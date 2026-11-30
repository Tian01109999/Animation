"""Giao diện HTML/JS: job nền, chống chạy trùng, lưu gán asset — trên bản sao project trong thư mục tạm."""
from __future__ import annotations

import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from storytoon import paths, pipeline, ui  # noqa: E402

HEADERS = {'X-StoryToon': '1'}


def _source_project() -> Path | None:
    for name in pipeline.list_projects():
        d = paths.PROJECTS / name
        if (d / 'storyboard.json').exists() and (d / 'script.txt').exists():
            return d
    return None


class WebUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = _source_project()
        if src is None:
            raise unittest.SkipTest('cần 1 project có storyboard.json')
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        shutil.copytree(src, root / 'demo_copy', ignore=shutil.ignore_patterns('*.mp4', 'audio', 'render*', 'cache*'))
        cls.patches = [patch.object(paths, 'PROJECTS', root),
                       patch('storytoon.login_portal.LoginPortal.validate',
                             return_value=SimpleNamespace(email='t@example.com'))]
        for p in cls.patches:
            p.start()
        from fastapi.testclient import TestClient
        from storytoon.desktop_server import build_app
        cls.client = TestClient(build_app('web-ui-test-token-' + '0' * 30))

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        cls.tmp.cleanup()

    def wait(self, job_id: str) -> dict:
        deadline = time.time() + 20
        since, lines = 0, []
        while time.time() < deadline:
            j = self.client.get(f'/api/jobs/{job_id}', params={'since': since}).json()
            lines += j['lines']
            since = j['next']
            if j['done']:
                j['all_lines'] = lines
                return j
            time.sleep(0.05)
        self.fail('job không xong')

    def test_breakdown_job_streams_log_saves_script_and_blocks_second_job(self):
        gate = threading.Event()

        def fake_run(p, steps, force=False, progress=None):
            progress('breakdown', 0.5, 'đang tách đoạn 1/2')
            gate.wait(5)
            progress('breakdown', 1.0, 'xong')
            return {'timings': {'breakdown': 1.0}}

        with patch.object(pipeline, 'run', side_effect=fake_run):
            r = self.client.post('/api/projects/demo_copy/breakdown', json={'text': 'Kịch bản mới.'}, headers=HEADERS)
            self.assertEqual(r.status_code, 200, r.text)
            job = r.json()['job']
            self.assertEqual((paths.PROJECTS / 'demo_copy' / 'script.txt').read_text(encoding='utf-8'), 'Kịch bản mới.')
            # Đang chạy: không cho job thứ hai, không cho sửa kịch bản, trang tải lại thấy job đang chạy.
            again = self.client.post('/api/projects/demo_copy/run', json={'steps': ['render']}, headers=HEADERS)
            self.assertEqual(again.status_code, 409)
            self.assertEqual(self.client.put('/api/projects/demo_copy/script', json={'text': 'x'},
                                             headers=HEADERS).status_code, 409)
            self.assertEqual(self.client.get('/api/projects/demo_copy/script').json()['job'], job)
            gate.set()
            done = self.wait(job)
        self.assertIsNone(done['error'])
        self.assertTrue(any('50%' in line and 'Tách kịch bản' in line for line in done['all_lines']), done['all_lines'])
        self.assertIsNone(self.client.get('/api/projects/demo_copy/script').json()['job'])

    def test_run_job_reports_error_without_crashing(self):
        with patch.object(pipeline, 'run', side_effect=pipeline.PipelineError('Thiếu asset X')):
            job = self.client.post('/api/projects/demo_copy/run', json={'steps': ['assets', 'bogus'], 'force': True},
                                   headers=HEADERS).json()['job']
            done = self.wait(job)
        self.assertEqual(done['error'], 'Thiếu asset X')
        self.assertIn('❌ LỖI: Thiếu asset X', done['all_lines'])

    def test_manual_assign_saves_storyboard_and_rejects_bad_asset(self):
        overview = self.client.get('/api/projects/demo_copy/assets').json()
        loc = next(t['id'] for t in overview['targets'] if t['id'].startswith('l:'))
        cand = self.client.get('/api/projects/demo_copy/assets/candidates', params={'target': loc}).json()
        new = next(x['id'] for x in cand['items'] if x['id'] != cand['current'])
        r = self.client.post('/api/projects/demo_copy/assets/assign', json={'target': loc, 'asset': new}, headers=HEADERS)
        self.assertEqual(r.status_code, 200, r.text)
        sb = pipeline.load_storyboard(pipeline.project('demo_copy'))
        self.assertEqual(sb.location(loc[2:]).asset_id, new)
        bad = self.client.post('/api/projects/demo_copy/assets/assign', json={'target': loc, 'asset': 'khong_ton_tai'},
                               headers=HEADERS)
        self.assertEqual(bad.status_code, 400)
        self.assertIn('error', bad.json())

    def test_create_and_delete_project(self):
        r = self.client.post('/api/projects', json={'name': 'Phim thử nghiệm'}, headers=HEADERS).json()
        self.assertIn(r['name'], r['projects'])
        self.assertEqual(self.client.delete('/api/projects/' + r['name']).status_code, 403)   # thiếu header
        after = self.client.delete('/api/projects/' + r['name'], headers=HEADERS).json()
        self.assertNotIn(r['name'], after['projects'])
        self.assertEqual(self.client.post('/api/projects', json={'name': '  '}, headers=HEADERS).status_code, 400)


class JobUnitTests(unittest.TestCase):
    def test_log_is_trimmed_but_offsets_stay_consistent(self):
        job = ui.Job('run', 'x')
        for i in range(ui.Job.MAX_LINES + 10):
            job.say(str(i))
        snap = job.snapshot(ui.Job.MAX_LINES + 5)
        self.assertEqual(snap['lines'], [str(i) for i in range(ui.Job.MAX_LINES + 5, ui.Job.MAX_LINES + 10)])
        self.assertEqual(snap['next'], ui.Job.MAX_LINES + 10)
        self.assertEqual(job.snapshot(0)['lines'][0], '10')


if __name__ == '__main__':
    unittest.main()
