"""
Book Translator AI - Web UI Launcher

اجرا با: python web/run.py
سپس مرورگر: http://127.0.0.1:8000
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("  Book Translator AI  —  Web UI")
    print("  Open http://127.0.0.1:8000 in your browser")
    print("=" * 60)
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False, log_level="info")