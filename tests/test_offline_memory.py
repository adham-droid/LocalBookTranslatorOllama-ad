"""Offline policy and local memory tests; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from offline_policy import cloud_enabled, require_loopback, require_local_model
from translation_engine import TranslationResult
from translation_memory import (TranslationMemory, memory_key, load_glossary,
                                save_glossary, glossary_context)

class OfflineMemoryTests(unittest.TestCase):
    def test_cloud_opt_in(self):
        self.assertFalse(cloud_enabled({}))
        self.assertFalse(cloud_enabled({"BOOK_TRANSLATOR_ENABLE_CLOUD":"true"}))
        self.assertTrue(cloud_enabled({"BOOK_TRANSLATOR_ENABLE_CLOUD":"1"}))

    def test_loopback_and_model_guard(self):
        self.assertEqual(require_loopback("http://127.0.0.1:11434/api/generate"),
                         "http://127.0.0.1:11434/api/generate")
        for url in ("https://example.com", "http://127.0.0.1@example.com", "http://192.168.1.1"):
            with self.assertRaises(ValueError):
                require_loopback(url)
        with self.assertRaises(ValueError):
            require_local_model("model:cloud")

    def test_memory_success_is_local_and_exact(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = TranslationMemory(Path(folder) / "memory.sqlite3")
            key = memory_key("prompt", {"model":"main"})
            self.assertIsNone(cache.get(key, "main"))
            for result in (TranslationResult("bad", "ollama", "main", False),
                           TranslationResult("remote", "deepseek", "main", True),
                           TranslationResult("backup", "ollama", "backup", True)):
                cache.put(key, result, "main")
            self.assertEqual(cache.count(), 0)
            cache.put(key, TranslationResult("good", "ollama", "main", True), "main")
            self.assertEqual(cache.get(key, "main").text, "good")
            self.assertIsNone(cache.get(memory_key("other", {"model":"main"}), "main"))
            self.assertIsNone(cache.get(key, "other"))
            cache.clear()
            self.assertEqual(cache.count(), 0)

    def test_glossary_and_duplicate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "glossary.json"
            entries = [{"source":"Network","target":"شبکه"}]
            save_glossary(path, entries)
            self.assertEqual(load_glossary(path), entries)
            self.assertIn("شبکه", glossary_context("network security", entries))
            self.assertEqual(glossary_context("book", entries), "")
            with self.assertRaises(ValueError):
                save_glossary(path, entries + [{"source":"network","target":"دیگر"}])
            self.assertEqual(load_glossary(path), entries)
