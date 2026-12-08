"""Offline advisory QA tests; GPL-3.0."""
import unittest
from quality_checks import check_text

class QualityTests(unittest.TestCase):
    def test_persian_digits_match(self):
        self.assertEqual(check_text("There are 12 devices and 3.5 units.", "۱۲ دستگاه و ۳٫۵ واحد وجود دارد."), [])

    def test_missing_numbers_and_math(self):
        result = check_text("Use 123 devices and $x^2$.", "از 124 دستگاه و $x^3$ استفاده کنید.")
        self.assertIn("numbers_missing_or_changed", result)
        self.assertIn("numbers_added_or_changed", result)
        self.assertIn("math_changed", result)

    def test_empty_and_glossary(self):
        self.assertEqual(check_text("Network", ""), ["missing_translation"])
        self.assertIn("glossary_term_not_found", check_text("Network", "اتصال", [{"source":"Network","target":"شبکه"}]))

    def test_repeated_and_short(self):
        self.assertIn("unusually_short", check_text("a long source " * 20, "short"))
        line = "A repeated sentence in output"
        self.assertIn("repeated_lines", check_text("A different source sentence", line+"\n"+line))
