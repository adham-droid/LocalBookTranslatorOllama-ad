"""Structured source editing regression tests; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from grounding.schema import Page, Element
from grounding.structured_store import StructuredStore
from book_agent.source_editor import (block_changes, markdown_changes, render_source,
    assert_source_matches, commit_source_changes)
from book_agent.composer import compose_page_to_markdown

class SourceEditorTests(unittest.TestCase):
    def page(self, elements):
        return Page(page_number=1, image_filename="page.png", image_width=100,
                    image_height=100, elements=elements)

    def test_source_projection_and_block_edit_preserve_assets(self):
        page = self.page([Element(order=1, content="old", translated="translation",
                                  status="translated", bbox=(0,0,1,1)),
                          Element(order=2, type="image", asset_path="assets/figure.png")])
        self.assertIn("old", render_source({1: page}))
        self.assertNotIn("translation", render_source({1: page}))
        updated = block_changes(page, [{"order":1,"original":"old","content":"new"}])
        self.assertEqual(updated.elements[0].content, "new")
        self.assertIsNone(updated.elements[0].translated)
        self.assertEqual(updated.elements[0].bbox, page.elements[0].bbox)
        self.assertEqual(updated.elements[1], page.elements[1])
        self.assertEqual(page.elements[0].content, "old")
        with self.assertRaises(ValueError):
            block_changes(page, [{"order":1,"original":"stale","content":"new"}])

    def test_markdown_rejects_flattening_complex_page(self):
        page = self.page([Element(order=1, content="old"),
                          Element(order=2, type="image", asset_path="assets/figure.png")])
        with self.assertRaises(ValueError):
            markdown_changes({1: page}, "# Page 1\n\nchanged")
        simple = self.page([Element(order=1, content="old")])
        self.assertEqual(markdown_changes({1:simple}, "# Page 1\n\nchanged")[1].elements[0].content, "changed")

    def test_commit_updates_projection_and_archives_translation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            store = StructuredStore(root)
            page = self.page([Element(order=1, content="old", translated="old translation")])
            store.save_page(page)
            md = root / "ocr.md"
            md.write_text(render_source({1:page}), encoding="utf-8")
            trans = root / "translation.md"
            trans.write_text("previous", encoding="utf-8")
            assert_source_matches({1:page}, md)
            changed = markdown_changes({1:page}, "# Page 1\n\nnew")
            commit_source_changes(store, {1:page}, changed, md, [trans])
            self.assertIn("new", md.read_text(encoding="utf-8"))
            self.assertEqual(store.load_page(1).elements[0].content, "new")
            self.assertFalse(trans.exists())
            self.assertEqual(next((root / "history").glob("*/translation.md")).read_text(), "previous")
