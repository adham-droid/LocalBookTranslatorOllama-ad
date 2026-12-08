"""Fork modification 2026-12-08; GPL-3.0. Conservative native PDF text path."""
import json
import math
import unicodedata
from pathlib import Path
from PIL import Image
from local_settings import atomic_text
from .identity import sha256_file, assign_identity
from .schema import Page, Element

def sidecar_path(image):
    image = Path(image)
    return image.parent / ".pdf-text" / (image.name + ".json")

def simple_text_blocks(page):
    # Complex or rotated pages are deliberately handled by the existing OCR path.
    if page.rotation or page.get_image_info() or page.get_drawings():
        return None
    width, height = page.rect.width, page.rect.height
    if width <= 0 or height <= 0:
        return None
    blocks = []
    for block in page.get_text("blocks", sort=True):
        if len(block) < 7 or block[6] != 0:
            return None
        text = block[4].strip()
        if not text:
            continue
        if any(ch == "\ufffd" or unicodedata.category(ch) in {"Co", "Cs"} for ch in text):
            return None
        # Avoid treating complex scripts/math as simple prose without a layout review.
        if any(unicodedata.category(ch) == "Sm" for ch in text):
            return None
        x0, y0, x1, y1 = block[:4]
        if not all(math.isfinite(x) for x in (x0, y0, x1, y1)):
            return None
        if not (0 <= x0 < x1 <= width + 0.1 and 0 <= y0 < y1 <= height + 0.1):
            return None
        for earlier in blocks:
            a, b, c, d = earlier["bbox"]
            # Overlapping vertical ranges suggest columns or complicated layout.
            if min(y1 / height, d) - max(y0 / height, b) > 0.002:
                return None
        blocks.append({"text": text, "bbox": [x0 / width, y0 / height,
                       min(1.0, x1 / width), min(1.0, y1 / height)]})
    if sum(len(b["text"]) for b in blocks) < 40:
        return None
    return blocks

def write_pdf_sidecars(pdf, images):
    import fitz
    source_hash = sha256_file(pdf)
    with fitz.open(pdf) as doc:
        if doc.is_encrypted or len(doc) != len(images):
            raise ValueError("PDF/image page count mismatch")
        for index, image in enumerate(images):
            image = Path(image)
            blocks = simple_text_blocks(doc[index])
            data = {"version": 1, "image_sha256": sha256_file(image),
                    "pdf_sha256": source_hash, "source_page": index + 1,
                    "blocks": blocks}
            atomic_text(sidecar_path(image), json.dumps(data, ensure_ascii=False))

def read_pdf_sidecar(image):
    try:
        data = json.loads(sidecar_path(image).read_text(encoding="utf-8"))
        if data.get("version") != 1 or data.get("image_sha256") != sha256_file(image):
            return None
        if not isinstance(data.get("source_page"), int) or data["source_page"] < 1:
            return None
        if not isinstance(data.get("pdf_sha256"), str) or len(data["pdf_sha256"]) != 64:
            return None
        return data
    except (OSError, ValueError, TypeError, AttributeError):
        return None

def native_page(image, number, data):
    if not data or not data.get("blocks"):
        return None
    with Image.open(image) as preview:
        w, h = preview.size
    elements = [Element(type="paragraph", order=i, content=block["text"],
                        bbox=tuple(block["bbox"]), status="extracted")
                for i, block in enumerate(data["blocks"], start=1)]
    page = Page(page_number=number, image_filename=Path(image).name,
                image_width=w, image_height=h, elements=elements,
                extraction_model="PyMuPDF")
    return assign_identity(page, data["pdf_sha256"], "pdf", data["source_page"], "native_pdf")
