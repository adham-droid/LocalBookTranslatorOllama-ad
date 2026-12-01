# 🎯 پرامپت ساخت فاز بعدی: Grounded Extraction + Book Builder Agent

این پرامپت را می‌توانید مستقیم به یک دستیار هوش مصنوعی (Claude/ChatGPT/Cursor) بدهید. همچنین فایل‌های فعلی (`config.py`, `main.py`, `prompts.py`) و پوشه `web/` را ضمیمه کنید.

---

## 📋 متن پرامپت

````markdown
# پروژه: Book Translator AI — فاز ۲ (Grounded Extraction + Book Builder Agent)

## 🎯 زمینه (Context)

من یک پروژه پایتون دارم به نام **Book Translator AI** که یک خط لوله دو مرحله‌ای برای تبدیل تصاویر صفحات کتاب به ترجمه فارسی انجام می‌دهد:

**وضعیت فعلی (Phase 1) — کار می‌کند و باید دست‌نخورده بماند:**
- مرحله ۱: OCR تمام صفحات با مدل `deepseek-ocr:3b` روی Ollama → تولید `ocr.full.md`
- **بازنگری انسانی**: کاربر فایل OCR را در UI وب ویرایش می‌کند (این مرحله عامل کیفیت بالای ترجمه است)
- مرحله ۲: ترجمه با `gemma4Translate:latest` (یا fallback به `translategemma:4b` یا DeepSeek API) → تولید `translation.full.md`
- UI وب با FastAPI + SSE + Jinja2 در پوشه `web/`
- Checkpoint ترجمه، لاگ زنده، اصلاح فرمول‌ها

**چالش فعلی که می‌خواهم حل شود:**
OCR فعلی فقط متن را استخراج می‌کند. **تصاویر، فرمول‌ها، نمودارها و جداول** جایگاهشان از دست می‌رود. برای یک کتاب علمی/فنی، این کافی نیست.

## 🎯 هدف فاز ۲

با استفاده از قابلیت **grounding** مدل‌های OCR (که علاوه بر متن، مختصات هر عنصر را برمی‌گردانند)، به این برسیم:

1. **استخراج ساختاریافته** هر صفحه به عناصر تفکیک‌شده: متن، فرمول، تصویر، جدول، عنوان — هر کدام با bbox
2. **برش و ذخیره‌سازی** تصاویر و نواحی مهم به‌صورت فایل‌های جداگانه
3. **بازنگری ساختاریافته** در UI: کاربر به‌جای ویرایش یک فایل Markdown، عناصر را می‌بیند و می‌تواند تصاویر را جابه‌جا/حذف کند
4. **ایجنتی که کتاب نهایی را می‌سازد**: ترجمه متن + جای‌گذاری صحیح تصاویر و فرمول‌ها + تولید خروجی در Markdown، EPUB و (اختیاری) PDF

## ⚠️ اصول معماری (خیلی مهم)

### اصل ۱: عدم دستکاری فایل‌های اصلی
- `config.py`، `main.py`، `prompts.py` **نباید تغییر کنند**.
- هر قابلیت جدید به‌صورت **ماژول مستقل** در پوشه‌های جدید اضافه شود.
- اگر جایی لازم شد از توابع `main.py` استفاده شود، آن‌ها را import کن — بازنویسی نکن.

### اصل ۲: حفظ جریان بازنگری انسانی
- جریان فعلی (OCR → بازنگری → ترجمه) باید **همچنان کار کند**.
- فاز ۲ یک مسیر **موازی و اختیاری** است، نه جایگزین.
- اگر کاربر مسیر قدیمی را انتخاب کرد، هیچ چیز جدیدی نباید اجرا شود.

### اصل ۳: ماژولار و قابل فهم
- هر ماژول یک مسئولیت روشن داشته باشد.
- کد با docstring فارسی/انگلیسی و type hints.
- کاربر نهایی باید بتواند هر ماژول را مستقل بخواند و بفهمد.

