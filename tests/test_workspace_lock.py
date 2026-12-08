"""Regression tests for Phase 1C; GPL-3.0."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from workspace_lock import WorkspaceLock, WorkspaceBusy

class LockTests(unittest.TestCase):
    def test_conflicting_process_and_release(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            code = ("import sys; from workspace_lock import WorkspaceLock, WorkspaceBusy; "
                    "lock = WorkspaceLock(sys.argv[1]); "
                    "\ntry:\n with lock: pass\nexcept WorkspaceBusy:\n sys.exit(7)")
            with WorkspaceLock(root):
                result = subprocess.run([sys.executable, "-c", code, str(root)], timeout=15)
                self.assertEqual(result.returncode, 7)
            result = subprocess.run([sys.executable, "-c", code, str(root)], timeout=15)
            self.assertEqual(result.returncode, 0)
            self.assertTrue((root / ".workspace.lock").exists())

    def test_separate_workspaces(self):
        with tempfile.TemporaryDirectory() as folder:
            with WorkspaceLock(Path(folder) / "a"):
                with WorkspaceLock(Path(folder) / "b"):
                    pass

    def test_exception_releases(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                with WorkspaceLock(folder):
                    raise ValueError("test")
            with WorkspaceLock(folder):
                pass

if __name__ == "__main__":
    unittest.main()
