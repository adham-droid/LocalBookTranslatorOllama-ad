"""
Book Translator AI — Web UI (FastAPI)
Background Task Manager Version
"""
import asyncio
import importlib
import io
import json
import re
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from typing import AsyncGenerator


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, Request, UploadFile, File, HTTPException, Response
from fastapi.responses import (
    HTMLResponse, StreamingResponse, FileResponse, JSONResponse, PlainTextResponse,
)
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import (
    PROJECT_NAME, VERSION, BOOK_TITLE, BOOK_TOPIC,
    SOURCE_LANGUAGE, TARGET_LANGUAGE,
    INPUT_DIR, OUTPUT_DIR, OCR_FULL_FILE, TRANSLATION_FULL_FILE,
    CHECKPOINT_TRANSLATE_FILE, BILINGUAL_MARKDOWN_FILE,
    OCR_MODEL, TRANSLATE_MODEL, BACKUP_MODEL,
    SUPPORTED_IMAGES, EMPTY_PAGE_TEXT, FAILED_TRANSLATION,
    DEEPSEEK_API_KEY, safe_filename,
)
import main as core
from pdf_converter import pdf_to_images



from grounding.structured_store import StructuredStore
from grounding.extractor import extract_page
from grounding.schema import Page, Element
from config import OUTPUT_DIR # اگر در ایمپورت‌ها نیست

from book_agent.agent import BookBuilderAgent

CONFIG_PATH = PROJECT_ROOT / "config.py"

app = FastAPI(title=f"{PROJECT_NAME} Web UI", version=VERSION)

BASE = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE / "templates"))

# =========================================================
# Background Job Manager
# =========================================================
class JobManager:
    def __init__(self):
        self.is_running = False
        self.cancel_requested = False
        self.task_type = None
        self.state = {}
        self.history = [] # لیست تاریخچه
        self.listeners = set()

    async def broadcast(self, event: dict):
        if event["type"] == "chunk":
            # به جای ذخیره هزاران کلمه، فقط 50 تکه آخر را نگه دار
            self.history.append(event["text"])
            if len(self.history) > 50:
                self.history.pop(0)
        elif event["type"] == "progress":
            self.state = event
        elif event["type"] in ("done", "error"):
            self.is_running = False
            self.state = event
            # هنگام پایان، بافر را خالی کن
            if hasattr(self, 'writer') and self.writer: self.writer.flush()

        dead = set()
        for q in self.listeners:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                dead.add(q)
        for d in dead:
            self.listeners.discard(d)

manager = JobManager()

# =========================================================
# Helpers
# =========================================================
def _list_images() -> list[Path]:
    if not INPUT_DIR.exists(): return []
    files = [p for p in INPUT_DIR.iterdir() if p.suffix.lower() in SUPPORTED_IMAGES]
    def sort_key(p: Path):
        nums = re.findall(r"\d+", p.stem)
        return int(nums[-1]) if nums else 0
    return sorted(files, key=sort_key)

def _count_pages(file: Path) -> int:
    if not file.exists(): return 0
    try:
        content = file.read_text(encoding="utf-8")
        return len(re.findall(r"(?m)^# Page \d+", content))
    except: return 0

def _deepseek_configured() -> bool:
    if not DEEPSEEK_API_KEY: return False
    if DEEPSEEK_API_KEY.startswith("sk-Your"): return False
    return True

def sse_event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

def _find_empty_pages(content: str) -> list[int]:
    parts = re.split(r"(?m)^(# Page \d+\s*\n)", content)
    empties: list[int] = []
    for i in range(1, len(parts), 2):
        m = re.search(r"# Page (\d+)", parts[i])
        if not m: continue
        page_num = int(m.group(1))
        text = parts[i + 1].strip() if i + 1 < len(parts) else ""
        if not text or text == EMPTY_PAGE_TEXT:
            empties.append(page_num)
    return empties

def _fix_inline_math(text: str) -> str:
    text = re.sub(r'\$\s+([^$\s]+)\s+\$', r'$\1$', text)
    text = re.sub(r'\$\s+([^$]+?)\s+\$', r'$\1$', text)
    return text

