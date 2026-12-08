# Canonical document model — design baseline

2026-12-08. Phase 2A defines the migration path; current runtime still uses grounding.schema.Page and Element. No destructive migration is included.

- Project: stable workspace identifier, bibliographic metadata, language pair, settings, job state.
- Source: immutable original, content digest, page index and source type; image and PDF provenance.
- Page: stable page identity, dimensions, ordered blocks, extraction provenance, source revision.
- Block: stable identifier, semantic role, geometry with explicit coordinate system, original text, optional translated text, asset reference, review status, revision and provider metadata.
- Translation: source revision, target language, model/provider identity, prompt/glossary revision, completion status, optional reviewer notes. Never mark failure as complete.
- Export: ordered source/translation blocks with asset and bibliography references, validation report and versioned manifest.

Migrate incrementally: read legacy structured JSON, retain originals, add validation and stable IDs, explicitly synchronize OCR edits and structured records, then implement export adapters. A data schema upgrade must be versioned and tested with old documents. Do not silently flatten tables or discard image regions.

Phase 2A implements a filesystem project catalog and launch-time GUI selector. Existing processing still binds a single workspace for process lifetime; no live switching or multi-user server support. Source hashes, stable block IDs and translation-review schema are planned, not implemented.

## Phase 2B implemented

Page JSON now has schema_version, page_id, source SHA-256, source kind/page, extraction method and deterministic block IDs based on page identity and reading order. Legacy files without a version load as v1; they are not rewritten in bulk. Block IDs remain stable across translation and repeat extraction with the same source and order; they are not yet stable across reorder/edit operations. PDF conversion records matching image hashes and source metadata in sidecars. Simple text-only digital pages use native text, while complex/scanned pages retain OCR. This is not a full semantic layout parser. Source PDF rendering is still required for preview. Text edits versus structured records remain a separate migration task.

## Phase 2C

Structured page records are canonical for web translation. The source projection never reads translated content. Visual editing changes source text only, checks the previous value and preserves geometry and asset references. Single-paragraph page Markdown changes can be synchronized; arbitrary complex Markdown changes are rejected to prevent structure loss. Edits archive stale outputs and checkpoints. Existing divergent Markdown is not silently discarded; manually reconcile it using supported simple-page edits or back it up and regenerate source. Provider and actual model are recorded per translated block. Full-page replacement API is disabled. Cross-file updates have rollback on ordinary errors but are not crash-atomic.
