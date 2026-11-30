"""Thumbnail YouTube: gợi ý bối cảnh/nhân vật, vẽ lớp, lưu ảnh ghép — trên bản sao project trong thư mục tạm."""
from __future__ import annotations

import base64
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from storytoon import paths, pipeline, thumbnail  # noqa: E402
from storytoon.schema import CharacterDef, CharacterInShot, Line, LocationDef, Shot, Storyboard  # noqa: E402

HEADERS = {'X-StoryToon': '1'}


def _sb() -> Storyboard:
    chars = [CharacterDef(id=c, name=c.upper(), asset_id=f'a_{c}') for c in ('chinh', 'phu', 'xac', 'qua_duong')]
    locs = [LocationDef(id='hoi_cung', name='Phòng hỏi cung', asset_id='x1'),
            LocationDef(id='hien_truong', name='Hiện trường', asset_id='x2'),
            LocationDef(id='chua_gan', name='Chưa gán')]
    shots = []
    for i in range(30):             # khung truyện: nhiều shot, không kịch tính
        shots.append(Shot(id=f'a{i}', location='hoi_cung', characters=[CharacterInShot(id='chinh', action='think')],
                          lines=[Line(speaker='chinh', text='...')]))
    for i in range(4):              # cao trào: xác + nhạc căng
        shots.append(Shot(id=f'b{i}', location='hien_truong', music_mood='horror', characters=[
            CharacterInShot(id='chinh', expression='shocked', action='cover_mouth'),
            CharacterInShot(id='xac', action='dead'), CharacterInShot(id='phu', expression='scared')]))
    shots.append(Shot(id='c0', location='hien_truong', characters=[CharacterInShot(id='qua_duong')]))
    shots.append(Shot(id='c1', location='hien_truong', characters=[CharacterInShot(id='chinh', action='dead')]))
    return Storyboard(title='t', characters=chars, locations=locs, shots=shots)


class SuggestTests(unittest.TestCase):
    def test_climax_location_beats_frame_story_location(self):
        sug = thumbnail.suggest(_sb())
        self.assertEqual(sug['location'], 'hien_truong')
        self.assertNotIn('chua_gan', [loc['id'] for loc in sug['locations']])

    def test_roles_and_defaults(self):
        by_id = {c['id']: c for c in thumbnail.suggest(_sb())['characters']}
        # nhân vật chính có 1 cảnh chết vẫn là nhân vật chính (đứng, biểu cảm kịch tính nhất)
        self.assertEqual(by_id['chinh']['role'], 'main')
        self.assertEqual(by_id['chinh']['expression'], 'shocked')
        self.assertEqual(by_id['chinh']['action'], 'think')
        self.assertEqual((by_id['xac']['role'], by_id['xac']['action']), ('victim', 'dead'))
        self.assertEqual(by_id['phu']['expression'], 'scared')
        self.assertTrue(by_id['chinh']['on'] and by_id['xac']['on'] and by_id['phu']['on'])
        self.assertEqual(thumbnail.suggest(_sb())['layout'], 'mystery')


def _jpeg(w=1280, h=720) -> str:
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (w, h), (40, 20, 20)).save(buf, 'JPEG')
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


class ThumbnailApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = next((paths.PROJECTS / n for n in pipeline.list_projects()
                    if (paths.PROJECTS / n / 'storyboard.json').exists()), None)
        if src is None:
            raise unittest.SkipTest('cần 1 project có storyboard.json')
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        shutil.copytree(src, root / 'demo_copy', ignore=shutil.ignore_patterns(
            '*.mp4', 'audio', 'shots', 'render*', 'cache*', 'thumbnail*', '*.wav'))
        cls.patches = [patch.object(paths, 'PROJECTS', root),
                       patch('storytoon.login_portal.LoginPortal.validate',
                             return_value=SimpleNamespace(email='t@example.com'))]
        for p in cls.patches:
            p.start()
        from fastapi.testclient import TestClient
        from storytoon.desktop_server import build_app
        cls.client = TestClient(build_app('thumb-test-token-' + '0' * 30))
        cls.dir = root / 'demo_copy'

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()

    def test_layers_then_save(self):
        st = self.client.get('/api/projects/demo_copy/thumbnail').json()
        self.assertTrue(st['ok'], st)
        sug = st['suggest']
        chosen = [c for c in sug['characters'] if c['on']][:2]
        r = self.client.post('/api/projects/demo_copy/thumbnail/layers', headers=HEADERS,
                             json={'location': sug['location'], 'characters': chosen})
        self.assertEqual(r.status_code, 200, r.text)
        layers = r.json()
        self.assertGreater(layers['background']['w'], 1000)
        self.assertEqual([c['id'] for c in layers['characters']], [c['id'] for c in chosen])
        for c in layers['characters']:            # ảnh lớp đọc được qua /api/file, có nền trong suốt
            img = self.client.get(c['url'])
            self.assertEqual(img.status_code, 200)
            from PIL import Image
            with Image.open(io.BytesIO(img.content)) as im:
                self.assertEqual(im.mode, 'RGBA')
                self.assertEqual(im.getpixel((0, 0))[3], 0)
                self.assertGreater(im.getchannel('A').getextrema()[1], 200)
        # lần 2: lấy lại từ cache (cùng tệp)
        again = self.client.post('/api/projects/demo_copy/thumbnail/layers', headers=HEADERS,
                                 json={'location': sug['location'], 'characters': chosen}).json()
        self.assertEqual(again['characters'][0]['url'].split('&v=')[0], layers['characters'][0]['url'].split('&v=')[0])

        state = {'version': 1, 'location': sug['location'], 'layers': [{'id': chosen[0]['id'], 'x': 300, 'y': 400,
                                                                         's': 0.6, 'flip': True, 'sil': False}]}
        ok = self.client.post('/api/projects/demo_copy/thumbnail/save', headers=HEADERS,
                              json={'image': _jpeg(), 'state': state})
        self.assertEqual(ok.status_code, 200, ok.text)
        self.assertTrue((self.dir / 'thumbnail.jpg').exists())
        back = self.client.get('/api/projects/demo_copy/thumbnail').json()
        self.assertEqual(back['state']['layers'][0]['x'], 300)
        self.assertTrue(back['saved'])

    def test_save_rejects_bad_images(self):
        for img in (_jpeg(640, 360), 'data:text/html;base64,PGI+', 'khong phai anh'):
            r = self.client.post('/api/projects/demo_copy/thumbnail/save', headers=HEADERS, json={'image': img})
            self.assertEqual(r.status_code, 400, img[:30])
        self.assertEqual(self.client.post('/api/projects/demo_copy/thumbnail/save',
                                          json={'image': _jpeg()}).status_code, 403)    # thiếu header

    def test_unknown_location_is_400(self):
        r = self.client.post('/api/projects/demo_copy/thumbnail/layers', headers=HEADERS,
                             json={'location': 'khong_co', 'characters': []})
        self.assertEqual(r.status_code, 400)


if __name__ == '__main__':
    unittest.main()