### اصل ۴: قابلیت بازگشت‌پذیری (Resumability)
- هر مرحله (extraction، translation، assembly) checkpoint مستقل داشته باشد.
- خرابی در assembly نباید extraction و translation را از بین ببرد.

## 📁 ساختار پوشه‌بندی پیشنهادی

```
Book Translator AI/
├── config.py                    ← دست‌نخورده
├── main.py                      ← دست‌نخورده
├── prompts.py                   ← دست‌نخورده
│
├── grounding/                   ← 🆕 فاز ۲
│   ├── __init__.py
│   ├── prompts.py               ← پرامپت‌های grounding (بدون دست زدن به prompts.py اصلی)
│   ├── schema.py                ← Pydantic/dataclass برای عناصر
│   ├── extractor.py             ← فراخوانی مدل + پارس خروجی grounding
│   ├── image_cropper.py         ← برش تصاویر با Pillow
│   ├── structured_store.py      ← خواندن/نوشتن JSON ساختاریافته
│   └── validator.py             ← اعتبارسنجی JSON، تشخیص عناصر گم‌شده
│
├── book_agent/                  ← 🆕 ایجنت ساخت کتاب نهایی
│   ├── __init__.py
│   ├── agent.py                 ← ارکستراتور اصلی
│   ├── translator.py            ← پوشش روی main.translate_page
│   ├── composer.py              ← بازچینش عناصر ترجمه‌شده + تصاویر
│   ├── exporters/
│   │   ├── __init__.py
│   │   ├── markdown_exporter.py
│   │   ├── epub_exporter.py
│   │   └── pdf_exporter.py      ← اختیاری
│   └── checkpoint.py            ← checkpoint مستقل برای agent
│
├── output/
│   ├── structured/              ← 🆕
│   │   ├── page_001.json
│   │   ├── page_002.json
│   │   └── ...
│   ├── assets/                  ← 🆕 تصاویر برش‌خورده
│   │   ├── page_001_img_01.png
│   │   ├── page_001_formula_01.png
│   │   └── ...
│   ├── <Book>.ocr.full.md       ← موجود، دست‌نخورده
│   ├── <Book>.translation.full.md ← موجود، دست‌نخورده
│   ├── <Book>.final.md          ← 🆕 خروجی agent
│   ├── <Book>.final.epub        ← 🆕
│   └── checkpoint_agent.json    ← 🆕
│
└── web/                         ← افزودن routeهای جدید
    ├── app.py                   ← افزودن endpointها (بدون حذف موجودها)
    ├── templates/
    │   ├── structured_editor.html ← 🆕
    │   └── book_builder.html     ← 🆕
    └── ...
```

## 🔬 جزئیات فنی

### ۱. قابلیت Grounding — چه انتظاری از مدل داریم؟

مدل `deepseek-ocr:3b` (و مشابه‌ها) با پرامپت‌هایی مثل:
```
<image>
<|grounding|>Convert the document to markdown.
```

خروجی ساختاریافته برمی‌گرداند که معمولاً شامل تگ‌هایی مثل این است:
```
<|ref|>paragraph<|/ref|><|det|>[[x1, y1, x2, y2]]<|/det|>
متن واقعی اینجا
<|ref|>formula<|/ref|><|det|>[[...]]<|/det|>
E = mc^2
<|ref|>image<|/ref|><|det|>[[...]]<|/det|>
```

**الزامات:**
- پرامپت‌های grounding در `grounding/prompts.py` تعریف شوند (چند variant برای انواع مختلف صفحه: text-heavy، figure-heavy، table-heavy).
- خروجی خام مدل ذخیره شود (`output/structured/page_XXX.raw.txt`) تا در صورت نیاز دیباگ شود.
- یک **parser مقاوم** بنویس که:
  - چندین الگوی ممکن تگ‌گذاری را بشناسد (deepseek-ocr، glm-ocr، …).
  - مختصات را نرمال‌سازی کند (نسبت به عرض/ارتفاع تصویر → بعداً برای برش استفاده شود).
  - ترتیب خواندن (reading order) را از ترتیب عناصر استخراج کند.
  - اگر مدل تگ‌گذاری نکرد، **fallback** به رفتار فعلی (کل صفحه = یک element از نوع paragraph) برگردد تا خرابی رخ ندهد.

