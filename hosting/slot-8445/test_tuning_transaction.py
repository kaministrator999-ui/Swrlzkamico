import tempfile
import unittest
from pathlib import Path
from tuning_transaction import apply_transaction

class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "override.conf"
        self.calls = []
    def reload(self):
        self.calls.append("reload")
    def restart(self):
        self.calls.append("restart")
    def apply(self, health):
        apply_transaction(self.path, b"new", self.reload, self.restart, health)
    def test_success(self):
        self.path.write_bytes(b"old")
        self.apply(lambda: True)
        self.assertEqual(self.path.read_bytes(), b"new")
        self.assertEqual(self.calls, ["reload", "restart"])
    def test_restore(self):
        self.path.write_bytes(b"old")
        results = iter([False, True])
        with self.assertRaisesRegex(RuntimeError, "previous configuration restored"):
            self.apply(lambda: next(results))
        self.assertEqual(self.path.read_bytes(), b"old")
        self.assertEqual(self.calls, ["reload", "restart"] * 2)
    def test_restore_absence(self):
        results = iter([False, True])
        with self.assertRaisesRegex(RuntimeError, "previous configuration restored"):
            self.apply(lambda: next(results))
        self.assertFalse(self.path.exists())
    def test_failed_rollback(self):
        with self.assertRaisesRegex(RuntimeError, "rollback failed"):
            self.apply(lambda: False)
    def test_symlink(self):
        target = self.path.with_name("target")
        target.write_bytes(b"old")
        self.path.symlink_to(target)
        with self.assertRaises(ValueError):
            self.apply(lambda: True)
        self.assertEqual(target.read_bytes(), b"old")
        self.assertEqual(self.calls, [])
