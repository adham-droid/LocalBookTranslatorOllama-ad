# LocalBookTranslatorOllama

[فارسی](README_FA.md) · [Architecture](docs/ARCHITECTURE.md) · [Installation](docs/INSTALLATION.md) · [User guide](docs/USER_GUIDE.md) · [Contributing](CONTRIBUTING.md)

A local-first book processing and translation application built with Python, Ollama and FastAPI. It supports scanned-page OCR, human review, context-aware translation, structured page extraction with bounding boxes, and Markdown book assembly.

> **Project status:** actively evolving. The classic OCR/translation workflow and the newer structured-grounding workflow coexist. Some planned export/UI features are not complete; see [Known limitations](docs/KNOWN_LIMITATIONS.md).

## What it does

- **Web dashboard:** local FastAPI interface served at `http://127.0.0.1:8000`.
- **PDF ingestion:** convert PDF pages to images with PyMuPDF.
- **Image ingestion:** upload PNG, JPG/JPEG, BMP, TIFF and WebP page images.
- **OCR:** run a local vision/OCR model through Ollama and save page-aware Markdown.
- **Human-in-the-loop review:** edit OCR output before translation; the editor also provides a visual page mode.
- **Context-aware translation:** translate page content with previous-paragraph context, retries and a backup Ollama model.
- **Structured grounding:** extract typed page elements and normalized bounding boxes; crop image, formula and table regions into separate assets.
- **Structured persistence:** store page data as JSON and maintain a separate checkpoint for the Book Builder Agent.
- **Markdown outputs:** generate OCR, translated, bilingual and structured-book Markdown files.

## Processing paths

### Classic OCR and translation

```text
PDF / page images
      ↓
PDF-to-image conversion (when needed)
      ↓
Ollama OCR → OCR Markdown
      ↓
Human review and correction
      ↓
Ollama translation (or optional DeepSeek API)
      ↓
Translated / bilingual Markdown
```

### Structured extraction and book assembly

```text
Page images
    ↓
Grounding extraction through Ollama
    ↓
Typed elements + normalized bounding boxes
    ↓
JSON page records + cropped assets
    ↓
Book Builder Agent
    ├─ translate text elements
    └─ compose page elements into Markdown
    ↓
output/final_book.md
```

These are separate processing paths. The structured workflow does not silently replace the classic OCR workflow.

## Default models

The defaults are defined in [config.py](config.py) and can be changed there or through the configuration page in the Web UI.

| Role | Default |
|---|---|
| OCR / grounding | `deepseek-ocr:3b` |
| Main translator | `gemma4Translate:latest` |
| Backup translator | `translategemma:4b` |

Models must be installed in Ollama separately. Model names are configurable; these defaults are not a guarantee that every Ollama installation has the models available.

## Requirements

- Windows, Linux or macOS with Python **3.10+**.
- [Ollama](https://ollama.com/) installed and running locally.
- The model(s) selected in `config.py` pulled into Ollama.
- Enough RAM/VRAM for the selected models. Resource requirements depend on model quantization and context length.
- Python packages from `requirements-web.txt` for the Web UI.

The supplied offline wheel bundles and batch installer target **Windows x64 with Python 3.10 or 3.13**. They are not universal offline installers for Linux/macOS or other Python versions.

## Quick start

1. Clone the repository:

   ```bash
   git clone https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama.git
   cd LocalBookTranslatorOllama
   ```

2. Install Python dependencies:

   ```bash
   python -m pip install -r requirements-web.txt
   ```

3. Install and start Ollama. Pull the configured models, for example:

   ```bash
   ollama pull deepseek-ocr:3b
   ollama pull gemma4Translate:latest
   ollama pull translategemma:4b
   ```

4. Review the book metadata, language settings and model names in `config.py`.

5. On Windows, run:

   ```bat
   start.bat
   ```

   Or on any supported OS:

   ```bash
   python web/run.py
   ```

6. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

For detailed platform and offline installation steps, see [Installation](docs/INSTALLATION.md).

## Basic workflow

1. Open the dashboard and upload page images, or upload a PDF and convert it to page images.
2. Run OCR.
3. Review and correct the OCR Markdown before translation.
4. Choose the translation engine and start translation.
5. Compare source and translated pages in the translation view.
6. Download the bilingual Markdown where needed.
7. For the structured path, run grounding extraction and then the Book Builder Agent; the current assembled output is `output/final_book.md`.

See the [User guide](docs/USER_GUIDE.md) for workflow details and output locations.

## Repository layout

```text
.
├── config.py                 # Project, model, language and path configuration
├── main.py                   # Classic OCR and translation engine
├── prompts.py                # OCR and translation prompts
├── pdf_converter.py          # PDF page rasterization
├── web/
│   ├── app.py                # FastAPI routes and task orchestration
│   ├── run.py                # Uvicorn launcher
│   ├── templates/            # Web UI pages
│   └── static/               # CSS, JavaScript and local vendor assets
├── grounding/
│   ├── extractor.py          # Structured extraction and bbox parsing
│   ├── schema.py             # Page and element data models
│   ├── image_cropper.py      # Crop image/table/formula regions
│   └── structured_store.py   # JSON page storage
├── book_agent/
│   ├── agent.py              # Translation and assembly orchestration
│   ├── translator.py         # Structured element translation
│   └── composer.py           # Markdown composition
├── input/                    # Runtime input images and PDFs/pages
├── output/                   # Runtime results and checkpoints
├── requirements-web.txt
└── requirements.txt
```

Runtime directories are created by the application as needed. Do not commit personal books, API keys, generated outputs or local model files.

## Privacy and network behavior

The default OCR and translation route uses the local Ollama service at `127.0.0.1:11434`; the Web UI binds to `127.0.0.1:8000`. The application also contains an **optional DeepSeek API translation mode**. If that mode is selected and configured, text is sent to the configured remote API. Therefore, do not describe every possible run as strictly offline: use Ollama mode and keep API mode disabled for local-only processing.

Treat `config.py` as sensitive if you enter an API key there. Never commit a real key. Prefer a local, untracked configuration and rotate any key that has been exposed.

## Documentation

- [Installation and offline setup](docs/INSTALLATION.md)
- [User guide](docs/USER_GUIDE.md)
- [Architecture and data flow](docs/ARCHITECTURE.md)
- [Known limitations and verification notes](docs/KNOWN_LIMITATIONS.md)
- [Contributing](CONTRIBUTING.md)

## License

This repository declares **GNU General Public License v3.0 (GPL-3.0)**. See [LICENSE](LICENSE). Third-party assets bundled in `web/static/vendor` may have their own licenses; consult their upstream license notices before redistribution.

## Contributing

Bug reports, reproducible test cases, OCR/translation prompt improvements, documentation fixes and pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md).

If this project is useful, please ⭐ star the repository and share feedback or improvements:
https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama
