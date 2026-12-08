# Fork modification 2026-12-08; GPL-3.0.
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
from contextlib import redirect_stdout, asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, Request, UploadFile, File, HTTPException, Response
from fastapi.responses import (
    HTMLResponse, StreamingResponse, FileResponse, JSONResponse, PlainTextResponse,
)
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from local_settings import atomic_text, save_settings
from config import SETTINGS_PATH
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

from workspace_lock import WorkspaceLock
from config import WORKSPACE_DIR, WORKSPACE_ID, CLOUD_ENABLED, GLOSSARY_PATH, MEMORY_PATH
from translation_memory import load_glossary, save_glossary, TranslationMemory
from book_agent.review import (review_report, update_review, find_block, check_revision,
    previous_context, render_reviewed_draft)
from project_library import list_projects, create_project
from local_diagnostics import query_inventory, model_readiness, system_info
from offline_policy import require_local_model

@asynccontextmanager
async def lifespan(app):
    with WorkspaceLock(WORKSPACE_DIR):
        try:
            yield
        finally:
            manager.cancel_requested = True
            if manager.task is not None and not manager.task.done():
                await asyncio.shield(manager.task)

app = FastAPI(title=f"{PROJECT_NAME} Web UI", version=VERSION, lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])

@app.middleware("http")
async def local_request_boundary(request: Request, call_next):
    # Reject browser cross-site requests, including GET endpoints which start jobs.
    if request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "Cross-site request rejected"}, status_code=403)
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        return JSONResponse({"detail": "Origin rejected"}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "connect-src 'self'; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' blob:; object-src 'none'; frame-src 'none'; base-uri 'self'"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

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
        self.task = None
        self.job_id = 0
        self.state = {}
        self.history = [] # لیست تاریخچه
        self.listeners = set()

    def start(self, task_type, coroutine):
        if self.is_running:
            raise RuntimeError("Job already running")
        self.is_running = True
        self.cancel_requested = False
        self.task_type = task_type
        self.job_id += 1
        self.state = {}
        self.history = []
        self.task = asyncio.create_task(coroutine)

    async def broadcast(self, event: dict):
        if event["type"] == "chunk":
            # به جای ذخیره هزاران کلمه، فقط 50 تکه آخر را نگه دار
            self.history.append(event["text"])
            if len(self.history) > 50:
                self.history.pop(0)
        elif event["type"] == "progress":
            self.state = event
        elif event["type"] in ("done", "error"):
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
    if not CLOUD_ENABLED or not DEEPSEEK_API_KEY: return False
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
from book_agent.source_editor import (load_pages, render_source, assert_source_matches,
    markdown_changes, block_changes, commit_source_changes)

async def _bg_run_ocr():
    import tempfile
    from ocr_publish import publish_ocr
    from grounding.pdf_native import read_pdf_sidecar, native_page
    from grounding.identity import assign_identity
    try:
        images = _list_images()
        total = len(images)
        if not total:
            raise RuntimeError("هیچ تصویری برای OCR وجود ندارد.")
        with tempfile.TemporaryDirectory(prefix=".ocr-stage-", dir=OUTPUT_DIR) as folder:
            stage = Path(folder)
            store = StructuredStore(stage)
            markdown = []
            ollama_checked = False
            for idx, img_path in enumerate(images, start=1):
                if manager.cancel_requested:
                    raise RuntimeError("توسط کاربر متوقف شد.")
                await manager.broadcast({
                    "type": "progress", "page": idx, "total": total,
                    "message": f"OCR و استخراج: {img_path.name}", "percent": round(idx / total * 100, 1)
                })
                meta = await asyncio.to_thread(read_pdf_sidecar, img_path)
                page = native_page(img_path, idx, meta)
                if page is not None:
                    await manager.broadcast({"type": "chunk", "text": f"Native PDF text: {img_path.name}\n"})
                else:
                    if not ollama_checked:
                        if not await asyncio.to_thread(core.check_ollama):
                            raise RuntimeError("برای صفحات تصویری یا پیچیده، Ollama باید در دسترس باشد.")
                        ollama_checked = True
                    async for ev in _stream_blocking(extract_page, img_path, store, idx, core.OCR_MODEL):
                        if ev["type"] == "result":
                            page = ev["text"]
                        elif ev["type"] == "error":
                            raise RuntimeError(ev.get("message", "OCR failed"))
                        else:
                            await manager.broadcast(ev)
                    if page is not None and meta:
                        assign_identity(page, meta["pdf_sha256"], "pdf", meta["source_page"], "ocr")
                if page is None:
                    raise RuntimeError(f"OCR ناموفق: {img_path.name}")
                for el in page.elements:
                    if el.asset_path:
                        el.asset_path = str(OUTPUT_DIR / "assets" / Path(el.asset_path).name)
                store.save_page(page)
                markdown.append(f"# Page {idx}\n\n{compose_page_to_markdown(page)}\n\n")
            if manager.cancel_requested:
                raise RuntimeError("توسط کاربر متوقف شد.")
            publish_ocr(stage, OUTPUT_DIR, OCR_FULL_FILE, "".join(markdown),
                        [TRANSLATION_FULL_FILE, BILINGUAL_MARKDOWN_FILE,
                         OUTPUT_DIR / "final_book.md", OUTPUT_DIR / "checkpoint_agent.json",
                         CHECKPOINT_TRANSLATE_FILE])
        await manager.broadcast({"type": "done", "output": str(OCR_FULL_FILE)})
    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        manager.task_type = None

async def _bg_run_pdf_convert():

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
                from grounding.pdf_native import write_pdf_sidecars
                await asyncio.to_thread(write_pdf_sidecars, pdf_path, res)
                start_num += len(res)
                # Preserve the uploaded source without reprocessing it on the next run.
                import uuid
                originals = INPUT_DIR / "originals"
                originals.mkdir(exist_ok=True)
                archived = originals / (uuid.uuid4().hex + "_" + pdf_path.name)
                pdf_path.rename(archived)
            except Exception as e:
                await manager.broadcast({"type": "error", "message": f"خطا در تبدیل {pdf_path.name}: {e}"})
                return
                
        if manager.cancel_requested:
            raise RuntimeError("توسط کاربر متوقف شد.")
        await manager.broadcast({"type": "done", "output": "تبدیل PDF با موفقیت انجام شد."})
    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        manager.task_type = None

async def _bg_run_translate(use_api: bool):

    try:
        store = StructuredStore(OUTPUT_DIR)
        pages = store.list_pages()
        if not pages:
            await manager.broadcast({"type": "error", "message": "هیچ داده ساختاریافته‌ای پیدا نشد. ابتدا OCR را اجرا کنید."})
            return

        assert_source_matches(load_pages(store), OCR_FULL_FILE)
        checkpoint_file = OUTPUT_DIR / "checkpoint_agent.json"
        agent = BookBuilderAgent(store, OUTPUT_DIR, checkpoint_file)
        
        # اجرای ایجنت در ترد جداگانه
        import queue, threading
        q = queue.Queue()
        
        def progress_cb(page, total, msg):
            q.put({"type": "progress", "page": page, "total": total, "message": msg, "percent": round(page/total*100, 1) if total > 0 else 0})
            
        def run_agent():
            try:
                res = agent.run(progress_callback=progress_cb, use_api=use_api, cancelled=lambda: manager.cancel_requested)
                # کپی کردن خروجی به فایل ترجمه اصلی برای سازگاری با UIهای قبلی
                atomic_text(TRANSLATION_FULL_FILE, res.read_text(encoding='utf-8'))
                q.put({"type": "done", "output": str(TRANSLATION_FULL_FILE)})
            except Exception as e:
                q.put({"type": "error", "message": str(e)})
            finally:
                q.put(None)

        threading.Thread(target=run_agent).start()
        
        while True:
            try:
                ev = await asyncio.to_thread(q.get, True, 1.0)
                if ev is None: break
                await manager.broadcast(ev)
            except queue.Empty:
                continue

    except Exception as e:
        await manager.broadcast({"type": "error", "message": str(e)})
    finally:
        manager.is_running = False
        manager.task_type = None
        
# =========================================================
# SSE Endpoints
# =========================================================
async def _sse_generator():
    q = asyncio.Queue()
    manager.listeners.add(q)
    job_id = manager.job_id
    try:
        if manager.state: yield sse_event(manager.state)
        for chunk in manager.history: yield sse_event({"type": "chunk", "text": chunk})
        if not manager.is_running: return

        while job_id == manager.job_id and (manager.is_running or not q.empty()):
            try:
                ev = await asyncio.wait_for(q.get(), timeout=2.0)
                if job_id != manager.job_id:
                    return
                yield sse_event(ev)
                if ev.get("type") in ("done", "error"):
                    return
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
    finally:
        manager.listeners.discard(q)

@app.get("/api/ocr/stream")
async def api_ocr_stream():
    if manager.is_running and manager.task_type != "ocr":
        raise HTTPException(409, "یک عملیات دیگر در حال اجراست.")
    if not manager.is_running:
        manager.start("ocr", _bg_run_ocr())
    
    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.get("/api/translate/stream")
async def api_translate_stream(engine: str = "ollama"):
    if manager.is_running and manager.task_type != "translate":
        raise HTTPException(409, "یک عملیات دیگر در حال اجراست.")
    use_api = engine == "deepseek"
    if engine not in ("ollama", "deepseek"):
        raise HTTPException(400, "موتور نامعتبر است.")
    if use_api and not _deepseek_configured():
        raise HTTPException(403, "حالت ابری غیرفعال است یا کلید تنظیم نشده است.")

    if not manager.is_running:
        if not use_api and not core.check_ollama():
            async def err():
                yield sse_event({"type": "error", "message": "Ollama در دسترس نیست."})
            return StreamingResponse(err(), media_type="text/event-stream")
        manager.start("translate", _bg_run_translate(use_api))

    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.post("/api/task/stop")
async def api_task_stop():
    if manager.is_running:
        manager.cancel_requested = True
        return {"ok": True, "message": "درخواست توقف ارسال شد"}
    return {"ok": False, "message": "عملیاتی در حال اجرا نیست"}
    
@app.post("/api/upload-pdf")
async def api_upload_pdf(file: UploadFile = File(...)):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    raw_name = Path(file.filename or '').name
    if not raw_name.lower().endswith(".pdf"):
        raise HTTPException(400, "فقط فایل‌های PDF مجاز هستند.")
        
    safe = safe_filename(raw_name)
    dest = INPUT_DIR / safe
    
    content = await file.read(50 * 1024 * 1024 + 1)
    if len(content) > 50 * 1024 * 1024: # 50MB limit
        raise HTTPException(400, "حجم فایل PDF نباید بیشتر از 50 مگابایت باشد.")
        
    if not content.startswith(b'%PDF-'):
        raise HTTPException(400, "محتوای PDF نامعتبر است.")
    try:
        with dest.open('xb') as stream:
            stream.write(content)
    except FileExistsError:
        raise HTTPException(409, "فایل با این نام موجود است.")
    return {"ok": True, "filename": safe}

@app.get("/api/convert-pdf/stream")
async def api_convert_pdf_stream():
    if manager.is_running and manager.task_type != "pdf_convert":
        raise HTTPException(409, "یک عملیات دیگر در حال اجراست.")
    if not manager.is_running:
        manager.start("pdf_convert", _bg_run_pdf_convert())
    return StreamingResponse(_sse_generator(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

# =========================================================
# Health & Pages
# =========================================================
@app.get("/api/health")
async def api_health():
    checkpoint = None
    try:
        saved = json.loads((OUTPUT_DIR / "checkpoint_agent.json").read_text(encoding="utf-8"))
        numbers = StructuredStore(OUTPUT_DIR).list_pages()
        last = saved.get("last_page")
        if type(last) is int and last in numbers:
            checkpoint = {"completed": numbers.index(last) + 1, "total": len(numbers), "last_page": last}
    except (OSError, ValueError, AttributeError):
        pass

    return {
        "ollama": await asyncio.to_thread(core.check_ollama),
        "images": len(_list_images()),
        "ocr_pages": _count_pages(OCR_FULL_FILE),
        "translated_pages": _count_pages(TRANSLATION_FULL_FILE),
        "checkpoint": checkpoint,
        "running": manager.is_running,
        "cancel_requested": manager.cancel_requested if manager.is_running else False,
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
        "cloud_enabled": CLOUD_ENABLED,
        "workspace_id": WORKSPACE_ID, "ocr_download": OCR_FULL_FILE.name,
        "translation_download": TRANSLATION_FULL_FILE.name,
    })

@app.get("/diagnostics", response_class=HTMLResponse)
async def diagnostics_page(request: Request):
    return templates.TemplateResponse(request=request, name="diagnostics.html", context={
        "project_name": PROJECT_NAME, "version": VERSION,
    })

@app.get("/api/diagnostics")
async def api_diagnostics():
    inventory = await asyncio.to_thread(query_inventory)
    return {**inventory, "system": system_info(WORKSPACE_DIR),
            "configured": model_readiness(inventory["models"],
                {"ocr": OCR_MODEL, "translate": TRANSLATE_MODEL, "backup": BACKUP_MODEL},
                inventory["reachable"]),
            "cloud_enabled": CLOUD_ENABLED, "running": manager.is_running}

@app.get("/review", response_class=HTMLResponse)
async def review_page(request: Request):
    return templates.TemplateResponse(request=request, name="review.html", context={
        "project_name": PROJECT_NAME, "version": VERSION,
    })

@app.get("/api/review")
async def api_review():
    store = StructuredStore(OUTPUT_DIR)
    return review_report(load_pages(store), load_glossary(GLOSSARY_PATH),
                         SOURCE_LANGUAGE, TARGET_LANGUAGE, store.assets_dir)

@app.patch("/api/review/{n}/{order}")
async def api_save_review(n: int, order: int, payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    store = StructuredStore(OUTPUT_DIR)
    try:
        pages = load_pages(store)
        if n not in pages:
            raise HTTPException(404, "صفحه پیدا نشد")
        assert_source_matches(pages, OCR_FULL_FILE)
        updated = update_review(pages[n], order, payload.get("revision"), payload.get("translation"),
                                payload.get("approved"), SOURCE_LANGUAGE, TARGET_LANGUAGE)
        if updated != pages[n]:
            commit_source_changes(store, pages, {n: updated}, OCR_FULL_FILE, source_obsolete())
        return {"ok": True}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

async def _bg_retry_block(n, order, revision):
    try:
        store = StructuredStore(OUTPUT_DIR)
        pages = load_pages(store)
        if n not in pages:
            raise ValueError("Page not found")
        assert_source_matches(pages, OCR_FULL_FILE)
        page = pages[n].model_copy(deep=True)
        el = find_block(page, order)
        check_revision(el, revision, SOURCE_LANGUAGE, TARGET_LANGUAGE)
        context = previous_context(pages, n, order, core.extract_last_paragraph)
        result = await asyncio.to_thread(core.translate_page_result, el.content, context,
                                         use_api=False, bypass_cache=True,
                                         cancelled=lambda: manager.cancel_requested)
        if manager.cancel_requested:
            raise RuntimeError("ترجمه مجدد متوقف شد.")
        if not result.ok:
            raise RuntimeError("ترجمه مجدد ناموفق بود؛ نسخه قبلی حفظ شد.")
        el.translated = result.text
        el.translation_provider = result.provider
        el.translation_model = result.model
        el.translation_source_language = SOURCE_LANGUAGE
        el.translation_target_language = TARGET_LANGUAGE
        el.status = "translated"
        el.reviewed = False
        commit_source_changes(store, pages, {n: page}, OCR_FULL_FILE, source_obsolete())
        await manager.broadcast({"type": "done", "output": "ترجمه مجدد ذخیره شد."})
    except Exception as exc:
        await manager.broadcast({"type": "error", "message": str(exc)})
    finally:
        manager.is_running = False
        manager.task_type = None

@app.post("/api/review/{n}/{order}/retry")
async def api_retry_review(n: int, order: int, payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    manager.start("review_retry", _bg_retry_block(n, order, payload.get("revision")))
    task = manager.task
    await asyncio.shield(task)
    if manager.state.get("type") != "done":
        raise HTTPException(409, manager.state.get("message", "ترجمه مجدد ناموفق بود."))
    return {"ok": True}

@app.get("/api/review/draft")
async def api_review_draft():
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    store = StructuredStore(OUTPUT_DIR)
    try:
        pages = load_pages(store)
        assert_source_matches(pages, OCR_FULL_FILE)
        content = render_reviewed_draft(pages, SOURCE_LANGUAGE, TARGET_LANGUAGE)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return PlainTextResponse(content, media_type="text/markdown; charset=utf-8",
                             headers={"Content-Disposition": 'attachment; filename="translation-draft.md"'})

@app.get("/glossary", response_class=HTMLResponse)
async def glossary_page(request: Request):
    return templates.TemplateResponse(request=request, name="glossary.html", context={
        "project_name": PROJECT_NAME, "version": VERSION,
    })

@app.get("/api/glossary")
async def api_glossary():
    return {"entries": load_glossary(GLOSSARY_PATH), "cache_count": TranslationMemory(MEMORY_PATH).count()}

@app.put("/api/glossary")
async def api_save_glossary(payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    try:
        entries = save_glossary(GLOSSARY_PATH, payload.get("entries"))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"entries": entries}

@app.post("/api/memory/clear")
async def api_clear_memory():
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    TranslationMemory(MEMORY_PATH).clear()
    return {"ok": True}

@app.get("/api/task/stream")
async def api_current_task_stream():
    return StreamingResponse(_sse_generator(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

@app.get("/projects", response_class=HTMLResponse)
async def projects_page(request: Request):
    return templates.TemplateResponse(request=request, name="projects.html", context={
        "project_name": PROJECT_NAME, "version": VERSION,
        "projects": list_projects(PROJECT_ROOT, WORKSPACE_ID), "active": WORKSPACE_ID,
    })

@app.get("/api/projects")
async def api_projects():
    return {"active": WORKSPACE_ID, "projects": list_projects(PROJECT_ROOT, WORKSPACE_ID)}

@app.post("/api/projects", status_code=201)
async def api_create_project(payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    try:
        project_id = payload.get("id")
        create_project(PROJECT_ROOT, project_id, payload.get("title"),
                       payload.get("source_language", "English"), payload.get("target_language", "Persian"))
    except FileExistsError:
        raise HTTPException(409, "این پروژه از قبل وجود دارد.")
    except (ValueError, TypeError):
        raise HTTPException(400, "مشخصات پروژه نامعتبر است.")
    return {"id": project_id, "message": "پروژه ساخته شد. برای باز کردن آن از انتخاب‌گر اجرا استفاده کنید."}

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
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    try:
        for field in ("ocr_model", "translate_model", "backup_model"):
            if field in payload:
                require_local_model(payload[field])
        save_settings(SETTINGS_PATH, payload)
    except (ValueError, TypeError):
        raise HTTPException(400, "تنظیمات نامعتبر است.")
    _reload_config_modules()
    return {"ok": True, "message": "تنظیمات ذخیره و بارگذاری شد."}

@app.get("/api/config/raw")
@app.post("/api/config/raw")
async def api_config_raw_disabled():
    raise HTTPException(410, "ویرایش خام Python غیرفعال است.")

@app.get("/api/images")
async def api_images():
    return [{"name": p.name, "size": p.stat().st_size} for p in _list_images()]

MAX_UPLOAD_BYTES = 20 * 1024 * 1024

@app.post("/api/upload")
async def api_upload(files: list[UploadFile] = File(...)):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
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
        content = await f.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            rejected.append(f"{raw_name} (بیش از ۲۰ مگابایت)")
            continue
        try:
            from PIL import Image
            with Image.open(io.BytesIO(content)) as image:
                image.verify()
            with (INPUT_DIR / safe).open("xb") as stream:
                stream.write(content)
        except (OSError, ValueError, Image.DecompressionBombError):
            rejected.append(f"{raw_name} (فایل نامعتبر یا نام تکراری)")
            continue
        saved.append(safe)
    return {"saved": saved, "rejected": rejected}

@app.post("/api/fix-math")
async def api_fix_math(payload: dict = None):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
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
                if key == "ocr":
                    save_source_markdown(fixed)
                else:
                    atomic_text(path, fixed)
                results.append({"target": key, "status": "fixed", "file": path.name})
            else:
                results.append({"target": key, "status": "unchanged", "file": path.name})
        except Exception as exc:
            results.append({"target": key, "status": "error", "message": str(exc)})
    return {"results": results}

def source_obsolete():
    return [TRANSLATION_FULL_FILE, BILINGUAL_MARKDOWN_FILE,
            OUTPUT_DIR / "final_book.md", OUTPUT_DIR / "checkpoint_agent.json",
            CHECKPOINT_TRANSLATE_FILE]

def save_source_markdown(content):
    store = StructuredStore(OUTPUT_DIR)
    pages = load_pages(store)
    if not pages:
        atomic_text(OCR_FULL_FILE, content)
        return
    changed = markdown_changes(pages, content)
    if changed:
        commit_source_changes(store, pages, changed, OCR_FULL_FILE, source_obsolete())
    else:
        atomic_text(OCR_FULL_FILE, render_source(pages))

@app.get("/api/ocr-file")
async def api_get_ocr_file():
    if not OCR_FULL_FILE.exists(): return {"content": "", "empty_pages": []}
    content = OCR_FULL_FILE.read_text(encoding="utf-8")
    return {"content": content, "empty_pages": _find_empty_pages(content)}

@app.post("/api/ocr-file")
async def api_save_ocr_file(payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    content = payload.get("content")
    if not isinstance(content, str):
        raise HTTPException(400, "متن نامعتبر است.")
    try:
        save_source_markdown(content)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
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
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    CHECKPOINT_TRANSLATE_FILE.unlink(missing_ok=True)
    (OUTPUT_DIR / "checkpoint_agent.json").unlink(missing_ok=True)
    return {"ok": True}

async def _bg_test_model(engine, model, text):
    try:
        started = time.perf_counter()
        prompt = core.build_translation_prompt(text)
        if engine == "deepseek":
            result = await asyncio.to_thread(core.call_deepseek_api, prompt)
        else:
            result = await asyncio.to_thread(core.call_ollama, model, prompt)
        if manager.cancel_requested:
            raise RuntimeError("آزمون مدل متوقف شد.")
        if not isinstance(result, str) or not result.strip() or result.strip() == FAILED_TRANSLATION:
            raise RuntimeError("مدل پاسخ کامل و قابل استفاده نداد. وضعیت Ollama و مدل انتخابی را بررسی کنید.")
        await manager.broadcast({"type": "done", "output": "آزمون مدل موفق بود.",
                                 "result": result, "elapsed_seconds": round(time.perf_counter()-started, 2)})
    except Exception as exc:
        await manager.broadcast({"type": "error", "message": str(exc)})
    finally:
        manager.is_running = False
        manager.task_type = None

@app.post("/api/test-model")
async def api_test_model(payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات دیگر در حال اجراست.")
    engine = payload.get("engine", "ollama")
    role = payload.get("model", "translate")
    text = payload.get("text", "The derivative of a function describes its rate of change.")
    if engine not in ("ollama", "deepseek") or role not in ("translate", "backup"):
        raise HTTPException(400, "موتور یا مدل نامعتبر است.")
    if not isinstance(text, str) or not text.strip() or len(text) > 1800:
        raise HTTPException(400, "متن آزمون باید بین ۱ تا ۱۸۰۰ کاراکتر باشد.")
    if engine == "deepseek" and not _deepseek_configured():
        raise HTTPException(403, "حالت ابری غیرفعال است یا کلید تنظیم نشده است")
    manager.start("model_test", _bg_test_model(engine, TRANSLATE_MODEL if role == "translate" else BACKUP_MODEL, text))
    await asyncio.shield(manager.task)
    result = manager.state
    if result.get("type") != "done":
        raise HTTPException(502, result.get("message", "آزمون مدل ناموفق بود."))
    return {"result": result["result"], "elapsed_seconds": result["elapsed_seconds"]}

# =========================================================
# Grounding (Structured Extraction) Endpoints
# =========================================================

@app.get("/structured-editor", response_class=HTMLResponse)
async def structured_editor_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="ocr_editor.html",
        context={"project_name": PROJECT_NAME, "version": VERSION},
    )

@app.get("/api/grounding/stream")
async def api_grounding_stream():
    return await api_ocr_stream()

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
    raise HTTPException(410, "Use the source block editor; full page replacement is disabled.")

@app.patch("/api/structured/page/{n}/source")
async def api_edit_source_blocks(n: int, payload: dict):
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    store = StructuredStore(OUTPUT_DIR)
    try:
        pages = load_pages(store)
        if n not in pages:
            raise HTTPException(404, "صفحه پیدا نشد")
        assert_source_matches(pages, OCR_FULL_FILE)
        page = block_changes(pages[n], payload.get("changes"))
        if page != pages[n]:
            commit_source_changes(store, pages, {n: page}, OCR_FULL_FILE, source_obsolete())
        return {"ok": True}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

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
    return await api_translate_stream(engine="ollama")

@app.get("/api/export/{fmt}")
async def api_export(fmt: str, require_review: bool = False, paper: str = "a4", margin_mm: int = 18, font_size: int = 12):
    from book_agent.exporter import prepare_book, render_book, EXPORT_TYPES
    from book_agent.pdf_export import pdf_options
    if fmt not in EXPORT_TYPES:
        raise HTTPException(400, "فرمت خروجی نامعتبر است.")
    if manager.is_running:
        raise HTTPException(409, "یک عملیات در حال اجراست.")
    store = StructuredStore(OUTPUT_DIR)
    try:
        pages = load_pages(store)
        assert_source_matches(pages, OCR_FULL_FILE)
        if fmt == "pdf":
            pdf_options(paper, margin_mm, font_size)
        snapshot = prepare_book(pages, store.assets_dir, SOURCE_LANGUAGE, TARGET_LANGUAGE, require_review)
        title, language = BOOK_TITLE, TARGET_LANGUAGE
        data = await asyncio.to_thread(render_book, fmt, title, language, snapshot,
                                       paper=paper, margin_mm=margin_mm, font_size=font_size)
    except (ValueError, OSError) as exc:
        raise HTTPException(409, str(exc)) from exc
    return Response(content=data, media_type=EXPORT_TYPES[fmt],
                    headers={"Content-Disposition": f'attachment; filename="translated-book.{fmt}"'})

@app.get("/book-builder", response_class=HTMLResponse)
async def book_builder_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="book_builder.html",
        context={"project_name": PROJECT_NAME, "version": VERSION},
    )