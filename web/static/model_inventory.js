// Fork modification 2026-12-08; GPL-3.0.
(async () => {
  const list=document.getElementById("installed-models"), status=document.getElementById("model-inventory-status");
  try {
    const response=await fetch("/api/diagnostics");
    if(!response.ok) throw new Error();
    const data=await response.json();
    for(const model of data.models) {
      const option=document.createElement("option");option.value=model.name;list.append(option);
    }
    status.textContent=data.reachable ? data.models.length+" مدل محلی شناسایی شد. مدل را از فهرست انتخاب کنید." : "Ollama در دسترس نیست؛ نام مدل را می‌توانید دستی وارد کنید.";
  }catch(_){status.textContent="فهرست مدل‌ها در دسترس نیست.";}
})();
