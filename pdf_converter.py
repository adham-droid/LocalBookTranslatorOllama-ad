"""
Book Translator AI - PDF to Image Converter
"""
import logging
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from config import INPUT_DIR

logger = logging.getLogger(__name__)

def pdf_to_images(pdf_path: Path, output_dir: Path = INPUT_DIR, dpi: int = 300, 
                  image_format: str = "png", start_num: int = 1, 
                  overwrite: bool = False) -> list[Path]:
    if fitz is None:
        raise ImportError("کتابخانه PyMuPDF نصب نیست. لطفاً 'pip install pymupdf' را اجرا کنید.")
        
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_files = []
    
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        raise ValueError(f"خطا در باز کردن فایل PDF: {e}")

    if doc.is_encrypted:
        raise ValueError("فایل PDF رمزدار است و قابل تبدیل نیست.")
        
    total_pages = len(doc)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    
    for page_num in range(total_pages):
        current_num = start_num + page_num
        filename = f"page_{current_num:03d}.{image_format}"
        out_path = output_dir / filename
        
        if out_path.exists() and not overwrite:
            generated_files.append(out_path)
            continue
            
        page = doc.load_page(page_num)
        pix = page.get_pixmap(matrix=matrix)
        
        if image_format.lower() in ("jpg", "jpeg"):
            pix.save(str(out_path), "jpeg")
        else:
            pix.save(str(out_path), image_format)
            
        generated_files.append(out_path)
        
    doc.close()
    return generated_files