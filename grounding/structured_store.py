# Fork modification 2026-12-08; GPL-3.0.
"""
مدیریت ذخیره و بازیابی داده‌های ساختاریافته (JSON)
"""
import json
import logging
from pathlib import Path
from .schema import Page

logger = logging.getLogger(__name__)

class StructuredStore:
    def __init__(self, output_dir: Path):
        self.store_dir = output_dir / "structured"
        self.assets_dir = output_dir / "assets"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir.mkdir(parents=True, exist_ok=True)

    def save_page(self, page: Page):
        """ذخیره اتمیک صفحه به صورت JSON"""
        file_path = self.store_dir / f"page_{page.page_number:03d}.json"
        tmp_path = file_path.with_suffix(".json.tmp")
        
        try:
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(page.model_dump_json(indent=4))
            # تغییر نام اتمیک (Atomic Rename)
            tmp_path.replace(file_path)
            logger.info(f"Saved structured page {page.page_number}")
        except Exception as e:
            logger.error(f"Failed to save page {page.page_number}: {e}")
            if tmp_path.exists():
                tmp_path.unlink()
            raise

    def load_page(self, page_number: int) -> Page | None:
        """خواندن اطلاعات یک صفحه"""
        file_path = self.store_dir / f"page_{page_number:03d}.json"
        if not file_path.exists():
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data.setdefault('schema_version', 1)
            return Page(**data)
        except Exception as e:
            logger.error(f"Failed to load page {page_number}: {e}")
            return None

    def list_pages(self) -> list[int]:
        """لیست شماره صفحاتی که ذخیره شده‌اند"""
        pages = []
        for file in self.store_dir.glob("page_*.json"):
            try:
                num = int(file.stem.split("_")[1])
                pages.append(num)
            except:
                pass
        return sorted(pages)