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
