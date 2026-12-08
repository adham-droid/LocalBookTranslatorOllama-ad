# Dependency and distribution review — phase 1C

2026-12-08. Direct web requirements are pinned, but transitives and the classic requests requirement are not locked. The existing offline bundles include 89 wheel files and multiple versions of some packages. See bundled-assets-inventory.json for the tracked asset paths and Git blob IDs. This is an inventory, not a verified SBOM or license audit.

- PyMuPDF/MuPDF and EbookLib require specific copyleft review; verify actual installed and bundled package metadata, source and notices.
- Vendor download script names markdown-it 14.1.0 and KaTeX 0.16.11. Verify actual vendored content, all plugins and font licenses, including their original notices.
- Do not infer the license of every wheel from the project license. Audit native libraries and transitive dependencies separately.
- Resolve and test a compatible dependency set for each supported Python/OS. Generate hash-locked requirements, a real SBOM, artifact SHA-256 checksums and vulnerability results from resolved artifacts. No claim of current vulnerability-free status.
- Keep existing offline wheel files unchanged pending a tested replacement plan. Do not distribute new installers or wheel bundles before compliance gates pass.

Run `python scripts/inspect_wheels.py "requirements offline"` locally to inspect archive metadata without installing or executing wheels. Verify reported declarations against original upstream sources. See COMPLIANCE.md.

## Phase 5A validation

Windows offline bundle CI inventories candidate wheel SHA-256, metadata, declared licenses and dependencies; resolves only local wheels; generates environment-specific hash locks; installs with --require-hashes; and runs regression tests. Audit artifacts contain evidence only. Success establishes local resolution, not upstream hash provenance or full license/security clearance.
