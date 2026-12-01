import base64
import requests
import json
from pathlib import Path
import config

# پیدا کردن خودکار اولین تصویر در پوشه input
input_dir = config.INPUT_DIR
images = [f for f in input_dir.iterdir() if f.suffix.lower() in config.SUPPORTED_IMAGES]

if not images:
    print(f"❌ هیچ تصویری در پوشه {input_dir} پیدا نشد!")
    exit()

image_path = images[0] # انتخاب اولین عکس
print(f"در حال ارسال تصویر: {image_path.name} به اولاما...")

with open(image_path, "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode()

payload = {
    "model": "deepseek-ocr:3b",
    "prompt": "<image>\n<|grounding|>Convert the document to markdown.",
    "images": [img_b64],
    "stream": False,
    "options": {"temperature": 0.1}
}

print("در حال پردازش (ممکن است چند ثانیه تا چند دقیقه طول بکشد)...")
r = requests.post("http://127.0.0.1:11434/api/generate", json=payload)

if r.status_code == 200:
    print("\n--- خروجی خام مدل (۱۵۰۰ کاراکتر اول) ---\n")
    response_text = r.json().get("response", "")
    print(response_text[:1500]) 
    print("\n----------------------------------------")
else:
    print(f"خطا در ارتباط با اولاما: {r.status_code}")