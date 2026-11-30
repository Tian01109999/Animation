"""Sound effects from BBC Sound Effects / Mixkit (automatic) and Pixabay / Zapsplat / Sonniss (manual import),
added to assets/sfx/ like every other sound (source + licence recorded in the catalog).


    # automatic: search BBC Sound Effects + Mixkit for every key in WANTED that is still missing
    runtime/venv/Scripts/python.exe -X utf8 tools/fetch_local_sfx.py [--redo key1,key2]

    # manual downloads (Pixabay / Zapsplat / Sonniss need a browser or an account): put the files in a folder,
    # name each file after the sound you want (e.g. "door_slam.mp3", "car alarm.wav"), then:
    runtime/venv/Scripts/python.exe -X utf8 tools/fetch_local_sfx.py --import "D:/Downloads/pixabay" --source pixabay
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_audio_library as mal  # noqa: E402  (DSP helpers: _cut, fades, norms, encode_ogg)
from storytoon.audio import audio_io  # noqa: E402
from storytoon.paths import SFX  # noqa: E402

LOCAL_SFX = SFX          # target folder: the bundled library
from storytoon.tools_bin import add_bundled_to_path  # noqa: E402

CACHE = ROOT / 'cache' / 'audio-sources' / 'local'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'}
BBC_API = 'https://sound-effects-api.bbcrewind.co.uk/api/sfx/search'
BBC_MP3 = 'https://sound-effects-media.bbcrewind.co.uk/mp3/{id}.mp3'
LICENSES = {
    'bbc': ('BBC Sound Effects', 'BBC RemArc licence — personal, educational & research use only, no redistribution'),
    'mixkit': ('Mixkit', 'Mixkit Free License — use in your projects, no redistribution as standalone sounds'),
    'pixabay': ('Pixabay', 'Pixabay Content License — no redistribution as standalone sounds'),
    'zapsplat': ('Zapsplat', 'Zapsplat Standard License — attribution required on the free plan, no redistribution'),
    'sonniss': ('Sonniss GDC Game Audio Bundle', 'Sonniss royalty-free licence — no redistribution as a sound library'),
    'other': ('Manual import', 'see the original source'),
}

# key -> (kind, select, seconds, use, aliases, [sources])
#   source ('bbc', query, min_s, max_s, words) | ('mixkit', category, words)   words: one must appear in the title
WANTED: dict[str, tuple[str, str, float, str, list[str], list[tuple]]] = {
    'applause': ('oneshot', 'start', 8, 'Vỗ tay chúc mừng (tiệc cưới, sân khấu, khán giả).', ['clapping', 'cheering'],
                 [('mixkit', 'applause', ('applause', 'clap')), ('bbc', 'applause audience', 3, 30, ('applause',))]),
    'crowd_panic': ('ambience', 'mid', 20, 'Đám đông hoảng loạn la hét, chạy tán loạn.', ['panic', 'chaos', 'crowd_screaming'],
                    [('bbc', 'crowd screaming panic', 5, 90, ('scream', 'panic')), ('mixkit', 'crowd', ('scream', 'panic'))]),
    'elevator_ding': ('oneshot', 'start', 3, 'Chuông "ding" thang máy tới tầng.', ['ding', 'lift_bell'],
                      [('mixkit', 'ding', ('elevator', 'lift')), ('bbc', 'lift arrival bell', 0.3, 10, ('lift+bell', 'lift+chime', 'elevator+bell', 'lift+ping', 'lift+ding'))]),
    'furniture_drag': ('oneshot', 'start', 5, 'Kéo lê bàn ghế / sofa trên sàn (chặn cửa).', ['drag', 'push_sofa', 'barricade'],
                       [('bbc', 'furniture dragged across floor', 1, 15, ('furniture+drag', 'table+drag', 'chair+drag', 'chair+scrap', 'furniture+scrap', '!piano', '!man ')),
                        ('bbc', 'chair scraping floor', 1, 15, ('chair+scrap', 'chair+drag', '!piano'))]),
    'door_slam': ('oneshot', 'start', 3, 'Đóng sầm cửa thật mạnh.', ['slam', 'door_slam_heavy'],
                  [('bbc', 'door slam', 0.3, 6, ('slam',)), ('mixkit', 'doors', ('slam',))]),
    'glass_crack': ('oneshot', 'start', 3, 'Kính / màn hình nứt rạn (chưa vỡ hẳn).', ['crack_glass', 'cracking'],
                    [('mixkit', 'glass', ('crack',)), ('bbc', 'glass cracking', 0.3, 15, ('glass+crack', 'windscreen+crack', 'ice+crack'))]),
    'bone_crack': ('oneshot', 'start', 2, 'Gãy xương, bẻ cổ (rùng rợn).', ['bone_break', 'snap'],
                   [('mixkit', 'horror', ('bone',)), ('mixkit', 'hit', ('bone',)), ('bbc', 'bones breaking', 0.2, 8, ('bone',))]),
    'body_fall': ('oneshot', 'start', 2, 'Người ngã vật xuống sàn.', ['fall_down', 'collapse'],
                  [('bbc', 'body falling to floor', 0.3, 6, ('fall', 'body')), ('mixkit', 'falling', ('body', 'fall'))]),
    'car_alarm': ('oneshot', 'start', 10, 'Còi báo động ô tô hú liên hồi.', ['car_siren'],
                  [('bbc', 'car alarm', 3, 60, ('alarm',)), ('mixkit', 'alarm', ('car',))]),
    'ambulance_siren': ('oneshot', 'start', 12, 'Còi xe cứu thương chạy ngang.', ['ambulance'],
                        [('mixkit', 'siren', ('ambulance',)), ('bbc', 'ambulance siren', 5, 90, ('ambulance+siren', '!no siren', '!without siren'))]),
    'crow_caw': ('oneshot', 'start', 5, 'Quạ kêu — điềm gở, nghĩa địa, cảnh rợn ban ngày.', ['crow', 'raven'],
                 [('mixkit', 'bird', ('crow', 'raven', '!crowing', '!rooster')), ('bbc', 'carrion crow calling', 1, 40, ('carrion crow', 'crows+call', 'crow+call', '!distant', '!crowing', '!rooster'))]),
    'church_bell': ('oneshot', 'start', 12, 'Chuông nhà thờ ngân (đám tang, nửa đêm).', ['bell_toll', 'funeral_bell'],
                    [('bbc', 'church bell tolling', 5, 120, ('church+bell', 'bell+toll')), ('mixkit', 'church-bell', ('church', 'toll'))]),
    'music_box': ('oneshot', 'start', 15, 'Hộp nhạc leng keng — kỷ niệm buồn hoặc rùng rợn.', ['musicbox', 'lullaby'],
                  [('bbc', 'musical box', 3, 120, ('musical box', 'music box', 'musical-box')), ('mixkit', 'toy', ('music box',))]),
    'child_laugh': ('oneshot', 'start', 4, 'Tiếng trẻ con cười khúc khích (có thể rợn trong nhà hoang).', ['kid_laugh', 'giggle'],
                    [('mixkit', 'children', ('laugh', 'giggle')), ('bbc', 'child laughing', 1, 15, ('laugh',))]),
    'clock_chime': ('oneshot', 'start', 12, 'Đồng hồ quả lắc điểm giờ (nửa đêm, 3 giờ sáng).', ['grandfather_clock', 'strike_midnight'],
                    [('bbc', 'clock striking', 3, 60, ('clock',)), ('mixkit', 'clock', ('chime', 'strike', 'bell'))]),
    'flatline': ('oneshot', 'start', 6, 'Máy đo nhịp tim kêu một tiếng dài — bệnh nhân ngừng tim.', ['heart_flatline', 'dead_monitor'],
                 [('mixkit', 'hospital', ('flatline', 'flat line')), ('mixkit', 'beep', ('flatline', 'flat line', 'heart monitor')), ('bbc', 'cardiac monitor alarm', 2, 60, ('flat', 'continuous tone'))]),
    'gun_cock': ('oneshot', 'start', 2, 'Lên đạn / mở chốt an toàn súng.', ['reload', 'cock_gun'],
                 [('mixkit', 'gun', ('cock', 'reload', 'load')), ('mixkit', 'shot', ('cock', 'reload')), ('bbc', 'rifle bolt action', 0.3, 10, ('bolt', 'cocking', 'cocked', 'loading'))]),
    'wedding_party': ('ambience', 'mid', 20, 'Tiệc cưới / tiệc đông người trò chuyện, cụng ly.', ['party_chatter', 'reception'],
                      [('bbc', 'cocktail party crowd', 20, 400, ('party', 'reception')),
                       ('mixkit', 'party', ('crowd', 'party'))]),
    'intercom_buzz': ('oneshot', 'start', 3, 'Chuông cửa / interphone chung cư.', ['door_buzzer', 'doorbell_buzz'],
                      [('mixkit', 'doorbell', ('buzz', 'intercom', 'electric')), ('bbc', 'intercom buzzer', 0.3, 10, ('intercom', 'entryphone', 'entry phone', 'door+buzz'))]),
    'rat_squeak': ('oneshot', 'start', 4, 'Chuột kêu chít chít (kho, hầm, nhà hoang).', ['rats', 'mouse_squeak'],
                   [('bbc', 'rats squeaking', 1, 30, ('rat+squeak', 'mice+squeak', 'mouse+squeak', 'rats squeal'))]),
    'cat_hiss': ('oneshot', 'start', 3, 'Mèo xù lông rít / gào (thấy ma).', ['cat', 'angry_cat'],
                 [('mixkit', 'cat', ('cat+hiss', 'cat+angry', 'angry cat', 'cat+growl', '!lion')), ('bbc', 'cat hissing', 0.5, 20, ('cat+hiss', 'cat+spit', 'cats fighting'))]),
    'monster_roar': ('oneshot', 'start', 4, 'Quái vật gầm lớn.', ['roar', 'beast_roar'],
                     [('mixkit', 'monster', ('roar', 'monster')), ('mixkit', 'roar', ('roar',))]),
    'helicopter_close': ('ambience', 'mid', 20, 'Trực thăng bay lượn ngay trên đầu (cứu hộ, sân thượng).', ['helicopter_hover'],
                         [('bbc', 'helicopter hovering overhead', 10, 300, ('helicopter',))]),
    'elevator_motor': ('ambience', 'mid', 15, 'Tiếng động cơ thang máy chạy trong cabin.', ['lift_ride', 'elevator_hum'],
                       [('bbc', 'lift interior moving', 5, 120, ('lift', 'elevator'))]),
    'water_drip': ('ambience', 'mid', 15, 'Nước nhỏ giọt tí tách (phòng tắm, hầm ẩm).', ['drip', 'dripping'],
                   [('mixkit', 'water', ('drip',)), ('bbc', 'water dripping', 5, 200, ('water+drip', 'dripping tap', 'drips', '!wing', '!bill'))]),
    'sliding_door': ('oneshot', 'start', 3, 'Cửa kéo / cửa kính trượt mở.', ['glass_sliding_door'],
                     [('bbc', 'sliding door', 0.5, 10, ('sliding',)), ('mixkit', 'doors', ('sliding', 'slide'))]),
    'knock_slow': ('oneshot', 'start', 6, 'Gõ cửa chậm rãi từng tiếng — điều gì đó ngoài cửa lúc nửa đêm.', ['slow_knock', 'three_knocks'],
                   [('mixkit', 'doors', ('knock',)), ('bbc', 'knocking on door', 1, 15, ('knock',))]),
    'heels_steps': ('oneshot', 'start', 6, 'Tiếng giày cao gót gõ trên sàn.', ['high_heels', 'heels'],
                    [('bbc', 'high heels walking', 2, 60, ('heel',)), ('mixkit', 'footsteps', ('heel',))]),
    'tv_static_news': ('ambience', 'mid', 15, 'TV / radio rè rè xen tiếng bản tin mất sóng.', ['broken_broadcast'],
                       [('mixkit', 'static', ('static', 'radio', 'tv')), ('bbc', 'radio tuning', 3, 120, ('tuning', 'radio'))]),
    'heavy_rain_roof': ('ambience', 'mid', 25, 'Mưa nặng hạt đập mái tôn / mái nhà.', ['rain_roof', 'downpour'],
                        [('bbc', 'heavy rain on roof', 20, 600, ('rain',)), ('mixkit', 'rain', ('rain',))]),
}


def _get(url: str, data: bytes | None = None, **headers) -> bytes:
    for attempt in range(4):
        try:
            with urlopen(Request(url, data=data, headers={**UA, **headers}), timeout=120) as r:
                return r.read()
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(6 * (attempt + 1))
    raise RuntimeError(url)


def _cached(name: str, url: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / re.sub(r'[^\w.\-]+', '_', name)
    if not p.exists() or p.stat().st_size == 0:
        p.write_bytes(_get(url))
        time.sleep(1)
    return p


def matches(text: str, words: tuple[str, ...]) -> bool:
    """words: any of them may match; 'a+b' needs both a and b; '!x' anywhere in words rejects texts containing x."""
    t = text.lower()

    def has(p: str) -> bool:      # whole word start: 'drip' hits 'dripping', 'lift' does not hit 'uplifting'
        return re.search(r'\b' + re.escape(p), t) is not None
    if any(has(w[1:]) for w in words if w.startswith('!')):
        return False
    return any(all(has(p) for p in w.split('+')) for w in words if not w.startswith('!'))


def bbc_pick(query: str, lo: float, hi: float, words: tuple[str, ...]) -> dict | None:
    body = json.dumps({'criteria': {'from': 0, 'size': 30, 'query': query}}).encode()
    data = json.loads(_get(BBC_API, body, **{'Content-Type': 'application/json'}))
    for r in data.get('results', []):
        desc = (r.get('description') or '').lower()
        dur = (r.get('duration') or 0) / 1000
        if lo <= dur <= hi and matches(desc, words):
            return {'id': r['id'], 'title': r.get('description', ''), 'url': BBC_MP3.format(id=r['id']),
                    'page': f'https://sound-effects.bbcrewind.co.uk/search?q={r["id"]}'}
    return None


_mixkit_pages: dict[str, list[dict]] = {}


def mixkit_items(category: str) -> list[dict]:
    if category not in _mixkit_pages:
        html = _get(f'https://mixkit.co/free-sound-effects/{category}/').decode('utf-8', 'ignore')
        items = []
        for chunk in html.split('data-audio-player-preview-url-value="')[1:]:
            url = chunk.split('"', 1)[0]
            title = re.search(r'<h2[^>]*>\s*([^<]+?)\s*</h2>', chunk)
            iid = re.search(r'/sfx/(\d+)/', url)
            if title and iid:
                items.append({'id': iid.group(1), 'title': re.sub(r'\s+', ' ', title.group(1)), 'url': url,
                              'page': f'https://mixkit.co/free-sound-effects/{category}/'})
        _mixkit_pages[category] = items
        time.sleep(1)
    return _mixkit_pages[category]


def mixkit_pick(category: str, words: tuple[str, ...]) -> dict | None:
    return next((it for it in mixkit_items(category) if matches(it['title'], words)), None)


def process(src: Path, kind: str, select: str, seconds: float, dst: Path) -> float:
    x = audio_io.decode(src, channels=2)
    x = mal._cut(x, select, seconds)
    if kind == 'ambience':
        x = mal.rms_norm(mal.fades(x, 0.8, 0.8), -20)
    else:
        x = mal.peak_norm(mal.fades(x, 0.003, min(0.4, len(x) / mal.SR / 4)), -1)
    mal.encode_ogg(x, dst, 4)
    return round(len(x) / mal.SR, 2)


def load_catalog() -> dict:
    f = LOCAL_SFX / 'catalog.json'
    if f.exists():
        return json.loads(f.read_text(encoding='utf-8'))
    return {'schema': 1, 'note': 'KHO RIÊNG TRÊN MÁY — nguồn chỉ cho dùng cá nhân / phi thương mại. '
                                 'Không đóng gói, không chia sẻ, không đưa lên GitHub.', 'sounds': {}}


def save_catalog(cat: dict) -> None:
    LOCAL_SFX.mkdir(parents=True, exist_ok=True)
    (LOCAL_SFX / 'catalog.json').write_text(json.dumps(cat, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    readme = LOCAL_SFX.parent / 'README.txt'
    if LOCAL_SFX != SFX and not readme.exists():
        readme.write_text('Kho hiệu ứng riêng trên máy (BBC, Mixkit, Pixabay, Zapsplat, Sonniss...).\n'
                          'Chỉ dùng cá nhân / phi thương mại. KHÔNG đóng gói, KHÔNG chia sẻ, KHÔNG đưa lên GitHub.\n',
                          encoding='utf-8')


def bundled_names() -> set[str]:
    cat = {k: v for k, v in json.loads((SFX / 'catalog.json').read_text(encoding='utf-8')).get('sounds', {}).items()
           if k not in WANTED}
    return set(cat) | {a for v in cat.values() for a in v.get('aliases', [])}


def fetch(redo: set[str]) -> None:
    cat = load_catalog()
    taken = bundled_names()
    for key, (kind, select, seconds, use, aliases, sources) in WANTED.items():
        if key in taken:
            print(f'  {key:<18} đã có trong kho đóng gói — bỏ qua')
            continue
        dst = LOCAL_SFX / f'{key}.ogg'
        if key in cat['sounds'] and dst.exists() and key not in redo:
            continue
        pick, origin = None, None
        for s in sources:
            try:
                pick = bbc_pick(*s[1:]) if s[0] == 'bbc' else mixkit_pick(*s[1:])
            except Exception as e:  # noqa: BLE001
                print(f'  {key:<18} {s[0]} lỗi: {str(e)[:70]}')
                pick = None
            if pick:
                origin = s[0]
                break
        if not pick:
            if key in cat['sounds']:            # lần trước chọn sai -> bỏ hẳn, không giữ âm sai ngữ cảnh
                cat['sounds'].pop(key)
                dst.unlink(missing_ok=True)
                save_catalog(cat)
            print(f'  {key:<18} chưa tìm được âm phù hợp')
            continue
        LOCAL_SFX.mkdir(parents=True, exist_ok=True)
        dur = process(_cached(f'{origin}_{pick["id"]}.mp3', pick['url']), kind, select, seconds, dst)
        author, lic = LICENSES[origin]
        cat['sounds'][key] = {'file': dst.name, 'kind': kind, 'use': use,
                              'aliases': [a for a in aliases if a not in taken], 'duration': dur,
                              'source': {'title': pick['title'], 'author': author, 'license': lic, 'page': pick['page']}}
        save_catalog(cat)
        print(f'  {key:<18} {kind:<8} {dur:5.1f}s  {origin}: {pick["title"][:60]}')


def import_folder(folder: Path, source: str) -> None:
    cat = load_catalog()
    taken = bundled_names()
    for f in sorted(folder.iterdir()):
        if not re.search(r'\.(mp3|wav|ogg|flac|m4a|aiff?)$', f.name, re.I):
            continue
        key = re.sub(r'[^a-z0-9]+', '_', f.stem.lower()).strip('_')[:40]
        if not key or key in taken:
            print(f'  bỏ qua {f.name}: tên "{key}" trùng kho đóng gói — đổi tên file')
            continue
        spec = WANTED.get(key)
        kind, select, seconds, use, aliases = (spec[:5] if spec else
                                               ('ambience' if re.search(r'ambience|loop|rain|wind|crowd', key) else 'oneshot',
                                                'start', 20, f'{f.stem} (nhập tay từ {source})', []))
        dst = LOCAL_SFX / f'{key}.ogg'
        LOCAL_SFX.mkdir(parents=True, exist_ok=True)
        dur = process(f, kind, 'mid' if kind == 'ambience' else select, seconds, dst)
        author, lic = LICENSES.get(source, LICENSES['other'])
        cat['sounds'][key] = {'file': dst.name, 'kind': kind, 'use': use, 'aliases': [a for a in aliases if a not in taken],
                              'duration': dur, 'source': {'title': f.name, 'author': author, 'license': lic, 'page': ''}}
        print(f'  {key:<18} {kind:<8} {dur:5.1f}s  {source}: {f.name}')
    save_catalog(cat)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--redo', default='', help='keys to search again, comma separated')
    ap.add_argument('--import', dest='folder', type=Path, help='folder of manually downloaded sounds')
    ap.add_argument('--source', default='other', choices=sorted(LICENSES), help='where the imported files came from')
    a = ap.parse_args()
    add_bundled_to_path()
    if a.folder:
        import_folder(a.folder, a.source)
    else:
        fetch({k.strip() for k in a.redo.split(',') if k.strip()})
    cat = load_catalog()
    print('kho riêng:', len(cat['sounds']), 'âm ->', LOCAL_SFX)


if __name__ == '__main__':
    main()
