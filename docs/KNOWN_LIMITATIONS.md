# Known Limitations and Verification Notes

[Back to README](../README.md)

This document records limitations visible in the repository source at the time these docs were reviewed. It is not a promise that every issue is fixed in a later commit.

## 1. Structured editor route/template mismatch

The FastAPI app defines a `/structured-editor` route that renders `structured_editor.html`, but that template is not present in the current repository tree. The structured page API endpoints exist, but the dedicated structured editor page cannot render until the missing template is added or the route is changed.

The OCR editor also includes a visual mode and frontend hooks related to page images/structured elements. Verify that mode against a real project before relying on it as a complete structured-data editor.

## 2. Book Builder page is a placeholder

The `/book-builder` page currently displays a "under development" placeholder. The backend Book Builder Agent and its streaming endpoint are present, and the agent writes `output/final_book.md`, but the UI page does not yet provide a completed export workflow.

## 3. Export formats

The implemented documented output is Markdown (including Markdown image links), classic-flow OCR/translation/bilingual Markdown and structured JSON. The current Book Builder page describes EPUB and PDF export as future work; do not assume EPUB/PDF book export is implemented.

## 4. Model-dependent grounding

The grounding parser expects model output containing supported tags and coordinate values. It maps headings, formulas, images and tables explicitly; unrecognized tags are treated as paragraphs. It does not guarantee semantic detection of every figure, chart, formula or table. Review structured results and crop assets.

## 5. Checkpoint behavior

Classic OCR, classic translation and the Book Builder Agent use separate progress files. Checkpoint files are local runtime state. If inputs or structured records are replaced, old checkpoints may no longer represent the current dataset. Review or reset the relevant checkpoint before rerunning.

The Book Builder Agent clears its checkpoint after successful assembly. Its checkpoint currently tracks the last completed page and context; it is not a complete content-hash-based cache invalidation system.

## 6. Offline scope

The default Ollama model calls are local. The application also includes an optional DeepSeek API translation engine, which sends source text to a remote endpoint when selected and configured. The Python offline wheel bundles cover Windows x64 with Python 3.10 and 3.13 only. Ollama and model weights must be installed/transferred separately.

## 7. Web security

The server is launched on `127.0.0.1`, suitable for local desktop use. The application has configuration endpoints that can write `config.py`; it should not be exposed to untrusted networks without authentication, authorization, CSRF protections and a security review.

## 8. Repository hygiene

The current repository tree includes Python bytecode cache files under `__pycache__`. These are generated artifacts and should generally be removed from version control and excluded with `.gitignore`.
