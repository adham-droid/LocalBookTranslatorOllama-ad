# Compliance and release gates

Status: preliminary review, 2026-12-08. This is a maintainer checklist, not a legal opinion, certification or proof of compliance. Applicable rules depend on distribution, deployment and jurisdiction.

## Source and redistribution

- Preserve the original GPL v3 LICENSE, copyright/license and warranty notices, authorship and history. Mark modified versions and changed files prominently with dates as appropriate; retain notices and record changes in CHANGELOG.md. Do not imply upstream endorsement.
- Distribute covered modifications under GPL v3 and make complete corresponding source available to recipients as required by sections 5–6, including applicable build/install scripts and installation information. Do not impose additional restrictions. GPL applies to covered software, not automatically to independent user documents or model weights.
- PyMuPDF 1.24.14 is pinned and its wheels are tracked. PyMuPDF/MuPDF use AGPL v3 or commercial terms. GPLv3 section 13 permits combination with AGPLv3; the AGPL network-interaction requirement applies to the combined work as specified. Confirm exact source, notices, license texts and distribution method for every bundled version; do not assume public GitHub hosting alone meets source obligations.
- Tracked offline wheels (including multiple versions), vendor JS and KaTeX fonts are inherited. Inventory exact versions and origins, verify hashes and licenses from original distributions, retain all required copyright, license and attribution notices, supply corresponding source or valid source arrangements where required. Audit wheel contents, bundled native libraries, icons, fonts and other assets. No full license inventory has yet been verified. Avoid republishing unchecked bundles; review existing tracked binaries and historical distribution separately; removing current files alone does not cure prior distribution.
- Check the exact license and acceptable-use terms of each model and model derivative (including custom Gemma model definition), Ollama and any remote provider before distributing weights, adding services or enabling cloud features. Do not treat all models as GPL. Check applicable service availability, export controls and sanctions before provider integration; no circumvention.

## Books and user data

- Process only material the user is legally entitled to process (permission, public domain, applicable exception, etc.). Translation rights are distinct from software rights; see Berne Convention art. 8 and national law. Preserve original author, publisher and relevant notices. No automatic right to publish translations; do not commit source books, outputs or copyrighted fixtures without permission. Do not bypass DRM.
- Local-only by default is the design goal, not a verified guarantee of all code paths. Current optional DeepSeek engine sends text/prompts to its configured endpoint. Future cloud engines require explicit opt-in, clear provider/destination/data disclosure, retention/transfer review and controls to prevent unintended transmission or fallback. Review privacy obligations including GDPR where applicable; support minimization, secure storage, deletion and redacted logs. Use synthetic/public-domain test data.
- Clearly label AI-assisted translation and provide review/error reporting where appropriate; assess relevant AI regulation for intended market/use before deployment. No unsupported accuracy or regulatory claims.

## Mandatory pre-release checklist (not yet passed)

- [ ] Verified SPDX or CycloneDX SBOM covering resolved dependencies, native code, vendored assets, fonts, model components and installer.
- [ ] Complete third-party license/notice bundle and corresponding source plan, including existing offline wheels; review GPL/AGPL combined distribution.
- [ ] Locked dependency versions/hashes, vulnerability and secret scanning, verified source provenance and build/test evidence.
- [ ] Reviewed user-data flows, rights, privacy notice and provider terms for intended deployment.
- [ ] Security tests against agreed OWASP ASVS scope; safe config and local request isolation; no unmitigated critical/high findings.
- [ ] Reproducible installation procedure, versioned release notes, source link, artifact checksums and Windows smoke test; document remaining limitations.

References: https://www.gnu.org/licenses/gpl-3.0.html ; https://www.gnu.org/licenses/agpl-3.0.html ; https://pymupdf.io/licensing ; https://www.wipo.int/wipolex/en/text/500541 ; https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/ ; https://spdx.dev/ ; https://owasp.org/projects/asvs/.

## Offline-first release gate

See [OFFLINE_FIRST.md](OFFLINE_FIRST.md). Real disconnected Windows workflow and outbound-network verification are mandatory; current code-level safeguards and mocked tests are not proof of air-gap operation.
