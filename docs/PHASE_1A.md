# Phase 1A — foundation patch

2026-12-08. This is a limited hardening increment, not a release or complete Phase 1. Existing project paths and engine interfaces remain in place.

## Migration
- The form now saves `settings.local.json` (ignored by Git). Existing non-secret config.py defaults still work. Raw Python editing via HTTP is disabled.
- Set DEEPSEEK_API_KEY in the process environment before launch if remote translation is intentionally used. No key is accepted via browser. Remove any old key from local config.py; rotate any key ever committed or shared.
- Successfully converted source PDFs are retained under input/originals with unique names. Duplicate upload names are rejected rather than overwritten.
- Cancellation of main structured translation takes effect at page boundaries; an active model request may finish first. Failed pages do not advance the checkpoint; retry to resume.

## Verification
Run `python -m unittest discover -s tests -v` from repository root. Also verify the local Web UI, invalid config requests, malicious origin/host rejection, PDF conversion, duplicate uploads, model errors and stop/restart using a synthetic book. No actual model execution or Windows installation was performed by the author of this patch.

## Remaining
Project isolation; source fingerprints and stale structured page cleanup; PDF conversion transaction/recovery; complete job manager unification and disconnect handling; safe OCR staging; stronger upload/CSRF checks; secret and dependency scan; lockfile/SBOM, vendor notices and license audit; full integration CI. Do not expose to a network or distribute new installers.
