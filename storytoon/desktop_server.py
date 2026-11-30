"""Private backend for the desktop window; never opens the default browser."""
from __future__ import annotations

import argparse
import os
import secrets


def build_app(token: str):
    from fastapi import FastAPI, Header, HTTPException
    from . import activity, paths, ui
    from .tools_bin import add_bundled_to_path

    add_bundled_to_path()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    from .login_portal import LoginPortal, attach
    attach(app, LoginPortal())
    from .update_portal import attach as attach_updates
    attach_updates(app, token)

    @app.get('/__desktop__/status')
    def status(x_storytoon_desktop: str = Header(default='')):
        if not secrets.compare_digest(x_storytoon_desktop, token):
            raise HTTPException(status_code=403)
        return {'ready': True, 'busy': activity.busy(), 'app': 'StoryToon',
                'dataRoot': str(paths.ROOT), 'assetsRoot': str(paths.ASSETS),
                'projectsRoot': str(paths.PROJECTS)}

    # Giao diện HTML/JS riêng (storytoon/web) + API JSON; không còn Gradio.
    ui.attach(app)
    ui._warm_thumbs()
    return app


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, required=True)
    args = parser.parse_args()
    token = os.environ.get('STORYTOON_DESKTOP_TOKEN', '')
    if len(token) < 32:
        raise RuntimeError('Desktop session token is missing.')
    import logging
    from . import errorlog
    logging.basicConfig(level=logging.WARNING, format='%(levelname)s %(name)s: %(message)s')
    errorlog.install()
    import uvicorn
    try:
        app = build_app(token)
    except Exception as exc:
        errorlog.record('Khởi động bộ xử lý', exc)
        raise
    # log_config=None: logger uvicorn đi qua root logger → lỗi máy chủ cũng vào logs/errors.log
    uvicorn.run(app, host='127.0.0.1', port=args.port, access_log=False, log_level='warning', log_config=None)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
