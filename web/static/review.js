// Fork modification 2026-12-08; GPL-3.0.
(() => {
  const $ = id => document.getElementById(id);
  const message = $("review-message"), container = $("review-block");
  const names = {
    missing_translation:"ترجمه موجود نیست", numbers_missing_or_changed:"عدد حذف یا تغییر کرده",
    numbers_added_or_changed:"عدد اضافه یا تغییر کرده", math_changed:"فرمول تغییر کرده",
    unusually_short:"ترجمه به‌طور غیرعادی کوتاه است", repeated_lines:"خط تکراری",
    unchanged_text:"متن بدون تغییر مانده", glossary_term_not_found:"معادل واژه‌نامه یافت نشد",
    missing_asset:"فایل تصویری یا جدول موجود نیست", translation_language_unknown_or_changed:"زبان ترجمه نیازمند بررسی است"
  };
  let report = {blocks:[], totals:{}}, index = 0, busy = false, dirty = false;
  function filtered() {
    return report.blocks.filter(b => $("review-filter").value === "all" ||
      ($("review-filter").value === "warnings" ? b.warnings.length : b.editable && !b.reviewed));
  }
  async function request(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) {
      let detail = "عملیات ناموفق";
      try { const data = await response.json(); if (typeof data.detail === "string") detail = data.detail; } catch (_) {}
      throw new Error(detail);
    }
    return response;
  }
  function text(tag, value) { const el = document.createElement(tag); el.textContent = value; return el; }
  function button(label, fn, className = "btn btn-secondary") {
    const el = text("button", label); el.type = "button"; el.className = className; el.addEventListener("click", fn); return el;
  }
  function mayLeave() { return !busy && (!dirty || confirm("تغییرات ذخیره نشده کنار گذاشته شوند؟")); }
  function render() {
    const list = filtered();
    index = Math.max(0, Math.min(index, list.length - 1));
    const b = list[index];
    container.replaceChildren(); dirty = false;
    $("review-page").textContent = list.length ? (index+1) + " / " + list.length : "—";
    $("review-prev").disabled = busy || index === 0;
    $("review-next").disabled = busy || index >= list.length - 1;
    if (!b) { container.append(text("p", "بخشی برای نمایش وجود ندارد.")); return; }
    container.append(text("h3", "صفحه " + b.page + " — بخش " + b.order + " — " + b.type));
    if (b.warnings.length) {
      const ul = document.createElement("ul");
      for (const warning of b.warnings) ul.append(text("li", names[warning] || warning));
      container.append(ul);
    } else container.append(text("p", "هشدار خودکار یافت نشد."));
    if (!b.editable) return;
    container.append(text("p", b.reviewed ? "تأیید انسانی شده" : "در انتظار بازبینی"));
    container.append(text("p", "موتور / مدل: " + (b.provider || "—") + " / " + (b.model || "—")));
    const grid = document.createElement("div"); grid.className = "grid grid-2";
    const source = document.createElement("div"), target = document.createElement("div");
    source.append(text("h4","متن اصلی")); const pre = text("pre",b.source);
    pre.dir = "auto"; pre.style.whiteSpace = "pre-wrap"; source.append(pre);
    target.append(text("h4","ترجمه"));
    const field = document.createElement("textarea"); field.className="editor"; field.dir="auto";
    field.rows=10; field.style.width="100%"; field.value=b.translation || "";
    field.setAttribute("aria-label","متن ترجمه"); field.addEventListener("input",()=>{dirty=true;});
    target.append(field); grid.append(source,target); container.append(grid);
    const actions = document.createElement("div"); actions.className="actions";
    const save = approved => perform(async () => {
      await request("/api/review/"+b.page+"/"+b.order, {method:"PATCH",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({revision:b.revision, translation:field.value, approved})});
    }, "اصلاحات ثبت شد.");
    actions.append(button("ذخیره اصلاحات",()=>save(false)),
      button("ذخیره و تأیید انسانی",()=>save(true),"btn btn-primary"),
      button("ترجمه مجدد محلی",()=> {
        if (!confirm("این بخش با Ollama و بدون حافظه قبلی دوباره ترجمه شود؟")) return;
        perform(async () => {
          await request("/api/review/"+b.page+"/"+b.order+"/retry",{method:"POST",
            headers:{"Content-Type":"application/json"},body:JSON.stringify({revision:b.revision})});
        },"ترجمه مجدد ذخیره شد.",true);
      }));
    container.append(actions);
  }
  async function load() {
    report = await (await request("/api/review")).json();
    const t=report.totals;
    $("review-summary").textContent="بخش متنی: "+t.text_blocks+" | ترجمه‌شده: "+t.translated+" | تأیید انسانی: "+t.reviewed+" | دارای هشدار: "+t.warnings+" | دارایی مفقود: "+t.missing_assets;
    render();
  }
  function setBusy(value,retry=false) {
    busy=value;
    for (const el of container.querySelectorAll("button,textarea")) el.disabled=value;
    for (const id of ["review-reload","review-download","review-filter","review-prev","review-next"]) $(id).disabled=value;
    $("review-stop").hidden=!(value&&retry);
  }
  async function perform(fn,success,retry=false) {
    if (busy) return;
    setBusy(true,retry); message.textContent=retry?"در حال ترجمه مجدد محلی…":"در حال ذخیره…";
    try { await fn(); dirty=false; await load(); message.textContent=success; }
    catch(e) { message.textContent=e.message; }
    finally { setBusy(false); $("review-prev").disabled=index===0; $("review-next").disabled=index>=filtered().length-1; }
  }
  $("review-prev").onclick=()=>{if(mayLeave()){index--;render();}};
  $("review-next").onclick=()=>{if(mayLeave()){index++;render();}};
  let lastFilter="all";
  $("review-filter").onchange=()=>{if(mayLeave()){lastFilter=$("review-filter").value;index=0;render();}else{$("review-filter").value=lastFilter;}};
  $("review-reload").onclick=()=>{if(mayLeave())load().catch(e=>{message.textContent=e.message;});};
  $("review-stop").onclick=async()=>{try{await request("/api/task/stop",{method:"POST"});message.textContent="درخواست توقف ارسال شد.";}catch(e){message.textContent=e.message;}};
  $("review-download").onclick=async()=>{if(busy)return;try{
    const response=await request("/api/review/draft"); const url=URL.createObjectURL(await response.blob());
    const link=document.createElement("a");link.href=url;link.download="translation-draft.md";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(e){message.textContent=e.message;}};
  window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue="";}});
  load().catch(e=>{message.textContent=e.message;});
})();
