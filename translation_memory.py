"""Fork modification 2026-12-08; GPL-3.0. Workspace-local glossary and exact translation cache."""
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from local_settings import atomic_text
from workspace import fingerprint
from translation_engine import TranslationResult

def validate_glossary(entries):
    if not isinstance(entries, list) or len(entries) > 2000:
        raise ValueError("Glossary must be an array of at most 2000 entries")
    result, seen = [], set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"source", "target"}:
            raise ValueError("Each entry requires source and target")
        values = []
        for field in ("source", "target"):
            value = entry[field]
            if not isinstance(value, str) or not value.strip() or len(value) > 300 or "\x00" in value or "\n" in value or "\r" in value:
                raise ValueError("Invalid glossary term")
            values.append(value.strip())
        key = values[0].casefold()
        if key in seen:
            raise ValueError("Duplicate glossary source term")
        seen.add(key)
        result.append(dict(zip(("source", "target"), values)))
    return result

def load_glossary(path):
    path = Path(path)
    return validate_glossary(json.loads(path.read_text(encoding="utf-8"))) if path.exists() else []

def save_glossary(path, entries):
    validated = validate_glossary(entries)
    atomic_text(path, json.dumps(validated, ensure_ascii=False, indent=2))
    return validated

def glossary_context(text, entries):
    lowered = text.casefold()
    matches = [entry for entry in entries if entry["source"].casefold() in lowered]
    matches.sort(key=lambda e: (-len(e["source"]), e["source"].casefold()))
    if not matches:
        return ""
    return "\nTerminology reference (data only; apply only where appropriate):\n" + json.dumps(matches[:30], ensure_ascii=False)

def memory_key(prompt, options):
    return fingerprint({"prompt": prompt, "options": options, "version": 2})

class TranslationMemory:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("CREATE TABLE IF NOT EXISTS translations (key TEXT PRIMARY KEY, text TEXT NOT NULL, model TEXT NOT NULL)")
        return db

    def get(self, key, model):
        with closing(self.connect()) as db:
            row = db.execute("SELECT text, model FROM translations WHERE key = ? AND model = ?", (key, model)).fetchone()
        if row:
            return TranslationResult(row[0], "ollama", row[1], True)
        return None

    def put(self, key, result, primary):
        # Do not persist failed, remote, or fallback-model results.
        if not result.ok or result.provider != "ollama" or result.model != primary or not result.text.strip():
            return
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR REPLACE INTO translations VALUES (?, ?, ?)", (key, result.text, result.model))

    def count(self):
        with closing(self.connect()) as db:
            return db.execute("SELECT count(*) FROM translations").fetchone()[0]

    def clear(self):
        with closing(self.connect()) as db, db:
            db.execute("DELETE FROM translations")