def _fix_math_blocks(text: str) -> str:
    text = re.sub(r'\\\[(.*?)\\\]', r'$$\1$$', text, flags=re.DOTALL)
    text = re.sub(r'\\\((.*?)\\\)', r'$\1$', text, flags=re.DOTALL)
    text = re.sub(r'\$\$\s+', '$$', text)
    text = re.sub(r'\s+\$\$', '$$', text)
    return text

def _fix_all_math(text: str) -> str:
    text = _fix_math_blocks(text)
    text = _fix_inline_math(text)
    return text

def _reload_config_modules() -> None:
    import config as config_module
    import main as main_module
    importlib.reload(config_module)
    importlib.reload(main_module)
    for name in dir(config_module):
        if name.startswith("_") or not name.isupper(): continue
        globals()[name] = getattr(config_module, name)
    globals()["safe_filename"] = config_module.safe_filename
    globals()["core"] = main_module

def _replace_string_var(content: str, var_name: str, new_value: str) -> str:
    literal = json.dumps(new_value, ensure_ascii=False)
    pattern = re.compile(rf'^(\s*{re.escape(var_name)}\s*=\s*)("(?:[^"\\]|\\.)*")', re.MULTILINE)
    new_content, n = pattern.subn(lambda m: f"{m.group(1)}{literal}", content, count=1)
    if n == 0: raise ValueError(f"متغیر {var_name} در config.py پیدا نشد")
    return new_content

def _replace_triple_quoted_var(content: str, var_name: str, new_value: str) -> str:
    if '"""' in new_value: raise ValueError(f"مقدار {var_name} نباید شامل \"\"\" باشد")
    pattern = re.compile(rf'({re.escape(var_name)}\s*=\s*)"""(.*?)"""', re.DOTALL)
    new_content, n = pattern.subn(lambda m: f'{m.group(1)}"""{new_value}"""', content, count=1)
    if n == 0: raise ValueError(f"متغیر {var_name} در config.py پیدا نشد")
    return new_content


class _AsyncQueueWriter(io.TextIOBase):
    def __init__(self, loop: asyncio.AbstractEventLoop, q: asyncio.Queue):
        self._loop = loop
        self._q = q
        self._buffer = []
        self._last_flush = 0

    def write(self, text: str) -> int:
        if text:
            self._buffer.append(text)
            # هر 0.2 ثانیه یک بار دیتای جمع شده را ارسال کن
            if time.time() - self._last_flush > 0.2:
                self.flush()
        return len(text)

    def flush(self) -> None:
        if not self._buffer: return
        text = "".join(self._buffer)
        self._buffer.clear()
        self._last_flush = time.time()
        try:
            self._loop.call_soon_threadsafe(
                self._q.put_nowait, {"type": "chunk", "text": text}
            )
        except RuntimeError:
            pass

async def _stream_blocking(fn, *args, **kwargs) -> AsyncGenerator[dict, None]:
    loop = asyncio.get_running_loop()
    q: asyncio.Queue = asyncio.Queue()
    def worker():
        writer = _AsyncQueueWriter(loop, q)
        try:
            with redirect_stdout(writer):
                result = fn(*args, **kwargs)
            loop.call_soon_threadsafe(q.put_nowait, {"type": "result", "text": result})
        except Exception as exc:
            loop.call_soon_threadsafe(q.put_nowait, {"type": "error", "message": str(exc)})
        finally:
            loop.call_soon_threadsafe(q.put_nowait, {"type": "end"})
    loop.run_in_executor(None, worker)
    while True:
        ev = await q.get()
        if ev["type"] == "end": break
        yield ev

# =========================================================
# Background Tasks
# =========================================================
from grounding.structured_store import StructuredStore
from grounding.extractor import extract_page
from book_agent.agent import BookBuilderAgent
from book_agent.composer import compose_page_to_markdown

