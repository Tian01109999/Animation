"""Thư mục người dùng chọn để lưu phim (mp4) và thumbnail (jpg) — áp dụng cho mọi project.

Bản gốc vẫn nằm trong thư mục project (cache dựng phim, xem trước trong app); khi đã chọn thư mục, app
chép thêm một bản ra đó với tên theo project: `<project>.mp4`, `<project>_thumbnail.jpg`.
Để trống = chỉ lưu trong thư mục project như trước.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from . import config

KEYS = {"video": "output.video_dir", "thumb": "output.thumb_dir"}
LABELS = {"video": "phim", "thumb": "thumbnail"}


def folder(kind: str) -> Path | None:
    raw = str(config.get(KEYS[kind], "") or "").strip()
    return Path(raw) if raw else None


def state() -> dict[str, str]:
    return {k: str(folder(k) or "") for k in KEYS}


def validate(raw: str) -> str:
    """'' = mặc định (thư mục project). Còn lại: đường dẫn tuyệt đối tới thư mục ghi được (tự tạo nếu chưa có)."""
    raw = (raw or "").strip().strip('"')
    if not raw:
        return ""
    p = Path(raw)
    if not p.is_absolute():
        raise ValueError("Hãy chọn đường dẫn đầy đủ, ví dụ D:\\Video\\StoryToon.")
    try:
        p.mkdir(parents=True, exist_ok=True)
        probe = p / ".storytoon_write_test"
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as exc:
        raise ValueError(f"Không ghi được vào thư mục {p}: {exc.strerror or exc}") from exc
    return str(p)


def set_folder(kind: str, raw: str) -> str:
    from . import account
    value = validate(raw)
    account.save_settings({KEYS[kind]: value})
    return value


def target(kind: str, project: str) -> Path | None:
    d = folder(kind)
    if d is None:
        return None
    name = f"{project}.mp4" if kind == "video" else f"{project}_thumbnail.jpg"
    return d / name


def export(kind: str, project: str, src: Path) -> Path | None:
    """Chép `src` ra thư mục đã chọn (bỏ qua nếu chưa chọn hoặc bản ở đó đã giống hệt). Trả đường dẫn đích."""
    dst = target(kind, project)
    if dst is None or not src.exists():
        return None
    try:
        if dst.exists() and dst.stat().st_size == src.stat().st_size and dst.stat().st_mtime_ns >= src.stat().st_mtime_ns:
            return dst
    except OSError:
        pass
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".partial")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    return dst


def open_folder(kind: str, project_dir: Path) -> Path:
    d = folder(kind) or project_dir
    d.mkdir(parents=True, exist_ok=True)
    os.startfile(str(d))  # noqa: S606 - mở Explorer trên máy người dùng
    return d
