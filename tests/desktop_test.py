"""Desktop backend contract: activity protection, native readiness and private files."""
from __future__ import annotations
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from storytoon import activity, paths


class ActivityTests(unittest.TestCase):
    def test_nested_work_and_exception_release(self):
        self.assertFalse(activity.busy())
        with self.assertRaisesRegex(ValueError, 'test'):
            with activity.work():
                self.assertTrue(activity.busy())
                with activity.work():
                    self.assertTrue(activity.busy())
                self.assertTrue(activity.busy())
                raise ValueError('test')
        self.assertFalse(activity.busy())


class DesktopBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from storytoon.desktop_server import build_app
        cls.client = TestClient(build_app('desktop-test-token-01234567890123456789'))

    def test_readiness_requires_native_session_token(self):
        self.assertEqual(self.client.get('/__desktop__/status').status_code, 403)
        headers = {'X-StoryToon-Desktop': 'desktop-test-token-01234567890123456789'}
        self.assertEqual(self.client.get('/__desktop__/status', headers=headers).json()['busy'], False)
        with activity.work():
            self.assertEqual(self.client.get('/__desktop__/status', headers=headers).json()['busy'], True)

    def test_full_backend_requires_login(self):
        self.assertEqual(self.client.get('/config').status_code, 401)
        self.assertEqual(self.client.get('/updates').status_code, 401)

    @patch('storytoon.login_portal.LoginPortal.validate', return_value=SimpleNamespace(email='test@example.com'))
    def test_native_ui_keeps_existing_tabs_and_blocks_configuration_download(self, _validate):
        import re
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        page = response.text
        tabs = re.findall(r'role="tab"[^>]*>([^<]+)<', page)
        self.assertEqual(tabs, ['Tài khoản &amp; Cài đặt', 'Kịch bản', 'Kho assets', 'Xuất phim', 'Thumbnail'])
        self.assertNotIn('Storyboard', tabs)
        for text in ('Đăng xuất GPT', 'Bộ tạo giọng', 'Ngôn ngữ giọng đọc', 'Nghe thử', 'AI phân tích và gán assets',
                     'project-picker', 'Đổi asset'):
            self.assertIn(text, page)
        self.assertNotIn('Gemini', page)
        self.assertNotIn('Người que', page)
        self.assertNotIn('Flow', page)
        self.assertNotIn('gradio', page.lower())
        script = self.client.get('/static/app.js')
        self.assertEqual(script.status_code, 200)
        self.assertIn('project-trash', script.text)
        state = self.client.get('/api/state').json()
        self.assertIn('projects', state)
        self.assertEqual([s['value'] for s in state['steps']], ['breakdown', 'assets', 'audio', 'render'])
        private = self.client.get('/api/file', params={'p': str(paths.CONFIG_FILE)})
        self.assertIn(private.status_code, [403, 404])
        outside = self.client.get('/api/file', params={'p': str(paths.ROOT / 'storytoon' / 'ui.py')})
        self.assertEqual(outside.status_code, 403)

    @patch('storytoon.login_portal.LoginPortal.validate', return_value=SimpleNamespace(email='test@example.com'))
    def test_api_changes_need_app_header_and_valid_project(self, _validate):
        self.assertEqual(self.client.post('/api/projects', json={'name': 'x'}).status_code, 403)
        missing = self.client.get('/api/projects/khong-co-project-nay/script')
        self.assertEqual(missing.status_code, 404)
        self.assertIn('error', missing.json())
        escape = self.client.get('/api/projects/..%2F..%2Fstorytoon/script')
        self.assertIn(escape.status_code, [404])
        self.assertEqual(self.client.get('/api/jobs/khongco').status_code, 404)


if __name__ == '__main__':
    unittest.main()
