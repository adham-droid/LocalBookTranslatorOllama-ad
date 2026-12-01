# User Guide

[Back to README](../README.md)

## Before you start

1. Start Ollama.
2. Confirm the configured OCR and translation models are installed.
3. Start the application and open `http://127.0.0.1:8000`.
4. Set the book title, topic, languages and model names in the configuration page or `config.py`.

The dashboard includes a local Ollama status indicator and counters for input images, OCR pages and translated pages.

## A. Classic OCR and translation workflow

### Step 1 — Add source pages

You can add pages in either of two ways:

- **Upload images:** drag files into the dashboard upload area or select them. Accepted extensions are PNG, JPG, JPEG, BMP, TIF, TIFF and WebP. The upload endpoint enforces a 20 MB per-image limit.
- **Convert a PDF:** select a PDF in the PDF conversion panel and start conversion. Pages are rasterized into images in the `input/` folder. Conversion uses the configured PDF DPI and image format.

Use clear, correctly ordered page images. The application sorts filenames using the last number found in each filename, so names such as `page_1.png`, `page_2.png` and `page_10.png` are preferable.

### Step 2 — Run OCR

Select **Start OCR** on the dashboard. The configured OCR model processes the page images and the application writes page-aware OCR Markdown under `output/`.

OCR is model-generated text. Check page numbers, headings, tables, symbols, mathematical notation and unusual typography rather than assuming every page is perfect.

### Step 3 — Review OCR

Open the OCR editor. Review and correct the extracted Markdown before translation. This manual pass is important for technical books: a mistranscribed variable, minus sign, decimal point or equation can change the meaning of a paragraph.

The editor provides text/preview editing and a visual mode. Use the math correction action where appropriate, then save your changes.

### Step 4 — Translate

Return to the dashboard and choose the translation engine:

- **Ollama:** local translation using `TRANSLATE_MODEL`; if it fails to return usable text, the configured backup model is tried.
- **DeepSeek API:** optional remote translation. The source text and translation prompt are sent to the configured API. Do not select this mode for a fully local workflow.

Start translation and monitor progress in the dashboard. The classic translation process stores a checkpoint so it can continue after an interruption.

### Step 5 — Review and export

Open the translation view to compare original OCR text and Persian translation page by page. Use the bilingual download action to generate/download the bilingual Markdown file.

## B. Structured extraction and Book Builder workflow

This is a separate path from classic OCR.

### Step 1 — Prepare page images

The grounding extractor works from page images in `input/`. It does not take a PDF directly; convert the PDF to images first if necessary.

### Step 2 — Run structured extraction

The grounding operation calls the configured OCR model with the grounding prompt. The parser converts supported model tags and coordinates into typed elements. Bounding boxes are normalized to the 0–1 range.

Image, formula-block and table regions are cropped into `output/assets/`. Structured page records are saved as:

`output/structured/page_NNN.json`

Extraction results are model-dependent. Inspect the source page and extracted elements; bounding boxes and element classification can be wrong or incomplete.

### Step 3 — Edit structured data where supported

The backend exposes structured-page read and update endpoints. The schema contains the page image, element order, type, content, bounding box, asset path, translation and status. Use the available structured editor only when its UI route/template is present in the checked-out version; see [Known limitations](KNOWN_LIMITATIONS.md).

### Step 4 — Run the Book Builder Agent

The agent translates text-bearing elements (paragraphs, headings, lists and captions), retains non-text assets and composes the page elements into Markdown.

The assembled file is written to:

`output/final_book.md`

The agent uses `output/checkpoint_agent.json` to store its last completed page and context. If you change the structured page records after a completed run, review/reset the agent checkpoint before rerunning so the agent does not skip pages based on stale progress.

## Output files and folders

The exact files depend on the workflow and configured book title.

| Location | Contents |
|---|---|
| `input/` | Uploaded and PDF-converted page images |
| `output/*.ocr.full.md` | Full classic OCR text |
| `output/*.translation.full.md` | Full classic translation |
| `output/*.bilingual.md` | Bilingual Markdown |
| `output/structured/page_NNN.json` | Structured page records |
| `output/assets/` | Cropped images, formula regions and tables |
| `output/final_book.md` | Structured Book Builder output |
| `output/logs/translator.log` | Classic engine log |
| `output/checkpoint_translate.json` | Classic translation progress |
| `output/checkpoint_agent.json` | Structured agent progress |

## Quality-control checklist

- Check that all source pages are present and in the intended order.
- Compare OCR output against the original image, especially equations and tables.
- Correct OCR before translating.
- Verify technical terminology and variable names in the translation.
- Inspect cropped assets for missing borders or excessive whitespace.
- Check image links in the final Markdown relative to the output folder.
- Keep a copy of the original PDF and page images.

## Important safety and privacy notes

- The Web UI is intended for local use and binds to loopback. Do not expose it to a public or untrusted network without adding authentication and deployment hardening.
- Do not use the optional API engine if source text must remain on the computer.
- Do not put real API keys, private books or generated personal data into public commits.
