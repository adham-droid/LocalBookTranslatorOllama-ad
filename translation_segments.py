"""Fork modification 2026-12-08; GPL-3.0. Conservative bounded text segmentation."""
import re
from translation_engine import TranslationResult

# Protect common Markdown code and math regions from internal splits.
PROTECTED = re.compile(r'(?ms)^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*(?=\n|$)|\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\$)\$[^$\n]+\$(?!\$)|\x60+[^\n]*?\x60+|(?m:^.*\|.*$)')
BOUNDARY = re.compile(r'\n\s*\n|(?<=[.!?؟。！？])\s+|\s+')

class SegmentTooLong(ValueError):
    pass

def split_source(text, limit):
    """Return exact source slices, never dropping characters."""
    if type(limit) is not int or limit < 128:
        raise ValueError("Invalid segment limit")
    if len(text) <= limit:
        return [text]
    protected = list(PROTECTED.finditer(text))
    candidates = []
    region = 0
    for match in BOUNDARY.finditer(text):
        end = match.end()
        while region < len(protected) and protected[region].end() <= end:
            region += 1
        if region < len(protected) and protected[region].start() < end < protected[region].end():
            continue
        priority = 2 if "\n\n" in match.group() else (1 if match.start() and text[match.start()-1] in ".!?؟。！？" else 0)
        candidates.append((end, priority))
    parts, start, cursor = [], 0, 0
    while len(text) - start > limit:
        valid = []
        while cursor < len(candidates) and candidates[cursor][0] <= start + limit:
            end, priority = candidates[cursor]
            if end > start and text[start:end].strip():
                valid.append((end, priority))
            cursor += 1
        if not valid:
            raise SegmentTooLong("No safe split within configured limit; shorten the source block or increase the limit")
        late = [item for item in valid if item[0]-start >= limit//2]
        end, _ = max(late or valid, key=lambda item:(item[1],item[0]))
        parts.append(text[start:end])
        start = end
        # Reconsider boundaries after a preferred earlier split.
        while cursor and candidates[cursor-1][0] > start:
            cursor -= 1
    if start < len(text):
        parts.append(text[start:])
    return parts

def bounded_context(text, limit):
    if limit <= 0 or not text:
        return ""
    if len(text) <= limit:
        return text
    tail = text[-limit:]
    # Prefer removing a partial first word when a nearby boundary exists.
    cut = re.search(r"\s+", tail[:min(80,len(tail))])
    return tail[cut.end():] if cut else tail

def translate_segments(text, context, *, limit, context_limit, engine, call,
                       cancelled=lambda:False, failure_marker="[TRANSLATION FAILED]"):
    try:
        parts = split_source(text, limit)
    except SegmentTooLong:
        return TranslationResult(failure_marker,engine,"",False)
    outputs, models = [], []
    previous = bounded_context(context,context_limit)
    for part in parts:
        if cancelled():
            return TranslationResult(failure_marker,engine,"",False)
        if not part.strip():
            continue
        result = call(part,previous)
        if not result.ok or not result.text.strip() or cancelled():
            return TranslationResult(failure_marker,engine,"",False)
        outputs.append(result.text.strip())
        if result.model and result.model not in models:
            models.append(result.model)
        previous = bounded_context((previous+"\n\n"+result.text).strip(),context_limit)
    if not outputs:
        return TranslationResult(failure_marker,engine,"",False)
    return TranslationResult("\n\n".join(outputs),engine," + ".join(models),True)
