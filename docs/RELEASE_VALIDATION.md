# Phase 5A — release evidence, not release approval

The Windows offline validation workflow runs Python 3.10 and 3.13 separately against existing wheel directories. It scans metadata, rejects direct-reference dependencies, resolves from local files, binds selected wheels to SHA-256, installs with hash verification, and checks imports and regression tests. Reports are CI artifacts, not application releases. Hosted CI has network access for checkout, tool setup and artifact upload; no claim of a disconnected machine is made. Local-only pip flags and URL checks do not prove the provenance or behavior of arbitrary installed wheels.

Remaining gates: compare wheel hashes to trusted upstream distributions; evaluate advisories and remediate dependencies; verify third-party source and license obligations including native libraries, vendor assets and fonts; create a complete SBOM (reports are inventory inputs); verify model licensing and real offline operation; review security/privacy; validate installer on Windows x64; then approve version, release notes, artifact checksums and distribution. Do not publish a binary or unchecked wheel bundle from this workflow.

Existing wheel files and original GPL license are unchanged. No new runtime dependency is introduced.
