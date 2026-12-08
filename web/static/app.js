// Fork modification 2026-12-08; GPL-3.0.
/* =========================================================
   Book Translator AI — Web UI helpers (Unified Version)
   ========================================================= */

// -------- Theme --------
(function initTheme() {
  const saved = localStorage.getItem("theme");
  if (saved === "dark") document.documentElement.setAttribute("data-theme", "dark");
  const btn = document.getElementById("theme-toggle");
  if (btn) {
    btn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      const next = cur === "dark" ? "light" : "dark";
      if (next === "dark") document.documentElement.setAttribute("data-theme", "dark");
      else document.documentElement.removeAttribute("data-theme");
      localStorage.setItem("theme", next);
      btn.textContent = next === "dark" ? "☀️" : "🌙";
    });
    if (saved === "dark") btn.textContent = "☀️";
  }
})();

// -------- Nav active --------
(function initNav() {
  const page = document.body.dataset.page;
  document.querySelectorAll(".nav-link").forEach((el) => {
    if (el.dataset.nav === page) el.classList.add("active");
  });
})();

// -------- Toast --------
function toast(message, kind = "ok", duration = 3500) {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `toast toast-${kind}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), duration);
}
window.toast = toast;

// -------- Global State for Tasks --------
let currentES = null;
let startOperation = null; 

// -------- Health polling --------
async function fetchHealth() {
  try {
    const r = await fetch("/api/health");
    if (!r.ok) throw new Error();
    return await r.json();
  } catch { return null; }
}

function updateHealthPill(data) {
  const pill = document.getElementById("ollama-status");
  if (!pill) return;
  if (!data) { pill.className = "status-pill status-unknown"; pill.querySelector(".label").textContent = "نامشخص"; return; }
  if (data.ollama) {
    pill.className = "status-pill status-ok";
    pill.querySelector(".label").textContent = "Ollama فعال";
  } else {
    pill.className = "status-pill status-bad";
    pill.querySelector(".label").textContent = "Ollama خاموش";
  }
}

async function refreshHealthUI() {
  const data = await fetchHealth();
  updateHealthPill(data);
  if (!data) return;

  const sImg = document.getElementById("stat-images");
  if (sImg) sImg.textContent = data.images;
  const sOcr = document.getElementById("stat-ocr");
  if (sOcr) sOcr.textContent = data.ocr_pages;
  const sTr = document.getElementById("stat-trans");
  if (sTr) sTr.textContent = data.translated_pages;
  
  for (const id of ["btn-ocr","btn-translate","btn-reset-checkpoint","btn-select-pdf"]) {
    const el = document.getElementById(id); if (el) el.disabled = data.running || !!currentES;
  }
  const stop = document.getElementById("btn-stop");
  if (stop && data.running) { stop.classList.remove("hidden"); stop.disabled = data.cancel_requested; }
  // اتصال مجدد خودکار به تسک در حال اجرا
  if (data.running && data.task_type !== "model_test" && !currentES && document.body.dataset.page === "index" && typeof startOperation === "function") {
      const url = "/api/task/stream";
      startOperation(url);
      const progMsg = document.getElementById("progress-message");
      if (progMsg) progMsg.textContent = "در حال اتصال به عملیات در حال اجرا...";
  }
  
  const cpEl = document.getElementById("checkpoint-info");
  if (cpEl) {
    if (data.checkpoint && typeof data.checkpoint.completed === "number") {
      const done = data.checkpoint.completed;
      const total = data.checkpoint.total;
      cpEl.classList.remove("hidden");
      cpEl.innerHTML = `⚠️ ترجمه ناتمام — ${done} از ${total} صفحه انجام شده. <strong>ترجمه را ادامه دهید</strong> یا <button id="cp-reset-inline" class="btn btn-secondary" style="padding:2px 8px;font-size:12px;">ریست</button>`;
      const btn = document.getElementById("cp-reset-inline");
      if (btn) { btn.disabled = data.running; btn.addEventListener("click", resetCheckpoint); }
    } else {
      cpEl.classList.add("hidden");
    }
  }
}

setInterval(refreshHealthUI, 5000);

async function resetCheckpoint() {
  if (!confirm("Checkpoint پاک شود؟ ترجمه از ابتدا شروع می‌شود.")) return;
  try {
    const response = await fetch("/api/checkpoint/reset", { method: "POST" });
    if (!response.ok) throw new Error("پاک‌کردن چک‌پوینت ناموفق بود.");
    toast("Checkpoint پاک شد", "ok");
    refreshHealthUI();
  } catch (error) { toast(error.message,"error"); }
}

// -------- Math fix (shared) --------
async function fixMathFiles(targets, options = {}) {
  try {
    const r = await fetch("/api/fix-math", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ targets }),
    });
    if (!r.ok) throw new Error((await r.json()).detail || "خطا");
    const data = await r.json();
    const fixed = data.results.filter((x) => x.status === "fixed");
    const unchanged = data.results.filter((x) => x.status === "unchanged");
    
    if (fixed.length) toast(`✅ ${fixed.length} فایل اصلاح شد`, "ok", 5000);
    if (unchanged.length) toast(`⏭️ بدون تغییر`, "ok", 4000);
    if (options.onDone) options.onDone(data);
    return data;
  } catch (e) {
    toast(`خطا: ${e.message || e}`, "error");
    return null;
  }
}
window.fixMathFiles = fixMathFiles;


/* =========================================================
   Dashboard page (index)
   ========================================================= */
if (document.body.dataset.page === "index") {
  refreshHealthUI();

  const dz = document.getElementById("dropzone");
  const fileInput = document.getElementById("file-input");
  const uploadResult = document.getElementById("upload-result");

  if (dz) {
    dz.addEventListener("click", () => fileInput.click());
    dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("dragover"); });
    dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
    dz.addEventListener("drop", (e) => {
      e.preventDefault(); dz.classList.remove("dragover");
      if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
    });
    fileInput.addEventListener("change", () => {
      if (fileInput.files.length) uploadFiles(fileInput.files);
    });
  }

  async function uploadFiles(files) {
    const fd = new FormData();
    for (const f of files) fd.append("files", f);
    uploadResult.innerHTML = '<span class="muted">در حال آپلود...</span>';
    try {
      const r = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "آپلود ناموفق");
      let html = "";
      if (data.saved.length) html += `<div class="badge badge-ok">✅ ${data.saved.length} فایل ذخیره شد</div>`;
      if (data.rejected.length) html += `<div class="badge badge-warn" style="margin-top:6px;">⚠️ رد شد: ${data.rejected.length} فایل</div>`;
      uploadResult.innerHTML = html;
      toast(`${data.saved.length} فایل آپلود شد`, "ok");
      refreshHealthUI();
    } catch (e) {
      uploadResult.textContent = `خطا: ${e.message || e}`;
      toast("آپلود ناموفق", "error");
    }
  }
    // --- PDF Conversion Logic ---
  const pdfInput = document.getElementById("pdf-input");
  const btnSelectPdf = document.getElementById("btn-select-pdf");
  const btnStartPdf = document.getElementById("btn-start-pdf");
  const pdfFileInfo = document.getElementById("pdf-file-info");

  if (btnSelectPdf) {
    btnSelectPdf.addEventListener("click", () => pdfInput.click());
  }

  if (pdfInput) {
    pdfInput.addEventListener("change", () => {
      if (pdfInput.files.length) {
        pdfFileInfo.textContent = `فایل انتخاب شده: ${pdfInput.files[0].name} (${(pdfInput.files[0].size / 1024 / 1024).toFixed(2)} MB)`;
        btnStartPdf.classList.remove("hidden");
      } else {
        pdfFileInfo.textContent = "";
        btnStartPdf.classList.add("hidden");
      }
    });
  }

  if (btnStartPdf) {
    btnStartPdf.addEventListener("click", async () => {
      if (!pdfInput.files.length) return;
      
      btnStartPdf.disabled = true;
      btnStartPdf.textContent = "در حال آپلود...";
      
      const fd = new FormData();
      fd.append("file", pdfInput.files[0]);
      
      try {
        // 1. Upload the PDF
        const uploadRes = await fetch("/api/upload-pdf", { method: "POST", body: fd });
        if (!uploadRes.ok) {
            const err = await uploadRes.json();
            throw new Error(err.detail || "خطا در آپلود فایل");
        }
        
        // 2. Start the conversion stream
        btnStartPdf.textContent = "در حال تبدیل...";
        startOperation("/api/convert-pdf/stream");
        
        // Reset input
        pdfInput.value = "";
        pdfFileInfo.textContent = "";
        btnStartPdf.classList.add("hidden");
        
      } catch (e) {
        toast(e.message, "error");
        btnStartPdf.disabled = false;
        btnStartPdf.textContent = "▶️ شروع تبدیل";
      }
    });
  }

  const btnOcr = document.getElementById("btn-ocr");
  const btnTranslate = document.getElementById("btn-translate");
  const btnStop = document.getElementById("btn-stop");
  const btnTest = document.getElementById("btn-test-model");
  const btnReset = document.getElementById("btn-reset-checkpoint");
  const progWrap = document.getElementById("progress-wrap");
  const progBar = document.getElementById("progress-bar");
  const progMsg = document.getElementById("progress-message");
  const progPct = document.getElementById("progress-percent");
  const liveLog = document.getElementById("live-log");

  // سیستم بافر برای جلوگیری از هنگ کردن مرورگر
  let logBuffer = "";
  let logUpdateTimer = null;

  function appendToLog(text) {
      logBuffer += text;
      if (!logUpdateTimer) {
          logUpdateTimer = setTimeout(() => {
              if (liveLog) {
                  liveLog.textContent += logBuffer;
                  if (liveLog.textContent.length > 50000) {
                      liveLog.textContent = liveLog.textContent.slice(-40000);
                  }
                  liveLog.scrollTop = liveLog.scrollHeight;
              }
              logBuffer = "";
              logUpdateTimer = null;
          }, 200); 
      }
  }

  function flushLog() {
      if (logUpdateTimer) {
          clearTimeout(logUpdateTimer);
          if (liveLog) {
              liveLog.textContent += logBuffer;
              liveLog.scrollTop = liveLog.scrollHeight;
          }
          logBuffer = "";
          logUpdateTimer = null;
      }
  }

  startOperation = function(url) {
    if (currentES) { currentES.close(); currentES = null; }
    progWrap.classList.remove("hidden");
    progBar.style.width = "0%";
    progMsg.textContent = "شروع...";
    progPct.textContent = "0%";
    liveLog.textContent = "";
    logBuffer = ""; if(logUpdateTimer) clearTimeout(logUpdateTimer); logUpdateTimer = null;
    
    btnOcr.disabled = true; btnTranslate.disabled = true; btnStop.classList.remove("hidden");

    currentES = new EventSource(url);
    currentES.onmessage = (e) => {
      let data;
      try { data = JSON.parse(e.data); } catch { return; }
      handleEvent(data);
    };
    currentES.onerror = () => {
      currentES?.close();
      currentES = null;
      progMsg.textContent = "ارتباط با جریان عملیات قطع شد؛ وضعیت را دوباره بررسی کنید.";
      toast("ارتباط با جریان عملیات قطع شد.", "error");
      finishOperation();
    };
  };

  function handleEvent(data) {
    if (data.type === "progress") {
      const percent = Math.max(0, Math.min(100, Number(data.percent) || 0));
      progMsg.textContent = `${data.message} — ${data.page}/${data.total}`;
      progPct.textContent = `${percent}%`;
      progBar.style.width = `${percent}%`;
    } else if (data.type === "chunk") {
      appendToLog(data.text);
    } else if (data.type === "done") {
      flushLog();
      progMsg.textContent = `✅ تمام شد — ${data.output}`;
      progBar.style.width = "100%";
      progPct.textContent = "100%";
      toast("عملیات با موفقیت انجام شد", "ok");
      currentES?.close();
      currentES = null;
      finishOperation();
      refreshHealthUI();
    } else if (data.type === "error") {
      flushLog();
      toast(data.message || "خطا", "error");
      progMsg.textContent = "❌ " + (data.message || "خطا");
      currentES?.close();
      currentES = null;
      finishOperation();
    }
  }

  function finishOperation() {
    btnOcr.disabled = false;
    btnTranslate.disabled = false;
    btnStop.classList.add("hidden");
    btnStop.disabled = false;
    if (btnStartPdf) { btnStartPdf.disabled = false; btnStartPdf.textContent = "▶️ شروع تبدیل"; }
    refreshHealthUI();
  }

  if (btnOcr) btnOcr.addEventListener("click", () => startOperation("/api/ocr/stream"));

  if (btnTranslate) btnTranslate.addEventListener("click", () => {
    const engine = document.querySelector('input[name="engine"]:checked')?.value || "ollama";
    startOperation(`/api/translate/stream?engine=${engine}`);
  });

  if (btnStop) btnStop.addEventListener("click", async () => {
    if (!confirm("آیا از توقف عملیات مطمئن هستید؟")) return;
    btnStop.disabled = true;
    try {
      const response = await fetch("/api/task/stop", { method: "POST" });
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.message || "توقف ناموفق بود.");
      progMsg.textContent = "درخواست توقف ثبت شد؛ پردازش جاری باید به نقطه امن برسد.";
      toast(result.message,"ok");
    } catch (e) { toast(e.message,"error"); btnStop.disabled = false; }
  });

  if (btnReset) btnReset.addEventListener("click", resetCheckpoint);

  if (btnTest) btnTest.addEventListener("click", async () => {
    const engine = document.querySelector('input[name="engine"]:checked')?.value || "ollama";
    btnTest.disabled = true; btnTest.textContent = "در حال تست...";
    try {
      const r = await fetch("/api/test-model", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ engine, model: "translate" }) });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "خطا");
      toast(`پاسخ در ${data.elapsed_seconds} ثانیه — ${data.result.slice(0, 60)}…`, "ok", 6000);
    } catch (e) { toast(`تست ناموفق: ${e}`, "error"); } finally { btnTest.disabled = false; btnTest.textContent = "🧪 تست مدل"; }
  });
}


/* =========================================================
   OCR Editor page (Unified Text & Visual Tabs)
   ========================================================= */
if (document.body.dataset.page === "ocr") {
  // تب‌ها
  const tabText = document.getElementById("tab-text");
  const tabVisual = document.getElementById("tab-visual");
  const viewText = document.getElementById("view-text");
  const viewVisual = document.getElementById("view-visual");

  // بخش متنی
  const ta = document.getElementById("ocr-textarea");
  const preview = document.getElementById("ocr-preview");
  const warnBox = document.getElementById("empty-warning");
  let renderTimer = null;

  // بخش بصری (BBox)
  let currentPages = [];
  let currentPageIndex = 0;
  let currentPageData = null;
  const mainImage = document.getElementById("main-image");
  const bboxOverlay = document.getElementById("bbox-overlay");
  const elementsList = document.getElementById("elements-list");
  const vPrev = document.getElementById("v-prev");
  const vNext = document.getElementById("v-next");
  const vPageNum = document.getElementById("v-page-num");

  // سوییچ تب‌ها
  tabText.addEventListener("click", () => {
    if (hasBlockEdits() && !confirm("تغییرات ذخیره نشده کنار گذاشته شوند؟")) return;
    tabText.className = "btn btn-primary"; tabVisual.className = "btn btn-secondary";
    viewText.classList.remove("hidden"); viewVisual.classList.add("hidden");
  });

  tabVisual.addEventListener("click", () => {
    tabText.className = "btn btn-secondary"; tabVisual.className = "btn btn-primary";
    viewText.classList.add("hidden"); viewVisual.classList.remove("hidden");
    loadVisualPages();
  });

  function schedulePreview() {
    if (renderTimer) clearTimeout(renderTimer);
    renderTimer = setTimeout(() => {
      if (window.renderMarkdownPreview && preview) {
        if (ta.value.length > 1000000) {
            preview.innerHTML = "<p style='color:#d97706;text-align:center;padding:20px;'>متن بسیار طولانی است. پیش‌نمایش غیرفعال شد.</p>";
            return;
        }
        window.renderMarkdownPreview(ta.value, preview);
      }
    }, 500);
  }

  async function loadFile() {
    ta.value = "در حال بارگذاری...";
    try {
      const r = await fetch("/api/ocr-file");
      const data = await r.json();
      ta.value = data.content || "";
      schedulePreview();
      if (data.empty_pages.length) {
        warnBox.classList.remove("hidden");
        warnBox.textContent = `⚠️ صفحات خالی: ${data.empty_pages.join("، ")}`;
      } else {
        warnBox.classList.add("hidden");
      }
    } catch (e) { ta.value = ""; toast("خطا در بارگذاری", "error"); }
  }

  document.getElementById("btn-reload").addEventListener("click", loadFile);
  document.getElementById("btn-save").addEventListener("click", async () => {
    try {
      const r = await fetch("/api/ocr-file", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content: ta.value }) });
      if (!r.ok) throw new Error((await r.json()).detail || "ذخیره ناموفق");
      await loadFile();
      toast("فایل متنی ذخیره شد", "ok");
    } catch (e) { toast(e.message || "ذخیره ناموفق", "error"); }
  });

  document.getElementById("btn-fix-math").addEventListener("click", async () => {
    if (!confirm("فایل OCR برای استانداردسازی فرمول‌ها اصلاح شود؟")) return;
    await fixMathFiles(["ocr"], { onDone: loadFile });
  });

  ta.addEventListener("input", schedulePreview);

  // --- لاجیک نمایش بصری ---
  async function loadVisualPages() {
    try {
      const r = await fetch("/api/structured/pages");
      currentPages = await r.json();
      if (currentPages.length > 0) {
        currentPageIndex = 0;
        await loadPageData(currentPages[0]);
      } else {
        elementsList.innerHTML = "<p style='text-align:center;color:#888;padding:20px;'>هیچ داده ساختاریافته‌ای وجود ندارد. ابتدا OCR را از داشبورد اجرا کنید.</p>";
        mainImage.src = "";
        bboxOverlay.innerHTML = "";
        vPageNum.textContent = "-";
      }
    } catch (e) { toast("خطا در بارگذاری صفحات بصری", "error"); }
  }

  async function loadPageData(pageNum) {
    try {
      const r = await fetch(`/api/structured/page/${pageNum}`);
      if (!r.ok) throw new Error("صفحه پیدا نشد");
      currentPageData = await r.json();
      vPageNum.textContent = `صفحه ${pageNum}`;
      mainImage.src = `/api/structured/page/${pageNum}/image`;
      
      elementsList.innerHTML = ""; bboxOverlay.innerHTML = "";
      currentPageData.elements.forEach((el, index) => {
        const card = document.createElement("div");
        card.style.cssText = "border: 1px solid var(--border); border-radius: 6px; padding: 10px; margin-bottom: 8px; background: var(--bg-soft);";
        const label = document.createElement("span");
        label.className = "badge badge-ok";
        label.textContent = el.type;
        card.appendChild(label);
        if (["paragraph","heading","list","caption","footnote"].includes(el.type)) {
          const field = document.createElement("textarea");
          field.className = "editor";
          field.style.cssText = "width:100%; min-height:100px; margin-top:8px;";
          field.dir = "auto";
          field.value = el.content || "";
          field.dataset.order = el.order;
          field.dataset.original = el.content || "";
          field.setAttribute("aria-label", "متن عنصر " + el.order);
          card.appendChild(field);
        } else {
          const content = document.createElement("div");
          content.textContent = el.content || "عنصر غیرمتنی";
          card.appendChild(content);
        }
        
        card.addEventListener("mouseenter", () => { const b = document.getElementById(`bbox-${index}`); if(b){ b.style.borderColor="var(--primary)"; b.style.backgroundColor="rgba(37,99,235,0.2)"; }});
        card.addEventListener("mouseleave", () => { const b = document.getElementById(`bbox-${index}`); if(b){ b.style.borderColor="transparent"; b.style.backgroundColor="transparent"; }});
        elementsList.appendChild(card);

        if (el.bbox) {
          const [x1, y1, x2, y2] = el.bbox;
          const box = document.createElement("div");
          box.id = `bbox-${index}`;
          box.style.cssText = `position:absolute; left:${x1*100}%; top:${y1*100}%; width:${(x2-x1)*100}%; height:${(y2-y1)*100}%; border:2px solid transparent; transition:all 0.2s; pointer-events:none; box-sizing:border-box;`;
          bboxOverlay.appendChild(box);
        }
      });

      vPrev.disabled = currentPageIndex === 0;
      vNext.disabled = currentPageIndex === currentPages.length - 1;
    } catch (e) { toast("خطا در لود صفحه", "error"); }
  }

  function hasBlockEdits() {
    return Array.from(elementsList.querySelectorAll("textarea")).some(f => f.value !== f.dataset.original);
  }
  document.getElementById("btn-save-blocks").addEventListener("click", async () => {
    if (!currentPageData) return;
    const button = document.getElementById("btn-save-blocks");
    const pageNumber = currentPageData.page_number;
    const changes = Array.from(elementsList.querySelectorAll("textarea"))
      .filter(f => f.value !== f.dataset.original)
      .map(f => ({order: Number(f.dataset.order), original: f.dataset.original, content: f.value}));
    if (!changes.length) { toast("تغییری وجود ندارد", "ok"); return; }
    button.disabled = true;
    try {
      const r = await fetch(`/api/structured/page/${pageNumber}/source`, {
        method: "PATCH", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({changes})
      });
      if (!r.ok) throw new Error((await r.json()).detail || "ذخیره ناموفق");
      await loadPageData(pageNumber);
      await loadFile();
      toast("اصلاحات در منبع ترجمه ذخیره شد", "ok");
    } catch (e) { toast(e.message || "ذخیره ناموفق", "error"); }
    finally { button.disabled = false; }
  });
  vPrev.addEventListener("click", () => { if(currentPageIndex > 0 && (!hasBlockEdits() || confirm("تغییرات ذخیره نشده کنار گذاشته شوند؟"))) { currentPageIndex--; loadPageData(currentPages[currentPageIndex]); } });
  vNext.addEventListener("click", () => { if(currentPageIndex < currentPages.length - 1 && (!hasBlockEdits() || confirm("تغییرات ذخیره نشده کنار گذاشته شوند؟"))) { currentPageIndex++; loadPageData(currentPages[currentPageIndex]); } });

  // شروع
  loadFile();
}


/* =========================================================
   Translation View page (view)
   ========================================================= */
if (document.body.dataset.page === "view") {
  let pages = [];
  let idx = 0;

  const sel = document.getElementById("page-select");
  const orig = document.getElementById("original-text");
  const trans = document.getElementById("translated-text");
  const prev = document.getElementById("prev-page");
  const next = document.getElementById("next-page");
  const status = document.getElementById("page-status");
  const btnFixTrans = document.getElementById("btn-fix-math-trans");

  function render() {
    if (!pages.length) {
      orig.innerHTML = "—";
      trans.innerHTML = "(فایل ترجمه‌ای موجود نیست)";
      status.textContent = "";
      prev.disabled = next.disabled = true;
      return;
    }
    const p = pages[idx];
    
    if (window.renderMarkdownPreview) {
        window.renderMarkdownPreview(p.original || "—", orig);
        window.renderMarkdownPreview(p.translated || "(ترجمه نشده)", trans);
    } else {
        orig.textContent = p.original || "—";
        trans.textContent = p.translated || "(ترجمه نشده)";
    }
    
    sel.value = idx;
    prev.disabled = idx === 0;
    next.disabled = idx === pages.length - 1;

    if (p.failed) { status.className = "badge badge-fail"; status.textContent = "❌ خطا"; }
    else if (p.empty) { status.className = "badge badge-warn"; status.textContent = "⚠️ خالی"; }
    else if (!p.translated) { status.className = "badge badge-warn"; status.textContent = "مترجم نشده"; }
    else { status.className = "badge badge-ok"; status.textContent = "✅"; }
  }

  async function load() {
    try {
      const r = await fetch("/api/translation");
      pages = await r.json();
      sel.innerHTML = "";
      pages.forEach((p, i) => {
        const opt = document.createElement("option");
        opt.value = i;
        opt.textContent = `صفحه ${p.page}`;
        sel.appendChild(opt);
      });
      idx = 0;
      render();
    } catch (e) { toast("خطا در بارگذاری ترجمه", "error"); }
  }

  sel.addEventListener("change", () => { idx = parseInt(sel.value, 10) || 0; render(); });
  prev.addEventListener("click", () => { if (idx > 0) { idx--; render(); } });
  next.addEventListener("click", () => { if (idx < pages.length - 1) { idx++; render(); } });

  if (btnFixTrans) {
    btnFixTrans.addEventListener("click", async () => {
      if (!confirm("فایل ترجمه برای استانداردسازی فرمول‌ها اصلاح شود؟")) return;
      await fixMathFiles(["translation"], { onDone: load });
    });
  }
  load();
}


/* =========================================================
   Config Editor page (config)
   ========================================================= */
if (document.body.dataset.page === "config") {
  const form = document.getElementById("config-form");
  const warnBox = document.getElementById("config-warning");

  const FIELDS = ["book_title", "book_topic", "source_language", "target_language", "ocr_model", "translate_model", "backup_model"];

  async function loadConfig() {
    try {
      const r = await fetch("/api/config");
      const data = await r.json();
      for (const f of FIELDS) if (form[f]) form[f].value = data[f] || "";
      warnBox.classList.add("hidden");
    } catch (e) { toast("خطا در بارگذاری تنظیمات", "error"); }
  }

  document.getElementById("btn-save-config").addEventListener("click", async () => {
    const payload = {};
    for (const f of FIELDS) payload[f] = form[f].value;

    const btn = document.getElementById("btn-save-config");
    btn.disabled = true;
    try {
      const r = await fetch("/api/config/save", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "خطا");
      toast(data.message, "ok", 5000);
      await loadConfig();
    } catch (e) { toast(`خطا: ${e.message || e}`, "error"); } finally { btn.disabled = false; }
  });

  document.getElementById("btn-reset-form").addEventListener("click", loadConfig);
  loadConfig();
}