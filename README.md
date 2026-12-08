# LocalBookTranslatorOllama

> **Independent fork — 2026-12-08.** Maintained by [adham-droid](https://github.com/adham-droid). Original project: [LocalBookTranslatorOllama by salehmohaghegh-glitch](https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama). Original authorship, copyright notices, Git history and GPL v3 license are retained. This fork is not an official upstream release or endorsement. See [attribution](NOTICE.md), [compliance and release gates](docs/COMPLIANCE.md), [security](SECURITY.md), [technical baseline](docs/TECHNICAL_BASELINE.md) and [change history](CHANGELOG.md). **Binary distribution compliance is not yet verified; no new installer release until the release gates are satisfied.**

[فارسی](README_FA.md) · [Architecture](docs/ARCHITECTURE.md) · [Installation](docs/INSTALLATION.md) · [User Guide](docs/USER_GUIDE.md) · [Known Limitations](docs/KNOWN_LIMITATIONS.md) · [Contributing](CONTRIBUTING.md)

**LocalBookTranslatorOllama** is a local-first book OCR, translation, and document-processing application built with Python, [Ollama](https://ollama.com/), and FastAPI.

It provides two processing paths:

- A **Classic OCR and Translation** pipeline for extracting page text, reviewing OCR results, and translating content.
- A **Structured Grounding and Book Builder** pipeline for extracting page elements, bounding boxes, and image regions, then translating and assembling them into a Markdown document.

The application is designed to run local vision and language models through Ollama. An optional remote DeepSeek API translation engine is also available.

> **Project status:** Actively evolving. The two processing paths coexist, but they do not have identical capabilities. Structured extraction is model-dependent, the dedicated Structured Editor page is not currently complete, and EPUB/PDF book export is not implemented. See [Known Limitations](docs/KNOWN_LIMITATIONS.md).

---

## Contents

- [Features](#features)
- [Processing Architecture](#processing-architecture)
- [Default Models](#default-models)
- [Requirements](#requirements)
- [Quick Start](#quick-start)
- [Web Application Workflow](#web-application-workflow)
- [Classic Command-Line Workflow](#classic-command-line-workflow)
- [Input and Output Structure](#input-and-output-structure)
- [Configuration](#configuration)
- [Offline Installation](#offline-installation)
- [Privacy and Security](#privacy-and-security)
- [Limitations](#limitations)
- [Repository Structure](#repository-structure)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### OCR and document ingestion

- Convert PDF pages into images using PyMuPDF.
- Upload scanned page images in PNG, JPG, JPEG, BMP, TIFF, and WebP formats.
- Process page images using vision/OCR models through Ollama.
- Preserve page-oriented OCR output in Markdown.
- Review and correct extracted text before translation.

### Translation

- Translate extracted text using locally hosted Ollama models.
- Use previous-paragraph context to improve translation continuity.
- Retry failed translation requests.
- Configure a backup translation model.
- Optionally use the remote DeepSeek API as a translation engine.
- Save translation progress in checkpoint files.

### Structured extraction

- Extract typed page elements from model output.
- Parse supported element labels and bounding-box coordinates.
- Normalize coordinates to the range 0–1.
- Store structured page data as JSON.
- Crop detected image, formula, and table regions into separate image assets.
- Preserve the original model response for inspection.

### Book assembly

- Translate text-bearing structured elements.
- Retain image and other non-text regions as assets.
- Compose extracted elements in their recorded reading order.
- Generate a Markdown document from structured pages.
- Resume interrupted processing using a separate agent checkpoint.

### Local Web UI

- FastAPI-based dashboard.
- Live operation progress and status updates.
- Image and PDF upload.
- OCR text editing and preview.
- Visual page inspection with bounding-box overlays.
- Translation review.
- Configuration editing.
- Markdown output access.

---

## Processing Architecture

The project contains two distinct processing paths.

### 1. Classic OCR and Translation

The Classic pipeline is implemented primarily in `main.py` and is suitable for the traditional page-by-page OCR and translation workflow.

```text
PDF or page images
        |
        v
PDF-to-image conversion (if required)
        |
        v
Ollama OCR
        |
        v
OCR Markdown
        |
        v
Human review and correction
        |
        v
Translation
   |             |
   v             v
Ollama       DeepSeek API
   |
   v
Translated Markdown
        |
        v
Bilingual Markdown
```

The Classic pipeline supports:

- Page image discovery and ordering.
- OCR using a configured Ollama vision model.
- Streaming model responses.
- Context-aware translation.
- Retry and backup-model handling.
- Translation checkpoints.
- Markdown and JSON output.

The Classic engine can be run independently through `main.py`.

### 2. Structured Grounding and Book Builder

The newer structured pipeline extracts page elements and their approximate locations before translation and assembly.

```text
Page images
     |
     v
Grounding extraction through Ollama
     |
     v
Element labels and coordinates
     |
     v
Structured page records (JSON)
     |
     +------> Cropped image assets
     |
     v
Book Builder Agent
     |
     +------> Translate text elements
     |
     +------> Preserve non-text elements
     |
     v
Markdown composition
     |
     v
output/final_book.md
```

The structured pipeline consists of:

- `grounding/extractor.py`: model invocation and parsing.
- `grounding/schema.py`: structured page and element data models.
- `grounding/image_cropper.py`: cropping image, formula, and table regions.
- `grounding/structured_store.py`: JSON persistence.
- `book_agent/translator.py`: translation of supported text elements.
- `book_agent/composer.py`: Markdown composition.
- `book_agent/agent.py`: processing orchestration and checkpoint management.

**Important distinction:** The Web UI's main OCR and translation operations use the structured pipeline. The standalone Classic workflow in `main.py` is a separate processing path. The Web UI also maintains compatibility with some older Markdown-based editor and viewer functions.

The dedicated `/api/grounding/stream` endpoint provides a separate structured-extraction operation.

---

## Default Models

The default model tags are defined in `config.py`.

| Role | Configuration | Default |
|---|---|---|
| OCR and Grounding | `OCR_MODEL` | `deepseek-ocr:3b` |
| Main Translator | `TRANSLATE_MODEL` | `gemma4Translate:latest` |
| Backup Translator | `BACKUP_MODEL` | `translategemma:4b` |

These are configuration defaults, not bundled model weights.

Install the required models separately through Ollama:

```bash
ollama pull deepseek-ocr:3b
ollama pull gemma4Translate:latest
ollama pull translategemma:4b
```

Verify installed models:

```bash
ollama list
```

You can change model names in `config.py` or through the Web UI configuration page.

The model tag in the configuration must match an installed Ollama model tag.

> Model quality, supported output formats, processing speed, and memory requirements depend on the selected model, its quantization, and its context settings.

---

## Requirements

### Software

- Windows, Linux, or macOS.
- Python 3.10 or later.
- [Ollama](https://ollama.com/) installed and running locally.
- The configured Ollama models downloaded and available.
- Python dependencies installed from the appropriate requirements file.

### Hardware

There is no single minimum VRAM or RAM requirement for every supported model.

Resource usage depends on:

- Model architecture and parameter count.
- Model quantization.
- Context length.
- Image resolution.
- Number of concurrently processed tasks.

Use models that fit the available system memory and GPU memory.

### Python dependencies

The repository provides two dependency files:

- `requirements.txt`: dependencies for the Classic command-line core.
- `requirements-web.txt`: dependencies for the full Web UI and its processing components.

For the full application, install:

```bash
python -m pip install -r requirements-web.txt
```

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/adham-droid/LocalBookTranslatorOllama-ad.git

cd LocalBookTranslatorOllama-ad
```

### 2. Create a virtual environment (recommended)

Windows:

```powershell
py -3.10 -m venv .venv

.venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip

python -m pip install -r requirements-web.txt
```

### 4. Install and start Ollama

Install Ollama from:

https://ollama.com/

Make sure the local Ollama service is running.

### 5. Download the models

```bash
ollama pull deepseek-ocr:3b

ollama pull gemma4Translate:latest

ollama pull translategemma:4b
```

### 6. Configure the project

Open `config.py` and review:

- Book title and subject.
- Source and target languages.
- OCR model.
- Main and backup translation models.
- PDF conversion settings.

Do not enter a real API key into a file that may be committed or shared.

### 7. Start the Web UI

Windows:

```bat
start.bat
```

Linux/macOS:

```bash
python web/run.py
```

Open the dashboard:

http://127.0.0.1:8000

The default server listens on the loopback interface.

For detailed installation and offline setup instructions, see [docs/INSTALLATION.md](docs/INSTALLATION.md).

---

## Web Application Workflow

The Web UI is the primary graphical interface.

### 1. Prepare source pages

You can provide source material in two ways.

**Image upload**

The dashboard accepts:

- PNG
- JPG / JPEG
- BMP
- TIF / TIFF
- WebP

The image upload endpoint enforces a 20 MB per-file limit.

**PDF upload**

The PDF upload endpoint accepts PDF files up to 50 MB.

The dashboard converts PDF pages into PNG images in the `input/` directory. The current Web UI conversion path uses a fixed 300 DPI and removes the uploaded PDF after successful conversion.

**Important:** Keep a separate copy of the original PDF before conversion.

### 2. Run OCR

Start OCR from the dashboard.

The Web UI uses the structured Grounding extractor to process page images. It attempts to identify page elements and their positions, stores structured JSON records, and also generates Markdown content for the OCR editor.

### 3. Review OCR output

Open the OCR editor to:

- Inspect extracted Markdown.
- Correct recognition errors.
- Preview formatted content.
- Inspect page images and available bounding-box overlays.
- Save the edited OCR text.

OCR output is model-generated and should not be treated as error-free.

### 4. Run translation

Choose a translation engine:

- **Ollama:** local model execution.
- **DeepSeek API:** optional remote translation.

The Web UI's translation operation uses the Book Builder Agent and structured page records. It translates supported text-bearing elements and composes the result into Markdown.

The Classic command-line engine uses its own page-oriented translation implementation.

### 5. Review the result

Use the translation view to compare original OCR text and translated content.

The Book Builder Agent writes:

```text
output/final_book.md
```

The Web UI also copies the assembled result to the configured full translation Markdown output for compatibility with the existing translation viewer.

### 6. Inspect generated assets

Structured extraction may generate cropped image assets under:

```text
output/assets/
```

Review these files to check whether the detected figures, formulas, and tables have been cropped correctly.

For more details, see [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

---

## Classic Command-Line Workflow

The Classic processing engine can be run independently of the Web UI.

Its main entry point is:

```bash
python main.py
```

The Classic workflow expects page images in:

```text
input/
```

The application discovers supported image files and orders them using the last number found in each filename.

Recommended naming:

```text
page_1.png
page_2.png
page_3.png
...
page_10.png
```

The Classic pipeline performs OCR, saves OCR output, and supports translation with context, retries, and a backup model.

Its principal output files are named using the configured `BOOK_TITLE`.

The Classic engine and the Web UI have separate orchestration and checkpoint behavior. Do not assume that a checkpoint from one workflow resumes the other.

---

## Input and Output Structure

The application uses the following main directories:

```text
LocalBookTranslatorOllama/
│
├── input/
│   ├── page_001.png
│   ├── page_002.png
│   └── ...
│
├── output/
│   ├── logs/
│   ├── json/
│   ├── temp/
│   ├── structured/
│   │   ├── page_001.json
│   │   └── ...
│   │
│   ├── assets/
│   │   ├── page_001_image_01.png
│   │   └── ...
│   │
│   ├── final_book.md
│   ├── checkpoint.json
│   ├── checkpoint_translate.json
│   └── checkpoint_agent.json
│
├── grounding/
├── book_agent/
├── web/
├── config.py
├── main.py
├── prompts.py
├── pdf_converter.py
├── requirements.txt
└── requirements-web.txt
```

### Important output files

| Path | Description |
|---|---|
| `output/*.ocr.md` | Classic OCR Markdown |
| `output/*.fa.md` | Classic translated Markdown |
| `output/*.ocr.full.md` | Full OCR Markdown |
| `output/*.translation.full.md` | Full translation Markdown |
| `output/*.bilingual.md` | Bilingual Markdown |
| `output/structured/page_NNN.json` | Structured page records |
| `output/assets/` | Cropped image, formula, and table assets |
| `output/final_book.md` | Structured Book Builder output |
| `output/checkpoint.json` | Classic processing checkpoint |
| `output/checkpoint_translate.json` | Classic translation checkpoint |
| `output/checkpoint_agent.json` | Book Builder Agent checkpoint |
| `output/logs/translator.log` | Classic engine log |

Actual filenames depend on the configured book title and the workflow being used.

Runtime data is local to the project. The `.gitignore` file excludes input/output runtime contents, Python caches, virtual environments, and selected local secret files. This does not remove files that were already tracked by Git.

---

## Configuration

Project configuration is stored in:

```text
config.py
```

### Book metadata

| Setting | Purpose |
|---|---|
| `BOOK_TITLE` | Book title |
| `BOOK_TOPIC` | Subject context for translation |
| `SOURCE_LANGUAGE` | Source language |
| `TARGET_LANGUAGE` | Target language |

### Model configuration

| Setting | Purpose |
|---|---|
| `OCR_MODEL` | OCR and Grounding model |
| `TRANSLATE_MODEL` | Main translation model |
| `BACKUP_MODEL` | Backup translation model |

### Generation and retry settings

| Setting | Purpose |
|---|---|
| `MAX_RETRY` | Maximum retry count |
| `TEMPERATURE` | Ollama generation temperature |
| `TOP_P` | Top-p sampling |
| `TOP_K` | Top-k sampling |
| `REPEAT_PENALTY` | Repetition penalty |
| `NUM_PREDICT` | Maximum generated token count |
| `TIMEOUT` | Request timeout |
| `USE_CONTEXT` | Context usage setting |
| `CONTEXT_PARAGRAPHS` | Number of previous paragraphs used for context |

### PDF conversion settings

The configuration file defines:

```python
PDF_DPI = 600
PDF_IMAGE_FORMAT = "png"
PDF_PAGE_PREFIX = "page_"
PDF_OVERWRITE = False
```

These values are used by code paths that explicitly read these settings. The current Web UI PDF conversion path instead uses fixed values of 300 DPI, PNG format, and overwrite enabled. The two paths should not be assumed to behave identically.

### DeepSeek API configuration

The project contains an optional DeepSeek API translation route.

Its settings include:

```python
DEEPSEEK_API_KEY
DEEPSEEK_API_URL
DEEPSEEK_MODEL
DEEPSEEK_MAX_TOKENS
DEEPSEEK_TEMPERATURE
```

Use a valid key only if you intend to use the remote API.

The application currently stores this configuration in `config.py`. Treat that file as sensitive when it contains a real key. Do not commit or share it with credentials.

---

## Offline Installation

The repository includes offline Python wheel bundles for:

- Windows x64 / Python 3.10
- Windows x64 / Python 3.13

These bundles are intended to install Python dependencies without downloading packages on the offline computer.

### On a computer with internet access

1. Clone or update the repository.
2. Run:

   ```bat
   download_offline.bat
   ```

3. Wait for the wheel downloads to complete.
4. Copy the complete project directory, including the offline wheel folders, to the target computer.

### On the offline Windows computer

1. Install the matching 64-bit Python version.
2. Open the project directory.
3. Run:

   ```bat
   install_offline.bat
   ```

4. Start the application:

   ```bat
   start.bat
   ```

The offline Python installer does **not** install Ollama or transfer model weights.

Ollama and all required models must be installed or transferred separately. Confirm that the model tags are available locally before starting OCR or translation.

The supplied wheel bundles are specific to their supported Windows and Python combinations. They are not general-purpose offline installers for Linux, macOS, or arbitrary Python versions.

---

## Privacy and Security

### Local processing

The default Ollama service endpoint is:

```text
http://127.0.0.1:11434
```

The Web UI server listens on:

```text
http://127.0.0.1:8000
```

When using the local Ollama engine, model requests are sent to the local Ollama service.

### Optional remote API

If DeepSeek API translation is selected, source text and translation prompts are sent to the configured remote API endpoint.

Therefore, the application should not be described as unconditionally offline. For local-only processing, use Ollama and do not select the API engine.

### Important security precautions

- Do not expose the Web UI to public or untrusted networks.
- The current Web UI does not provide a complete authentication and authorization layer.
- Configuration endpoints can read and write `config.py`.
- The raw configuration endpoint can expose values stored in that file, including API credentials.
- Do not store real API keys in files that may be committed or shared.
- Keep private books, source scans, generated documents, and runtime logs out of public commits.
- Keep backups of original PDFs and page images.

A loopback binding reduces network exposure but does not replace authentication, authorization, CSRF protection, or a full security review.

---

## Limitations

The current implementation has several known limitations:

- Grounding quality depends on the selected vision model and its actual output format.
- The parser supports a specific tag-and-coordinate pattern; model output that does not match that pattern may not be parsed correctly.
- Element classification and bounding boxes are not guaranteed to be correct.
- Cropped image, formula, and table regions require manual inspection.
- The dedicated `/structured-editor` route references a template that is not present in the current repository.
- The `/book-builder` page is still a placeholder, although the backend Book Builder Agent exists.
- EPUB and PDF book export are not currently implemented.
- The Book Builder Agent currently uses the first page image filename as a temporary document title.
- Classic and structured processing use separate checkpoints.
- The Web UI PDF conversion behavior differs from the PDF settings declared in `config.py`.
- The Web UI deletes the uploaded PDF after successful conversion.
- The current configuration editor and API key handling need additional security hardening.

See [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) for the detailed verification notes.

---

## Repository Structure

```text
LocalBookTranslatorOllama/
│
├── main.py
│   └── Classic OCR and translation engine
│
├── config.py
│   └── Project, model, language, and path configuration
│
├── prompts.py
│   └── Classic OCR and translation prompts
│
├── pdf_converter.py
│   └── PDF page rasterization
│
├── grounding/
│   ├── extractor.py
│   │   └── Structured extraction and bounding-box parsing
│   ├── schema.py
│   │   └── Structured page and element models
│   ├── prompts.py
│   │   └── Grounding prompts
│   ├── image_cropper.py
│   │   └── Image, formula, and table cropping
│   └── structured_store.py
│       └── Structured JSON persistence
│
├── book_agent/
│   ├── agent.py
│   │   └── Book Builder orchestration
│   ├── translator.py
│   │   └── Structured element translation
│   └── composer.py
│       └── Markdown composition
│
├── web/
│   ├── app.py
│   │   └── FastAPI application and endpoints
│   ├── run.py
│   │   └── Web server launcher
│   ├── templates/
│   │   └── Web UI templates
│   └── static/
│       └── CSS, JavaScript, and vendor assets
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── INSTALLATION.md
│   ├── USER_GUIDE.md
│   └── KNOWN_LIMITATIONS.md
│
├── input/
├── output/
├── requirements.txt
├── requirements-web.txt
├── start.bat
├── download_offline.bat
├── install_offline.bat
├── README.md
├── README_FA.md
└── CONTRIBUTING.md
```

---

## Documentation

| Document | Description |
|---|---|
| [README.md](README.md) | Project overview and quick start |
| [README_FA.md](README_FA.md) | Persian project overview |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Architecture and processing paths |
| [INSTALLATION.md](docs/INSTALLATION.md) | Installation and offline setup |
| [USER_GUIDE.md](docs/USER_GUIDE.md) | Application usage |
| [KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | Known limitations and verification notes |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |

---

## Contributing

Contributions are welcome.

Useful contributions include:

- Grounding parser improvements and test cases.
- OCR and translation prompt improvements.
- Better page-element detection and crop accuracy.
- Translation quality improvements.
- Checkpoint and recovery improvements.
- Documentation corrections.
- Bug reports with reproducible steps.

Before submitting changes, review [CONTRIBUTING.md](CONTRIBUTING.md).

For OCR or Grounding changes, include representative model outputs and tests for the formats being parsed. Avoid claiming support for a model output format without a reproducible test case.

---

## License

This project is distributed under the **GNU General Public License v3.0 (GPL-3.0)**.

See [LICENSE](LICENSE) for the full license text.

Third-party libraries and assets may have separate licenses. Review their respective license notices before redistribution.

---

## Acknowledgements

This project builds on the local model ecosystem provided by [Ollama](https://ollama.com/) and the Python open-source community.

If the project is useful to you, consider starring the repository and sharing feedback:

https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama

### Fork offline-first policy

Local Ollama is the primary engine. Cloud calls are disabled by default even if a key exists; glossary and translation memory stay in the local workspace. See [offline-first policy and release gate](docs/OFFLINE_FIRST.md).
