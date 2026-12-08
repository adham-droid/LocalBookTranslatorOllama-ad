// Fork modification 2026-12-08; GPL-3.0.
(() => {
  const field = document.getElementById("glossary-text");
  const message = document.getElementById("glossary-message");
  async function request(url, options) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "عملیات ناموفق");
    return data;
  }
  async function load() {
    try {
      const data = await request("/api/glossary");
      field.value = data.entries.map(e => e.source + "\t" + e.target).join("\n");
      document.getElementById("memory-count").textContent = data.cache_count;
      message.textContent = "";
    } catch (e) { message.textContent = e.message; }
  }
  document.getElementById("glossary-save").addEventListener("click", async () => {
    try {
      const entries = field.value.split(/\r?\n/).filter(line => line.trim()).map(line => {
        const parts = line.split("\t");
        if (parts.length !== 2) throw new Error("هر خط باید دقیقاً یک تب داشته باشد.");
        return {source: parts[0], target: parts[1]};
      });
      await request("/api/glossary", {method:"PUT", headers:{"Content-Type":"application/json"}, body:JSON.stringify({entries})});
      message.textContent = "واژه‌نامه ذخیره شد.";
    } catch (e) { message.textContent = e.message; }
  });
  document.getElementById("glossary-load").addEventListener("click", load);
  document.getElementById("memory-clear").addEventListener("click", async () => {
    if (!confirm("حافظه ترجمه پاک شود؟ فایل‌های کتاب حذف نمی‌شوند.")) return;
    try {
      await request("/api/memory/clear", {method:"POST"});
      document.getElementById("memory-count").textContent = "0";
      message.textContent = "حافظه ترجمه پاک شد.";
    } catch (e) { message.textContent = e.message; }
  });
  load();
})();
