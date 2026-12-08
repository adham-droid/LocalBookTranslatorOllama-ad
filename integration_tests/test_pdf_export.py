"""Synthetic offline PDF tests; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
import fitz
from PIL import Image
from grounding.schema import Page, Element
from book_agent.exporter import export_book
from book_agent.pdf_export import pdf_options

class PdfExportTests(unittest.TestCase):
    def page(self,number,text):
        return Page(page_number=number,image_filename="source.png",image_width=100,image_height=100,
            elements=[Element(order=1,content="Source text",translated=text,status="translated",
                translation_source_language="English",translation_target_language="Persian")])

    def test_persian_image_and_bookmarks(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.page(1,"کتاب فارسی با ۱۲۳ و English")
            Image.new("RGB",(150,80),"white").save(Path(folder)/"figure.png")
            page.elements.append(Element(order=2,type="image",asset_path="figure.png"))
            data=export_book("pdf",{1:page,2:self.page(2,"متن دوم")},folder,"کتاب","English","Persian")
            with fitz.open(stream=data,filetype="pdf") as doc:
                self.assertEqual(len(doc),2)
                self.assertEqual(doc.metadata["title"],"کتاب")
                self.assertTrue(doc[0].get_images())
                self.assertIn("English",doc[0].get_text())
                self.assertIn("1 / 2",doc[0].get_text())
                self.assertEqual([x[2] for x in doc.get_toc()],[1,2])

    def test_long_text_flows_and_a5(self):
        with tempfile.TemporaryDirectory() as folder:
            text="A sentence for pagination. "*400+" END_MARKER"
            data=export_book("pdf",{1:self.page(1,text)},folder,"Title","English","Persian",paper="a5")
            with fitz.open(stream=data,filetype="pdf") as doc:
                self.assertGreater(len(doc),1)
                self.assertAlmostEqual(doc[0].rect.width,fitz.paper_rect("a5").width,places=1)
                self.assertIn("END_MARKER","".join(p.get_text() for p in doc))

    def test_invalid_options(self):
        for opts in (("bad",18,12),("a4",5,12),("a4",18,20)):
            with self.assertRaises(ValueError):
                pdf_options(*opts)

    def test_unreviewed_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                export_book("pdf",{1:self.page(1,"متن")},folder,"Title","English","Persian",True)
