"""Console encoding regression tests; GPL-3.0."""
import io
import unittest
from contextlib import redirect_stdout
from console_output import safe_print

class ConsoleOutputTests(unittest.TestCase):
    def test_strict_windows_codepage(self):
        buffer = io.BytesIO()
        with io.TextIOWrapper(buffer, encoding="cp1252", errors="strict") as stream:
            with redirect_stdout(stream):
                safe_print("⚠ فارسی", flush=True)
            result = buffer.getvalue().decode("cp1252")
            self.assertIn(r"\u26a0", result)
            self.assertIn(r"\u0641", result)

    def test_unicode_writer_preserves_text(self):
        stream = io.StringIO()
        with redirect_stdout(stream):
            safe_print("فارسی", end="", flush=True)
        self.assertEqual(stream.getvalue(), "فارسی")
