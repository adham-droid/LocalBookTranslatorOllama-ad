
# 📚 LocalBookTranslatorOllama

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python Version">
  <img src="https://img.shields.io/badge/Ollama-Compatible-black?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama">
  <img src="https://img.shields.io/badge/FastAPI-Web_UI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Offline-100%25-success?style=for-the-badge" alt="Offline Ready">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License">
</p>

<p align="center">
  <strong>An advanced, completely offline AI pipeline with a Web UI to extract, structure, and translate scanned technical books using DeepSeek-OCR and local LLMs.</strong>
</p>

---

## 🌐 Documentation / مستندات
* [English Documentation](#english-documentation)
* [راهنمای جامع فارسی](#مستندات-فارسی)

---

## English Documentation

### 🚀 Overview
**LocalBookTranslatorOllama** has evolved from a command-line script into a full-stack, enterprise-grade local application. It is designed for researchers, engineers, and translators who need to process, review, and translate scanned technical documents, textbooks, and scientific papers with **100% privacy**. 

By combining the visual extraction power of **DeepSeek-OCR** with a modern **FastAPI Web Interface**, users can convert PDFs to images, visually inspect extracted bounding boxes for images and formulas, review the extracted text, and finally translate the entire book while preserving its structural layout (including images) using a built-in **Book Builder Agent**.

### 💡 Key Capabilities
* **📄 PDF to Image Pipeline:** Upload a PDF directly in the Web UI. The system automatically converts pages into high-quality PNGs using `PyMuPDF` and feeds them into the pipeline.
* **🧩 Structured Grounding & Visual Editor:** Leverages DeepSeek-OCR's grounding capabilities to extract not just text, but the exact bounding box coordinates of images, tables, and complex formulas. Review and edit them visually in the UI.
* **🤖 Book Builder Agent:** An automated agent that translates text blocks, leaves images and math untouched, and perfectly composes them into a final Markdown book with correctly placed assets.
* **🖥️ 100% Offline Web UI:** A beautiful, RTL-supported (Persian) web dashboard built with FastAPI, vanilla JS, and local KaTeX/Markdown-it vendors. No internet required.
* **Privacy-First Architecture:** Zero network requests. Your books never leave your local machine.
* **Contextual Continuum (Page-Aware):** Injects the last paragraph of the previous page into the prompt window to maintain consistent tone and terminology across page breaks.
* **Self-Healing Checkpoint Engine:** Progress is committed page-by-page. If your system crashes, resume exactly from where you left off.
* **Hallucination & Loop Defense:** Monitors generation behavior to prevent infinite loops or AI hallucinations.

---

### 🔄 Architectural Pipeline Data Flow

```text
[ PDF File ] ──(PyMuPDF)──► [ Input Images ] (.png)
                                  │
                                  ▼
[ DeepSeek-OCR (Grounding) ] ◄── Extracts Text + Bounding Boxes
                                  │
                                  ▼
[ Web UI Visual Editor ] ◄── User reviews text and image coordinates
                                  │
                                  ▼
[ Book Builder Agent ] 
       │
       ├─► Translates text using Ollama (Context-aware)
       ├─► Crops images & formulas using extracted BBox
       └─► Assembles everything into a final Markdown book
                                  │
                                  ▼
[ Final Output ] ──► .md (Translated Book with images), .json (Structured Data)
```

---

### 📦 Recommended Model Matrix

| Pipeline Role | Target Model | Primary Objective |
| :--- | :--- | :--- |
| **Vision / OCR** | `deepseek-ocr:3b` | Layout-free structural extraction & bounding box generation. |
| **Primary Translator**| `gemma4Translate:latest` | High-fidelity technical English-to-Persian translation. |
| **Fallback / Shield** | `translategemma:4b` | Disengages repetitive loops and resolves anomalies. |

---

### 🛠️ Setup & Installation

#### 1. Repository Setup
```bash
git clone https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama
cd LocalBookTranslatorOllama
```

#### 2. Install Dependencies
Install the required Python packages (FastAPI, PyMuPDF, Pillow, etc.):
```bash
pip install -r requirements-web.txt
```

*(Optional) Offline Installation:* If you are installing on an air-gapped machine, use the provided `download_offline.bat` on a connected PC first, then transfer the `requirements offline` folder and run `install_offline.bat`.

#### 3. Establish Local LLM Infrastructure
Install [Ollama](https://ollama.com/) and pull the required models:
```bash
ollama pull deepseek-ocr:3b
ollama pull gemma4Translate:latest
ollama pull translategemma:4b
```

#### 4. Run the Application
Simply double-click the **`start.bat`** file. It will verify dependencies, start the FastAPI server, and automatically open your browser at `http://127.0.0.1:8000`.

---

### 📖 How to Use (Web UI)
1. **Dashboard:** Upload a PDF (it will be converted to images automatically) or upload images directly.
2. **Start OCR:** Click "شروع OCR" (Start OCR). The system extracts text, images, and formulas into structured JSON and Markdown.
3. **Visual Review:** Go to "ویرایش OCR" (Edit OCR) to review the text, fix math formulas, or inspect the visual bounding boxes of extracted images.
4. **Translate:** Back on the dashboard, click "شروع ترجمه" (Start Translation). The Book Builder Agent will translate the text, crop the images, and assemble the final book.
5. **View & Download:** Check the "مشاهده ترجمه" (View Translation) tab, or download the final Markdown files directly from the dashboard.

---

## مستندات فارسی

### 🚀 مرور اجمالی پروژه
پروژه **LocalBookTranslatorOllama** از یک اسکریپت خط فرمان ساده به یک نرم‌افزار کامل و صنعتی مجهز به **رابط کاربری وب (Web UI)** ارتقا یافته است. این ابزار برای پژوهشگران، مهندسان و مترجمانی طراحی شده که می‌خواهند کتاب‌های اسکن‌شده و مقالات علمی را با حفظ ۱۰۰٪ حریم خصوصی (بدون اتصال به اینترنت) پردازش و ترجمه کنند.

با ترکیب قدرت مدل بینایی **DeepSeek-OCR** و یک رابط کاربری مدرن مبتنی بر **FastAPI**، شما می‌توانید فایل‌های PDF را به عکس تبدیل کنید، مختصات دقیق تصاویر و فرمول‌ها را به صورت بصری (Bounding Box) بررسی کنید، متن استخراج‌شده را ویرایش کنید و در نهایت با استفاده از **ایجنت ساخت کتاب (Book Builder Agent)**، کل کتاب را با حفظ ساختار تصاویر و فرمول‌ها به فارسی ترجمه کنید.

### 💡 ویژگی‌های کلیدی
- **📄 تبدیل خودکار PDF به تصویر:** آپلود فایل PDF در وب و تبدیل خودکار آن به تصاویر با کیفیت بالا با استفاده از `PyMuPDF`.
- **🧩 استخراج ساختاریافته (Grounding) و ویرایشگر بصری:** استخراج متن به همراه مختصات دقیق تصاویر، جداول و فرمول‌های ریاضی. امکان بررسی و هایلایت این نواحی در رابط کاربری.
- **🤖 ایجنت هوشمند ساخت کتاب:** ترجمه خودکار متون، حفظ فرمول‌ها و چیدمان تصاویر برش‌خورده در قالب یک فایل مارک‌داون (Markdown) نهایی.
- **🖥️ رابط کاربری ۱۰۰٪ آفلاین:** داشبورد وب زیبا و راست‌چین با قابلیت رندر فرمول‌های ریاضی (KaTeX) بدون نیاز به اینترنت.
- **امنیت کامل داده‌ها (Zero-Cloud):** تمامی فرآیندها روی سیستم لوکال شما انجام می‌شود.
- **پیوستگی معنایی مرز صفحات (Context-Aware):** تزریق هوشمند آخرین پاراگراف صفحه قبل به صفحه جدید برای جلوگیری از شکستگی لحن.
- **چک‌پوینت مقاوم (Self-Healing):** ذخیره گام‌به‌گام وضعیت؛ در صورت قطع برق، پردازش از همان نقطه ادامه می‌یابد.

---

### 🛠️ نصب و راه‌اندازی

#### ۱. دریافت مخزن پروژه
```bash
git clone https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama
cd LocalBookTranslatorOllama
```

#### ۲. نصب پیش‌نیازهای پایتون
پکیج‌های مورد نیاز (شامل FastAPI، PyMuPDF و Pillow) را نصب کنید:
```bash
pip install -r requirements-web.txt
```
*(اختیاری) نصب آفلاین:* اگر سیستم شما به اینترنت متصل نیست، ابتدا فایل `download_offline.bat` را در سیستم متصل اجرا کنید، پوشه `requirements offline` را منتقل کرده و سپس `install_offline.bat` را اجرا کنید.

#### ۳. راه‌اندازی مدل‌های هوش مصنوعی (Ollama)
نرم‌افزار [Ollama](https://ollama.com/) را نصب کرده و مدل‌ها را دریافت کنید:
```bash
ollama pull deepseek-ocr:3b
ollama pull gemma4Translate:latest
ollama pull translategemma:4b
```

#### ۴. اجرای برنامه
کافیست روی فایل **`start.bat`** دابل‌کلیک کنید. اسکریپت به طور خودکار سرور را بالا می‌آورد و مرورگر شما را در آدرس `http://127.0.0.1:8000` باز می‌کند.

---

### 📖 راهنمای استفاده (در رابط کاربری وب)
۱. **داشبورد:** یک فایل PDF آپلود کنید (خودکار به عکس تبدیل می‌شود) یا تصاویر صفحات را مستقیماً آپلود کنید.
۲. **شروع OCR:** روی «شروع OCR» کلیک کنید تا متن‌ها، تصاویر و فرمول‌ها استخراج شوند.
۳. **ویرایش و بررسی:** به بخش «ویرایش OCR» بروید. می‌توانید متن‌ها را اصلاح کنید، فرمول‌ها را استاندارد کنید و یا در تب «نمایش بصری»، محل دقیق تصاویر برش‌خورده را ببینید.
۴. **ترجمه:** به داشبورد برگردید و روی «شروع ترجمه» کلیک کنید. ایجنت به طور خودکار متن را ترجمه کرده، عکس‌ها را جای‌گذاری کرده و فایل نهایی کتاب را می‌سازد.
۵. **مشاهده و دانلود:** در صفحه «مشاهده ترجمه»، کتاب نهایی را مطالعه کنید یا فایل‌های مارک‌داون را از داشبورد دانلود کنید.

---

<<<<<<< HEAD
### 📁 ساختار پوشه‌ها
=======
#### گام پنجم: بارگذاری صفحات و انجام مرحله  OCR
>>>>>>> e8d5f5438d947f3dcf5943a384fe69935adc1a92

```text
LocalBookTranslatorOllama/
│
├── start.bat               # اسکریپت اجرای وب‌سرور (ویندوز)
├── main.py                 # هسته اصلی پردازش (CLI)
├── config.py               # تنظیمات پروژه (مدل‌ها، زبان، مسیرها)
├── pdf_converter.py        # ماژول تبدیل PDF به تصویر
├── requirements-web.txt    # نیازمندی‌های پایتون
│
├── grounding/              # ماژول استخراج ساختاریافته و برش تصاویر
├── book_agent/             # ایجنت ترجمه و ساخت کتاب نهایی
├── web/                    # رابط کاربری وب (FastAPI + HTML/JS)
│
├── input/                  # پوشه ورودی (فایل‌های PDF و تصاویر)
└── output/                 # پوشه خروجی (ترجمه‌ها، تصاویر برش‌خورده، JSONها)
    ├── assets/             # تصاویر استخراج‌شده از کتاب
    ├── structured/         # داده‌های ساختاریافته (JSON هر صفحه)
    ├── logs/               # لاگ‌های سیستم
    └── *.md                # فایل‌های نهایی مارک‌داون
```


#### گام ششم: اصلاح دستی فایل OCR 
فایل متنی ocr را بازنگری کنید .

#### گام هفتم: اجرای مجدد برنامه و انجام ترجمه نهایی
مجددا برنامه را اجرا کرده و 2 را انتخاب کنید و پس از انتخاب روش ترجمه به کمک API یا مدل آفلاین، ترجمه شروع میشود:
Bash

```
python main.py
```



### 📄 License / مجوز
This project is licensed under the MIT License. / این پروژه تحت مجوز بین‌المللی MIT منتشر شده است.
```

---

### 🎯 نکات کلیدی که در این README لحاظ شد:
۱. **معرفی قابلیت‌های وب:** توضیح دادیم که چطور می‌توان از طریق مرورگر فایل PDF آپلود کرد و به صورت بصری مختصات تصاویر را دید.
۲. **تغییر مسیر نصب:** از آنجا که پروژه به سمت وب رفته، تأکید بر نصب `requirements-web.txt` و اجرای `start.bat` است.
۳. **حفظ نصب آفلاین:** به اسکریپت‌های `download_offline.bat` و `install_offline.bat` که زحمت کشیده بودید اشاره شد تا کاربران بدون اینترنت هم راحت باشند.
۴. **ساختار پوشه‌ها:** ساختار کاملاً واقعی و به‌روز شده (شامل `grounding` و `book_agent`) جایگزین ساختار قدیمی شد.