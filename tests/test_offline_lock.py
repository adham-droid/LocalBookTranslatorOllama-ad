"""Synthetic local lock tests; GPL-3.0."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from scripts.offline_lock import inventory,lock_resolution

class OfflineLockTests(unittest.TestCase):
    def wheel(self,folder,dependency=""):
        path=Path(folder)/"demo-1.0-py3-none-any.whl"
        with ZipFile(path,"w") as archive:
            archive.writestr("demo-1.0.dist-info/METADATA","Name: demo\nVersion: 1.0\n"+dependency)
        return path

    def report(self,path):
        return {"install":[{"download_info":{"url":path.as_uri()},"metadata":{"name":"demo","version":"1.0"}}]}

    def test_hash_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            path=self.wheel(folder)
            entries=inventory(folder)
            result=lock_resolution(self.report(path),folder,entries)
            self.assertEqual(result[0]["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())

    def test_remote_and_changed_wheel_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path=self.wheel(folder)
            entries=inventory(folder)
            report=self.report(path)
            report["install"][0]["download_info"]["url"]="https://example.org/demo.whl"
            with self.assertRaises(ValueError): lock_resolution(report,folder,entries)
            path.write_bytes(b"changed")
            with self.assertRaises((ValueError, __import__("zipfile").BadZipFile)):
                lock_resolution(self.report(path),folder,entries)

    def test_direct_reference_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            self.wheel(folder,"Requires-Dist: external @ https://example.org/external.whl\n")
            with self.assertRaises(ValueError): inventory(folder)
