# Fork modification 2026-12-08; GPL-3.0.
# =====================================================
# BookTranslatorAI
# Main Program
# Version 3
# two stage trnaslation
# =====================================================
# =====================================================
# BookTranslatorAI
# Main Program
# Version 2.0 (Refactored for two-phase OCR & Translate)
# =====================================================

import base64
import json
import logging
import re
from pathlib import Path

import requests
import config as runtime_config
from translation_engine import TranslationResult, dispatch
from offline_policy import require_loopback, require_local_model
from translation_memory import load_glossary, glossary_context, memory_key, TranslationMemory
import sqlite3
from console_output import safe_print as print
from translation_segments import translate_segments, bounded_context

from config import (
    PROJECT_NAME,
    VERSION,
    OLLAMA_URL,
    OCR_MODEL,
    TRANSLATE_MODEL,
    BACKUP_MODEL,
    INPUT_DIR,
    OUTPUT_DIR,
    JSON_DIR,
    LOG_DIR,
    TEMP_DIR,
    OCR_FULL_FILE,
    TRANSLATION_FULL_FILE,
    CHECKPOINT_TRANSLATE_FILE,
    LOG_FILE,
    BOOK_TITLE,
    BOOK_TOPIC,
    STREAM,
    TEMPERATURE,
    TOP_P,
    TOP_K,
    REPEAT_PENALTY,
    NUM_PREDICT,
    MAX_RETRY,
    TIMEOUT,
    SAVE_JSON,
    SAVE_MARKDOWN,
    SUPPORTED_IMAGES,
    EMPTY_PAGE_TEXT,
    FAILED_TRANSLATION,
    DEEPSEEK_API_KEY,
)
from prompts import (
    OCR_PROMPT,
    TRANSLATION_PROMPT,
)

# =====================================================
# DeepSeek API
# =====================================================

def call_deepseek_api(prompt, max_tokens=None, temperature=None):
    """ارسال درخواست به API DeepSeek برای ترجمه"""
    import os
    from config import DEEPSEEK_API_KEY, DEEPSEEK_API_URL, DEEPSEEK_MODEL, DEEPSEEK_MAX_TOKENS, DEEPSEEK_TEMPERATURE

    if not runtime_config.CLOUD_ENABLED or not DEEPSEEK_API_KEY:
        return ""
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": "You are a professional book translator. Follow the requested source and target languages."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens or DEEPSEEK_MAX_TOKENS,
        "temperature": temperature if temperature is not None else DEEPSEEK_TEMPERATURE,
        "stream": False
    }

    try:
        response = requests.post(DEEPSEEK_API_URL, json=payload, headers=headers, timeout=120)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content'].strip()
    except requests.exceptions.Timeout:
        logger.error("DeepSeek API timeout.")
        return ""
    except requests.exceptions.RequestException as e:
        logger.error(f"DeepSeek API error: {e}")
        return ""

# =====================================================
# HTTP Session
# =====================================================

session = requests.Session()
session.trust_env = False

# =====================================================
# Logger
# =====================================================

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    encoding="utf-8",
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

# =====================================================
# Startup & Helpers
# =====================================================

def print_header():
    print("=" * 60)
    print(f"{PROJECT_NAME}   v{VERSION}")
    print("=" * 60)
    print()

def print_ok(text):
    print(f"✓ {text}")

def print_error(text):
    print(f"✗ {text}")

def print_warning(text):
    print(f"⚠ {text}")

def check_ollama():
    """بررسی اجرای Ollama"""
    try:
        with session.get("http://127.0.0.1:11434", timeout=2, allow_redirects=False) as response:
            return response.status_code == 200
    except:
        return False

