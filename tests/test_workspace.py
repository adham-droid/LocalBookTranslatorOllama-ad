"""Regression tests for Phase 1B; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from workspace import workspace_root, fingerprint, document_fingerprint
from ocr_publish import publish_ocr

class WorkspaceTests(unittest.TestCase):
    def test_isolation_and_legacy(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            self.assertEqual(workspace_root(base, ""), base)
            self.assertNotEqual(workspace_root(base, "book-a"), workspace_root(base, "book-b"))
            for name in ("../escape", "/absolute", "CON", "con", "a/b", "a\\b"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    workspace_root(base, name)

    def test_fingerprint(self):
        self.assertEqual(fingerprint({"b": 1, "a": 2}), fingerprint({"a": 2, "b": 1}))
        self.assertNotEqual(fingerprint({"a": "original"}), fingerprint({"a": "edited"}))

    def test_document_identity_ignores_translation(self):
        class Page:
            def model_dump(self, **kwargs):
                return {"elements": [{"content": self.source, "translated": self.translation, "status": "translated"}]}
        class Store:
            def load_page(self, number):
                return page
        page = Page()
        page.source, page.translation = "one", "اول"
        first = document_fingerprint(Store(), [1], {"engine": "local"})
        page.translation = "دیگر"
        self.assertEqual(first, document_fingerprint(Store(), [1], {"engine": "local"}))
        self.assertNotEqual(first, document_fingerprint(Store(), [1], {"engine": "remote"}))
        page.source = "two"
        self.assertNotEqual(first, document_fingerprint(Store(), [1], {"engine": "local"}))

    def test_publish_archives_old_and_removes_stale_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            out = root / "output"
            stage = out / "stage"
            for parent in (out, stage):
                for name in ("structured", "assets"):
                    (parent / name).mkdir(parents=True)
            (out / "structured" / "page_002.json").write_text("old")
            (stage / "structured" / "page_001.json").write_text("new")
            md = out / "book.ocr.md"
            md.write_text("old")
            cp = out / "checkpoint.json"
            cp.write_text("old")
            backup = publish_ocr(stage, out, md, "new", [cp])
            self.assertEqual(md.read_text(), "new")
            self.assertFalse(cp.exists())
            self.assertFalse((out / "structured" / "page_002.json").exists())
            self.assertTrue((backup / "structured" / "page_002.json").exists())

    def test_publish_failure_restores_old(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            stage = out / "stage"
            (stage / "structured").mkdir(parents=True)
            (out / "structured").mkdir()
            (out / "structured" / "old.json").write_text("old")
            md = out / "ocr.md"
            md.write_text("old")
            with self.assertRaises(FileNotFoundError):
                publish_ocr(stage, out, md, "new", [])
            self.assertEqual(md.read_text(), "old")
            self.assertTrue((out / "structured" / "old.json").exists())

if __name__ == "__main__":
    unittest.main()
