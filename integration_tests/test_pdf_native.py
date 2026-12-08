"""Synthetic PDF integration tests; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
import fitz
from PIL import Image
from grounding.pdf_native import write_pdf_sidecars, read_pdf_sidecar, native_page
from grounding.schema import Page
from grounding.structured_store import StructuredStore
from grounding.identity import assign_identity

class NativePDFTests(unittest.TestCase):
    def test_text_page_and_blank_fallback_and_stale_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pdf = root / "synthetic.pdf"
            with fitz.open() as doc:
                page = doc.new_page()
                page.insert_text((50, 70), "This is a simple synthetic document with enough text for a test.")
                doc.new_page()
                doc.save(pdf)
            images = [root / "page_001.png", root / "page_002.png"]
            with fitz.open(pdf) as doc:
                for i, image in enumerate(images):
                    doc[i].get_pixmap().save(image)
            write_pdf_sidecars(pdf, images)
            meta = read_pdf_sidecar(images[0])
            page = native_page(images[0], 1, meta)
            self.assertEqual(page.extraction_method, "native_pdf")
            self.assertIn("synthetic document", page.elements[0].content)
            self.assertTrue(page.page_id and page.elements[0].block_id)
            self.assertIsNone(native_page(images[1], 2, read_pdf_sidecar(images[1])))
            Image.new("RGB", (10, 10)).save(images[0])
            self.assertIsNone(read_pdf_sidecar(images[0]))

    def test_legacy_and_identity_stability(self):
        with tempfile.TemporaryDirectory() as folder:
            store = StructuredStore(Path(folder))
            (store.store_dir / "page_001.json").write_text(
                '{"page_number":1,"image_filename":"old.png","image_width":10,"image_height":10,"elements":[{"order":1,"content":"old"}]}',
                encoding="utf-8")
            page = store.load_page(1)
            self.assertEqual(page.schema_version, 1)
            assign_identity(page, "a"*64, "image", None, "ocr")
            block_id = page.elements[0].block_id
            page.elements[0].translated = "new"
            assign_identity(page, "a"*64, "image", None, "ocr")
            self.assertEqual(block_id, page.elements[0].block_id)
            store.save_page(page)
            self.assertEqual(store.load_page(1).schema_version, 2)

if __name__ == "__main__":
    unittest.main()
