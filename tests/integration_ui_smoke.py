"""Khói giao diện HTML/JS + API trên dữ liệu thật (chỉ đọc), rồi khởi động server thật ở cổng riêng.

    runtime\\python\\python.exe -X utf8 tests\\integration_ui_smoke.py
"""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
PORT = 7891


def in_process() -> None:
    from fastapi.testclient import TestClient

    from storytoon import pipeline, ui
    from storytoon.desktop_server import build_app
    projects = [p for p in pipeline.list_projects() if ui._sb_or_none(p) is not None]
    assert projects, "cần ít nhất 1 project có storyboard.json"
    p = projects[0]
    with patch('storytoon.login_portal.LoginPortal.validate', return_value=SimpleNamespace(email='t@example.com')):
        c = TestClient(build_app('smoke-token-' + '0' * 32))
        t = time.perf_counter()
        page = c.get('/')
        assert page.status_code == 200 and 'Kho assets' in page.text
        for asset in ('/static/app.js', '/static/app.css'):
            assert c.get(asset).status_code == 200, asset
        state = c.get('/api/state').json()
        assert p in state['projects']
        script = c.get(f'/api/projects/{p}/script').json()
        assert script['text'] and script['view']['rows'], 'kịch bản/shot trống'
        shots = c.get(f'/api/projects/{p}/shots').json()
        overview = c.get(f'/api/projects/{p}/assets').json()
        assert overview['targets'], overview
        target = overview['targets'][0]['id']
        cur = c.get(f'/api/projects/{p}/assets/current', params={'target': target}).json()
        if cur['image']:
            assert c.get(cur['image']).status_code == 200
        cand = c.get(f'/api/projects/{p}/assets/candidates', params={'target': target}).json()
        assert cand['items'], 'không có asset phù hợp'
        assert c.get(cand['items'][0]['thumb']).status_code == 200
        loc = next((x['id'] for x in overview['targets'] if x['id'].startswith('l:')), None)
        if loc:
            assert c.get(f'/api/projects/{p}/assets/candidates', params={'target': loc}).json()['items']
        traits = c.get('/api/traits').json()['traits']
        settings = c.get('/api/settings').json()
        assert settings['choices'] and settings['engines']
        final = c.get(f'/api/projects/{p}/final').json()
        if final['url']:
            r = c.get(final['url'], headers={'Range': 'bytes=0-99'})
            assert r.status_code == 206 and len(r.content) == 100, r.status_code
        print(f"API OK — project {p}: {len(shots['rows'])} shot, {len(overview['targets'])} mục gán, "
              f"{len(cand['items'])} asset phù hợp, {len(traits)} trait, video={'có' if final['url'] else 'chưa'} "
              f"({time.perf_counter() - t:.1f}s)")


def server() -> None:
    py = ROOT / "runtime" / "python" / "python.exe"
    proc = subprocess.Popen([str(py), "-X", "utf8", "-m", "storytoon.ui", "--port", str(PORT), "--no-browser"],
                            cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/", timeout=3) as r:
                    body = r.read().decode("utf-8", "ignore")
                    # Chưa đăng nhập 24Media → chuyển tới trang đăng nhập.
                    assert r.status == 200 and "Đăng nhập 24Media" in body, r.status
                    print(f"GET / -> {r.url} ({r.status}), trang đăng nhập hiển thị")
                    return
            except OSError:
                time.sleep(1)
            if proc.poll() is not None:
                break
        out = proc.stdout.read().decode("utf-8", "ignore") if proc.stdout else ""
        raise SystemExit(f"UI không khởi động được:\n{out[-3000:]}")
    finally:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    in_process()
    server()
    print("OK")
