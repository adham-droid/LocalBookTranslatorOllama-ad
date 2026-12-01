"""
ساختار داده‌ای (Schema) برای فاز Grounding
"""
from typing import Literal, Optional, Tuple, List
from pydantic import BaseModel, Field

class Element(BaseModel):
    type: Literal[
        "heading", "paragraph", "formula", "formula_block",
        "image", "table", "list", "caption", "footnote"
    ] = "paragraph"
    order: int = Field(..., description="ترتیب خواندن عنصر در صفحه")
    content: str = Field(default="", description="متن یا LaTeX استخراج‌شده")
    bbox: Optional[Tuple[float, float, float, float]] = Field(
        default=None, description="مختصات نرمال‌شده (0 تا 1): (x1, y1, x2, y2)"
    )
    asset_path: Optional[str] = Field(default=None, description="مسیر فایل تصویر برش‌خورده")
    level: Optional[int] = Field(default=None, description="سطح تیتر (1 تا 6)")
    translated: Optional[str] = Field(default=None, description="متن ترجمه‌شده")
    status: Literal["pending", "extracted", "translated", "failed"] = "pending"

class Page(BaseModel):
    page_number: int
    image_filename: str
    image_width: int
    image_height: int
    elements: List[Element] = []
    raw_model_output: Optional[str] = None
    extraction_model: str = ""
    extraction_timestamp: str = ""