async def _bg_run_ocr():
    manager.is_running = True
    manager.cancel_requested = False
    manager.task_type = "ocr"
    manager.history = []
    
    store = StructuredStore(OUTPUT_DIR)
    OCR_FULL_FILE.write_text("", encoding="utf-8") # پاک کردن فایل قبلی

    try:
        images = _list_images()
        total = len(images)
        
        for idx, img_path in enumerate(images, start=1):
            if manager.cancel_requested: break
            
            await manager.broadcast({
                "type": "progress", "page": idx, "total": total,
                "message": f"OCR و استخراج: {img_path.name}", "percent": round(idx / total * 100, 1)
            })

            # استفاده از موتور Grounding به جای OCR ساده
            page = None
            async for ev in _stream_blocking(extract_page, img_path, store, idx, core.OCR_MODEL):
                if ev["type"] == "result": page = ev["text"]
                elif ev["type"] == "error": await manager.broadcast(ev)
                else: await manager.broadcast(ev)
            
            if page:
                # تولید همزمان فایل مارک‌داون سنتی برای اینکه ویرایشگر متنی هم کار کند
                md_content = compose_page_to_markdown(page)
                with open(OCR_FULL_FILE, "a", encoding="utf-8") as f:
                    f.write(f"# Page {idx}\n\n{md_content}\n\n")

        await manager.broadcast({"type": "done", "output": str(OCR_FULL_FILE)})
    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        
async def _bg_run_pdf_convert():
    manager.is_running = True
    manager.cancel_requested = False
    manager.task_type = "pdf_convert"
    manager.history = []

    try:
        pdfs = list(INPUT_DIR.glob("*.pdf"))
        if not pdfs:
            await manager.broadcast({"type": "error", "message": "هیچ فایل PDF در پوشه input پیدا نشد."})
            return
            
        images = _list_images()
        start_num = 1
        if images:
            nums = [int(re.findall(r"\d+", f.stem)[-1]) for f in images if re.findall(r"\d+", f.stem)]
            if nums:
                start_num = max(nums) + 1
                
        total_pdfs = len(pdfs)
        for i, pdf_path in enumerate(pdfs):
            if manager.cancel_requested:
                break
                
            await manager.broadcast({
                "type": "progress", "page": i+1, "total": total_pdfs,
                "message": f"تبدیل PDF: {pdf_path.name}", "percent": round((i+1)/total_pdfs*100, 1)
            })
            
            loop = asyncio.get_running_loop()
            try:
                # اجرای تبدیل در ترد جداگانه
                res = await loop.run_in_executor(None, pdf_to_images, pdf_path, INPUT_DIR, 300, "png", start_num, True)
                start_num += len(res)
                # پاک کردن فایل PDF پس از تبدیل موفقیت‌آمیز
                pdf_path.unlink()
            except Exception as e:
                await manager.broadcast({"type": "error", "message": f"خطا در تبدیل {pdf_path.name}: {e}"})
                return
                
        await manager.broadcast({"type": "done", "output": "تبدیل PDF با موفقیت انجام شد."})
    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        manager.task_type = None

async def _bg_run_translate(use_api: bool):
    manager.is_running = True
    manager.cancel_requested = False
    manager.task_type = "translate"
    manager.history = []

    try:
        store = StructuredStore(OUTPUT_DIR)
        pages = store.list_pages()
        if not pages:
            await manager.broadcast({"type": "error", "message": "هیچ داده ساختاریافته‌ای پیدا نشد. ابتدا OCR را اجرا کنید."})
            return

        checkpoint_file = OUTPUT_DIR / "checkpoint_agent.json"
        agent = BookBuilderAgent(store, OUTPUT_DIR, checkpoint_file)
        
        # اجرای ایجنت در ترد جداگانه
        import queue, threading
        q = queue.Queue()
        
        def progress_cb(page, total, msg):
            q.put({"type": "progress", "page": page, "total": total, "message": msg, "percent": round(page/total*100, 1) if total > 0 else 0})
            
        def run_agent():
            try:
                res = agent.run(progress_callback=progress_cb, use_api=use_api)
                # کپی کردن خروجی به فایل ترجمه اصلی برای سازگاری با UIهای قبلی
                import shutil
                shutil.copy(res, TRANSLATION_FULL_FILE)
                q.put({"type": "done", "output": str(TRANSLATION_FULL_FILE)})
            except Exception as e:
                q.put({"type": "error", "message": str(e)})
            finally:
                q.put(None)

        threading.Thread(target=run_agent).start()
        
        while True:
            if manager.cancel_requested:
                await manager.broadcast({"type": "error", "message": "توسط کاربر متوقف شد."})
                break
            try:
                ev = q.get(timeout=1.0)
                if ev is None: break
                await manager.broadcast(ev)
            except queue.Empty:
                continue

    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        
        
