"""Build the full in-app update package: StoryToon-Update-<version>.zip (+ .sha256).

Contains the desktop EXE, storytoon/ code and the whole assets/ library, plus update.json
with the changelog and the files removed since earlier published packages.
Usage: python tools/prepare_update.py --notes docs/release_notes/1.1.0.md
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from storytoon import __version__
from storytoon.updater import ASSETS_VERSION_FILE, EXE_NAME

ASSETS_LIBRARY_VERSION = '1.2.0'   # marker so old assets-only clients stop prompting


def previous_paths(dist: Path, skip: str = '') -> set[str]:
    """Root-relative paths shipped (or already deleted) by earlier packages found in dist/.

    Earlier update packages contribute their files and their own delete lists, so deletions
    carry forward even when the original full release zip is no longer in dist/.
    """
    seen: set[str] = set()
    # Keep old-client cleanup even when dist/ has been cleared between releases.
    git = ROOT / 'runtime' / 'devtools' / 'git' / 'cmd' / 'git.exe'
    if git.is_file() and (ROOT / '.git').exists():
        deleted = subprocess.run(
            [str(git), '-c', 'core.quotepath=false', 'log', '--no-renames', '--diff-filter=D', '--name-only', '--format=', '--', 'assets', 'storytoon'],
            cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True)
        seen.update(p for p in deleted.stdout.splitlines() if p.startswith(('storytoon/', 'assets/')))
    for z in dist.glob('*.zip'):
        if z.name == skip:
            continue
        try:
            with zipfile.ZipFile(z) as archive:
                if 'update.json' in archive.namelist():
                    try:
                        old = json.loads(archive.read('update.json').decode('utf-8'))
                        seen.update(p for p in old.get('delete', []) if isinstance(p, str)
                                    and p.startswith(('storytoon/', 'assets/')))
                    except (ValueError, AttributeError):
                        pass
                for name in archive.namelist():
                    if name.endswith('/'):
                        continue
                    if name.startswith('StoryToon/'):
                        name = name[len('StoryToon/'):]
                    if name.startswith(('storytoon/', 'assets/')):
                        seen.add(name)
        except zipfile.BadZipFile:
            continue
    return seen


_COMPILE = r'''
import importlib.util, pathlib, py_compile, sys
src_root, out_root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
for src in sorted((src_root / "storytoon").rglob("*.py")):
    if "__pycache__" in src.parts:
        continue
    rel = src.relative_to(src_root)
    cache = pathlib.Path(importlib.util.cache_from_source(str(rel)))
    target = out_root / cache
    target.parent.mkdir(parents=True, exist_ok=True)
    py_compile.compile(str(src), cfile=str(target), dfile=rel.as_posix(), doraise=True,
                       invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    print(cache.as_posix())
'''


def precompiled(stage: Path) -> list[tuple[Path, str]]:
    """Bytecode for storytoon/ built by the bundled runtime Python (same version the app runs).

    CHECKED_HASH pycs stay valid after unzip even though file timestamps change, so the first
    launch after an update does not have to recompile every module.
    """
    python = ROOT / 'runtime' / 'python' / 'python.exe'
    if not python.is_file():
        raise RuntimeError(f'Missing bundled Python: {python}')
    out = subprocess.run([str(python), '-I', '-X', 'utf8', '-c', _COMPILE, str(ROOT), str(stage)],
                         capture_output=True, text=True, encoding='utf-8', check=True)
    return [(stage / rel, rel) for rel in out.stdout.split()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--notes', required=True, help='Markdown/text file with the changelog')
    parser.add_argument('--exe', help='Desktop EXE to ship (default: .new.exe build, else the root EXE)')
    args = parser.parse_args()
    notes = Path(args.notes).read_text(encoding='utf-8').strip()
    version = __version__
    if args.exe:
        exe = Path(args.exe)
    else:
        exe = ROOT / 'StoryToon-Desktop-Portable.new.exe'
        if not exe.exists():
            exe = ROOT / EXE_NAME
    files: list[tuple[Path, str]] = [(exe, EXE_NAME), (ROOT / 'README.md', 'README.md')]
    config = ROOT / (EXE_NAME + '.config')
    if config.exists():
        files.append((config, EXE_NAME + '.config'))
    marker = 'assets/' + ASSETS_VERSION_FILE
    for tree in ('storytoon', 'assets'):
        for path in sorted((ROOT / tree).rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            rel = path.relative_to(ROOT).as_posix()
            if '__pycache__' in rel or path.suffix in ('.pyc', '.pyo', '.updating') or rel == marker:
                continue
            if path.name.lower() in ('auth.json', 'credentials.json', '.env'):
                raise RuntimeError(f'Account data in package input: {rel}')
            files.append((path, rel))
    stage_dir = tempfile.TemporaryDirectory(prefix='storytoon-pyc-')
    compiled = precompiled(Path(stage_dir.name))
    files.extend(compiled)
    current = {rel for _, rel in files}
    output = ROOT / 'dist' / f'StoryToon-Update-{version}.zip'
    deleted = sorted(p for p in previous_paths(ROOT / 'dist', skip=output.name)
                     if p not in current and p != marker)
    manifest = {'version': version, 'notes': notes, 'delete': deleted}
    output.parent.mkdir(exist_ok=True)
    temporary = output.with_suffix('.partial')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path, rel in files:
            archive.write(path, rel)
        archive.writestr(marker, json.dumps({'schema': 1, 'version': ASSETS_LIBRARY_VERSION}, indent=2) + '\n')
        archive.writestr('update.json', json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    with zipfile.ZipFile(temporary) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f'Corrupt archive entry: {bad}')
    temporary.replace(output)
    stage_dir.cleanup()
    print(f'precompiled {len(compiled)} modules (__pycache__, checked-hash)')
    with output.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    output.with_suffix('.zip.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    print(f'{output.name}: {len(files)} files, {len(deleted)} deletions, {output.stat().st_size:,} bytes')
    print(f'SHA256 {digest}')
    for rel in deleted[:40]:
        print('  delete', rel)


if __name__ == '__main__':
    main()
