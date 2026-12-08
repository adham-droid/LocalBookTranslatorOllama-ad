"""Fork modification 2026-12-08; GPL-3.0. Canonical source editing and safe projection."""
import re
import uuid
from pathlib import Path
from local_settings import atomic_text
from .composer import compose_page_to_markdown

TEXT_TYPES = {"paragraph", "heading", "list", "caption", "footnote"}
MARKER = re.compile(r"(?m)^# Page ([1-9][0-9]*)[ \t]*$")

def load_pages(store):
    result = {}
    for number in store.list_pages():
        page = store.load_page(number)
        if page is None:
            raise ValueError("Unreadable structured page")
        result[number] = page
    return result

def render_source(pages):
    return "".join(f"# Page {number}\n\n{compose_page_to_markdown(page, source=True)}\n\n"
                   for number, page in sorted(pages.items()))

def split_markdown(text):
    matches = list(MARKER.finditer(text))
    if not matches or text[:matches[0].start()].strip():
        raise ValueError("Page markers must be preserved")
    result = {}
    for i, match in enumerate(matches):
        number = int(match.group(1))
        if number in result:
            raise ValueError("Duplicate page marker")
        end = matches[i+1].start() if i+1 < len(matches) else len(text)
        result[number] = text[match.end():end].strip()
    return result

def clear_translation(element):
    element.translated = None
    element.translation_provider = None
    element.translation_model = None
    element.translation_source_language = None
    element.translation_target_language = None
    element.reviewed = False
    element.status = "extracted"

def markdown_changes(pages, content):
    edited = split_markdown(content)
    if list(edited) != sorted(pages):
        raise ValueError("Page markers cannot be added, removed or reordered")
    changed = {}
    for number, page in pages.items():
        before = compose_page_to_markdown(page, source=True).strip()
        if before == edited[number]:
            continue
        # A plain single paragraph can be edited without losing layout/asset mapping.
        if len(page.elements) != 1 or page.elements[0].type != "paragraph":
            raise ValueError(f"Page {number}: use the visual block editor for structured content")
        if not edited[number]:
            raise ValueError(f"Page {number}: empty source is not allowed")
        copy = page.model_copy(deep=True)
        copy.elements[0].content = edited[number]
        clear_translation(copy.elements[0])
        changed[number] = copy
    return changed

def block_changes(page, changes):
    if not isinstance(changes, list) or not changes:
        raise ValueError("No block changes")
    updated = page.model_copy(deep=True)
    by_order = {el.order: el for el in updated.elements}
    if len(by_order) != len(updated.elements):
        raise ValueError("Duplicate block order; repair source first")
    seen = set()
    for change in changes:
        if not isinstance(change, dict) or set(change) != {"order", "original", "content"}:
            raise ValueError("Invalid change")
        order = change["order"]
        if type(order) is not int or order in seen or order not in by_order:
            raise ValueError("Invalid block order")
        seen.add(order)
        element = by_order[order]
        content = change["content"]
        if element.type not in TEXT_TYPES or change["original"] != element.content:
            raise ValueError("Block changed or is not editable; reload the page")
        if not isinstance(content, str) or not content.strip() or len(content) > 1000000:
            raise ValueError("Invalid source text")
        if MARKER.search(content):
            raise ValueError("Reserved page marker inside block")
        if element.content != content:
            element.content = content
            clear_translation(element)
    return updated

def assert_source_matches(pages, markdown_path):
    if not pages or not markdown_path.exists():
        return
    actual = split_markdown(markdown_path.read_text(encoding="utf-8"))
    expected = split_markdown(render_source(pages))
    if actual != expected:
        raise ValueError("Existing Markdown differs from structured source; synchronize it before translation")

def commit_source_changes(store, pages, changed, markdown_path, obsolete):
    if not changed:
        return
    output = store.store_dir.parent
    backup = output / "history" / ("source-edit-" + uuid.uuid4().hex)
    backup.mkdir(parents=True)
    originals = {number: pages[number] for number in changed}
    markdown_before = markdown_path.read_text(encoding="utf-8") if markdown_path.exists() else None
    if markdown_before is not None:
        atomic_text(backup / markdown_path.name, markdown_before)
    for number, page in originals.items():
        atomic_text(backup / f"page_{number:03d}.json", page.model_dump_json(indent=2))
    moved = []
    try:
        for path in dict.fromkeys(map(Path, obsolete)):
            if path.exists():
                destination = backup / path.name
                path.rename(destination)
                moved.append((path, destination))
        for page in changed.values():
            store.save_page(page)
        atomic_text(markdown_path, render_source({**pages, **changed}))
    except BaseException:
        for page in originals.values():
            store.save_page(page)
        if markdown_before is None:
            markdown_path.unlink(missing_ok=True)
        else:
            atomic_text(markdown_path, markdown_before)
        for path, destination in reversed(moved):
            destination.rename(path)
        raise
