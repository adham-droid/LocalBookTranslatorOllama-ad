# Fork modification 2026-12-08; GPL-3.0.
"""
=====================================================
Book Translator AI
Configuration File
=====================================================
فقط تنظیمات پروژه
"""
import re
import os
from local_settings import load_settings
from workspace import workspace_root
from offline_policy import cloud_enabled

def safe_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()

from pathlib import Path

# =====================================================
# Project
# =====================================================

PROJECT_NAME = "Book Translator AI"

VERSION = "3.0.0-beta.1" if os.environ.get("BOOK_TRANSLATOR_PREVIEW") == "1" else "2.2"

# =====================================================
# Book Information
# =====================================================

BOOK_TITLE = "Your Book Name"

BOOK_TOPIC = """Your book subject"""

SOURCE_LANGUAGE = "English"

TARGET_LANGUAGE = "Persian" 

# =====================================================
# Paths
# =====================================================

BASE_DIR = Path(__file__).parent
WORKSPACE_ID = os.environ.get('BOOK_TRANSLATOR_WORKSPACE', '')
WORKSPACE_DIR = workspace_root(BASE_DIR, WORKSPACE_ID)
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
SETTINGS_PATH = WORKSPACE_DIR / 'settings.local.json'
CLOUD_ENABLED = cloud_enabled(os.environ)
GLOSSARY_PATH = WORKSPACE_DIR / 'glossary.local.json'
MEMORY_PATH = WORKSPACE_DIR / 'translation-memory.sqlite3'
_local = load_settings(SETTINGS_PATH)
BOOK_TITLE = _local.get('book_title', BOOK_TITLE)
BOOK_TOPIC = _local.get('book_topic', BOOK_TOPIC)
SOURCE_LANGUAGE = _local.get('source_language', SOURCE_LANGUAGE)
TARGET_LANGUAGE = _local.get('target_language', TARGET_LANGUAGE)

INPUT_DIR = WORKSPACE_DIR / "input"

OUTPUT_DIR = WORKSPACE_DIR / "output"

LOG_DIR = OUTPUT_DIR / "logs"

JSON_DIR = OUTPUT_DIR / "json"

TEMP_DIR = OUTPUT_DIR / "temp"

INPUT_DIR.mkdir(exist_ok=True)

OUTPUT_DIR.mkdir(exist_ok=True)

LOG_DIR.mkdir(exist_ok=True)

JSON_DIR.mkdir(exist_ok=True)

TEMP_DIR.mkdir(exist_ok=True)

# =====================================================
# Output Files
# =====================================================

MARKDOWN_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.md"

OCR_MARKDOWN_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.ocr.md"

TRANSLATION_MARKDOWN_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.fa.md"

BILINGUAL_MARKDOWN_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.bilingual.md"

CHECKPOINT_FILE = OUTPUT_DIR / "checkpoint.json"

LOG_FILE = LOG_DIR / "translator.log"


OCR_FULL_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.ocr.full.md"
TRANSLATION_FULL_FILE = OUTPUT_DIR / f"{safe_filename(BOOK_TITLE)}.translation.full.md"
CHECKPOINT_TRANSLATE_FILE = OUTPUT_DIR / "checkpoint_translate.json"


# =====================================================
# Ollama
# =====================================================

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

TIMEOUT = 1000

STREAM = True

# =====================================================
# Models
# =====================================================

OCR_MODEL =  "deepseek-ocr:3b"  #"glm-ocr:latest"  "deepseek-ocr:latest" 

TRANSLATE_MODEL = "gemma4Translate:latest" #"translategemma:4b "   "Gemma4:26b" #"gpt-oss:20B"

BACKUP_MODEL ="translategemma:4b" #Gemma4:latest " #"translategemma:4b " 
OCR_MODEL = _local.get('ocr_model', OCR_MODEL)
TRANSLATE_MODEL = _local.get('translate_model', TRANSLATE_MODEL)
BACKUP_MODEL = _local.get('backup_model', BACKUP_MODEL)

# =====================================================
# Retry
# =====================================================

MAX_RETRY = 3

# =====================================================
# Generation
# =====================================================

TEMPERATURE = 0.1

TOP_P = 0.9

TOP_K = 40

REPEAT_PENALTY = 1.05

NUM_PREDICT = 8192
# Conservative character budgets, not tokenizer-measured limits.
TRANSLATION_SEGMENT_CHARS = 1800
TRANSLATION_CONTEXT_CHARS = 700

# =====================================================
# Context
# =====================================================

USE_CONTEXT = True

# فقط آخرین پاراگراف صفحه قبل
CONTEXT_PARAGRAPHS = 1

# =====================================================
# Validation
# =====================================================

EMPTY_PAGE_TEXT = "EMPTY_PAGE"

FAILED_TRANSLATION = "[TRANSLATION FAILED]"

# =====================================================
# Supported Images
# =====================================================

SUPPORTED_IMAGES = (
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
    ".tif",
    ".tiff",
    ".webp"
)

# =====================================================
# Logging
# =====================================================

LOG_LEVEL = "INFO"

# =====================================================
# Save Options
# =====================================================

SAVE_JSON = True

SAVE_MARKDOWN = True


# =====================================================
# DeepSeek API (برای ترجمه)
# =====================================================

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "").strip()
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-v4-pro"  # یا "deepseek-reasoner" برای مدل استدلالی
DEEPSEEK_MAX_TOKENS = 8000
DEEPSEEK_TEMPERATURE = 0.3


# =====================================================
# PDF to Image Configuration
# =====================================================

PDF_DPI = 600
PDF_IMAGE_FORMAT = "png"   # png | jpg | webp
PDF_PAGE_PREFIX = "page_"
PDF_OVERWRITE = False