### ۲. Schema داده‌ای (`grounding/schema.py`)

با `dataclass` یا `pydantic.BaseModel`:

```python
class Element(BaseModel):
    type: Literal["heading", "paragraph", "formula", "formula_block",
                  "image", "table", "list", "caption", "footnote"]
    order: int                       # ترتیب خواندن
    content: str                     # متن یا LaTeX یا OCR داخل table
    bbox: tuple[float, float, float, float] | None  # نرمال‌شده 0..1
    asset_path: str | None           # برای image/formula_block
    level: int | None                # برای heading (1..6)
    translated: str | None           # پر می‌شود توسط translator
    status: Literal["pending", "extracted", "translated", "failed"] = "pending"

class Page(BaseModel):
    page_number: int
    image_filename: str              # نام فایل اصلی
    image_width: int
    image_height: int
    elements: list[Element]
    raw_model_output: str | None     # برای دیباگ
    extraction_model: str
    extraction_timestamp: str
```

### ۳. Extractor (`grounding/extractor.py`)

**وظایف:**
- تابع `extract_page(image_path, model_name) -> Page`
- از `main.call_ollama` (موجود) استفاده کند — بازنویسی نکن.
- با یک `threading.Lock` از اجرای موازی روی Ollama جلوگیری کند (چون Ollama در نسخه‌های قدیمی یک درخواست هم‌زمان می‌پذیرد).
- در صورت خطا یا خروجی نامعتبر، **retry** کند (از `MAX_RETRY` در config استفاده کند).
- نتایج را با `structured_store.py` ذخیره کند.

**تابع کمکی:**
- `extract_all_pages(images, progress_callback)` که برای هر صفحه callback صدا بزند تا UI بتواند SSE stream کند.

### ۴. Image Cropper (`grounding/image_cropper.py`)

**وظایف:**
- تابع `crop_element(page_image_path, element, output_dir) -> str`
- از `PIL.Image` استفاده کند.
- bbox نرمال‌شده را به پیکسل تبدیل کند.
- فاصله ایمنی (padding) اختیاری.
- نام‌گذاری: `page_XXX_{type}_{NN}.{ext}` با padding صفر (مثلاً `page_001_image_01.png`).
- برای `image` و `formula_block` برش بزند.
- برای `formula_block`: گزینه ترجیحی این است که **هم تصویر برش بخورد و هم LaTeX از مدل گرفته شود** — کاربر در UI تصمیم بگیرد کدام را در کتاب نهایی استفاده کند.

### ۵. Structured Store (`grounding/structured_store.py`)

**وظایف:**
- `save_page(page: Page)`, `load_page(page_num)`, `list_pages()`
- ذخیره اتمیک (نوشتن به `.tmp` و rename) برای جلوگیری از خرابی در قطع برق.
- `export_flat_markdown()` برای سازگاری با جریان فعلی (تولید `ocr.full.md` مشابه قبل) — تا کاربری که مسیر قدیمی را می‌خواهد، هنوز کار کند.

### ۶. Validator (`grounding/validator.py`)

**وظایف:**
- تشخیص صفحاتی که هیچ element ندارند یا متن خیلی کمی دارند.
- تشخیص bboxهای نامعتبر (خارج از [0,1]).
- تشخیص عناصر همپوشان زیاد (نشانه پارس اشتباه).
- گزارش به UI: «صفحه ۱۲: احتمال مشکل در پارس — بازنگری کنید»

### ۷. Book Builder Agent (`book_agent/agent.py`)

**این قلب فاز ۲ است.** یک ایجنت که با checkpoint کار می‌کند و ۳ مرحله دارد:

