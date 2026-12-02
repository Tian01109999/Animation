"""Giọng đọc gán riêng cho từng nhân vật của một project (tab Kho assets).

Lưu ở projects/<p>/voices.json  {"characters": {"<id nhân vật>": "<id giọng>"}} — tách khỏi storyboard.json nên
tách lại kịch bản không làm mất lựa chọn. Nhân vật không có trong file = "Mặc định": giọng do AI phân tích
(giới tính / tuổi -> giọng nam / nữ trong Cài đặt, như trước). Giọng đã chọn chỉ dùng khi còn hợp với bộ đọc +
ngôn ngữ hiện tại; đổi bộ đọc khiến giọng không còn -> tạm quay về mặc định (UI báo).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import voices

FILE = "voices.json"


def _file(project_dir: Path) -> Path:
    return Path(project_dir) / FILE


def load(project_dir: Path) -> dict[str, str]:
    try:
        data = json.loads(_file(project_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    chars = data.get("characters") if isinstance(data, dict) else None
    return {str(k): str(v) for k, v in (chars or {}).items() if isinstance(v, str) and v}


def raw_bytes(project_dir: Path) -> bytes:
    """Cho hash đầu vào bước Âm thanh: đổi giọng -> lồng tiếng lại."""
    try:
        return _file(project_dir).read_bytes()
    except OSError:
        return b""


def set_voice(project_dir: Path, character_id: str, voice: str | None, engine: str, language: str) -> None:
    """voice rỗng/None = về mặc định (AI). Giọng phải thuộc ngôn ngữ của project (CapCut hoặc Edge đều được;
    `engine` giữ cho tương thích, không còn giới hạn)."""
    data = load(project_dir)
    if voice:
        if not voices.valid_any(voice, language):
            raise ValueError("Giọng này không có trong bộ đọc / ngôn ngữ đang dùng.")
        data[character_id] = voice
    else:
        data.pop(character_id, None)
    f = _file(project_dir)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"characters": data}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def active(project_dir: Path | None, engine: str, language: str) -> dict[str, str]:
    """Các giọng đã chọn còn dùng được với ngôn ngữ của project (giọng CapCut hoặc Edge)."""
    if project_dir is None:
        return {}
    return {cid: v for cid, v in load(project_dir).items() if voices.valid_any(v, language)}


def state(sb: Any, project_dir: Path, tcfg: dict[str, Any], language: str | None = None) -> dict[str, Any]:
    """Dữ liệu cho UI: danh sách giọng (mọi bộ đọc của ngôn ngữ project, có nhóm CapCut / Edge) + với mỗi nhân vật:
    giọng mặc định (AI) và giọng đã chọn."""
    from .timing import build_voice_map

    engine = tcfg.get("engine", "edge")
    language = language or tcfg.get("language", "vi")
    choices = voices.all_choices(language)
    label = {c["value"]: c["label"] for c in choices}
    roles = voices.role_settings(tcfg, language)
    auto = build_voice_map(sb, tcfg, language=language) if sb is not None else {}
    saved = load(project_dir)
    chars = []
    for c in (sb.characters if sb is not None else []):
        chosen = saved.get(c.id)
        ok = bool(chosen) and voices.valid_any(chosen, language)
        spec = auto.get(c.id)
        auto_label = label.get(spec.voice, spec.voice) if spec else ""
        if spec and spec.pitch not in ("+0Hz", "0Hz"):
            auto_label += f" (cao độ {spec.pitch})"
        chars.append({"id": c.id, "name": c.name, "gender": c.gender, "auto": auto_label,
                      "voice": chosen if ok else "", "stale": bool(chosen) and not ok})
    return {"engine": engine, "language": language, "rate": roles["rate"],
            "choices": [{"label": c["label"], "value": c["value"], "group": c["group"], "engine": c["engine"]}
                        for c in choices], "characters": chars}
