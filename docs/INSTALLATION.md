# Installation

[Back to README](../README.md)

## 1. Prerequisites

- Python 3.10 or later.
- Ollama installed and running.
- The Ollama models configured in `config.py`.
- Disk space for input PDFs, rasterized pages, generated Markdown, JSON records and cropped image assets.

The model memory requirement is determined by the selected models, their quantization and context settings. There is no single VRAM minimum that applies to every model.

## 2. Clone the repository

```bash
git clone https://github.com/adham-droid/LocalBookTranslatorOllama-ad.git
cd LocalBookTranslatorOllama-ad
```

## 3. Install Python dependencies

Install the Web UI dependency set:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-web.txt
```

The classic command-line core has a smaller `requirements.txt`, but the Web UI also needs FastAPI, Uvicorn, Jinja2, multipart handling, Pillow and PyMuPDF. For the full application, install `requirements-web.txt`.

Optional: create and activate a virtual environment before installing packages.

### Windows virtual environment example

```powershell
py -3.10 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements-web.txt
```

## 4. Install and prepare Ollama

Install Ollama from [ollama.com](https://ollama.com/) and make sure its local service is running.

The defaults in `config.py` are:

```text
OCR_MODEL       = deepseek-ocr:3b
TRANSLATE_MODEL = gemma4Translate:latest
BACKUP_MODEL    = translategemma:4b
```

Pull the default models:

```bash
ollama pull deepseek-ocr:3b
ollama pull gemma4Translate:latest
ollama pull translategemma:4b
```

If you use different models, edit `config.py` or use the configuration page in the Web UI. Confirm that each configured model name exactly matches the name reported by `ollama list`.

Check that Ollama responds locally:

```bash
ollama list
```

## 5. Configure the project

Before processing a book, review these values in `config.py`:

- `BOOK_TITLE`: title used to name classic-flow output files.
- `BOOK_TOPIC`: subject context supplied to the translator.
- `SOURCE_LANGUAGE` and `TARGET_LANGUAGE`.
- `OCR_MODEL`, `TRANSLATE_MODEL` and `BACKUP_MODEL`.
- `PDF_DPI` and `PDF_IMAGE_FORMAT`.

The application currently defines a DeepSeek API configuration as an optional translation route. Cloud is disabled by default. Only explicit BOOK_TRANSLATOR_ENABLE_CLOUD=1 and DEEPSEEK_API_KEY enable the optional route. Never commit a real API key.

## 6. Start the Web UI

### Windows

Double-click `start.bat`, or run it from Command Prompt.

The script prefers the local .venv, checks dependencies, and starts the server. It never installs dependencies automatically; open the printed loopback URL manually.

### Linux / macOS

From the repository root:

```bash
python web/run.py
```

Open:

`http://127.0.0.1:8000`

Stop the server with Ctrl+C in the terminal.

## 7. Offline installation on Windows

The repository contains wheel bundles for **Windows x64 / Python 3.10** and **Windows x64 / Python 3.13**.

On a computer with internet access:

1. Make sure the repository and `requirements-web.txt` are up to date.
2. Run `download_offline.bat`.
3. Wait for both Python-version wheel sets to finish downloading.
4. Copy the repository, including the complete `requirements offline\` folder, to the offline Windows computer using removable storage.

On the offline computer:

1. Install Python 3.10 or Python 3.13 (64-bit).
2. Open the project folder.
3. Run `install_offline.bat`.
4. Start the app with `start.bat`.

The offline installer selects the wheel folder based on the detected Python version and uses pip with `--no-index`. It does not install Ollama or download model weights. Transfer/install Ollama and all required model files separately before disconnecting from the internet.

The checked-in wheel folder may contain multiple versions of some packages. If installation reports dependency conflicts, regenerate the wheel bundles from the current requirements file rather than assuming every bundled wheel is the selected version.

## 8. Offline model preparation

Ollama models are separate from Python wheels. On a connected machine, download the exact model tags required by your configuration, then follow Ollama's supported model transfer procedure for your target operating system. Verify each model is available with `ollama list` on the offline machine.

## Troubleshooting

### The dashboard does not open

- Confirm the terminal reports that Uvicorn started.
- Check whether port 8000 is already in use.
- Open `http://127.0.0.1:8000` manually.
- Read the terminal output for import or dependency errors.

### The dashboard reports Ollama is unavailable

- Start Ollama.
- Verify that the local Ollama service responds on `127.0.0.1:11434`.
- Run `ollama list` and confirm the configured models exist.

### Model not found

The configured model tag must match an installed Ollama tag exactly. Update `config.py` or pull the requested tag.

### PDF conversion fails

Confirm PyMuPDF is installed and the PDF is not encrypted. High DPI conversion can consume significant disk space and memory; reduce `PDF_DPI` in `config.py` if necessary.

### Upload rejected

The image upload endpoint accepts PNG, JPG/JPEG, BMP, TIFF and WebP files up to 20 MB each. Convert unsupported formats before upload.

## Offline bundle verification

See [RELEASE_VALIDATION.md](RELEASE_VALIDATION.md). The inherited wheels are not yet cleared for release. Separate Windows CI verifies local resolution and hash-locked installation; it is not an air-gap certification.
