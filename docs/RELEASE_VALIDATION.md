# Phase 5A — release evidence, not release approval

The Windows offline validation workflow runs Python 3.10 and 3.13 separately against existing wheel directories. It scans metadata, rejects direct-reference dependencies, resolves from local files, binds selected wheels to SHA-256, installs with hash verification, and checks imports and regression tests. Reports are CI artifacts, not application releases. Hosted CI has network access for checkout, tool setup and artifact upload; no claim of a disconnected machine is made. Local-only pip flags and URL checks do not prove the provenance or behavior of arbitrary installed wheels.

Remaining gates: compare wheel hashes to trusted upstream distributions; evaluate advisories and remediate dependencies; verify third-party source and license obligations including native libraries, vendor assets and fonts; create a complete SBOM (reports are inventory inputs); verify model licensing and real offline operation; review security/privacy; validate installer on Windows x64; then approve version, release notes, artifact checksums and distribution. Do not publish a binary or unchecked wheel bundle from this workflow.

Existing wheel files and original GPL license are unchanged. No new runtime dependency is introduced.

## Phase 5B — provenance and advisory gate

Run `python scripts/audit_supply_chain.py . audit` on a connected maintainer machine, not on the offline translator. The audit reads wheel bytes without installing them, compares exact file SHA-256 to PyPI's version JSON, and queries OSV by package and version. Missing/yanked files, mismatches, lookup errors and reported advisories fail the audit. Reported issues require review before remediation; a candidate unused by the resolver is still included because it is distributed in the inherited repository. Reports include a CycloneDX 1.5 candidate inventory with declared license metadata. It is not a full resolved-runtime SBOM, signature verification, license clearance, or vulnerability-free guarantee. Native dependencies, fonts, vendor scripts, model weights, original notices and corresponding source obligations remain separate gates. Only public package identifiers are sent to PyPI/OSV. See https://docs.pypi.org/api/json/ and https://google.github.io/osv.dev/post-v1-query/.

First offline CI run 48144198412: Python 3.13 passed; 3.10 failed during hosted Python setup because global PIP_NO_INDEX blocked setup-python's pip upgrade. Remove global flag while retaining explicit --no-index on each local installation command. Hosted setup remains online; real disconnected acceptance remains separate.

## Phase 5C

Both Windows local-wheel installation jobs passed (48144862510), but the supply-chain audit identified advisory matches for 12 of 89 files (48144862618). See [SECURITY_REMEDIATION.md](SECURITY_REMEDIATION.md). Separate replacement-candidate workflow must pass before changing the supported offline bundle. Release remains blocked.

## Phase 5D

See [PREVIEW_READINESS.md](PREVIEW_READINESS.md). The exact Python 3.13 preview candidate is pinned; automated license evidence is collected but requires manual review. Python 3.10 remains blocked by a reported Pillow advisory. Release remains blocked.
