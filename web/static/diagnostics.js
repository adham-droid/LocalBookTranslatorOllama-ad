// Fork modification 2026-12-08; GPL-3.0.
(() => {
  const $=id=>document.getElementById(id);
  const bytes=n=>typeof n==="number" ? (n/1024**3).toFixed(2)+" GiB" : "نامشخص";
  const node=(tag,value)=>{const e=document.createElement(tag);e.textContent=value;return e;};
  async function load(){
    const button=$("diagnostics-refresh"),message=$("diagnostics-message");
    button.disabled=true;message.textContent="در حال بررسی محلی…";
    try{
      const response=await fetch("/api/diagnostics");
      if(!response.ok)throw new Error("بررسی ناموفق بود.");
      const d=await response.json(),sys=d.system;
      message.textContent=d.reachable?"Ollama در دسترس است.":"Ollama یا فهرست مدل‌های آن در دسترس نیست.";
      const dl=$("diagnostics-system");dl.replaceChildren();
      for(const [key,value] of [["سیستم",sys.os+" "+sys.architecture],["Python",sys.python+(sys.python_supported?"":" (نسخه آزمون‌نشده)")],["پردازنده منطقی",sys.logical_cpus??"نامشخص"],["RAM",bytes(sys.ram_bytes)],["فضای آزاد دیسک پروژه",bytes(sys.disk_free_bytes)],["حالت ابری",d.cloud_enabled?"اختیاری فعال":"خاموش"],["عملیات",d.running?"در حال اجرا":"آماده"]]){
        dl.append(node("dt",key),node("dd",value));
      }
      const configured=$("diagnostics-configured");configured.replaceChildren();
      const names={ocr:"OCR",translate:"ترجمه",backup:"پشتیبان"};
      for(const m of d.configured) configured.append(node("p",names[m.role]+": "+m.name+" — "+(m.installed===null?"نامشخص":m.installed?"موجود":"یافت نشد")));
      const models=$("diagnostics-models");models.replaceChildren();
      for(const m of d.models) models.append(node("p",m.name+" — "+bytes(m.size)));
      if(!d.models.length) models.append(node("p","مدل قابل نمایش یافت نشد."));
    }catch(error){message.textContent=error.message;}finally{button.disabled=false;}
  }
  $("diagnostics-refresh").onclick=load;load();
})();
