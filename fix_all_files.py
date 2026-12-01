import re
from pathlib import Path

def fix_inline_math(text):
    text = re.sub(r'\$\s+([^$\s]+)\s+\$', r'$\1$', text)
    text = re.sub(r'\$\s+([^$]+?)\s+\$', r'$\1$', text)
    return text

def fix_math_blocks(text):
    text = re.sub(r'\\\[(.*?)\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\((.*?)\\\)', r'$\1$', text, flags=re.DOTALL)
    text = re.sub(r'\$\$\s+', '$$', text)
    text = re.sub(r'\s+\$\$', '$$', text)
    return text

def fix_all_math(text):
    text = fix_math_blocks(text)
    text = fix_inline_math(text)
    return text

# ========== اصلاح همه‌ی فایل‌های Markdown در پوشه‌ی جاری ==========
for file in Path('.').glob('**/*.md'):
    try:
        content = file.read_text(encoding='utf-8')
        fixed = fix_all_math(content)
        if content != fixed:  # فقط در صورت تغییر، ذخیره کن
            file.write_text(fixed, encoding='utf-8')
            print(f"✅ Fixed: {file.name}")
        else:
            print(f"⏭️ No changes needed: {file.name}")
    except Exception as e:
        print(f"❌ Error processing {file.name}: {e}")