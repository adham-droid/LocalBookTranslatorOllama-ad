"""Offline export structural tests; GPL-3.0."""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from grounding.schema import Page, Element
from book_agent.exporter import export_book, W

class ExportTests(unittest.TestCase):
    def page(self, folder):
        Image.new("RGB",(20,10),"white").save(Path(folder)/"figure.png")
        return Page(page_number=1,image_filename="page.png",image_width=100,image_height=100,
            elements=[Element(order=1,type="heading",content="Chapter",translated="فصل <اول>",
                              status="translated",translation_source_language="English",translation_target_language="Persian"),
                      Element(order=2,type="image",asset_path="figure.png",content="Figure")])

    def export(self,fmt,page,folder,review=False):
        return export_book(fmt,{1:page},folder,"کتاب","English","Persian",review)

    def test_html_safe_embedded_and_rtl(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.page(folder)
            html=self.export("html",page,folder).decode("utf-8")
            self.assertIn('dir="rtl"',html)
            self.assertIn("فصل &lt;اول&gt;",html)
            self.assertIn("data:image/png;base64,",html)

    def test_epub_structure(self):
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(io.BytesIO(self.export("epub",self.page(folder),folder))) as z:
                self.assertEqual(z.infolist()[0].filename,"mimetype")
                self.assertEqual(z.infolist()[0].compress_type,zipfile.ZIP_STORED)
                self.assertIsNone(z.testzip())
                for name in ("META-INF/container.xml","EPUB/package.opf","EPUB/book.xhtml","EPUB/nav.xhtml"):
                    ET.fromstring(z.read(name))
                self.assertIn("EPUB/images/image-1.png",z.namelist())

    def test_docx_structure_and_unicode(self):
        with tempfile.TemporaryDirectory() as folder:
            with zipfile.ZipFile(io.BytesIO(self.export("docx",self.page(folder),folder))) as z:
                self.assertIsNone(z.testzip())
                for name in ("[Content_Types].xml","_rels/.rels","word/_rels/document.xml.rels"):
                    ET.fromstring(z.read(name))
                doc=ET.fromstring(z.read("word/document.xml"))
                self.assertIn("فصل <اول>",[el.text for el in doc.iter("{"+W+"}t")])
                self.assertIsNotNone(doc.find(".//{"+W+"}bidi"))
                self.assertIn("word/media/image-1.png",z.namelist())

    def test_missing_translation_review_or_asset_blocks_export(self):
        with tempfile.TemporaryDirectory() as folder:
            page=self.page(folder)
            with self.assertRaises(ValueError):
                self.export("html",page,folder,True)
            page.elements[0].reviewed=True
            self.assertTrue(self.export("html",page,folder,True))
            page.elements[0].translation_target_language="French"
            with self.assertRaises(ValueError):
                self.export("docx",page,folder)
            page.elements[0].translation_target_language="Persian"
            (Path(folder)/"figure.png").unlink()
            with self.assertRaises(ValueError):
                self.export("epub",page,folder)
