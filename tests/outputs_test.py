"""Thư mục người dùng chọn để lưu phim / thumbnail: cài đặt, chép sau khi dựng, chép khi lưu thumbnail."""
from __future__ import annotations

import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from storytoon import config, outputs, paths, pipeline  # noqa: E402
from tests.thumbnail_test import _jpeg  # noqa: E402

HEADERS = {'X-StoryToon': '1'}


class OutputFolderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = next((paths.PROJECTS / n for n in pipeline.list_projects()
                    if (paths.PROJECTS / n / 'storyboard.json').exists()), None)
        if src is None:
            raise unittest.SkipTest('cần 1 project có storyboard.json')
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        shutil.copytree(src, root / 'projects' / 'phim_a', ignore=shutil.ignore_patterns(
            '*.mp4', 'audio', 'shots', '*.wav', 'thumbnail*', 'breakdown_parts*'))
        cfg_file = root / 'config.yaml'
        cfg_file.write_text('tts:\n  engine: edge\n', encoding='utf-8')
        cls.patches = [patch.object(paths, 'PROJECTS', root / 'projects'),
                       patch.object(paths, 'CONFIG_FILE', cfg_file),          # không đụng config.yaml thật
                       patch.object(config, 'CONFIG_FILE', cfg_file),
                       patch('storytoon.login_portal.LoginPortal.validate',
                             return_value=SimpleNamespace(email='t@example.com'))]
        for p in cls.patches:
            p.start()
        config.cfg.cache_clear()
        from fastapi.testclient import TestClient
        from storytoon.desktop_server import build_app
        cls.client = TestClient(build_app('outputs-test-token-' + '0' * 30))
        cls.root, cls.cfg_file = root, cfg_file

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        config.cfg.cache_clear()
        cls.tmp.cleanup()

    def set_folder(self, kind, path):
        return self.client.post('/api/output-folders', headers=HEADERS, json={'kind': kind, 'path': str(path)})

    def test_validate(self):
        self.assertEqual(outputs.validate(''), '')
        with self.assertRaises(ValueError):
            outputs.validate('tuong_doi\\video')
        new = self.root / 'moi' / 'tao'
        self.assertEqual(outputs.validate(f'"{new}"'), str(new))
        self.assertTrue(new.is_dir())

    def test_settings_roundtrip_keeps_other_config(self):
        r = self.set_folder('video', self.root / 'Video ra')
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.client.get('/api/output-folders').json()['video'], str(self.root / 'Video ra'))
        self.assertIn('engine: edge', self.cfg_file.read_text(encoding='utf-8'))
        self.assertEqual(self.set_folder('video', '').json()['video'], '')               # Mặc định
        self.assertEqual(self.set_folder('khac', self.root).status_code, 400)
        self.assertEqual(self.set_folder('video', 'chi_ten').status_code, 400)
        self.assertEqual(self.client.post('/api/output-folders', json={'kind': 'video', 'path': ''}).status_code, 403)

    def test_run_copies_final_video(self):
        out_dir = self.root / 'Phim xuất'
        self.set_folder('video', out_dir)
        pr = pipeline.project('phim_a')

        def fake_run(p, steps, force=False, progress=None):
            pr.final.write_bytes(b'mp4-data' * 1000)
            return {}
        try:
            with patch.object(pipeline, 'run', side_effect=fake_run):
                job = self.client.post('/api/projects/phim_a/run', headers=HEADERS,
                                       json={'steps': ['render']}).json()['job']
                deadline = time.time() + 20
                while not (j := self.client.get(f'/api/jobs/{job}').json())['done'] and time.time() < deadline:
                    time.sleep(0.05)
            self.assertIsNone(j['error'], j)
            dst = out_dir / 'phim_a.mp4'
            self.assertEqual(dst.read_bytes(), pr.final.read_bytes())
            self.assertTrue(any('Đã lưu phim' in line for line in j['lines']), j['lines'])
            # nút "Lưu phim hiện có vào thư mục"
            dst.unlink()
            r = self.client.post('/api/projects/phim_a/final/export', headers=HEADERS)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertTrue(dst.exists())
        finally:
            self.set_folder('video', '')
        self.assertEqual(self.client.post('/api/projects/phim_a/final/export', headers=HEADERS).status_code, 400)

    def test_thumbnail_save_copies_to_folder(self):
        out_dir = self.root / 'Thumb'
        self.set_folder('thumb', out_dir)
        try:
            r = self.client.post('/api/projects/phim_a/thumbnail/save', headers=HEADERS, json={'image': _jpeg()})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual(r.json()['path'], str(out_dir / 'phim_a_thumbnail.jpg'))
            self.assertTrue((out_dir / 'phim_a_thumbnail.jpg').exists())
            self.assertTrue((paths.PROJECTS / 'phim_a' / 'thumbnail.jpg').exists())      # bản trong project vẫn có
        finally:
            self.set_folder('thumb', '')


if __name__ == '__main__':
    unittest.main()