def startup():
    """بررسی اولیه و دریافت لیست تصاویر"""
    print_header()
    print("Checking Ollama...")
    if not check_ollama():
        print_error("Ollama is not running.")
        print()
        print("Please start Ollama and run the program again.")
        print()
        input("Press Enter to exit...")
        return None

    print_ok("Ollama is running.")

    # ایجاد پوشه‌های ضروری
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    JSON_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    # لیست تصاویر
    if not INPUT_DIR.exists():
        print_error("Input folder not found.")
        return []

    images = sorted(
        [file for file in INPUT_DIR.iterdir() if file.suffix.lower() in SUPPORTED_IMAGES],
        key=lambda f: int(re.findall(r"\d+", f.stem)[-1]) if re.findall(r"\d+", f.stem) else 0
    )

    if not images:
        print_warning("No images found in input folder.")
    else:
        print_ok(f"Pages Found : {len(images)}")

    print()
    print("-" * 60)
    print("Configuration")
    print("-" * 60)
    print(f"OCR Model       : {OCR_MODEL}")
    print(f"Translate Model : {TRANSLATE_MODEL}")
    print(f"Backup Model    : {BACKUP_MODEL}")
    print()
    print(f"Book Title : {BOOK_TITLE}")
    print("-" * 60)
    print()

    return images

# =====================================================
# Checkpoint for Translation (Paragraph-based)
# =====================================================

def load_translate_checkpoint():
    """خواندن آخرین وضعیت ترجمه‌ی پاراگراف‌ها"""
    if not CHECKPOINT_TRANSLATE_FILE.exists():
        return None
    try:
        with open(CHECKPOINT_TRANSLATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading translate checkpoint: {e}")
        return None

def save_translate_checkpoint(index, page, context):
    """ذخیره وضعیت ترجمه‌ی پاراگراف‌ها"""
    with open(CHECKPOINT_TRANSLATE_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {"last_index": index, "last_page": page, "context": context},
            f,
            ensure_ascii=False,
            indent=4
        )

# =====================================================
# Ollama
# =====================================================

import sys  # این کتابخانه را در بالای فایل main.py اضافه کنید

def call_ollama(model, prompt, image=None):
    """ارسال درخواست به Ollama به همراه نمایش زنده خروجی (Streaming)"""
    require_loopback(OLLAMA_URL)
    require_local_model(model)
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": True,  # اجبار به فعال بودن استریم برای دیباگ
        "think": False,
        "options": {
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
            "top_k": TOP_K,
            "repeat_penalty": REPEAT_PENALTY,
            "num_predict": NUM_PREDICT,
        }
    }
    
    if image:
        with open(image, "rb") as f:
            payload["images"] = [base64.b64encode(f.read()).decode()]

    for attempt in range(MAX_RETRY):
        try:
            # ارسال درخواست با قابلیت stream=True در requests
            with session.post(OLLAMA_URL, json=payload, timeout=TIMEOUT, stream=True, allow_redirects=False) as response:
                if 300 <= response.status_code < 400:
                    return ""
                response.raise_for_status()
                full_text = ""
                completed = False
                print(f"\n--- [Streaming Output from {model}] ---", flush=True)
                for line in response.iter_lines():
                    if not line:
                        continue
                    chunk = json.loads(line.decode("utf-8"))
                    if chunk.get("error"):
                        raise RuntimeError("Ollama returned an error")
                    text_chunk = chunk.get("response", "")
                    full_text += text_chunk
                    print(text_chunk, end="", flush=True)
                    if chunk.get("done") is True:
                        completed = chunk.get("done_reason") in (None, "stop")
                        break
                if not completed:
                    raise RuntimeError("Ollama response incomplete or truncated")
            print("\n----------------------------------------\n", flush=True)

            # پاک‌سازی تگ‌های احتمالی تفکر (مثل <think> یا channel thoughts)
            cleaned_text = re.sub(r'<think>.*?</think>', '', full_text, flags=re.DOTALL)
            cleaned_text = re.sub(r'<\|channel\|>thought.*?<\|channel\|>', '', cleaned_text, flags=re.DOTALL)

            if cleaned_text.strip():
                return cleaned_text.strip()

        except Exception as e:
            logger.warning(f"{model} Retry {attempt+1}: {e}")
            print(f"\n⚠ Error in streaming: {e}")

    logger.error(f"{model} failed.")
    return ""


