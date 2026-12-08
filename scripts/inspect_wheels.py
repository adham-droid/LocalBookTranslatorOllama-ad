"""Fork modification 2026-12-08; GPL-3.0. Read-only wheel inventory; no package execution."""
import argparse
import hashlib
import json
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

def inspect(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    with ZipFile(path) as archive:
        files = archive.namelist()
        meta = [name for name in files if name.endswith(".dist-info/METADATA")]
        if len(meta) != 1:
            raise ValueError("Expected one METADATA file")
        if archive.getinfo(meta[0]).file_size > 4 * 1024 * 1024:
            raise ValueError("Unexpected metadata size")
        message = BytesParser().parsebytes(archive.read(meta[0]))
        return {"path": str(path), "sha256": digest.hexdigest(),
                "name": message.get("Name"), "version": message.get("Version"),
                "license": message.get("License"), "license_expression": message.get("License-Expression"),
                "license_classifiers": [c for c in message.get_all("Classifier", []) if c.startswith("License ::")],
                "license_files": [n for n in files if "license" in n.lower() or "notice" in n.lower()],
                "requires_dist": message.get_all("Requires-Dist", [])}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error("Folder does not exist")
    wheels = sorted(args.folder.rglob("*.whl"))
    if not wheels:
        parser.error("No wheels found")
    results = []
    failed = False
    for path in wheels:
        try:
            results.append(inspect(path))
        except Exception as exc:
            failed = True
            results.append({"path": str(path), "error": str(exc)})
    print(json.dumps(results, ensure_ascii=True, indent=2))
    return int(failed)

if __name__ == "__main__":
    raise SystemExit(main())
