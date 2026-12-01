"""
ایجنت اصلی ساخت کتاب
"""
import json
import logging
from pathlib import Path
from grounding.structured_store import StructuredStore
from grounding.schema import Page
from .translator import translate_page_elements
from .composer import compose_page_to_markdown

logger = logging.getLogger(__name__)

class BookBuilderAgent:
    def __init__(self, store: StructuredStore, output_dir: Path, checkpoint_file: Path):
        self.store = store
        self.output_dir = output_dir
        self.checkpoint_file = checkpoint_file
        self.checkpoint = self._load_checkpoint()
        
    def _load_checkpoint(self) -> dict:
        if self.checkpoint_file.exists():
            try:
                with open(self.checkpoint_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"last_page": 0, "context": ""}

    def _save_checkpoint(self):
        with open(self.checkpoint_file, "w", encoding="utf-8") as f:
            json.dump(self.checkpoint, f, ensure_ascii=False, indent=4)

    def run(self, progress_callback=None, use_api: bool = False) -> Path:
        pages_list = self.store.list_pages()
        if not pages_list:
            raise ValueError("هیچ صفحه ساختاریافته‌ای پیدا نشد.")
            
        total = len(pages_list)
        start_page_idx = 0
        
        # پیدا کردن ایندکس صفحه‌ای که باید از آن شروع کنیم
        last_done = self.checkpoint.get("last_page", 0)
        if last_done > 0 and last_done in pages_list:
            start_page_idx = pages_list.index(last_done) + 1
            context = self.checkpoint.get("context", "")
        else:
            context = ""

        # مرحله ۱: ترجمه
        for i in range(start_page_idx, total):
            page_num = pages_list[i]
            page = self.store.load_page(page_num)
            
            if not page:
                continue
                
            if progress_callback:
                progress_callback(page_num, total, "در حال ترجمه...")
                
            context = translate_page_elements(page, context, use_api=use_api)
            self.store.save_page(page)
            
            self.checkpoint["last_page"] = page_num
            self.checkpoint["context"] = context
            self._save_checkpoint()

        # مرحله ۲: چینش و تولید فایل نهایی
        if progress_callback:
            progress_callback(0, 1, "در حال ساخت فایل نهایی...")
            
        final_md = []
        final_md.append(f"# {self.store.load_page(pages_list[0]).image_filename}\n") # عنوان موقت
        
        for page_num in pages_list:
            page = self.store.load_page(page_num)
            final_md.append(f"<!-- Page {page_num} -->")
            final_md.append(compose_page_to_markdown(page))
            final_md.append("\n---\n")
            
        final_content = "\n".join(final_md)
        out_path = self.output_dir / "final_book.md"
        out_path.write_text(final_content, encoding="utf-8")
        
        # ریست کردن چک‌پوینت بعد از اتمام موفقیت‌آمیز
        self.checkpoint_file.unlink(missing_ok=True)
        
        return out_path