# Fork modification 2026-12-08; GPL-3.0.
"""
ترجمه عناصر ساختاریافته یک صفحه
"""
import logging
from grounding.schema import Page
import main as core

logger = logging.getLogger(__name__)

def translate_page_elements(page: Page, context: str = "", use_api: bool = False) -> str:
    """
    عناصر یک صفحه را ترجمه می‌کند و آخرین پاراگراف را برای context برمی‌گرداند.
    """
    last_paragraph = context
    
    for el in page.elements:
        # فقط عناصر متنی ترجمه می‌شوند
        if el.type in ("paragraph", "heading", "list", "caption", "footnote"):
            if not el.content.strip():
                continue
                
            # استفاده از تابع ترجمه در main.py
            translated = core.translate_page(el.content, last_paragraph, use_api=use_api)
            
            if not translated or not translated.strip() or translated == core.FAILED_TRANSLATION:
                logger.warning(f"Translation failed for element {el.order} in page {page.page_number}")
                el.translated = translated
                el.status = "failed"
            else:
                el.translated = translated
                el.status = "translated"
                # فقط پاراگراف‌ها context را به‌روزرسانی می‌کنند
                if el.type == "paragraph":
                    last_paragraph = core.extract_last_paragraph(translated)
        
        # عناصر تصویری، فرمولی و جدول ترجمه نمی‌شوند
        elif el.type in ("image", "formula", "formula_block", "table"):
            el.translated = el.content # متن اصلی را نگه می‌داریم
            el.status = "translated"
            
    return last_paragraph