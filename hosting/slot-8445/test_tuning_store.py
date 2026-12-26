import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tuning_store import Store, validate

class TuningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "tuning.sqlite3"
        self.store = Store(self.path)

    def test_validation(self):
        for settings in ({"threads": True}, {"threads": 0}, {"mmap": 1}, {"command": "x"}, {"swap_mib": -1}):
            with self.assertRaises(ValueError):
                validate("coder", settings)

    def test_history_and_reset(self):
        a = self.store.save("coder", {"threads": 4})
        b = self.store.save("coder", {"threads": 6})
        self.store.select("coder", "factory", a)
        self.store.select("coder", "factory", b)
        self.store.select("coder", "staged", b)
        self.store.record(b, "warm-v1", {"engine": "test"}, {"tokens_per_second": 5.8}, "completed")
        self.assertEqual(self.store.reset("coder"), a)
        reopened = Store(self.path)
        self.assertEqual(reopened.history("coder")[0]["settings"], {"threads": 6})
        self.assertEqual(reopened.history("vision"), [])
        with self.assertRaises(ValueError):
            reopened.select("vision", "default", a)

    def test_concurrent_records(self):
        ident = self.store.save("vision", {"threads": 4})
        def run(i):
            return self.store.record(ident, "warm-v1", {}, {"tokens_per_second": i}, "completed")
        with ThreadPoolExecutor(max_workers=4) as pool:
            ids = list(pool.map(run, range(20)))
        self.assertEqual(len(set(ids)), 20)
        self.assertEqual(len(self.store.history("vision")), 20)

    def test_working_history_is_idempotent(self):
        a=self.store.save("vision", {})
        b=self.store.save("vision", {"threads":4})
        self.store.mark_working("vision",a)
        self.store.mark_working("vision",b)
        self.store.mark_working("vision",b)
        selections=self.store.configurations("vision")["selections"]
        self.assertEqual(selections["last_working"],b)
        self.assertEqual(selections["previous"],a)
        with self.assertRaises(ValueError):
            self.store.mark_working("coder",b)
        self.store.mark_working("vision",a)
        self.assertEqual(self.store.configurations("vision")["selections"]["previous"],b)

    def test_invalid_metrics(self):
        ident = self.store.save("coder", {})
        for value in (float("nan"), float("inf"), -1, True):
            with self.assertRaises(ValueError):
                self.store.record(ident, "warm-v1", {}, {"speed": value}, "completed")

if __name__ == "__main__":
    unittest.main()
