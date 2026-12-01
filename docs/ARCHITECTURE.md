# Architecture

[Back to README](../README.md)

## Scope

The repository currently contains two related but distinct processing flows:

1. The **classic flow**, implemented mainly in `main.py`, which performs OCR over page images, writes Markdown, supports human editing, and translates OCR text.
2. The **structured flow**, implemented in `grounding/` and `book_agent/`, which extracts page elements with bounding boxes, persists them as JSON, crops selected regions and assembles a Markdown book.

The FastAPI application in `web/app.py` exposes the dashboard and coordinates these operations.

## Main components

| Component | Responsibility |
|---|---|
| `config.py` | Project metadata, source/target languages, model names, Ollama URL, generation options and runtime paths |
| `prompts.py` | Classic OCR and translation prompts |
| `main.py` | Ollama HTTP calls, optional DeepSeek API translation, OCR cleanup, translation, retry/fallback and classic checkpoints |
| `pdf_converter.py` | Rasterizes PDF pages into images using PyMuPDF |
| `web/app.py` | FastAPI routes, uploads, task streaming, editors, configuration endpoints and structured-flow endpoints |
| `web/run.py` | Starts Uvicorn on loopback |
| `grounding/prompts.py` | Prompt for structured document extraction |
| `grounding/extractor.py` | Calls the OCR model, parses typed elements and normalized coordinates, and invokes cropping |
| `grounding/schema.py` | Pydantic `Page` and `Element` models |
| `grounding/structured_store.py` | Saves and loads one JSON record per page |
| `grounding/image_cropper.py` | Crops image, formula and table regions |
| `book_agent/translator.py` | Translates text-bearing structured elements using the classic translation function |
| `book_agent/composer.py` | Converts ordered page elements into Markdown |
| `book_agent/agent.py` | Coordinates structured translation, checkpointing and final Markdown assembly |

## Classic flow

1. The user uploads page images or converts a PDF into page images.
2. `main.py` calls the configured Ollama OCR model with `OCR_PROMPT`.
3. OCR output is cleaned and stored in page-aware Markdown files under `output/`.
4. The user can edit the OCR Markdown in the Web UI before translation.
5. Translation uses the configured prompt and previous-page context.
6. If the primary Ollama translator returns no usable result, `main.py` tries the configured backup model.
7. The classic translation checkpoint is stored separately so an interrupted translation can continue.

When the DeepSeek API engine is selected, the application sends the translation prompt and source text to the configured remote endpoint. A failed API call falls back to local Ollama.

## Structured flow

### Extraction

`grounding.extractor.extract_page()`:

- reads the source image dimensions;
- calls the configured OCR model with `GROUNDING_PROMPT`;
- parses model tags and coordinate tuples;
- normalizes coordinates to the 0–1 range;
- crops elements typed as `image`, `formula_block` or `table`;
- stores the page and its elements through `StructuredStore`.

Supported schema element types are `heading`, `paragraph`, `formula`, `formula_block`, `image`, `table`, `list`, `caption` and `footnote`. The current parser explicitly maps model tags for headings, formulas, images and tables; unrecognized tags become paragraphs. Actual extraction quality depends on model output and should be reviewed.

### Persistence

Structured pages are written as:

`output/structured/page_NNN.json`

Cropped assets are written under:

`output/assets/`

The page JSON includes the source image filename and dimensions, ordered elements, normalized bounding boxes, extraction model, timestamp and raw model output.

### Translation and assembly

`BookBuilderAgent` loads structured page records, translates text-bearing elements (paragraphs, headings, lists and captions), saves the updated page JSON and advances `output/checkpoint_agent.json`. It then composes the pages into:

`output/final_book.md`

The composer emits Markdown image links relative to the `assets/` directory. Formula blocks are wrapped in display-math delimiters when necessary.

## Runtime directory model

The project creates runtime folders from the paths in `config.py`.

| Path | Purpose |
|---|---|
| `input/` | Uploaded or converted page images |
| `output/` | Main generated files |
| `output/logs/` | Application log |
| `output/json/` | Classic-flow JSON output |
| `output/temp/` | Temporary processing files |
| `output/structured/` | Structured page JSON records |
| `output/assets/` | Cropped page elements |
| `output/checkpoint.json` | Classic OCR checkpoint |
| `output/checkpoint_translate.json` | Classic translation checkpoint |
| `output/checkpoint_agent.json` | Structured agent checkpoint |

The exact set of files depends on which flow has been run.

## Local services and trust boundaries

- Web UI: `127.0.0.1:8000`.
- Ollama generation API: `127.0.0.1:11434`.
- Optional remote translation: DeepSeek API, when explicitly configured and selected.

The application is local-first, not unconditionally network-isolated. Do not expose the Web UI to an untrusted network without adding authentication, authorization and deployment hardening. The configuration editor can modify `config.py`; keep the service bound to loopback for personal use.

## Design constraints and extension points

- Keep model names and project paths in `config.py`.
- Keep classic prompts in `prompts.py` and grounding prompts in `grounding/prompts.py`.
- Keep structured data compatible with `Page` and `Element` schemas.
- Keep the classic and structured checkpoints independent.
- Validate extraction and crop coordinates against source images.
- When changing a route, update its matching Jinja template and frontend JavaScript.