```
[Extraction done] → [Translating] → [Assembling] → [Done]
```

**API عمومی:**
```python
class BookBuilderAgent:
    def __init__(self, config, callback=None): ...
    def run(self, format: Literal["md", "epub", "pdf"]) -> Path: ...
    def resume(self) -> Path: ...
    def status(self) -> dict: ...
```

**رفتار:**
1. برای هر صفحه که هنوز ترجمه نشده:
   - متن‌های `paragraph`, `heading`, `list`, `caption` را با `main.translate_page` (موجود) ترجمه کند.
   - **فرمول‌ها را ترجمه نکند** (فقط LaTeX حفظ).
   - **تصاویر را ترجمه نکند** (فقط ارجاع).
   - از context پاراگراف قبلی (مثل `main.py` فعلی) استفاده کند.
2. پس از ترجمه همه صفحات، **composer** را صدا بزند.
3. Composer بر اساس `order` عناصر را در کنار هم بچیند و بر اساس `format` خروجی بدهد.

**Checkpoint:**
- فایل `output/checkpoint_agent.json` با `{phase: "translating", last_page: 12, last_element_id: "page_012_el_05"}` — ریزدانه‌تر از checkpoint فعلی تا اگر وسط یک صفحه خراب شد، همان عنصر ادامه یابد.

### ۸. Composer (`book_agent/composer.py`)

**وظایف:**
- برای هر صفحه، عناصر ترجمه‌شده را به ترتیب `order` پردازش کند.
- قوانین چینش:
  - `heading` → `#`, `##`, `###` بسته به `level`
  - `paragraph` → پاراگراف معمولی
  - `formula` (inline) → `$...$` داخل همان پاراگراف (اگر کنار متن است) — یا به‌صورت بلوک
  - `formula_block` → `$$...$$`
  - `image` → `![caption](assets/...)` در Markdown، `<figure>` در EPUB
  - `table` → جدول Markdown (اگر مدل ساختار داده) یا تصویر برش‌خورده (fallback)
- **بینیاز از حفظ شماره صفحه در خروجی نهایی** (اما اختیاری: یک `<!-- page: 12 -->` کامنت HTML برای دیباگ)

### ۹. Exporters

- **Markdown** (`exporters/markdown_exporter.py`): ساده‌ترین، مستقیم از composer.
- **EPUB** (`exporters/epub_exporter.py`): با `ebooklib`. هر فصل = یک chapter. تصاویر داخل EPUB embed شوند.
- **PDF** (`exporters/pdf_exporter.py`): **اختیاری**. با `weasyprint` یا `reportlab`. اگر پیچیده شد، فعلاً Markdown کافی است و PDF را به فاز بعد موکول کن.

### ۱۰. هم‌زیستی با جریان فعلی

- **مسیر قدیمی (Legacy)**: هیچ تغییری نمی‌کند. کاربر از داشبورد «OCR» بزند → همان `main.ocr_all_pages` اجرا شود.
- **مسیر جدید (Structured)**: دکمه جدید «OCR ساختاریافته» در داشبورد → `grounding.extractor.extract_all_pages` اجرا شود.
- پس از extraction، کاربر می‌تواند:
  - به `structured_editor.html` برود و عناصر را بازبینی کند.
  - یا دکمه «ساخت کتاب» بزند تا agent اجرا شود.
- اگر کاربر بخواهد فقط از Markdown فعلی استفاده کند، هیچ چیز جدیدی اذیتش نمی‌کند.

## 🖥️ افزودن به UI وب

### صفحه جدید: `structured_editor.html` — بازنگری ساختاریافته

- **سمت چپ**: تصویر اصلی صفحه (با zoom/pan)
- **سمت راست**: لیست عناصر استخراج‌شده با پیش‌نمایش
  - هر element: نوع، متن، bbox (هایلایت روی تصویر وقتی hover)
  - دکمه‌ها: Merge با بعدی، Split، حذف، تغییر نوع، ویرایش متن
