"""Extra CC0 sound sources for tools/make_audio_library.py: Kenney.nl audio packs and OpenGameArt.org CC0 packs.

Every pack is CC0 (checked: Kenney License.txt says CC0; each OpenGameArt page lists only "CC0"), so the processed
sounds can ship inside the app. Downloads are cached in cache/audio-sources/extra/<pack>/ (never packaged).

Short game clips are assembled into usable story sounds:
  single  - one file
  seq     - the files played one after another with a gap (footsteps, banging on a door, clinks)
  scatter - many files placed at random over `length` seconds (zombie horde, crowd of moans)
"""
from __future__ import annotations

import io
import json
import random
import re
import time
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'cache' / 'audio-sources' / 'extra'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) StoryToonAssetBuilder/1.0'}
AUDIO = re.compile(r'\.(ogg|wav|mp3|flac|oga)$', re.I)

KENNEY = ['impact-sounds', 'rpg-audio', 'interface-sounds', 'sci-fi-sounds']
OGA = {  # slug -> author (page lists the CC0 license)
    'zombies-sound-pack': 'artisticdude', 'zombie-moans': 'Darsycho', '80-cc0-creature-sfx': 'rubberduck',
    '100-cc0-sfx': 'rubberduck', '100-cc0-sfx-2': 'rubberduck', '202-more-sound-effects': 'OwlishMedia',
    'ghost-breath': 'qubodup', 'horror-sfx': 'TinyWorlds', 'fire-crackling': 'AntumDeluge',
    'ghost-monster-voice-moaning-growling': 'qubodup', 'horror-scream1': 'Vinrax',
    'zombie-skeleton-monster-voice-effects': 'ArcadeParty', 'rpg-sound-pack': 'artisticdude', 'random-sfx': 'Ecrivain',
}

