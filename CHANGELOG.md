# Changelog

## Unreleased — 2026-12-08

- Identify the independent fork in English and Persian README files and point clone commands to the fork.
- Record upstream attribution and baseline commit; preserve existing GPL v3 LICENSE and Git history.
- Add security reporting guidance, compliance/release gates and a static technical assessment.
- No application behavior, dependencies, bundled assets or model configuration changed. No runtime tests or binary release performed.

## Phase 1A — 2026-12-08

- Replace web editing of Python with validated local JSON settings; remote API key now comes from environment only. Disable raw config endpoints and UI. Add loopback host and browser origin checks.
- Preserve successfully converted PDFs in input/originals; reject duplicate uploads and invalid file headers/images. Bound application-level upload reads.
- Prevent failed structured translation pages from advancing checkpoint; propagate persistence errors; atomic checkpoint and final output writes; cooperative page-boundary cancellation in the main translation job.
- No new release. Existing shared workspaces, OCR overwrite behavior, full content-hash checkpoint validation, complete upload resource limits and full license audit remain open. No real model or Windows tests yet.

## Phase 1B — 2026-12-08

- Add opt-in named local workspaces using BOOK_TRANSLATOR_WORKSPACE; retain existing root-level data by default. Separate local settings, input, output and logs.
- Bind structured translation checkpoints to a fingerprint of source records and translation settings. Reset legacy/incompatible checkpoints; preserve page-oriented markers for the translation viewer.
- Stage web OCR output before publishing; archive old structured files, assets and incompatible output/checkpoints rather than deleting them. Unify alternate OCR and Book Builder routes with the primary background tasks; block selected edits during running tasks.
- Add five regression tests for workspace paths, fingerprints and OCR publication/rollback. No model or Windows installation test performed. Named workspace selection is launch-time only; no multi-process locking or crash-atomic multi-file commit yet.

## Phase 1C — 2026-12-08

- Add OS-backed cooperative workspace lock to web server lifespan and classic CLI entry point; retain lock file for safe reuse and release on process exit.
- Reserve jobs synchronously before scheduling, reject mismatched concurrent job requests, retain task reference and wait for active job on ordinary server shutdown.
- Remove 15 tracked Python bytecode files from the current tree without rewriting history or altering user data. Add tracked-asset inventory and read-only wheel inspection tool.
- Add three process-lock regression tests. Dependency and license audits remain incomplete; no binary release.

- Add source-check CI matrix for Windows/Linux and Python 3.10/3.13; dependency installation and import checks are included. CI execution must be verified before release.

## Phase 2A — 2026-12-08

- Record successful initial CI run 48015212862 (all four Windows/Linux Python 3.10/3.13 jobs).
- Add local project catalog, creation API and Persian library page; add optional graphical workspace selector and Windows batch launcher. Switching requires restarting the current server to preserve process isolation.
- Remove duplicate JavaScript loading and external font CDN requests from the base template; use existing CSS/system font fallback. Correct dashboard download names.
- Add three regression tests for project creation, isolation and validation; document canonical document model design. No model quality benchmark, live GUI test or new installer release.

## Phase 2B — 2026-12-08

- Add versioned page provenance and deterministic page/block identifiers, compatible with legacy JSON.
- Record native PDF text candidates during conversion, bind them to rendered image SHA-256 and choose native extraction for conservative simple-text pages. Fall back to OCR for scanned or complex pages; native-only extraction does not require Ollama.
- Preserve cropped formula assets in Markdown; support footnotes and inline formula types in structured translation/composition.
- Add dependency-backed PDF and schema tests to CI; no real Ollama or full layout quality benchmark yet.

## Phase 2C — 2026-12-08

- Record successful Phase 2B CI run 48018894270.
- Introduce provider-neutral dispatch and explicit local/remote selection; local backup is allowed, remote failure does not silently switch engines. Honor configured source/target languages and context switch; retain provider/model metadata on translated blocks.
- Add canonical text block editing with original-value conflict detection; keep geometry/assets, synchronize source Markdown, archive stale output/checkpoints. Safe single-paragraph Markdown edits are supported; complex pages require visual editing. Existing mismatches are rejected rather than overwritten on visual edit or translation.
- Complete visual editing route via existing OCR editor; safely render block contents as text and check HTTP save results. Add six automated tests. No real-model or interactive browser test yet.

## Phase 3A — 2026-12-08

- Record successful Phase 2C CI run 48019628721.
- Establish offline-first policy: disable remote calls by default, require explicit environment opt-in, keep local Ollama/backup active, bypass proxy settings for loopback and reject redirects. Restrict browser resource loading; fix reconnection so it subscribes without starting a different job.
- Add local per-workspace glossary, exact-request SQLite cache for successful primary Ollama translations and a Persian UI to manage both. Include glossary in checkpoint identity; add six tests of network policy and local storage. Real disconnected machine/model tests and full distribution audit remain open.

## Phase 3B — 2026-12-08

- Verify all four Phase 3A CI jobs succeeded (run 48026571975).
- Add local advisory QA for missing translation, Unicode-normalized numbers, inline math, unusual shortening, duplicate lines, unchanged text, glossary and missing assets; no semantic accuracy score.
- Add Persian block review UI, human approval, optimistic revision validation, local-only selected-block retry without cache reuse, source-preserving history backups and draft Markdown export. Preserve approved blocks on full translation when source/target language pair still matches; source edits clear approval. Full semantic/chapter context evaluation remains pending.
- Require completed Ollama stream, reject truncation and invalidate older cache-key version. Add nine automated tests. No real model or interactive browser test yet.

