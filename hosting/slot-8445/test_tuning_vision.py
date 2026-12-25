import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("vision_runtime", Path(__file__).resolve().parents[2]/"scripts/ovh_vision_runtime.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class VisionTuning(unittest.TestCase):
    def test_validation(self):
        defaults=["--threads","8","--threads-batch","8","--ctx-size","8192","--batch-size","512","--ubatch-size","256","--parallel","1"]
        self.assertEqual(v.validate_resident_settings(defaults,{"context":4096})[5],"4096")
        for settings in ({"swap_mib":100},{"batch":32},{"parallel":2},{"context":True}):
            with self.assertRaises(RuntimeError):
                v.validate_resident_settings(defaults,settings)

    def test_verified_rollback(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(v,"CACHE",Path(tmp)), patch.object(v,"RESIDENT",object()), patch.object(v,"stop_resident"), patch.object(v,"load_resident_checked") as load, patch.object(v,"verify_resident",side_effect=[RuntimeError("bad"),None]) as verify:
            v.write_resident_profile({"context":4096})
            v.write_metric(".resident-tuning-pending.json",{"context":2048})
            v.apply_pending_resident()
            self.assertEqual(v.read_resident_profile(),{"context":4096})
            self.assertEqual(load.call_count,2)
            self.assertEqual(verify.call_count,2)
            self.assertEqual(v.read_resident_profile(".resident-tuning-result.json")["status"],"rolled_back")

if __name__=="__main__":
    unittest.main()
