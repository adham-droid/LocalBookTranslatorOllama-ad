"""Regression tests for Phase 2A; GPL-3.0."""
import tempfile
import unittest
from pathlib import Path
from project_library import create_project, list_projects

class ProjectLibraryTests(unittest.TestCase):
    def test_create_and_list_independent_projects(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            a = create_project(base, "book-a", "کتاب الف")
            b = create_project(base, "book-b", "کتاب ب", "French", "Persian")
            (a / "input" / "source.txt").write_text("one")
            result = {p["id"]: p for p in list_projects(base, "book-b")}
            self.assertEqual(result["book-a"]["input_files"], 1)
            self.assertEqual(result["book-b"]["input_files"], 0)
            self.assertTrue(result["book-b"]["active"])
            self.assertEqual(result["book-b"]["source_language"], "French")
            self.assertTrue((b / "settings.local.json").exists())
            self.assertIn("", result)

    def test_duplicate_does_not_change_title(self):
        with tempfile.TemporaryDirectory() as folder:
            create_project(folder, "book-a", "Original")
            with self.assertRaises(FileExistsError):
                create_project(folder, "book-a", "Replacement")
            self.assertEqual(list_projects(folder)[1]["title"], "Original")

    def test_invalid_id_and_title(self):
        with tempfile.TemporaryDirectory() as folder:
            for project_id, title in [("../escape", "Title"), ("", "Title"), ("valid", ""), ("valid", None)]:
                with self.subTest(project_id=project_id), self.assertRaises(ValueError):
                    create_project(folder, project_id, title)
            self.assertEqual(len(list_projects(folder)), 1)
