# Fork modification 2026-12-08; GPL-3.0.
"""
ترجمه عناصر ساختاریافته یک صفحه
"""
import logging
from grounding.schema import Page
import main as core
import config as settings
from quality_checks import block_ready
from translation_segments import bounded_context

logger = logging.getLogger(__name__)

def translate_page_elements(page: Page, context: str = "", use_api: bool = False, cancelled=lambda: False) -> str:
    """
    عناصر یک صفحه را ترجمه می‌کند و آخرین پاراگراف را برای context برمی‌گرداند.
    """
    limit = settings.TRANSLATION_CONTEXT_CHARS if settings.USE_CONTEXT else 0
    last_paragraph = bounded_context(context, limit)
    
    for el in sorted(page.elements, key=lambda e: e.order):
        if cancelled():
            raise RuntimeError('Translation cancelled')
        # فقط عناصر متنی ترجمه می‌شوند
        if el.type in ("paragraph", "heading", "list", "caption", "footnote"):
            if not el.content.strip():
                continue
                
            if (el.reviewed and block_ready(el) and
                el.translation_source_language == settings.SOURCE_LANGUAGE and
                el.translation_target_language == settings.TARGET_LANGUAGE):
                if el.type == 'paragraph':
                    last_paragraph = bounded_context(last_paragraph + '\n\n' + el.translated, limit)
                continue
            el.reviewed = False
            el.translation_source_language = settings.SOURCE_LANGUAGE
            el.translation_target_language = settings.TARGET_LANGUAGE
            # استفاده از تابع ترجمه در main.py
            result = core.translate_page_result(el.content, last_paragraph, use_api=use_api, cancelled=cancelled)
            translated = result.text
            el.translation_provider = result.provider
            el.translation_model = result.model
            
            if not result.ok:
                logger.warning(f"Translation failed for element {el.order} in page {page.page_number}")
                el.translated = translated
                el.status = "failed"
            else:
                el.translated = translated
                el.status = "translated"
                # فقط پاراگراف‌ها context را به‌روزرسانی می‌کنند
                if el.type == "paragraph":
                    last_paragraph = bounded_context(last_paragraph + '\n\n' + translated, limit)
        
        # عناصر تصویری، فرمولی و جدول ترجمه نمی‌شوند
        elif el.type in ("image", "formula", "formula_block", "table"):
            el.translated = el.content # متن اصلی را نگه می‌داریم
            el.status = "translated"
            
    return last_paragraph