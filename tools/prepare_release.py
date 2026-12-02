"""Package the root portable app without local accounts or generated work — bản gửi cho người khác dùng.

Không đóng gói: projects/, cache/ (khoá Freesound, mẫu giọng), logs/, config.yaml riêng (dùng config.example.yaml),
dist/, .git, runtime/venv, runtime/chatgpt-account, runtime/chrome-profile, runtime/desktop-webview (cookie WebView)…
Loại thêm: âm BBC / Mixkit (giấy phép chỉ dùng nội bộ, không được phân phối lại) khỏi assets/sfx + catalog.json,
tệp tạm (.updating / .partial / .bak / .orig), __pycache__. Dừng nếu thấy email trong tệp văn bản sẽ đóng gói.
"""
from pathlib import Path
import hashlib
import json
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from storytoon import __version__

ROOT_FILES = (
    'StoryToon-Desktop-Portable.exe', 'StoryToon-Desktop-Portable.exe.config',
    'StoryToon.bat', 'Microsoft.Web.WebView2.Core.dll',
    'Microsoft.Web.WebView2.WinForms.dll', 'WebView2Loader.dll',
    'WebView2-LICENSE.txt', 'README.md',
)
TREES = ('storytoon', 'assets', 'runtime/python', 'runtime/node',
         'runtime/codex', 'runtime/ffmpeg', 'runtime/rhubarb')
TEMP_SUFFIXES = ('.updating', '.partial', '.bak', '.orig', '.tmp')
SFX_CATALOG = 'assets/sfx/catalog.json'
INTERNAL_ONLY = re.compile(r'bbc|mixkit', re.I)          # giấy phép không cho phân phối lại
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]+@(?:gmail|yahoo|outlook|hotmail|icloud|proton)\.[a-z]{2,}', re.I)
TEXT_SUFFIXES = {'.py', '.js', '.json', '.html', '.css', '.md', '.txt', '.yaml', '.yml', '.toml', '.ini', '.cfg'}


def shareable_sfx() -> tuple[bytes, set[str]]:
    """catalog.json của SFX đã bỏ âm BBC / Mixkit + tập tệp âm bị loại."""
    data = json.loads((ROOT / SFX_CATALOG).read_text(encoding='utf-8'))
    sounds = data.get('sounds', {})
    dropped = {k for k, v in sounds.items() if INTERNAL_ONLY.search(json.dumps(v.get('source', ''), ensure_ascii=False))}
    files = {'assets/sfx/' + sounds[k].get('file', f'{k}.ogg') for k in dropped}
    data['sounds'] = {k: v for k, v in sounds.items() if k not in dropped}
    return json.dumps(data, ensure_ascii=False, indent=1).encode('utf-8') + b'\n', files


def main():
    output = ROOT / 'dist' / f'StoryToon-{__version__}-Windows-x64.zip'
    output.parent.mkdir(exist_ok=True)
    files = [(ROOT / name, name) for name in ROOT_FILES]
    files.append((ROOT / 'config.example.yaml', 'config.yaml'))
    sfx_catalog, internal_files = shareable_sfx()
    for directory in TREES:
        source = ROOT / directory
        if not source.is_dir():
            raise RuntimeError(f'Missing dependency: {directory}')
        for path in sorted(source.rglob('*')):
            if not path.is_file():
                continue
            relative = path.relative_to(ROOT)
            if '__pycache__' in relative.parts or path.suffix in ('.pyc', '.pyo'):
                continue
            if path.name.endswith(TEMP_SUFFIXES) or relative.as_posix() in internal_files \
                    or relative.as_posix() == SFX_CATALOG:
                continue
            if (path.name.lower() in ('auth.json', 'credentials.json', '.env')
                    or path.suffix == '.dat' and 'session' in path.name.lower()):
                raise RuntimeError(f'Account data found in package input: {relative}')
            if path.suffix.lower() in TEXT_SUFFIXES and 'site-packages' not in relative.parts \
                    and EMAIL.search(path.read_bytes()):
                raise RuntimeError(f'Email found in package input: {relative}')
            files.append((path, relative.as_posix()))
    for name in ('config.example.yaml', 'README.md'):
        if EMAIL.search((ROOT / name).read_bytes()):
            raise RuntimeError(f'Email found in package input: {name}')
    temporary = output.with_suffix('.partial')
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path, name in files:
            archive.write(path, 'StoryToon/' + name)
        archive.writestr('StoryToon/' + SFX_CATALOG, sfx_catalog)
    print(f'Bỏ {len(internal_files)} âm BBC/Mixkit (chỉ dùng nội bộ)')
    with zipfile.ZipFile(temporary) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f'Corrupt archive entry: {bad}')
    temporary.replace(output)
    with output.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    output.with_suffix('.zip.sha256').write_text(f'{digest}  {output.name}\n', encoding='ascii')
    print(f'Created {output.name}: {len(files)} files, {output.stat().st_size:,} bytes')
    print(f'SHA256 {digest}')


if __name__ == '__main__':
    main()