# =========================================================
# SSE Endpoints
# =========================================================
async def _sse_generator():
    q = asyncio.Queue()
    manager.listeners.add(q)
    try:
        if manager.state: yield sse_event(manager.state)
        for chunk in manager.history: yield sse_event({"type": "chunk", "text": chunk})
        if not manager.is_running: return

        while manager.is_running or not q.empty():
            try:
                ev = await asyncio.wait_for(q.get(), timeout=2.0)
                yield sse_event(ev)
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
    finally:
        manager.listeners.discard(q)

@app.get("/api/ocr/stream")
async def api_ocr_stream():
    if not manager.is_running:
        if not core.check_ollama():
            async def err():
                yield sse_event({"type": "error", "message": "Ollama در دسترس نیست."})
            return StreamingResponse(err(), media_type="text/event-stream")
        asyncio.create_task(_bg_run_ocr())
        await asyncio.sleep(0.1)
    
    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.get("/api/translate/stream")
async def api_translate_stream(engine: str = "ollama"):
    use_api = engine == "deepseek"
    if use_api and not _deepseek_configured(): use_api = False

    if not manager.is_running:
        if not use_api and not core.check_ollama():
            async def err():
                yield sse_event({"type": "error", "message": "Ollama در دسترس نیست."})
            return StreamingResponse(err(), media_type="text/event-stream")
        asyncio.create_task(_bg_run_translate(use_api))
        await asyncio.sleep(0.1)

    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.post("/api/task/stop")
async def api_task_stop():
    if manager.is_running:
        manager.cancel_requested = True
        return {"ok": True, "message": "درخواست توقف ارسال شد"}
    return {"ok": False, "message": "عملیاتی در حال اجرا نیست"}
    
@app.post("/api/upload-pdf")
async def api_upload_pdf(file: UploadFile = File(...)):
    raw_name = Path(file.filename).name
    if not raw_name.lower().endswith(".pdf"):
        raise HTTPException(400, "فقط فایل‌های PDF مجاز هستند.")
        
    safe = safe_filename(raw_name)
    dest = INPUT_DIR / safe
    
    content = await file.read()
    if len(content) > 50 * 1024 * 1024: # 50MB limit
        raise HTTPException(400, "حجم فایل PDF نباید بیشتر از 50 مگابایت باشد.")
        
    dest.write_bytes(content)
    return {"ok": True, "filename": safe}

@app.get("/api/convert-pdf/stream")
async def api_convert_pdf_stream():
    if not manager.is_running:
        asyncio.create_task(_bg_run_pdf_convert())
        await asyncio.sleep(0.1)
    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

# =========================================================
# Health & Pages
# =========================================================
@app.get("/api/health")
async def api_health():
    checkpoint = None
    try: checkpoint = core.load_translate_checkpoint()
    except: pass

    return {
        "ollama": core.check_ollama(),
        "images": len(_list_images()),
        "ocr_pages": _count_pages(OCR_FULL_FILE),
        "translated_pages": _count_pages(TRANSLATION_FULL_FILE),
        "checkpoint": checkpoint,
        "running": manager.is_running,
        "task_type": manager.task_type if manager.is_running else None
    }

# (بقیه Endpointهای صفحات و تنظیمات دقیقا مثل نسخه قبلی اینجا قرار می‌گیرند)
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={
        "project_name": PROJECT_NAME, "version": VERSION, "book_title": BOOK_TITLE,
        "source_language": SOURCE_LANGUAGE.strip(), "target_language": TARGET_LANGUAGE.strip(),
        "ocr_model": OCR_MODEL, "translate_model": TRANSLATE_MODEL, "backup_model": BACKUP_MODEL,
        "deepseek_configured": _deepseek_configured(),
    })

