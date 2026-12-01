from .schema import Element
from pathlib import Path
from PIL import Image
import logging

logger = logging.getLogger(__name__)

def crop_element(
    page_image_path: Path, 
    element: Element, 
    output_dir: Path, 
    page_number: int,  # <-- پارامتر جدید
    padding: float = 0.02
) -> str | None:
    if not element.bbox or element.type not in ("image", "formula_block", "table"):
        return None
        
    try:
        with Image.open(page_image_path) as img:
            w, h = img.size
            x1, y1, x2, y2 = element.bbox
            
            left = int(x1 * w)
            top = int(y1 * h)
            right = int(x2 * w)
            bottom = int(y2 * h)
            
            pad_x = int(w * padding)
            pad_y = int(h * padding)
            
            left = max(0, left - pad_x)
            top = max(0, top - pad_y)
            right = min(w, right + pad_x)
            bottom = min(h, bottom + pad_y)
            
            if left >= right or top >= bottom:
                return None
                
            cropped = img.crop((left, top, right, bottom))
            
            output_dir.mkdir(parents=True, exist_ok=True)
            # اصلاح نام‌گذاری: استفاده از شماره صفحه برای جلوگیری از بازنویسی
            filename = f"page_{page_number:03d}_{element.type}_{element.order:02d}.png"
            out_path = output_dir / filename
            
            cropped.save(out_path, format="PNG")
            return str(out_path)
            
    except Exception as e:
        logger.error(f"Error cropping image for page {page_number}: {e}")
        return None