# Fork modification 2026-12-08; GPL-3.0.
"""
استخراج ساختاریافته (Grounding) با استفاده از مدل OCR
"""
import re
import time
import logging
from pathlib import Path
from PIL import Image

import main as core
from .schema import Page, Element
from .prompts import GROUNDING_PROMPT
from .image_cropper import crop_element
from .structured_store import StructuredStore
from .identity import sha256_file, assign_identity

logger = logging.getLogger(__name__)

def parse_grounding_output(raw_text: str, image_width: int, image_height: int) -> list[Element]:
    """
    پارس کردن خروجی مدل با استفاده از re.split.
    این روش هم تگ‌ها را پیدا می‌کند و هم متن‌هایی که مدل فراموش کرده تگ‌گذاری کند.
    """
    elements = []
    order = 1

    # الگوی پیدا کردن تگ‌ها
    tag_pattern = r'([a-zA-Z_]+)\[\[\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?),\s*(\d+(?:\.\d+)?)\s*\]\]'

    # تقسیم متن به بخش‌های متنی و بخش‌های تگ
    parts = re.split(tag_pattern, raw_text)

    # پردازش متن قبل از اولین تگ
    current_text = parts[0].strip()
    if current_text:
        elements.append(Element(type="paragraph", order=order, content=current_text, bbox=(0.0, 0.0, 1.0, 1.0), status="extracted"))
        order += 1

    # پردازش تگ‌ها و متن‌های بین آن‌ها
    i = 1
    while i < len(parts):
        if i + 5 >= len(parts): break

        el_type_raw = parts[i].strip().lower()
        x1, y1, x2, y2 = parts[i+1], parts[i+2], parts[i+3], parts[i+4]
        text_after = parts[i+5].strip()

        # نگاشت تایپ مدل به تایپ‌های Schema
        if "title" in el_type_raw or "header" in el_type_raw or "heading" in el_type_raw: el_type = "heading"
        elif "formula" in el_type_raw or "equation" in el_type_raw: el_type = "formula_block"
        elif "image" in el_type_raw or "figure" in el_type_raw or "picture" in el_type_raw: el_type = "image"
        elif "table" in el_type_raw: el_type = "table"
        else: el_type = "paragraph"

        # نرمال‌سازی مختصات
        bx1, by1 = float(x1) / image_width, float(y1) / image_height
        bx2, by2 = float(x2) / image_width, float(y2) / image_height
        bbox = (
            max(0.0, min(1.0, bx1)), max(0.0, min(1.0, by1)), 
            max(0.0, min(1.0, bx2)), max(0.0, min(1.0, by2))
        )

        # اگر المان از نوع تصویر، فرمول یا جدول باشد
        if el_type in ("image", "formula_block", "table"):
            elements.append(Element(type=el_type, order=order, content="", bbox=bbox, status="extracted"))
            order += 1
            # متنی که بعد از تگ تصویر آمده، در واقع پاراگراف بعدی است و نباید محتوای تصویر شود
            if text_after:
                elements.append(Element(type="paragraph", order=order, content=text_after, bbox=(0.0, 0.0, 1.0, 1.0), status="extracted"))
                order += 1
        else:
            # اگر المان متنی باشد (تیتر، پاراگراف و...)
            elements.append(Element(type=el_type, order=order, content=text_after, bbox=bbox, status="extracted"))
            order += 1

        i += 6

    return elements

def extract_page(image_path: Path, store: StructuredStore, page_num: int, model_name: str = "deepseek-ocr:3b") -> Page | None:
    """استخراج یک صفحه با grounding"""
    try:
        with Image.open(image_path) as img:
            w, h = img.size
            
        raw_text = core.call_ollama(model_name, GROUNDING_PROMPT, image_path)
        
        if not raw_text:
            return None
            
        elements = parse_grounding_output(raw_text, w, h)
        
        # برش تصاویر برای عناصر تصویری و فرمولی با پاس دادن شماره صفحه
        for el in elements:
            if el.type in ("image", "formula_block", "table"):
                asset_path = crop_element(image_path, el, store.assets_dir, page_num) # <-- تغییر اصلی
                el.asset_path = asset_path
                
        page = Page(
            page_number=page_num,
            image_filename=image_path.name,
            image_width=w,
            image_height=h,
            elements=elements,
            raw_model_output=raw_text,
            extraction_model=model_name,
            extraction_timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
        )
        
        assign_identity(page, sha256_file(image_path), 'image', None, 'ocr')
        store.save_page(page)
        return page
        
    except Exception as e:
        logger.error(f"Extraction failed for {image_path.name}: {e}")
        return None