# Preview readiness — phase 5D

Target version designation: 3.0.0-beta.1 (proposed; no tag or published release yet).
Target environment: Windows x64, Python 3.13, installed local Ollama and appropriate local model weights. Existing Python 3.10 remains a legacy development path, not an approved preview target.

Candidate CI run 48146652730: Python 3.13 audited 31 wheels with no reported issues and passed 42 dependency-free plus 24 integration tests. Python 3.10 resolved Pillow 12.3.0 and failed the OSV advisory gate. Do not waive that gate or label Python 3.10 secure. Python 3.13 exact candidate versions are now pinned in requirements-preview-py313.txt. Every CI rebuild still checks exact wheel hashes against PyPI, current OSV results, and resolves a per-environment hash lock; these pins alone are not hash provenance.

License evidence collection copies only candidate wheel notice/license files to numbered safe paths and records the originating path and SHA-256. All components still require manual legal review. Missing notices are explicitly reported; the collection is not a license grant, an approved notice bundle or corresponding source. Vendor assets, native libraries and models remain separate obligations.

No installer, binary, bundled candidate wheels or tag is published in this step. The current supported requirement file and inherited wheels remain unchanged and must not be presented as a cleared release. The preview target is conditional on successful exact-pin CI, completing distribution review, source and notice obligations, native component SBOM, and actual local Ollama smoke/air-gap testing. Maintainer CI needs Internet; normal application execution does not.

## Phase 5E — practical source preview

Exact-pin Python 3.13 passed run 48147280466 and all source checks passed run 48147280524. Add a user-operated preparation path (online only on the preparation machine), independent offline installer, and launcher with cloud disabled. The installer checks wheel metadata, successful audit evidence, exact package versions, hashes and lock before installing into .preview-venv. CI exercises this same installer and actual local HTTP smoke. No new binaries or wheel bundles are published; original license remains unchanged. This source preview is not a signed installer or a compliance-approved redistribution. Real model/air-gap acceptance and legal review remain open.
