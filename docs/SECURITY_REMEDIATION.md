# Phase 5C — dependency remediation

Evidence: audit run 48144862618 examined 89 inherited wheel files; 12 require review because OSV reported advisories. The reported problem files matched PyPI hashes. This is not a count of distinct CVEs: the advisory database can report aliases, and the same package appears in multiple folders.

| Affected package | Inherited version | Files flagged |
|---|---|---:|
| certifi | 2026.6.17 | 1 |
| urllib3 | 2.7.0 | 1 |
| Jinja2 | 3.1.4 | 2 |
| Pillow | 11.0.0 | 2 |
| python-multipart | 0.0.19 | 2 |
| requests | 2.32.3 | 2 |
| Starlette | 0.41.3 | 2 |

The existing offline validation passed both Windows Python versions (48144862510); source checks also passed (48144862947). Installation success does not imply security clearance.

Candidate requirements are separate from the current runtime pin file. Candidate floors are based on newer inherited versions for the affected packages where present, and an exploratory Pillow major-version range. FastAPI is updated together with Starlette because their compatibility constraints are linked. The resolver may fail, and the candidates may still have advisories. No version is declared fixed before independent exact-file audit and full regression. PyMuPDF and EbookLib pins remain unchanged pending separate compatibility and license reviews.

The replacement workflow uses connected maintainer CI to download wheels from PyPI into a fresh directory, checks exact file provenance and OSV before installation, resolves offline, generates hash locks, installs only hash-locked local files and tests the app for Python 3.10/3.13. Reports only are uploaded. Neither candidate wheels nor binaries are published. Existing pinned requirements and wheel bundles are unchanged in this step; they are known to require remediation and must not be used as approved release bundles.

After a successful candidate validation, select exact verified versions, review licenses and corresponding source, replace old wheel sets (including the legacy requests_offline folder), repeat offline audit and real Windows air-gap testing, and only then publish. Historical distribution obligations remain. No automatic download is added to the application.

## Phase 5D

Windows Python 3.13 passed the replacement audit and all 66 tests with 31 resolved packages; Python 3.10 failed on Pillow 12.3.0. Freeze the successful 3.13 package versions as the preview candidate, re-audit exact wheels and collect selected-wheel license evidence. See [PREVIEW_READINESS.md](PREVIEW_READINESS.md). No waiver or release approval.
