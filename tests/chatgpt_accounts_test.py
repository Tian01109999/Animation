"""Nhiều tài khoản ChatGPT: mỗi tài khoản một CODEX_HOME, hết lượt thì tự chuyển sang tài khoản kế tiếp."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from storytoon import chatgpt


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict('os.environ', {'LOCALAPPDATA': self.tmp.name})
        self.env.start()
        chatgpt.forget_account()
        self.calls = []

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()
        chatgpt.forget_account()

    def test_slot_connected_retries_after_slow_status(self):
        """Máy bận (đang xuất phim) làm `login status` quá hạn lần đầu → thử lại, không báo nhầm chưa kết nối."""
        import subprocess
        tries = []

        def run(args, **kw):
            tries.append(kw['timeout'])
            if len(tries) == 1:
                raise subprocess.TimeoutExpired(args, kw['timeout'])
            return SimpleNamespace(returncode=0, stdout='Logged in using ChatGPT', stderr='')
        with patch.object(chatgpt, 'executable', return_value='codex'), \
                patch.object(chatgpt.subprocess, 'run', side_effect=run):
            self.assertTrue(chatgpt.slot_connected('1'))
        self.assertEqual(len(tries), 2)
        self.assertGreater(tries[1], tries[0])

    def _registry(self, slots, active='1', cooldown=None):
        f = Path(self.tmp.name) / 'StoryToon' / 'chatgpt-accounts.json'
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({'slots': slots, 'active': active, 'cooldown': cooldown or {}}), encoding='utf-8')

    def _run(self, outcomes):
        """outcomes: {slot: 'ok' | 'limit' | 'login' | 'error'} theo CODEX_HOME của lần gọi exec."""
        def run(args, **kw):
            home = kw['env']['CODEX_HOME']
            slot = '1' if home.endswith('chatgpt-account') else home.rsplit('-', 1)[1]
            if 'exec' not in args:                         # login status
                return SimpleNamespace(returncode=0, stdout='Logged in using ChatGPT', stderr='')
            self.calls.append(slot)
            what = outcomes[slot]
            if what == 'ok':
                Path(args[args.index('--output-last-message') + 1]).write_text('{"ok":true}', encoding='utf-8')
                return SimpleNamespace(returncode=0, stdout='', stderr='')
            msg = {'limit': "You've hit your usage limit. Try again in 2 hours 5 minutes.",
                   'login': '401 Unauthorized', 'error': 'network down'}[what]
            return SimpleNamespace(returncode=1, stdout='', stderr=msg)
        return patch.multiple(chatgpt, command=lambda *a: ['codex', *a],
                              account_label=lambda slot=None: f'acc{slot}@mail'), \
            patch.object(chatgpt.subprocess, 'run', side_effect=run)

    def test_legacy_folder_is_first_account(self):
        self.assertEqual(chatgpt.slots(), ['1'])
        self.assertTrue(chatgpt.environment()['CODEX_HOME'].endswith('chatgpt-account'))
        self.assertTrue(chatgpt.environment('3')['CODEX_HOME'].endswith('chatgpt-account-3'))

    def test_rotates_on_limit_and_remembers(self):
        self._registry(['1', '2', '3'])
        a, b = self._run({'1': 'limit', '2': 'ok', '3': 'ok'})
        with a, b:
            self.assertEqual(json.loads(chatgpt.generate('x')), {'ok': True})
        self.assertEqual(self.calls, ['1', '2'])
        data = chatgpt._load()
        self.assertEqual(data['active'], '2')
        wait = data['cooldown']['1'] - time.time()
        self.assertTrue(2 * 3600 < wait < 2 * 3600 + 10 * 60, wait)
        # lần sau bắt đầu ngay ở tài khoản 2, bỏ qua tài khoản 1 đang chờ
        self.calls.clear()
        a, b = self._run({'1': 'ok', '2': 'ok', '3': 'ok'})
        with a, b:
            chatgpt.generate('x')
        self.assertEqual(self.calls, ['2'])

    def test_skips_account_needing_login(self):
        self._registry(['1', '2'])
        a, b = self._run({'1': 'login', '2': 'ok'})
        with a, b:
            chatgpt.generate('x')
        self.assertEqual(self.calls, ['1', '2'])

    def test_all_limited_message(self):
        self._registry(['1', '2'])
        a, b = self._run({'1': 'limit', '2': 'limit'})
        with a, b, self.assertRaisesRegex(RuntimeError, 'giới hạn'):
            chatgpt.generate('x')

    def test_other_errors_do_not_rotate(self):
        self._registry(['1', '2'])
        a, b = self._run({'1': 'error', '2': 'ok'})
        with a, b, self.assertRaisesRegex(RuntimeError, 'không hoàn tất'):
            chatgpt.generate('x')
        self.assertEqual(self.calls, ['1'])

    def test_all_cooling_tries_earliest(self):
        now = time.time()
        self._registry(['1', '2'], cooldown={'1': now + 3000, '2': now + 100})
        self.assertEqual(chatgpt._rotation(), ['2'])

    def test_wait_parsing(self):
        self.assertAlmostEqual(chatgpt.limit_wait_seconds('try again in 45 minutes.'), 45 * 60 + 60)
        self.assertEqual(chatgpt.limit_wait_seconds('rate limit reached'), chatgpt.DEFAULT_COOLDOWN)

    def test_remove_and_active(self):
        self._registry(['1', '2'], active='2')
        with patch.object(chatgpt, 'command', lambda *a: ['codex', *a]), \
                patch.object(chatgpt.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='', stderr='')):
            chatgpt.remove_account('2')
        self.assertEqual(chatgpt.slots(), ['1'])
        self.assertEqual(chatgpt.active_slot(), '1')


if __name__ == '__main__':
    unittest.main()