# key -> (pack dir, [globs], mode, kwargs, use, aliases, kind)
RECIPES: dict[str, tuple[str, list[str], str, dict, str, list[str], str]] = {
    # zombies / horror voices
    'zombie_growl': ('oga_zombies-sound-pack', ['**/zombie-1.wav', '**/zombie-4.wav', '**/zombie-7.wav', '**/zombie-12.wav'],
                     'seq', {'gap': 0.45}, 'Zombie / người nhiễm bệnh gầm gừ, rít lên khi lao tới.',
                     ['zombie', 'infected_growl', 'zombie_attack'], 'oneshot'),
    'zombie_horde': ('oga_zombies-sound-pack', ['**/zombie-*.wav'], 'scatter', {'length': 14, 'n': 34, 'seed': 3},
                     'Cả đám zombie gầm gừ ngoài hành lang / ngoài cửa (âm nền).',
                     ['zombies', 'horde', 'infected_crowd'], 'ambience'),
    'zombie_moan': ('oga_zombie-moans', ['**/*.ogg'], 'single', {}, 'Tiếng rên rỉ trầm, kéo dài của xác sống.',
                    ['zombie_groan', 'undead_moan'], 'oneshot'),
    'man_yell': ('oga_zombie-skeleton-monster-voice-effects', ['**/humanYell1.wav', '**/humanYell2.wav'], 'seq',
                 {'gap': 0.25}, 'Đàn ông hét lên (đau, hoảng, cảnh báo).', ['shout', 'man_scream'], 'oneshot'),
    'death_cry': ('oga_zombie-skeleton-monster-voice-effects', ['**/humanDeath2.wav'], 'single', {},
                  'Tiếng kêu tắt nghẹn của người bị tấn công / gục chết.', ['dying', 'death_scream'], 'oneshot'),
    'horror_scream': ('oga_horror-scream1', ['**/*.mp3'], 'single', {'seconds': 4},
                      'Tiếng hét kinh hoàng vọng xa.', ['distant_scream', 'terror_scream'], 'oneshot'),
    'ghost_groan': ('oga_ghost-monster-voice-moaning-growling', ['**/wav/qubodup-GhostMoan02.wav'], 'single', {},
                   'Hồn ma rên dài, trầm đục.', ['spirit_moan', 'ghost_wail_low'], 'oneshot'),
    'ghost_breath': ('oga_ghost-breath', ['**/*.flac'], 'single', {}, 'Hơi thở ma quái sát bên tai.',
                     ['creepy_breath', 'breath_ghost'], 'oneshot'),
    'horror_drone': ('oga_horror-sfx', ['**/horror_effect1.wav'], 'single', {'seconds': 20},
                     'Âm nền rùng rợn kéo dài, căng thẳng chờ điều xấu.', ['creepy_ambience', 'dread', 'tension_drone'],
                     'ambience'),
    'hollow_wind': ('oga_random-sfx', ['**/Hollow_Wind.wav'], 'single', {}, 'Gió rít trong toà nhà / hành lang trống.',
                    ['empty_building', 'eerie_wind'], 'ambience'),
    'snore': ('oga_80-cc0-creature-sfx', ['**/snore.ogg'], 'seq', {'repeat': 5, 'gap': 1.1},
              'Tiếng ngáy đều đều — có người đang ngủ say.', ['snoring', 'sleeping'], 'ambience'),
    # violence / impacts
    'punch': ('kenney_impact-sounds', ['**/impactPunch_heavy_000.ogg'], 'single', {}, 'Đấm, đánh mạnh vào người.',
              ['slap', 'beating', 'fist'], 'oneshot'),
    'bite': ('oga_rpg-sound-pack', ['**/bite-small.wav', '**/bite-small3.wav'], 'seq', {'gap': 0.08},
             'Cắn xé (zombie cắn người).', ['bite_flesh', 'zombie_bite'], 'oneshot'),
    'gore_squish': ('kenney_sci-fi-sounds', ['**/slime_000.ogg', '**/slime_001.ogg'], 'seq', {'gap': 0.05},
                    'Âm ướt nhầy, máu thịt (cảnh rùng rợn).', ['squish', 'gore', 'flesh'], 'oneshot'),
    'knife_draw': ('kenney_rpg-audio', ['**/drawKnife1.ogg'], 'single', {}, 'Rút dao.', ['unsheathe', 'blade_draw'], 'oneshot'),
    'knife_stab': ('kenney_rpg-audio', ['**/knifeSlice.ogg'], 'single', {}, 'Dao đâm / chém.', ['stab', 'slash'], 'oneshot'),
    'explosion': ('kenney_sci-fi-sounds', ['**/lowFrequency_explosion_000.ogg'], 'single', {}, 'Tiếng nổ trầm từ xa.',
                  ['blast', 'boom_far'], 'oneshot'),
    # doors / locks / objects
    'door_pound': ('oga_100-cc0-sfx', ['**/slam_01.ogg', '**/slam_02.ogg', '**/slam_03.ogg', '**/slam_05.ogg',
                                       '**/slam_02.ogg', '**/slam_06.ogg'], 'seq', {'gap': 0.32},
                   'Đập cửa thình thình dồn dập (ai đó muốn xông vào).', ['banging', 'door_bang', 'pounding'], 'oneshot'),
    'key_unlock': ('oga_202-more-sound-effects', ['**/Key_Lock_Door_01.wav'], 'single', {},
                   'Tra chìa, vặn ổ khoá mở cửa.', ['unlock', 'key_turn', 'lock_door'], 'oneshot'),
    'door_latch': ('kenney_rpg-audio', ['**/metalLatch.ogg'], 'single', {}, 'Cài chốt / then cửa.', ['latch', 'bolt'],
                   'oneshot'),
    'chain_rattle': ('oga_rpg-sound-pack', ['**/chainmail1.wav', '**/chainmail2.wav'], 'seq', {'gap': 0.15},
                     'Xích leng keng (xích cửa, xích sắt).', ['chain', 'door_chain'], 'oneshot'),
    'floor_creak': ('kenney_rpg-audio', ['**/creak1.ogg', '**/creak2.ogg'], 'seq', {'gap': 0.5},
                    'Sàn gỗ / đồ gỗ kêu cót két.', ['creaking', 'wood_creak'], 'oneshot'),
    'cloth_rustle': ('kenney_rpg-audio', ['**/cloth1.ogg', '**/cloth3.ogg', '**/cloth2.ogg'], 'seq', {'gap': 0.12},
                     'Sột soạt quần áo, chăn (trở mình, mặc đồ).', ['rustle', 'clothes'], 'oneshot'),
    'book_close': ('kenney_rpg-audio', ['**/bookOpen.ogg', '**/bookFlip1.ogg', '**/bookClose.ogg'], 'seq', {'gap': 0.3},
                   'Mở sách, lật trang rồi gập lại.', ['book', 'notebook'], 'oneshot'),
    'glass_clink': ('kenney_impact-sounds', ['**/impactGlass_light_000.ogg', '**/impactGlass_light_003.ogg'], 'seq',
                    {'gap': 0.25}, 'Cụng ly, chạm ly thuỷ tinh (tiệc).', ['toast', 'clink', 'cheers'], 'oneshot'),
    'bottle_clink': ('oga_rpg-sound-pack', ['**/bottle.wav'], 'single', {}, 'Chai thuỷ tinh / chai nước va nhau.',
                     ['bottle'], 'oneshot'),
    'drink_gulp': ('oga_202-more-sound-effects', ['**/Drink_05.wav'], 'single', {}, 'Uống nước ừng ực.',
                   ['drink', 'gulp', 'drinking'], 'oneshot'),
    'dishes': ('oga_100-cc0-sfx', ['**/dishes_01.ogg', '**/dishes_03.ogg'], 'seq', {'gap': 0.2},
               'Chén bát va nhau, dọn bàn.', ['plates', 'kitchen_clatter'], 'oneshot'),
    'water_splash': ('oga_100-cc0-sfx', ['**/splash_01.ogg'], 'single', {}, 'Nước bắn tung, rơi xuống nước.',
                     ['splash'], 'oneshot'),
    'toilet_flush': ('oga_100-cc0-sfx', ['**/toilet_01.ogg'], 'single', {}, 'Xả nước bồn cầu.', ['flush'], 'oneshot'),
    'light_switch': ('oga_100-cc0-sfx', ['**/switch_02.ogg'], 'single', {}, 'Bật / tắt công tắc đèn.',
                     ['switch', 'lights_off', 'lights_on'], 'oneshot'),
    'fire_crackle': ('oga_fire-crackling', ['**/fire-1_0.ogg'], 'single', {}, 'Lửa cháy lách tách (đống lửa, nhà cháy).',
                     ['fire', 'burning', 'campfire'], 'ambience'),
    'water_stream': ('oga_100-cc0-sfx-2', ['**/sfx100v2_loop_water_02.ogg'], 'single', {}, 'Nước chảy liên tục.',
                     ['running_water', 'stream'], 'ambience'),
    # footsteps by surface
    'footsteps_wood': ('kenney_impact-sounds', ['**/footstep_wood_00[0-4].ogg'] * 2, 'seq', {'gap': 0.42},
                       'Bước chân trên sàn gỗ trong nhà.', ['steps_wood', 'walking_inside'], 'oneshot'),
    'footsteps_concrete': ('kenney_impact-sounds', ['**/footstep_concrete_00[0-4].ogg'] * 2, 'seq', {'gap': 0.4},
                           'Bước chân trên nền xi măng (cầu thang thoát hiểm, hầm xe).', ['steps_concrete'], 'oneshot'),
    'footsteps_carpet': ('kenney_impact-sounds', ['**/footstep_carpet_00[0-4].ogg'] * 2, 'seq', {'gap': 0.42},
                         'Bước chân êm trên thảm (hành lang khách sạn, chung cư).', ['steps_carpet', 'sneaking'], 'oneshot'),
    'running_steps': ('kenney_impact-sounds', ['**/footstep_concrete_00[0-4].ogg'] * 3, 'seq', {'gap': 0.17},
                      'Tiếng chạy gấp, bỏ chạy.', ['running', 'run_away'], 'oneshot'),
}