@app.get("/ocr-editor", response_class=HTMLResponse)
async def ocr_editor_page(request: Request):
    return templates.TemplateResponse(request=request, name="ocr_editor.html", context={"project_name": PROJECT_NAME, "version": VERSION})

@app.get("/translation-view", response_class=HTMLResponse)
async def translation_view_page(request: Request):
    return templates.TemplateResponse(request=request, name="translation_view.html", context={"project_name": PROJECT_NAME, "version": VERSION})

@app.get("/config-editor", response_class=HTMLResponse)
async def config_editor_page(request: Request):
    return templates.TemplateResponse(request=request, name="config_editor.html", context={"project_name": PROJECT_NAME, "version": VERSION})

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    icon_path = PROJECT_ROOT / "icon.ico"
    if icon_path.exists(): return FileResponse(str(icon_path), media_type="image/x-icon")
    return Response(status_code=204)

@app.get("/api/config")
async def api_config():
    return {
        "project_name": PROJECT_NAME, "version": VERSION, "book_title": BOOK_TITLE,
        "book_topic": BOOK_TOPIC.strip(), "source_language": SOURCE_LANGUAGE.strip(),
        "target_language": TARGET_LANGUAGE.strip(), "ocr_model": OCR_MODEL,
        "translate_model": TRANSLATE_MODEL, "backup_model": BACKUP_MODEL,
        "deepseek_configured": _deepseek_configured(), "supported_images": list(SUPPORTED_IMAGES),
    }

@app.post("/api/config/save")
async def api_config_save(payload: dict):
    if manager.is_running: raise HTTPException(409, "یک عملیات در حال اجراست.")
    if not CONFIG_PATH.exists(): raise HTTPException(500, "فایل config.py پیدا نشد")
    content = CONFIG_PATH.read_text(encoding="utf-8")
    original = content
    changed = []
    for var, key in [("BOOK_TITLE", "book_title"), ("SOURCE_LANGUAGE", "source_language"), ("TARGET_LANGUAGE", "target_language"), ("OCR_MODEL", "ocr_model"), ("TRANSLATE_MODEL", "translate_model"), ("BACKUP_MODEL", "backup_model")]:
        val = payload.get(key)
        if val and str(val).strip():
            content = _replace_string_var(content, var, str(val).strip())
            changed.append(var)
    if payload.get("book_topic"): 
        content = _replace_triple_quoted_var(content, "BOOK_TOPIC", str(payload["book_topic"]).strip())
        changed.append("BOOK_TOPIC")
    if payload.get("deepseek_api_key"):
        content = _replace_string_var(content, "DEEPSEEK_API_KEY", str(payload["deepseek_api_key"]).strip())
        changed.append("DEEPSEEK_API_KEY")
    if content == original: return {"ok": True, "changed": [], "message": "تغییری اعمال نشد."}
    try: compile(content, str(CONFIG_PATH), "exec")
    except SyntaxError as exc: raise HTTPException(400, f"خطای نحوی: {exc}")
    CONFIG_PATH.write_text(content, encoding="utf-8")
    try: _reload_config_modules()
    except Exception as exc: raise HTTPException(500, f"ذخیره شد اما reload ناموفق: {exc}")
    return {"ok": True, "changed": changed, "message": "تنظیمات ذخیره و بارگذاری شد."}

@app.get("/api/config/raw")
async def api_config_raw_get():
    if not CONFIG_PATH.exists(): raise HTTPException(500, "فایل پیدا نشد")
    return {"content": CONFIG_PATH.read_text(encoding="utf-8")}

@app.post("/api/config/raw")
async def api_config_raw_save(payload: dict):
    if manager.is_running: raise HTTPException(409, "یک عملیات در حال اجراست.")
    content = payload.get("content", "")
    if not content.strip(): raise HTTPException(400, "محتوا خالی است")
    try: compile(content, str(CONFIG_PATH), "exec")
    except SyntaxError as exc: raise HTTPException(400, f"خطای نحوی: {exc}")
    CONFIG_PATH.write_text(content, encoding="utf-8")
    try: _reload_config_modules()
    except Exception as exc: raise HTTPException(500, f"ذخیره شد اما reload ناموفق: {exc}")
    return {"ok": True, "message": "فایل ذخیره و reload شد."}

