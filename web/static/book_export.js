// Fork modification 2026-12-08; GPL-3.0.
(() => {
  const buttons = Array.from(document.querySelectorAll("[data-export]"));
  const message = document.getElementById("export-message");
  for (const button of buttons) button.addEventListener("click", async () => {
    const format = button.dataset.export;
    buttons.forEach(b => b.disabled = true);
    message.textContent = "در حال تولید خروجی محلی…";
    try {
      const review = document.getElementById("export-reviewed").checked;
      const params = new URLSearchParams({require_review: String(review)});
      if (format === "pdf") {
        for (const [id, key] of [["pdf-paper","paper"],["pdf-margin","margin_mm"],["pdf-font","font_size"]]) {
          const field = document.getElementById(id);
          if (!field.checkValidity() || !field.value) throw new Error("تنظیمات PDF نامعتبر است.");
          params.set(key, field.value);
        }
      }
      const response = await fetch("/api/export/" + format + "?" + params.toString());
      if (!response.ok) {
        const data = await response.json();
        throw new Error(typeof data.detail === "string" ? data.detail : "تولید خروجی ناموفق بود.");
      }
      const url = URL.createObjectURL(await response.blob());
      const a = document.createElement("a");
      a.href = url; a.download = "translated-book." + format;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      message.textContent = "خروجی تولید شد.";
    } catch (error) { message.textContent = error.message; }
    finally { buttons.forEach(b => b.disabled = false); }
  });
})();