def _get(url: str, **headers) -> bytes:
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={**UA, **headers}), timeout=180) as r:
                return r.read()
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(url)


def _unpack(dst: Path, data: bytes, name: str) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    if data[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for n in z.namelist():
                if AUDIO.search(n) or n.lower().endswith('license.txt'):
                    t = dst / re.sub(r'[^\w.\-/]+', '_', n)
                    t.parent.mkdir(parents=True, exist_ok=True)
                    t.write_bytes(z.read(n))
    elif AUDIO.search(name):
        (dst / re.sub(r'[^\w.\-]+', '_', name)).write_bytes(data)


def fetch_packs() -> dict[str, dict]:
    """Download (once) every pack and return {pack_dir: {'title', 'author', 'page', 'license'}}."""
    from urllib.parse import unquote
    info: dict[str, dict] = {}
    for pack in KENNEY:
        d = CACHE / f'kenney_{pack}'
        page = f'https://kenney.nl/assets/{pack}'
        if not d.exists():
            link = json.loads(_get('https://kenney.nl/download-link/' + f'assets/{pack}'.encode().hex(), Referer=page))['url']
            _unpack(d, _get(link), pack + '.zip')
        lic = next(d.rglob('License.txt'), None)
        if lic is None or 'CC0' not in lic.read_text(errors='ignore'):
            raise SystemExit(f'Kenney {pack}: không thấy giấy phép CC0 — dừng.')
        info[d.name] = {'title': f'Kenney {pack}', 'author': 'Kenney (kenney.nl)', 'license': 'CC0', 'page': page}
    for slug, author in OGA.items():
        d = CACHE / f'oga_{slug}'
        page = f'https://opengameart.org/content/{slug}'
        html = _get(page).decode('utf-8', 'ignore')
        i = html.find('field-name-field-art-licenses')
        lic = re.findall(r"class='license-name'>([^<]+)<", html[i: i + 2000])
        if lic != ['CC0']:
            raise SystemExit(f'OpenGameArt {slug}: giấy phép {lic} không phải CC0 — dừng.')
        if not d.exists():
            for f in re.findall(r'href="(https://opengameart\.org/sites/default/files/[^"]+)"', html):
                fname = unquote(f.rsplit('/', 1)[1])
                if fname.lower().endswith('.zip') or AUDIO.search(fname):
                    _unpack(d, _get(f), fname)
                    time.sleep(1)
        info[d.name] = {'title': f'OpenGameArt: {slug}', 'author': author, 'license': 'CC0', 'page': page}
    return info


def _files(pack: str, globs: list[str]) -> list[Path]:
    out: list[Path] = []
    for g in globs:
        hits = [p for p in sorted((CACHE / pack).glob(g)) if p.is_file() and not p.name.startswith('._')]
        if not hits:
            raise SystemExit(f'{pack}: không có file khớp {g}')
        out.extend(hits)
    return out


def assemble(key: str, decode, sr: int) -> tuple[np.ndarray, list[str]]:
    """Build the audio for RECIPES[key]; returns (stereo float array, source file names)."""
    pack, globs, mode, kw, *_ = RECIPES[key]
    files = _files(pack, globs)
    clips = [decode(p) for p in files]
    if mode == 'single':
        x = clips[0]
    elif mode == 'seq':
        rep = int(kw.get('repeat', 1))
        gap = np.zeros((int(kw.get('gap', 0.3) * sr), 2), np.float32)
        parts = []
        for _ in range(rep):
            for c in clips:
                parts += [c, gap]
        x = np.concatenate(parts[:-1])
    else:  # scatter
        rng = random.Random(kw.get('seed', 1))
        n = int(kw.get('length', 12) * sr)
        x = np.zeros((n, 2), np.float32)
        for _ in range(int(kw.get('n', 20))):
            c = rng.choice(clips) * rng.uniform(0.35, 1.0)
            pan = rng.uniform(0.3, 1.0)
            c = c * np.array([pan, 1.3 - pan], np.float32)
            at = rng.randrange(0, max(1, n - len(c)))
            x[at: at + len(c)] += c[: n - at]
        x /= max(1e-6, float(np.abs(x).max()))
    return x.astype(np.float32), sorted({p.name for p in files})
