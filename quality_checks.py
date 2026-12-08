"""Fork modification 2026-12-08; GPL-3.0. Offline advisory translation checks."""
import re
import unicodedata
from collections import Counter

TEXT_TYPES = {"paragraph", "heading", "list", "caption", "footnote"}
FAILURE = "[TRANSLATION FAILED]"
NUMBER = re.compile(r"[+-]?\d+(?:[.,\u066b\u066c]\d+)*")
MATH = re.compile(r"\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\$)\$[^$\n]+\$(?!\$)", re.DOTALL)

def normalize(text):
    result = []
    for char in unicodedata.normalize("NFC", text):
        try:
            result.append(str(unicodedata.decimal(char)))
        except (ValueError, TypeError):
            result.append({"٫": ".", "٬": ","}.get(char, char))
    return "".join(result)

def numbers(text):
    return Counter(NUMBER.findall(normalize(text)))

def math_tokens(text):
    return Counter(re.sub(r"\s+", "", normalize(value)) for value in MATH.findall(text))

def repeated_lines(text):
    lines = [line.strip().casefold() for line in text.splitlines() if len(line.strip()) >= 20]
    return {line for line, count in Counter(lines).items() if count > 1}

def check_text(source, target, glossary=()):
    if not isinstance(target, str) or not target.strip() or target.strip() == FAILURE:
        return ["missing_translation"]
    warnings = []
    a, b = numbers(source), numbers(target)
    if a - b:
        warnings.append("numbers_missing_or_changed")
    if b - a:
        warnings.append("numbers_added_or_changed")
    if math_tokens(source) != math_tokens(target):
        warnings.append("math_changed")
    if len(source.strip()) >= 100 and len(target.strip()) < len(source.strip()) * 0.25:
        warnings.append("unusually_short")
    if repeated_lines(target) - repeated_lines(source):
        warnings.append("repeated_lines")
    if len(source.strip()) >= 40 and normalize(source).strip() == normalize(target).strip():
        warnings.append("unchanged_text")
    src, dst = source.casefold(), target.casefold()
    if any(entry["source"].casefold() in src and entry["target"].casefold() not in dst for entry in glossary):
        warnings.append("glossary_term_not_found")
    return warnings

def block_ready(element):
    return (element.type not in TEXT_TYPES or not element.content.strip()
            or (element.status == "translated" and isinstance(element.translated, str)
                and bool(element.translated.strip()) and element.translated.strip() != FAILURE))
