"""Fork modification 2026-12-08; GPL-3.0. Versioned page provenance."""
import hashlib
from pathlib import Path

def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def assign_identity(page, source_hash, source_kind, source_page, method):
    page.schema_version = 2
    page.source_sha256 = source_hash
    page.source_kind = source_kind
    page.source_page = source_page
    page.extraction_method = method
    page.page_id = hashlib.sha256(
        f"{source_kind}:{source_hash}:{source_page}:{page.page_number}".encode()
    ).hexdigest()
    for element in page.elements:
        element.block_id = hashlib.sha256(
            f"{page.page_id}:{element.order}".encode()
        ).hexdigest()
    return page
