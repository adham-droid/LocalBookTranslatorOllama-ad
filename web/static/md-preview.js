/* =========================================================
   Offline Markdown Preview — markdown-it + KaTeX + bidi
   Version 2 — fixed placeholder (no null char)
   ========================================================= */
(function () {
  if (typeof window.markdownit === "undefined") {
    console.error("[md-preview] markdown-it is not loaded");
    return;
  }

  // ---- 1) markdown-it ----
  const md = window.markdownit({
    html: false,
    linkify: true,
    typographer: false, // برای فارسی: typographer می‌تواند علائم را جابه‌جا کند
    breaks: false,
  });

  // ---- 2) محافظت از فرمول‌ها ----
  //   الگو: $$...$$ (display) و $...$ (inline)
  //   نکته: از @@@MATH:n@@@ استفاده می‌کنیم تا با markdown-it و HTML سازگار باشد
  const MATH_RE = /(\$\$[\s\S]*?\$\$|\$(?:[^$\\\n]|\\.)+?\$)/g;
  const PLACEHOLDER_PREFIX = "@@@MATH:";
  const PLACEHOLDER_SUFFIX = "@@@";

  function protectMath(src) {
    const store = [];
    const replaced = src.replace(MATH_RE, (m) => {
      const id = store.length;
      store.push(m);
      return `${PLACEHOLDER_PREFIX}${id}${PLACEHOLDER_SUFFIX}`;
    });
    return { replaced, store };
  }

  function restoreMath(html, store) {
    const re = new RegExp(
      "@@@MATH:(\\d+)@@@",
      "g"
    );
    return html.replace(re, (_, id) => store[+id]);
  }

  // ---- 3) bidi: RTL فقط برای متون فارسی/عربی ----
  function applyBidi(html) {
    const wrapper = document.createElement("div");
    wrapper.innerHTML = html;
    
    // الگوی تشخیص دقیق کاراکترهای فارسی و عربی
    const rtlRegex = /[\u0600-\u06FF\u0750-\u077F\u8A00-\u8DFF\uFB50-\uFDFF\uFE70-\uFEFF]/;
    
    wrapper.querySelectorAll("p, li, h1, h2, h3, h4, h5, h6, blockquote, td, th")
      .forEach((el) => {
        if (rtlRegex.test(el.textContent)) {
          el.setAttribute("dir", "rtl");
        } else {
          el.setAttribute("dir", "ltr"); // اگر حرف فارسی نبود، قطعاً چپ‌چین
        }
      });
    return wrapper.innerHTML;
  }

  // ---- 4) KaTeX auto-render ----
  function renderMath(el) {
    if (typeof window.renderMathInElement === "undefined") return;
    window.renderMathInElement(el, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$",  right: "$",  display: false },
        { left: "\\[", right: "\\]", display: true },
        { left: "\\(", right: "\\)", display: false },
      ],
      throwOnError: false,
      errorColor: "#cc0000",
      strict: "ignore",
    });
  }

  // ---- 5) API عمومی ----
  window.renderMarkdownPreview = function (markdownText, container) {
    const { replaced, store } = protectMath(markdownText || "");
    let html = md.render(replaced);
    html = restoreMath(html, store);
    html = applyBidi(html);
    container.innerHTML = html;
    renderMath(container);
  };
})();