"""
پرامپت‌های مربوط به فاز Grounding (استخراج ساختاریافته)
"""

# پرامپت استاندارد برای تبدیل سند به مارک‌داون همراه با مختصات
GROUNDING_PROMPT = """<image>
<|grounding|>Convert the document to markdown.
"""

# پرامپت جایگزین برای صفحاتی که بیشتر شکل و نمودار دارند
FIGURE_HEAVY_PROMPT = """<image>
<|grounding|>Parse the figure. Convert the document to markdown.
"""