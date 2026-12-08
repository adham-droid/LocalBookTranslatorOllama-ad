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