- **بالا**: ناوبری صفحه (قبلی/بعدی) + شماره صفحه + دکمه ذخیره
- **پایین**: دکمه «تأیید و رفتن به صفحه بعد»

### صفحه جدید: `book_builder.html` — ساخت کتاب نهایی

- انتخاب فرمت خروجی (Markdown / EPUB / PDF)
- پیش‌نمایش زنده ساختار کتاب
- دکمه «شروع ساخت کتاب» با SSE progress
- دکمه «ادامه از checkpoint»
- دانلود خروجی نهایی

### Endpointهای جدید (به `web/app.py` اضافه شوند، بدون حذف موجودها)

| Method | Path | توضیح |
|--------|------|-------|
| GET | `/structured-editor` | صفحه بازنگری ساختاریافته |
| GET | `/book-builder` | صفحه ساخت کتاب |
| GET | `/api/grounding/stream` | SSE اجرای extraction |
| GET | `/api/structured/pages` | لیست صفحات ساختاریافته |
| GET | `/api/structured/page/{n}` | جزئیات یک صفحه |
| PUT | `/api/structured/page/{n}` | ذخیره تغییرات کاربر روی یک صفحه |
| GET | `/api/structured/page/{n}/image` | تصویر اصلی صفحه (برای نمایش) |
| GET | `/api/assets/{filename}` | سرو تصاویر برش‌خورده |
| POST | `/api/book-builder/run` | اجرای agent (JSON body: `{format: "md"\|"epub"}`) |
| GET | `/api/book-builder/stream` | SSE اجرای agent |
| GET | `/api/book-builder/status` | وضعیت checkpoint agent |
| POST | `/api/book-builder/resume` | ادامه از checkpoint |

## 📋 الزامات غیرعملکردی

### کارایی
- Extraction: موازی‌سازی ممکن نیست (Ollama تک‌درخواستی)، اما cache کردن نتایج اجباری است — استخراج دوباره صفحه = بازخوانی از cache.
- Composer: باید در چند ثانیه برای کتاب ۵۰۰ صفحه‌ای تمام شود.

### پایداری
- هر نوشتن فایل اتمیک (tmp + rename).
- هر مرحله checkpoint مستقل.
- در صورت خرابی وسط agent، ادامه از آخرین نقطه سالم.

### قابل دیباگ بودن
- خروجی خام مدل ذخیره شود.
- لاگ کامل در `output/logs/grounding.log` و `output/logs/agent.log`.
- هر صفحه JSON قابل بازخوانی و ویرایش دستی باشد.

### سازگاری با نسخه‌های قدیمی
- اگر `output/structured/` خالی باشد، UI جدید بگوید «ابتدا OCR ساختاریافته را اجرا کنید» و دکمه فعال شود.
- اگر کاربر به‌جای structured از legacy استفاده کرده، agent بتواند از `ocr.full.md` قدیمی هم (بدون تصاویر) کار کند — با هشدار.

## 📦 تحویل نهایی

1. **کد کامل تمام فایل‌ها** (نه نمونه).
2. **`README-grounding.md`** با:
   - توضیح هر ماژول
   - نحوه افزودن مدل OCR جدید
   - فرمت JSON خروجی
   - راهنمای دیباگ
3. **`requirements-grounding.txt`** (احتمالاً فقط `pillow`، `ebooklib`، اختیاری `weasyprint`).
4. **نمونه JSON** یک صفحه برای مرجع.
5. **تست‌های ساده** (`pytest` اختیاری اما ترجیح داده می‌شود):
   - تست parser با نمونه خروجی‌های مختلف مدل
   - تست cropper با bboxهای مصنوعی
   - تست composer با صفحه ساختگی
6. **توضیح دهید کدام مدل OCR در حال حاضر best grounding را می‌دهد** (deepseek-ocr vs glm-ocr vs سایر) — و اگر مدلی نیاز به پرامپت خاصی دارد، آن را در `grounding/prompts.py` بگذارید.