## Phase 3B corrective patch — 2026-12-08

- CI run 48027370087: Linux jobs passed; both Windows jobs failed when printing a Unicode warning to a strict CP1252 stream. Fix diagnostic and streaming display with encoding-aware output; preserve original Unicode model result and UTF-8 web output. Do not relax stream completion validation or force the CI encoding to hide the failure.
- Add three regression tests covering strict CP1252, Unicode writers and complete/incomplete Persian model streams. New CI result pending.

## Phase 3C — 2026-12-08

- Verify corrective CI run 48027875517 succeeded in all four environments.
- Add conservative bounded text segmentation, protected code/math regions, bounded rolling translation context and cancellation checks between requests. Reject incomplete blocks; retain local-first dispatch and cache behavior. Include budgets in checkpoint identity.
- Add six regression tests. Character budgets are not token limits; no semantic chapter benchmark or export adapters yet.

## Phase 4A — 2026-12-08

- Replace Book Builder placeholder with offline export UI. Add self-contained HTML, basic EPUB 3 and editable OOXML DOCX with embedded images and RTL support; local browser print-to-PDF workflow (not native PDF generator).
- Validate completeness, language identity and asset availability; optionally require all text blocks to be human-reviewed. Do not modify source records. No new package dependencies.
- Add four integration tests for output structures, Unicode, asset embedding and rejection of incomplete data. Full Word/reader visual validation, EPUBCheck, native PDF generation and real offline machine testing remain open.

## Phase 4B — 2026-12-08

- Verify all four Phase 4A CI jobs succeeded (run 48140980284).
- Add local direct PDF with configurable paper, margins, text size, RTL layout, images, physical page numbering and bookmarks using existing PyMuPDF. Capture export assets before threaded rendering.
- Add four PDF integration tests. Pinned dependency CI and visual validation still pending; no installer release.

## Phase 4C (local readiness) — 2026-12-08

- Verify Phase 4B CI run 48142397756 succeeded in all four environments.
- Add local model inventory and system readiness page; model suggestions in settings; distinguish unavailable inventory from missing model. No automatic download. Add four diagnostics tests.
- Remove inherited online dependency installation from start.bat. Offline installer uses a local venv, wheel-only no-index install and import/dependency checks. Keep existing wheel bundles unchanged. Windows batch execution and real disconnected installation still unverified.

## Phase 4C (dashboard feedback) — 2026-12-08

- Display structured checkpoint completion rather than obsolete CLI checkpoint. Reset is available for local mode and HTTP failures are surfaced. Keep progress bounded and based on completed page count, including noncontiguous source page numbers.
- Model test runs under job manager, off the event loop, and rejects empty/failed responses. Stop remains a cooperative request; do not report completion prematurely. Restore PDF conversion controls, report stream errors and use safe text for upload errors. Add two model-test integration tests. Browser interaction and real-model checks remain pending.

## Phase 5A — 2026-12-08

- Add Windows local-wheel validation for both supported Python versions, wheel metadata/hash inventory, local-only resolution, generated per-environment hash locks, hash-verified installation and regression checks. Retain reports only.
- Add three synthetic lock tests and update installation guide to match offline launcher and fork. No wheel replacement, new binary, or claim of security/license clearance. CI, independent upstream verification, vulnerability remediation, full SBOM and disconnected machine acceptance remain pending.

## Phase 5B — 2026-12-08

- Source checks passed all four environments in run 48144198423. Offline Python 3.13 passed; 3.10 failed in hosted Python setup before wheel resolution (run 48144198412). Scope no-index to offline pip commands rather than hosted setup.
- Add maintainer-only PyPI file-hash and OSV advisory audit of all bundled wheel candidates, fail closed on mismatches/unknown/advisories, generate candidate CycloneDX inventory and detailed evidence. Add three mocked tests. No wheel replacements, installer or compliance approval. Audit and rerun results remain pending.

## Phase 5C (replacement candidates) — 2026-12-08

- Record successful general and Windows offline checks; record 12 inherited wheel files with advisory matches, not a count of unique vulnerabilities.
- Introduce isolated replacement-candidate requirements and Windows CI for PyPI provenance/advisory verification before local hash-locked installation and regression. Candidate evidence only; no release bundle published. Existing offline runtime pins and wheel files retained pending validated replacements. No new runtime network access.

## Phase 5D — 2026-12-08

- Record Python 3.13 replacement candidate success (31 wheels, 66 tests) and Python 3.10 Pillow advisory failure in run 48146652730.
- Freeze exact tested 3.13 versions for preview, rerun provenance/advisory/lock/test workflow, collect selected-wheel notice and license evidence with hash linkage and two regression tests. No release tag, installer or distribution clearance. Keep legacy dependency pins and files unchanged pending approved replacement.

## Phase 5E — 2026-12-08

- Exact-pin Python 3.13 validated; 68 source tests passed. Add practical Windows source preview preparation, hash-verified offline install and cloud-off launch scripts; separate preview environment and version designation. Run actual local HTTP smoke in candidate CI and provide Persian user instructions. No binary distribution, installer EXE or release tag; actual user machine and legal review outstanding.