@app.get("/api/images")
async def api_images():
    return [{"name": p.name, "size": p.stat().st_size} for p in _list_images()]

MAX_UPLOAD_BYTES = 20 * 1024 * 1024

@app.post("/api/upload")
async def api_upload(files: list[UploadFile] = File(...)):
    saved, rejected = [], []
    for f in files:
        if not f.filename: continue
        raw_name = Path(f.filename).name
        if not any(raw_name.lower().endswith(ext) for ext in SUPPORTED_IMAGES):
            rejected.append(f"{raw_name} (پسوند نامعتبر)")
            continue
        safe = safe_filename(raw_name)
        if ".." in safe or "/" in safe or "\\" in safe:
            rejected.append(f"{raw_name} (نام نامعتبر)")
            continue
        content = await f.read()
        if len(content) > MAX_UPLOAD_BYTES:
            rejected.append(f"{raw_name} (بیش از ۲۰ مگابایت)")
            continue
        (INPUT_DIR / safe).write_bytes(content)
        saved.append(safe)
    return {"saved": saved, "rejected": rejected}

@app.post("/api/fix-math")
async def api_fix_math(payload: dict = None):
    payload = payload or {}
    targets = payload.get("targets", ["ocr", "translation"])
    targets_map = {"ocr": OCR_FULL_FILE, "translation": TRANSLATION_FULL_FILE}
    results = []
    for key in targets:
        path = targets_map.get(key)
        if not path or not path.exists():
            results.append({"target": key, "status": "skipped", "message": "فایل موجود نیست"})
            continue
        try:
            content = path.read_text(encoding="utf-8")
            fixed = _fix_all_math(content)
            if content != fixed:
                path.write_text(fixed, encoding="utf-8")
                results.append({"target": key, "status": "fixed", "file": path.name})
            else:
                results.append({"target": key, "status": "unchanged", "file": path.name})
        except Exception as exc:
            results.append({"target": key, "status": "error", "message": str(exc)})
    return {"results": results}

@app.get("/api/ocr-file")
async def api_get_ocr_file():
    if not OCR_FULL_FILE.exists(): return {"content": "", "empty_pages": []}
    content = OCR_FULL_FILE.read_text(encoding="utf-8")
    return {"content": content, "empty_pages": _find_empty_pages(content)}

@app.post("/api/ocr-file")
async def api_save_ocr_file(payload: dict):
    OCR_FULL_FILE.write_text(payload.get("content", ""), encoding="utf-8")
    return {"ok": True}

