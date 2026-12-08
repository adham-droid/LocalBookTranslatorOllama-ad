# Fork modification 2026-12-08; GPL-3.0.
"""
تبدیل صفحات ساختاریافته به فایل Markdown نهایی
"""
from grounding.schema import Page
from pathlib import Path

def compose_page_to_markdown(page: Page, *, source: bool = False) -> str:
    lines = []
    
    # مرتب‌سازی بر اساس ترتیب خواندن
    sorted_elements = sorted(page.elements, key=lambda x: x.order)
    
    for el in sorted_elements:
        content = el.content if source else (el.translated if el.translated else el.content)
        
        if el.type == "heading":
            level = "#" * (el.level or 1)
            lines.append(f"{level} {content}\n")
            
        elif el.type == "paragraph":
            lines.append(f"{content}\n")
            
        elif el.type == "list":
            # فرض بر این است که مدل لیست را با - یا اعداد فرمت کرده است
            lines.append(f"{content}\n")
            
        elif el.type in ("caption", "footnote"):
            lines.append(f"*{content}*\n")
            
        elif el.type in ("formula", "formula_block"):
            if el.asset_path:
                lines.append(f"![formula](assets/{Path(el.asset_path).name})\n")
                continue
            # اگر مدل فرمول را به صورت LaTeX داده باشد
            if not content.startswith("$$") and not content.startswith("\\["):
                lines.append(f"$$\n{content}\n$$\n")
            else:
                lines.append(f"{content}\n")
                
        elif el.type == "image" or el.type == "table":
            if el.asset_path:
                # ساخت مسیر نسبی برای تصویر
                rel_path = f"assets/{Path(el.asset_path).name}"
                lines.append(f"![{el.type}]({rel_path})\n")
                if content:
                    lines.append(f"*{content}*\n")
            else:
                # اگر تصویر برش نخورده بود
                lines.append(f"[{el.type}]\n")
                
    return "\n".join(lines)