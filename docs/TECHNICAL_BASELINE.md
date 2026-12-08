# Technical baseline and proposed development gates

Static source review, 2026-12-08. Baseline: `b7d005b457b3c9e5e8310fd961fca62173c106c3`. No code execution, model benchmark, dependency vulnerability scan or real Windows installation performed. Current config version: 2.2 (upstream value, unchanged).

| Priority | Observed finding | Proposed acceptance criterion |
| --- | --- | --- |
| P0 | web/app.py configuration routes expose raw config and write executable Python; configuration reload imports it; no complete auth layer documented. | Typed non-executable config, secrets outside Git, masked responses, reject unsafe cross-origin/host requests, test local-only boundary. |
| P0 | Shared input/output paths and checkpoints in config.py; OCR overwrites existing Markdown and successful PDF conversion deletes uploaded copy. | Isolated project workspaces, immutable source originals, atomic writes, safe resume keyed by input/config/model identity, no destructive defaults. |
| P0 | Existing offline wheels, duplicate dependency versions, vendored assets and tracked pyc; no verified complete notices/SBOM. | Resolve compliance gates; deterministic install, checksums, clean source tree and reproducible offline workflow. |
| P1 | book_agent/translator.py flags failed elements but agent.py saves page checkpoints and clears checkpoint after assembly, even though failures can remain. | Explicit partial/failure states, retry failed items, no false success, cancellation and recovery tests. |
| P1 | Structured and classic processing coexist; edited Markdown vs structured records require consistency review; structured editor template absent, Book Builder UI placeholder. | One canonical project document model and explicit conversion/sync boundaries; completed review workflow without losing either existing engine. |
| P1 | Grounding parser assumes pixel coordinates and clamps them; table/formula/image preserved as crops; semantic/reading order accuracy unverified. | Text-first PDF ingestion where valid, OCR fallback for scans, per-model coordinate adapters, validated geometry, multilingual layout and review tests. |
| P1 | requirements-web.txt pins direct dependencies, requirements.txt only requests; no .github workflow or dedicated automated tests directory visible in baseline tree. | Supported Python matrix, locked transitive dependencies, pytest unit/integration tests with mock model server, CI plus offline Windows test. |
| P2 | Markdown and JSON output only; no complete PDF/EPUB/Word export. | Canonical document model, RTL/Unicode-aware export, table/formula/image preservation, metadata, golden-file and visual tests. |

## Proposed roadmap — pending maintainer agreement

1. Stabilize security, storage, dependency compliance and test harness before feature development.
2. Define project lifecycle, job state machine, canonical document schema and provider interface; retain local Ollama as default.
3. Improve ingestion, editable OCR and translation quality: terminology glossary, chapter context, alignment, completeness and review. Use synthetic and public-domain multilingual samples. Measure CER/WER for OCR, terminology adherence, omission rate and human translation review; do not promise quality without benchmarks.
4. Improve Persian RTL/accessibility and exports (DOCX, PDF, EPUB); test Unicode bidi, fonts, reading order, large documents, cancellation and recovery.
5. Package Windows release only after compliance/security gates, CI and smoke testing. Optional remote providers require separate review and explicit opt-in.

References for evaluation (not certifications): ISO/IEC 25010 quality model, OWASP ASVS, SPDX/CycloneDX, WCAG 2.2 where relevant. No application changes authorized by this baseline document alone.