@app.get("/api/translation")
async def api_translation():
    ocr_pages = dict(core.extract_pages_from_ocr_file()) if OCR_FULL_FILE.exists() else {}
    trans_pages = {}
    if TRANSLATION_FULL_FILE.exists():
        content = TRANSLATION_FULL_FILE.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^(# Page \d+\s*\n)", content)
        for i in range(1, len(parts), 2):
            m = re.search(r"# Page (\d+)", parts[i])
            if m: trans_pages[int(m.group(1))] = parts[i+1].strip() if i+1 < len(parts) else ""
    return [{"page": n, "original": ocr_pages.get(n, ""), "translated": trans_pages.get(n, ""), "failed": trans_pages.get(n, "") == FAILED_TRANSLATION, "empty": ocr_pages.get(n, "") == EMPTY_PAGE_TEXT} for n in sorted(set(ocr_pages) | set(trans_pages))]

@app.get("/api/bilingual")
async def api_bilingual():
    if not OCR_FULL_FILE.exists(): raise HTTPException(404, "فایل OCR موجود نیست")
    ocr_pages = dict(core.extract_pages_from_ocr_file())
    trans_pages = {}
    if TRANSLATION_FULL_FILE.exists():
        content = TRANSLATION_FULL_FILE.read_text(encoding="utf-8")
        parts = re.split(r"(?m)^(# Page \d+\s*\n)", content)
        for i in range(1, len(parts), 2):
            m = re.search(r"# Page (\d+)", parts[i])
            if m: trans_pages[int(m.group(1))] = parts[i+1].strip() if i+1 < len(parts) else ""
    lines = []
    for n in sorted(ocr_pages.keys()):
        lines.append(f"# Page {n}\n\n## Original\n\n{ocr_pages[n].strip()}\n\n## Translation\n\n{(trans_pages.get(n) or '_(ترجمه نشده)_').strip()}\n\n---\n")
    content = "\n".join(lines)
    BILINGUAL_MARKDOWN_FILE.write_text(content, encoding="utf-8")
    return PlainTextResponse(content, media_type="text/markdown; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{BILINGUAL_MARKDOWN_FILE.name}"'})

@app.get("/api/download/{name}")
async def api_download(name: str):
    safe = Path(name).name
    if safe != name or ".." in safe: raise HTTPException(400, "نام نامعتبر")
    target = (OUTPUT_DIR / safe).resolve()
    try: target.relative_to(OUTPUT_DIR.resolve())
    except ValueError: raise HTTPException(403, "دسترسی مجاز نیست")
    if not target.exists(): raise HTTPException(404, "فایل پیدا نشد")
    return FileResponse(str(target), filename=safe)

@app.post("/api/checkpoint/reset")
async def api_reset_checkpoint():
    if CHECKPOINT_TRANSLATE_FILE.exists(): CHECKPOINT_TRANSLATE_FILE.unlink()
    return {"ok": True}

@app.post("/api/test-model")
async def api_test_model(payload: dict):
    import time
    engine = payload.get("engine", "ollama")
    text = payload.get("text") or "The derivative of a function describes its rate of change."
    if engine == "deepseek" and not _deepseek_configured(): raise HTTPException(400, "کلید تنظیم نشده است")
    t0 = time.perf_counter()
    try:
        prompt = core.TRANSLATION_PROMPT.format(BOOK_TITLE=BOOK_TITLE, BOOK_TOPIC=BOOK_TOPIC, CONTEXT="", TEXT=text)
        result = core.call_deepseek_api(prompt) if engine == "deepseek" else core.call_ollama(TRANSLATE_MODEL if payload.get("model", "translate") == "translate" else BACKUP_MODEL, prompt)
    except Exception as exc: raise HTTPException(500, str(exc))
    return {"result": result or "(خروجی خالی)", "elapsed_seconds": round(time.perf_counter() - t0, 2)}
    
    
    # =========================================================
# Grounding (Structured Extraction) Endpoints
# =========================================================

@app.get("/structured-editor", response_class=HTMLResponse)
async def structured_editor_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="structured_editor.html",
        context={"project_name": PROJECT_NAME, "version": VERSION},
    )

@app.get("/api/grounding/stream")
async def api_grounding_stream():
    """اجرای فرآیند استخراج ساختاریافته (Grounding) به صورت زنده"""
    async def gen():
        if not core.check_ollama():
            yield sse_event({"type": "error", "message": "Ollama در دسترس نیست."})
            return

        # استفاده از سیستم مدیریت تسک به جای op_lock
        if manager.is_running:
            yield sse_event({"type": "error", "message": "یک عملیات دیگر در حال اجراست. لطفاً صبر کنید."})
            return

        manager.is_running = True
        manager.task_type = "grounding"
        
        images = _list_images()
        store = StructuredStore(OUTPUT_DIR)
        total = len(images)
        
        try:
            for idx, img_path in enumerate(images, start=1):
                yield sse_event({
                    "type": "progress", "page": idx, "total": total,
                    "message": f"استخراج ساختاریافته: {img_path.name}", "percent": round(idx/total*100, 1)
                })
                
                # اجرای استخراج در ترد جداگانه تا UI هنگ نکند
                # idx به عنوان شماره صفحه پاس داده می‌شود
                async for ev in _stream_blocking(extract_page, img_path, store, idx, core.OCR_MODEL):
                    if ev["type"] == "chunk":
                        yield sse_event(ev)
                    elif ev["type"] == "error":
                        yield sse_event(ev)
                        
            yield sse_event({"type": "done", "output": "استخراج تمام صفحات به پایان رسید."})
        except Exception as e:
            yield sse_event({"type": "error", "message": str(e)})
        finally:
            manager.is_running = False
            manager.task_type = None

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/structured/pages")
async def api_structured_pages():
    """لیست صفحاتی که استخراج شده‌اند"""
    store = StructuredStore(OUTPUT_DIR)
    return store.list_pages()


@app.get("/api/structured/page/{n}")
async def api_get_structured_page(n: int):
    """دریافت اطلاعات یک صفحه"""
    store = StructuredStore(OUTPUT_DIR)
    page = store.load_page(n)
    if not page:
        raise HTTPException(404, "صفحه پیدا نشد")
    return page.model_dump()


@app.put("/api/structured/page/{n}")
async def api_update_structured_page(n: int, payload: dict):
    """ذخیره تغییرات دستی روی یک صفحه"""
    store = StructuredStore(OUTPUT_DIR)
    try:
        # اعتبارسنجی با Pydantic
        page = Page(**payload)
        if page.page_number != n:
            raise ValueError("شماره صفحه مطابقت ندارد")
        store.save_page(page)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(400, f"خطا در اعتبارسنجی داده‌ها: {e}")


@app.get("/api/structured/page/{n}/image")
async def api_get_page_image(n: int):
    """سرو کردن تصویر اصلی یک صفحه برای نمایش در UI"""
    store = StructuredStore(OUTPUT_DIR)
    page = store.load_page(n)
    if not page:
        raise HTTPException(404, "صفحه پیدا نشد")
    
    # جستجوی فایل تصویر در پوشه input
    for img in INPUT_DIR.iterdir():
        if img.name == page.image_filename:
            return FileResponse(str(img))
    raise HTTPException(404, "فایل تصویر اصلی پیدا نشد")


@app.get("/api/assets/{filename}")
async def api_get_asset(filename: str):
    """سرو کردن تصاویر برش‌خورده"""
    safe_name = Path(filename).name
    target = (OUTPUT_DIR / "assets" / safe_name).resolve()
    try:
        target.relative_to((OUTPUT_DIR / "assets").resolve())
    except ValueError:
        raise HTTPException(403, "دسترسی مجاز نیست")
        
    if not target.exists():
        raise HTTPException(404, "تصویر پیدا نشد")
    return FileResponse(str(target))
    
    
# =========================================================
# Book Builder Agent
# =========================================================

@app.get("/api/book-builder/stream")
async def api_book_builder_stream():
    async def gen():
        if manager.is_running:
            yield sse_event({"type": "error", "message": "یک عملیات دیگر در حال اجراست."})
            return

        manager.is_running = True
        manager.task_type = "book_builder"
        
        store = StructuredStore(OUTPUT_DIR)
        checkpoint_file = OUTPUT_DIR / "checkpoint_agent.json"
        agent = BookBuilderAgent(store, OUTPUT_DIR, checkpoint_file)
        
        # چون agent به صورت blocking کار می‌کند، آن را در یک thread اجرا می‌کنیم
        # و برای دریافت پیشرفت از یک Queue ساده استفاده می‌کنیم
        import queue
        import threading
        
        q = queue.Queue()
        
        def progress_cb(page, total, msg):
            q.put({"type": "progress", "page": page, "total": total, "message": msg, "percent": round(page/total*100, 1) if total > 0 else 0})
            
        def run_agent():
            try:
                res = agent.run(progress_callback=progress_cb)
                q.put({"type": "done", "output": str(res)})
            except Exception as e:
                q.put({"type": "error", "message": str(e)})
            finally:
                q.put(None) # پایان

        thread = threading.Thread(target=run_agent)
        thread.start()
        
        try:
            while True:
                try:
                    ev = q.get(timeout=1.0)
                    if ev is None:
                        break
                    yield sse_event(ev)
                except queue.Empty:
                    yield ": keep-alive\n\n"
        finally:
            manager.is_running = False
            manager.task_type = None

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
@app.get("/book-builder", response_class=HTMLResponse)
async def book_builder_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="book_builder.html",
        context={"project_name": PROJECT_NAME, "version": VERSION},
    )