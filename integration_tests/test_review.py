"""Structured review tests; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from grounding.schema import Page, Element
from book_agent.review import block_revision, update_review, review_report, render_reviewed_draft
from book_agent.source_editor import clear_translation
from workspace import document_fingerprint

class ReviewTests(unittest.TestCase):
    def page(self):
        return Page(page_number=1,image_filename="page.png",image_width=100,image_height=100,
                    elements=[Element(order=1,content="12 devices",translated="۱۲ دستگاه",status="translated",
                                      translation_source_language="English",translation_target_language="Persian")])

    def test_review_and_stale_revision(self):
        page=self.page()
        rev=block_revision(page.elements[0],"English","Persian")
        updated=update_review(page,1,rev,"۱۲ دستگاه جدید",True,"English","Persian")
        self.assertTrue(updated.elements[0].reviewed)
        self.assertEqual(updated.elements[0].translation_provider,"human")
        self.assertFalse(page.elements[0].reviewed)
        with self.assertRaises(ValueError):
            update_review(updated,1,rev,"old",True,"English","Persian")

    def test_report_and_draft(self):
        page=self.page()
        with tempfile.TemporaryDirectory() as folder:
            report=review_report({1:page},[],"English","Persian",Path(folder))
            self.assertEqual(report["totals"]["translated"],1)
            self.assertEqual(report["totals"]["reviewed"],0)
            self.assertIn("۱۲ دستگاه",render_reviewed_draft({1:page},"English","Persian"))
            with self.assertRaises(ValueError):
                render_reviewed_draft({1:page},"English","French")
            clear_translation(page.elements[0])
            self.assertFalse(page.elements[0].reviewed)
            with self.assertRaises(ValueError):
                render_reviewed_draft({1:page},"English","Persian")

    def test_review_does_not_change_source_fingerprint(self):
        page=self.page()
        class Store:
            def load_page(self,number): return page
        first=document_fingerprint(Store(),[1],{})
        page.elements[0].reviewed=True
        page.elements[0].translated="new translation"
        self.assertEqual(first,document_fingerprint(Store(),[1],{}))
