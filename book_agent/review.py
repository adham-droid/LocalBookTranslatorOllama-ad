"""Fork modification 2026-12-08; GPL-3.0. Local block review and reporting."""
from pathlib import Path
from workspace import fingerprint
from quality_checks import TEXT_TYPES, check_text, block_ready
from .composer import compose_page_to_markdown

def block_revision(element, source_language, target_language):
    return fingerprint({"element": element.model_dump(mode="json"),
                        "source_language": source_language, "target_language": target_language})

def find_block(page, order):
    matches = [el for el in page.elements if el.order == order]
    if len(matches) != 1 or matches[0].type not in TEXT_TYPES or not matches[0].content.strip():
        raise ValueError("Text block not found")
    return matches[0]

def check_revision(element, revision, source_language, target_language):
    if revision != block_revision(element, source_language, target_language):
        raise ValueError("Block or language settings changed; reload before editing")

def update_review(page, order, revision, translation, approved, source_language, target_language):
    if type(approved) is not bool or not isinstance(translation, str) or not translation.strip() or len(translation) > 1000000:
        raise ValueError("Invalid translation or approval")
    if translation.strip() == "[TRANSLATION FAILED]":
        raise ValueError("Failure marker is not a translation")
    if any(line.startswith("# Page ") for line in translation.splitlines()):
        raise ValueError("Reserved page marker")
    updated = page.model_copy(deep=True)
    el = find_block(updated, order)
    check_revision(el, revision, source_language, target_language)
    if translation != el.translated:
        el.translation_provider = "human"
        el.translation_model = None
    el.translated = translation
    el.status = "translated"
    el.translation_source_language = source_language
    el.translation_target_language = target_language
    el.reviewed = approved
    return updated

def review_report(pages, glossary, source_language, target_language, assets_dir):
    blocks = []
    totals = {"text_blocks": 0, "translated": 0, "reviewed": 0, "warnings": 0, "missing_assets": 0}
    for number, page in sorted(pages.items()):
        for el in sorted(page.elements, key=lambda e: e.order):
            if el.type not in TEXT_TYPES or not el.content.strip():
                if el.type in {"image", "table", "formula_block", "formula"}:
                    # A formula may be represented as text instead of an image.
                    missing = (not el.asset_path and (el.type in {"image", "table"} or not el.content.strip()))
                    if el.asset_path:
                        missing = not (Path(assets_dir) / Path(el.asset_path).name).is_file()
                    if missing:
                        totals["missing_assets"] += 1
                        blocks.append({"page": number, "order": el.order, "type": el.type,
                                       "editable": False, "warnings": ["missing_asset"]})
                continue
            totals["text_blocks"] += 1
            ready = block_ready(el)
            same_languages = (el.translation_source_language == source_language and
                              el.translation_target_language == target_language)
            warnings = check_text(el.content, el.translated if ready else None, glossary)
            if ready and not same_languages:
                warnings.append("translation_language_unknown_or_changed")
            reviewed = bool(ready and same_languages and el.reviewed)
            totals["translated"] += int(ready)
            totals["reviewed"] += int(reviewed)
            totals["warnings"] += int(bool(warnings))
            blocks.append({"page": number, "order": el.order, "type": el.type, "editable": True,
                           "source": el.content, "translation": el.translated if ready else "",
                           "provider": el.translation_provider, "model": el.translation_model,
                           "reviewed": reviewed, "ready": ready, "warnings": warnings,
                           "revision": block_revision(el, source_language, target_language)})
    return {"totals": totals, "blocks": blocks, "source_language": source_language,
            "target_language": target_language}

def render_reviewed_draft(pages, source_language, target_language):
    if not pages:
        raise ValueError("No pages")
    lines = ["# Translation draft\n\n"]
    for number, page in sorted(pages.items()):
        for el in page.elements:
            if not block_ready(el):
                raise ValueError(f"Page {number} has missing translation")
            if el.type in TEXT_TYPES and el.content.strip():
                if (el.translation_source_language != source_language or
                    el.translation_target_language != target_language):
                    raise ValueError(f"Page {number} translation language must be verified")
        lines.append(f"# Page {number}\n\n{compose_page_to_markdown(page)}\n\n")
    return "".join(lines)

def previous_context(pages, number, order, extract_last_paragraph):
    context = ""
    for n, page in sorted(pages.items()):
        if n > number:
            break
        for el in sorted(page.elements, key=lambda e: e.order):
            if n == number and el.order >= order:
                return context
            if el.type == "paragraph" and el.content.strip() and block_ready(el):
                context = extract_last_paragraph(el.translated or "")
    return context
