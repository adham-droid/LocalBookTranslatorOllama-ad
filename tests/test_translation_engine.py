"""Provider dispatch regression tests; GPL-3.0."""
import unittest
from translation_engine import dispatch

class ProviderTests(unittest.TestCase):
    def run_engine(self, engine, local, remote):
        return dispatch("prompt", engine=engine, local_call=local, remote_call=remote,
                        local_model="primary", backup_model="backup", remote_model="remote")

    def test_local_backup_records_model(self):
        calls = []
        def local(model, prompt):
            calls.append(model)
            return "translation" if model == "backup" else ""
        result = self.run_engine("ollama", local, lambda p: self.fail("remote called"))
        self.assertTrue(result.ok)
        self.assertEqual(result.model, "backup")
        self.assertEqual(calls, ["primary", "backup"])

    def test_remote_failure_no_local_fallback(self):
        result = self.run_engine("deepseek", lambda *a: self.fail("local called"), lambda p: "")
        self.assertFalse(result.ok)
        self.assertEqual(result.provider, "deepseek")

    def test_remote_success(self):
        result = self.run_engine("deepseek", lambda *a: self.fail("local called"), lambda p: "ok")
        self.assertTrue(result.ok)
        self.assertEqual(result.model, "remote")