## 🚫 چیزهایی که نباید انجام شود

- ❌ تغییر در `main.py`, `config.py`, `prompts.py`
- ❌ حذف یا تغییر رفتار جریان legacy
- ❌ hardcode کردن مسیر یا نام مدل (همه از `config.py`)
- ❌ وابستگی به سرویس ابری جدید (به‌جز DeepSeek که از قبل هست)
- ❌ استفاده از build step (React/Vue/Webpack) — همان Jinja2 + HTML/JS خالص

## 🎯 معیارهای موفقیت

- ✅ کاربر می‌تواند یک کتاب با تصاویر و فرمول‌ها را ترجمه کند و خروجی نهایی از نظر جای‌گذاری عناصر به کتاب اصلی وفادار باشد.
- ✅ جریان legacy بدون هیچ تغییری کار می‌کند.
- ✅ هر ماژول قابل تست و درک مستقل است.
- ✅ قطع برق یا بستن مرورگر باعث از دست رفتن کار نمی‌شود.
- ✅ در صورت خرابی مدل در یک صفحه، بقیه کتاب ادامه می‌یابد.

---

## 🚀 شروع کار

لطفاً این ترتیب را رعایت کن:

1. ابتدا **معماری و schema داده** را تأیید کن (یک نمودار کوتاه).
2. سپس `grounding/schema.py` و `grounding/prompts.py` را بنویس.
3. سپس `grounding/extractor.py` + `grounding/image_cropper.py` + `grounding/structured_store.py`.
4. سپس `web/app.py` را با endpointهای جدید گسترش بده و `structured_editor.html` را بساز.
5. سپس `book_agent/` را با `agent.py`, `composer.py`, `exporters/`.
6. سپس `book_builder.html` را در UI.
7. در آخر، `README-grounding.md` و تست‌ها.

اگر جایی به تصمیم طراحی نیاز داری که در این پرامپت پوشش داده نشده، **قبل از پیاده‌سازی بپرس** — نه اینکه فرض کنی.
````

---

## 💡 نکات تکمیلی برای خودتان

### چه چیزهایی خوب است از قبل آماده باشد
- **۲ تا ۳ تصویر نمونه کتاب** که هم متن، هم فرمول، هم شکل داشته باشند → برای تست parser.
- **یک صفحه آزمایشی** که با مدل grounding اجرا کنید و خروجی خام را ببینید → این خروجی واقعی، مرجع parser می‌شود.

### قبل از شروع، یک تست کوچک grounding بزنید

در ترمینال، با مدل خودتان:

```batch
curl http://127.0.0.1:11434/api/generate -d "{\"model\":\"deepseek-ocr:3b\",\"prompt\":\"<image>\\n<|grounding|>Convert the document to markdown.\",\"images\":[\"<BASE64>\"],\"stream\":false}"
```

یا ساده‌تر، در پایتون:

```python
import base64, requests
img = base64.b64encode(open("input/page_001.png","rb").read()).decode()
r = requests.post("http://127.0.0.1:11434/api/generate", json={
    "model": "deepseek-ocr:3b",
    "prompt": "<image>\n<|grounding|>Convert the document to markdown.",
    "images": [img],
    "stream": False,
})
print(r.json()["response"])
```

خروجی خام را نگه دارید — این **قرارداد واقعی** مدل شماست و باید در parser پوشش داده شود. هر مدل grounding فرمت متفاوتی دارد و بدون دیدن خروجی واقعی، parser قابل اعتماد نیست.

### پیشنهاد مسیر تدریجی
- **گام اول**: فقط extraction + structured editor. جریان ترجمه فعلی دست‌نخورده. (این ۶۰٪ ارزش است)
- **گام دوم**: composer ساده برای Markdown با تصاویر.
- **گام سوم**: EPUB.
- **گام چهارم**: PDF و بهبودهای UX.

موفق باشید! 🚀📚