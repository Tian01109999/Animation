"""Local voice catalogs shared by settings and the audio pipeline."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

LANGUAGES = [('Tiếng Việt', 'vi'), ('Tiếng Thái', 'th'), ('Tiếng Hàn', 'ko')]
ENGINES = [('CapCut TTS', 'capcut'), ('Microsoft Edge TTS', 'edge')]
SAMPLES = {
    'vi': 'Xin chào, đây là giọng đọc thử cho câu chuyện của bạn.',
    'th': 'สวัสดี นี่คือเสียงตัวอย่างสำหรับเรื่องราวของคุณ',
    'ko': '안녕하세요. 여러분의 이야기를 위한 음성 미리 듣기입니다.',
}
VENDOR = Path(__file__).resolve().parents[1] / 'vendor' / 'capcut_tts'
_EDGE = {
    'vi': [('Nam Minh', 'vi-VN-NamMinhNeural', 'nam'), ('Hoài My', 'vi-VN-HoaiMyNeural', 'nu')],
    'th': [('Niwat', 'th-TH-NiwatNeural', 'nam'), ('Premwadee', 'th-TH-PremwadeeNeural', 'nu')],
    'ko': [('InJoon', 'ko-KR-InJoonNeural', 'nam'), ('SunHi', 'ko-KR-SunHiNeural', 'nu')],
}


@lru_cache(maxsize=8)
def catalog(engine: str, language: str) -> list[dict]:
    if language not in SAMPLES:
        raise ValueError('Ngôn ngữ giọng đọc không được hỗ trợ.')
    if engine == 'capcut':
        return json.loads((VENDOR / 'voices' / f'{language}.json').read_text(encoding='utf-8'))
    if engine == 'edge':
        return [{'ten': name, 'id': voice, 'gioi': gender} for name, voice, gender in _EDGE[language]]
    raise ValueError('Bộ tạo giọng không được hỗ trợ.')


def choices(engine: str, language: str) -> list[tuple[str, str]]:
    return [(' · '.join(filter(None, [v.get('tenCapcut') or v['ten'],
             {'nam': 'Nam', 'nu': 'Nữ'}.get(v.get('gioi')), v.get('vungMien')])), v['id'])
            for v in catalog(engine, language)]


def valid(voice: str | None, engine: str, language: str) -> bool:
    return any(v['id'] == voice for v in catalog(engine, language))


def default_voice(engine: str, language: str, gender: str = 'nam') -> str:
    entries = catalog(engine, language)
    return next((v['id'] for v in entries if v.get('gioi') == gender), entries[0]['id'])


def selected(engine: str, language: str, voice: str | None, gender: str = 'nam') -> str:
    return voice if valid(voice, engine, language) else default_voice(engine, language, gender)


# ------------------------------------------------------------------ giọng trộn nguồn (mỗi vai chọn CapCut hoặc Edge)
ENGINE_LABEL = {'capcut': 'CapCut', 'edge': 'Edge'}
# Mặc định cho ngôn ngữ chưa có cài đặt riêng: (bộ đọc, giới). Tiếng Thái: CapCut chỉ có giọng nữ -> nam dùng Edge Niwat.
ROLE_DEFAULTS = {
    'th': {'narrator': ('capcut', 'nu'), 'male': ('edge', 'nam'), 'female': ('capcut', 'nu')},
}


def engine_of(voice: str | None, language: str) -> str | None:
    """Bộ đọc sở hữu giọng (id giọng CapCut và Edge không trùng nhau)."""
    if not voice or language not in SAMPLES:
        return None
    for engine in ('capcut', 'edge'):
        if valid(voice, engine, language):
            return engine
    return None


def valid_any(voice: str | None, language: str) -> bool:
    return engine_of(voice, language) is not None


def all_choices(language: str, engine: str | None = None) -> list[dict]:
    """Giọng của mọi bộ đọc cho ngôn ngữ (lọc theo `engine` nếu có): [{label, value, group, engine}]."""
    out = []
    for e in ('capcut', 'edge'):
        if engine and engine != e:
            continue
        for label, value in choices(e, language):
            out.append({'label': f'{ENGINE_LABEL[e]} · {label}', 'value': value, 'group': ENGINE_LABEL[e],
                        'engine': e})
    return out


def role_settings(tcfg: dict, language: str | None = None) -> dict:
    """Giọng người kể / nam / nữ + tốc độ cho một ngôn ngữ.

    tts.voices.<lang> = {narrator, male, female, rate} (lưu từ Cài đặt, mỗi giọng thuộc CapCut hoặc Edge). Ngôn ngữ
    chính cũ (tts.language) không có mục riêng -> đọc khoá cũ narrator_voice / default_male / default_female / rate
    với một bộ đọc tts.engine, đúng như trước. Ngôn ngữ khác chưa cài -> ROLE_DEFAULTS."""
    legacy_lang = tcfg.get('language', 'vi')
    language = language or legacy_lang
    if language not in SAMPLES:
        language = 'vi'
    per = ((tcfg.get('voices') or {}).get(language) or {}) if isinstance(tcfg.get('voices'), dict) else {}
    engine = tcfg.get('engine', 'edge')
    engine = engine if engine in ENGINE_LABEL else 'edge'
    legacy = language == legacy_lang and not per
    keys = {'narrator': ('narrator_voice', 'nam'), 'male': ('default_male', 'nam'), 'female': ('default_female', 'nu')}
    out = {}
    for role, (key, gender) in keys.items():
        if legacy:
            out[role] = selected(engine, language, tcfg.get(key), gender)
            continue
        voice = per.get(role)
        if valid_any(voice, language):
            out[role] = voice
            continue
        e, g = ROLE_DEFAULTS.get(language, {}).get(role, (engine, gender))
        out[role] = default_voice(e, language, g)
    out['rate'] = str((per.get('rate') if per else None) or tcfg.get('rate') or '+0%')
    out['language'] = language
    return out


def validate_any(language: str, narrator: str, male: str, female: str, rate: str) -> str:
    """Như validate_settings nhưng mỗi giọng được thuộc bất kỳ bộ đọc nào của ngôn ngữ."""
    for voice in (narrator, male, female):
        if not valid_any(voice, language):
            raise ValueError('Hãy chọn lại giọng phù hợp với ngôn ngữ.')
    return validate_settings(engine_of(narrator, language), language, narrator, narrator, narrator, rate)


def validate_settings(engine: str, language: str, narrator: str, male: str, female: str, rate: str) -> str:
    for voice in (narrator, male, female):
        if not valid(voice, engine, language):
            raise ValueError('Hãy chọn lại giọng phù hợp với bộ đọc và ngôn ngữ.')
    if not re.fullmatch(r'[+-]?\d+%', rate.strip()) or not -50 <= int(rate.strip()[:-1]) <= 100:
        raise ValueError('Tốc độ đọc phải từ -50% đến +100%, ví dụ +20%.')
    return f'{int(rate.strip()[:-1]):+d}%'
