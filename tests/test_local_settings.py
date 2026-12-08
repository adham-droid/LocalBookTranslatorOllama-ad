"""Regression tests for Phase 1A; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from local_settings import load_settings, save_settings, validate_settings

class SettingsTests(unittest.TestCase):
    def test_roundtrip_and_merge(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "settings.json"
            self.assertEqual(load_settings(p), {})
            save_settings(p, {"book_title": "کتاب"})
            save_settings(p, {"book_topic": "موضوع"})
            self.assertEqual(load_settings(p), {"book_title": "کتاب", "book_topic": "موضوع"})

    def test_reject_unknown_and_secret(self):
        for value in ({"deepseek_api_key": "test"}, {"unknown": "test"}, {"book_title": 3}, {"book_title": ""}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_settings(value)

    def test_invalid_update_preserves_previous(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "settings.json"
            save_settings(p, {"book_title": "original"})
            with self.assertRaises(ValueError):
                save_settings(p, {"book_title": ""})
            self.assertEqual(load_settings(p), {"book_title": "original"})

if __name__ == "__main__":
    unittest.main()
