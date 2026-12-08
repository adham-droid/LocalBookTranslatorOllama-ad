"""License evidence tests; GPL-3.0."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.collect_license_evidence import collect

class LicenseEvidenceTests(unittest.TestCase):
    def fixture(self,root):
        path=root/"demo-1.0-py3-none-any.whl"
        with ZipFile(path,"w") as archive:
            archive.writestr("demo-1.0.dist-info/METADATA","Name: demo\nVersion: 1.0\nLicense: MIT\n")
            archive.writestr("../../LICENSE","example license")
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        selected=[{"name":"demo","version":"1.0","wheel":path.name,"sha256":digest}]
        audit={"issues":0,"wheels":[{"filename":path.name,"sha256":digest,"provenance":"matched",
                                    "advisories":{"status":"checked","ids":[]}}]}
        return selected,audit

    def test_extract_as_evidence_not_archive_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            selected,audit=self.fixture(root)
            output=root/"evidence"
            rows=collect(root,selected,audit,output)
            self.assertEqual(rows[0]["review"],"manual_required")
            self.assertEqual((output/"demo"/"notice-001.txt").read_text(),"example license")
            self.assertFalse((root/"LICENSE").exists())

    def test_fail_closed_on_audit_or_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            selected,audit=self.fixture(root)
            audit["issues"]=1
            with self.assertRaises(ValueError): collect(root,selected,audit,root/"evidence")
            audit["issues"]=0
            selected[0]["sha256"]="0"*64
            with self.assertRaises(ValueError): collect(root,selected,audit,root/"evidence")