# =====================================================
# OCR
# =====================================================

def ocr_page(image_path):
    """OCR یک صفحه"""
    text = call_ollama(OCR_MODEL, OCR_PROMPT, image_path)
    if not text:
        return EMPTY_PAGE_TEXT
    cleaned_text = clean_ocr_output(text)
    return cleaned_text

def clean_ocr_output(text):
    # ۱. تبدیل براکت‌های بلاک ریاضی به $$
    text = re.sub(r'\\\[', '$$\n', text)
    text = re.sub(r'\\\]', '\n$$', text)
    # ۲. تبدیل پرانتزهای ریاضی اینلاین به $
    text = re.sub(r'\\\(', '$', text)
    text = re.sub(r'\\\)', '$', text)
    # ۳. حذف مختصات احتمالی
    text = re.compile(r'(text|equation)\d+,\s*\d+,\s*\d+,\s*\d+').sub('', text)
    return text.strip()

# =====================================================
# Translation Helpers
# =====================================================

def build_translation_prompt(text, context=""):
    prompt = TRANSLATION_PROMPT.format(
        BOOK_TITLE=BOOK_TITLE, BOOK_TOPIC=BOOK_TOPIC,
        SOURCE_LANGUAGE=runtime_config.SOURCE_LANGUAGE,
        TARGET_LANGUAGE=runtime_config.TARGET_LANGUAGE,
        CONTEXT=context if runtime_config.USE_CONTEXT else "",
        TEXT=text,
    )
    return prompt + glossary_context(text, load_glossary(runtime_config.GLOSSARY_PATH))

def _translate_single_result(text, context="", use_api=False, *, bypass_cache=False):
    engine = "deepseek" if use_api else "ollama"
    if not text:
        return TranslationResult(FAILED_TRANSLATION, engine, "", False)
    if text == EMPTY_PAGE_TEXT:
        return TranslationResult(EMPTY_PAGE_TEXT, engine, "", True)
    if use_api and not runtime_config.CLOUD_ENABLED:
        return TranslationResult(FAILED_TRANSLATION, engine, "", False)
    prompt = build_translation_prompt(text, context)
    cache = None
    key = None
    if not use_api:
        require_local_model(TRANSLATE_MODEL)
        require_local_model(BACKUP_MODEL)
        key = memory_key(prompt, {"model": TRANSLATE_MODEL, "backup": BACKUP_MODEL,
                         "temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K,
                         "repeat_penalty": REPEAT_PENALTY, "num_predict": NUM_PREDICT})
        try:
            cache = TranslationMemory(runtime_config.MEMORY_PATH)
            cached = cache.get(key, TRANSLATE_MODEL)
            if cached and not bypass_cache:
                return cached
        except (OSError, sqlite3.Error):
            logger.warning("Local translation cache unavailable")
            cache = None
    result = dispatch(prompt, engine=engine,
                      local_call=call_ollama, remote_call=call_deepseek_api,
                      local_model=TRANSLATE_MODEL, backup_model=BACKUP_MODEL,
                      remote_model=runtime_config.DEEPSEEK_MODEL, failure_marker=FAILED_TRANSLATION)
    if cache is not None:
        try:
            cache.put(key, result, TRANSLATE_MODEL)
        except (OSError, sqlite3.Error):
            logger.warning("Local translation cache write failed")
    return result

