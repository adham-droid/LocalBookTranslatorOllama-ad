"""Fork modification 2026-12-08; GPL-3.0. Non-executable local settings."""
import json
import os
import tempfile
from pathlib import Path

FIELDS = {
    "book_title": 200, "book_topic": 10000, "source_language": 80,
    "target_language": 80, "ocr_model": 200, "translate_model": 200,
    "backup_model": 200,
}

def validate_settings(values):
    if not isinstance(values, dict) or set(values) - FIELDS.keys():
        raise ValueError("Unknown or invalid setting")
    result = {}
    for key, value in values.items():
        if not isinstance(value, str) or len(value) > FIELDS[key] or "\x00" in value:
            raise ValueError("Invalid setting: " + key)
        value = value.strip()
        if not value and key != "book_topic":
            raise ValueError("Empty setting: " + key)
        result[key] = value
    return result

def load_settings(path):
    if not path.exists():
        return {}
    return validate_settings(json.loads(path.read_text(encoding="utf-8")))

def atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def save_settings(path, changes):
    current = load_settings(path)
    current.update(validate_settings(changes))
    atomic_text(path, json.dumps(current, ensure_ascii=False, indent=2))
    return current
