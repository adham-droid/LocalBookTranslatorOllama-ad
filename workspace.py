"""Fork modification 2026-12-08; GPL-3.0. Local project paths and fingerprints."""
import hashlib
import json
import re
from pathlib import Path

def workspace_root(base, name):
    base = Path(base)
    if not name:
        return base
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", name):
        raise ValueError("Invalid workspace ID: use lowercase letters, digits, _ or -")
    if name in {"con", "prn", "aux", "nul"} or re.fullmatch(r"(?:com|lpt)[1-9]", name):
        raise ValueError("Reserved workspace ID")
    root = base / "projects" / name
    if root.resolve().parent != (base / "projects").resolve() or root.is_symlink():
        raise ValueError("Workspace path escapes project directory")
    return root

def fingerprint(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

def document_fingerprint(store, pages, options):
    records = []
    for number in pages:
        page = store.load_page(number)
        if page is None:
            raise RuntimeError(f"Missing or unreadable page {number}")
        record = page.model_dump(mode="json", exclude={"raw_model_output", "extraction_timestamp"})
        for element in record["elements"]:
            element.pop("translated", None)
            element.pop("status", None)
            element.pop("translation_provider", None)
            element.pop("translation_model", None)
            element.pop("translation_source_language", None)
            element.pop("translation_target_language", None)
            element.pop("reviewed", None)
        records.append(record)
    return fingerprint({"pages": records, "options": options})