def translate_page_result(text, context="", use_api=False, *, bypass_cache=False, cancelled=lambda: False):
    engine = "deepseek" if use_api else "ollama"
    if not text or not text.strip():
        return TranslationResult(FAILED_TRANSLATION, engine, "", False)
    if use_api and not runtime_config.CLOUD_ENABLED:
        return TranslationResult(FAILED_TRANSLATION, engine, "", False)
    if text == EMPTY_PAGE_TEXT:
        return _translate_single_result(text, context, use_api, bypass_cache=bypass_cache)
    return translate_segments(
        text, context, limit=runtime_config.TRANSLATION_SEGMENT_CHARS,
        context_limit=runtime_config.TRANSLATION_CONTEXT_CHARS if runtime_config.USE_CONTEXT else 0,
        engine=engine, cancelled=cancelled, failure_marker=FAILED_TRANSLATION,
        call=lambda part, prior: _translate_single_result(part, prior, use_api, bypass_cache=bypass_cache))

def translate_page(text, context="", use_api=False):
    return translate_page_result(text, context, use_api).text

def extract_last_paragraph(text):
    """استخراج آخرین پاراگراف از یک متن"""
    if not text:
        return ""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if not paragraphs:
        return ""
    return paragraphs[-1]

# =====================================================
# Phase 1: OCR All Pages
# =====================================================

# =====================================================
# Phase 1: OCR All Pages
# =====================================================

def ocr_all_pages(images):
    """OCR تمام صفحات و ذخیره در یک فایل مارک‌داون یکپارچه (با قابلیت ادامه)"""
    total = len(images)
    print(f"\nStarting OCR of {total} pages...\n")

    # پیدا کردن صفحاتی که قبلاً OCR شده‌اند
    processed_pages = set()
    if OCR_FULL_FILE.exists():
        with open(OCR_FULL_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        matches = re.findall(r"(?m)^# Page (\d+)", content)
        for m in matches:
            processed_pages.add(int(m))
    
    if processed_pages:
        print(f"Found {len(processed_pages)} previously processed pages. Resuming...")
    else:
        # فقط اگر هیچ صفحه‌ای پردازش نشده بود، فایل را از اول می‌سازیم
        with open(OCR_FULL_FILE, "w", encoding="utf-8") as f:
            pass

    for idx, image_path in enumerate(images, start=1):
        # اگر این صفحه قبلاً پردازش شده، از آن رد شو
        if idx in processed_pages:
            print(f"[{idx}/{total}] Skipping {image_path.name} (already processed).")
            continue
            
        print(f"[{idx}/{total}] OCRing {image_path.name}...")
        ocr_text = ocr_page(image_path)

        # اضافه کردن به انتهای فایل
        with open(OCR_FULL_FILE, "a", encoding="utf-8") as f:
            f.write(f"# Page {idx}\n\n")
            f.write(ocr_text.strip())
            f.write("\n\n")

        print(f"Page {idx} done.")

    print(f"\n✅ OCR completed. Output saved to: {OCR_FULL_FILE}")
    print("📝 Edit this file, then run the program again and choose Translate.")
    
# =====================================================
# Phase 2: Extract Paragraphs from OCR File
# =====================================================

def extract_pages_from_ocr_file():
    """خواندن فایل OCR و استخراج محتوای هر صفحه به‌صورت یک قطعه"""
    with open(OCR_FULL_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # تقسیم بر اساس سرصفحه‌های # Page
    parts = re.split(r'(?m)^(# Page \d+\s*\n)', content)
    pages = []

    for i in range(1, len(parts), 2):
        header = parts[i].strip()
        text = parts[i+1].strip() if i+1 < len(parts) else ""

        match = re.search(r'# Page (\d+)', header)
        if not match:
            continue
        page_num = int(match.group(1))

        # کل متن صفحه را به‌عنوان یک قطعه ذخیره می‌کنیم
        pages.append((page_num, text))

    return pages

# =====================================================
# Phase 2: Translate Paragraphs
# =====================================================

def translate_pages():
    """ترجمهٔ صفحات با انتخاب روش ترجمه (Ollama یا API)"""
    if not OCR_FULL_FILE.exists():
        print_error("OCR file not found. Please run OCR first.")
        return

    # ========== انتخاب موتور ترجمه ==========
    print("\n" + "-" * 40)
    print("Select translation engine:")
    print("1. Ollama (local, free, slower)")
    if runtime_config.CLOUD_ENABLED:
        print("2. DeepSeek API (optional, sends text to a remote service)")
    choice = input("Enter 1 or 2: ").strip()
    use_api = (choice == "2")

    if use_api:
        if not runtime_config.CLOUD_ENABLED:
            print_error("Cloud mode is disabled. Choose Ollama.")
            return
        # بررسی وجود کلید API
        if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "sk-...":
            print_error("DEEPSEEK_API_KEY is not set. Select the local engine explicitly.")
            return
        else:
            print_ok("Using DeepSeek API for translation.")
    else:
        print_ok("Using Ollama (local) for translation.")
    print("-" * 40 + "\n")

    # ========== استخراج صفحات ==========
    pages = extract_pages_from_ocr_file()
    total = len(pages)
    if total == 0:
        print_error("No pages found in OCR file.")
        return

    print(f"\nFound {total} pages to translate.\n")

    # ========== بارگذاری checkpoint ==========
    checkpoint = load_translate_checkpoint()
    if checkpoint and "last_index" in checkpoint:
        start_index = checkpoint["last_index"] + 1
        context = checkpoint.get("context", "")
        last_written_page = checkpoint.get("last_page", None)
        print(f"Resuming from page {start_index+1}...")
    else:
        start_index = 0
        context = ""
        last_written_page = None
        # پاک کردن فایل قبلی
        with open(TRANSLATION_FULL_FILE, "w", encoding="utf-8") as f:
            pass
        print("Starting fresh translation.")

    # ========== حلقه‌ی ترجمه ==========
    for i in range(start_index, total):
        page_num, page_text = pages[i]

        print(f"Translating page {i+1}/{total} (page {page_num})...")
        # ارسال use_api به تابع translate_page
        translation = translate_page(page_text, context, use_api=use_api)

        if translation == FAILED_TRANSLATION:
            print_error(f"Translation failed for page {i+1}. Stopping.")
            save_translate_checkpoint(i - 1, last_written_page, context)
            return

        # نوشتن در فایل
        with open(TRANSLATION_FULL_FILE, "a", encoding="utf-8") as f:
            if last_written_page is not None and last_written_page != page_num:
                f.write("\n")
            f.write(f"# Page {page_num}\n\n")
            f.write(translation)
            f.write("\n\n")
            last_written_page = page_num

        # به‌روزرسانی context و checkpoint
        context = extract_last_paragraph(translation)
        save_translate_checkpoint(i, page_num, context)

    print(f"\n✅ All pages translated. Output saved to: {TRANSLATION_FULL_FILE}")    
# =====================================================
# Main Program
# =====================================================

def main():
    images = startup()
    if images is None:  # خطای جدی (مثلاً Ollama اجرا نیست)
        return

    print("Choose mode:")
    print("1. OCR only (generate OCR file for editing)")
    print("2. Translate from existing OCR file")
    choice = input("Enter 1 or 2: ").strip()

    if choice == "1":
        if not images:
            print_error("No images found. Cannot perform OCR.")
            return
        ocr_all_pages(images)
    elif choice == "2":
        if not OCR_FULL_FILE.exists():
            print_error("OCR file not found. Please run OCR first.")
            return
        translate_pages()
    else:
        print_error("Invalid choice. Please enter 1 or 2.")

if __name__ == "__main__":
    from config import WORKSPACE_DIR
    from workspace_lock import WorkspaceLock, WorkspaceBusy
    try:
        with WorkspaceLock(WORKSPACE_DIR):
            main()
    except WorkspaceBusy as exc:
        raise SystemExit(str(exc)) from exc
