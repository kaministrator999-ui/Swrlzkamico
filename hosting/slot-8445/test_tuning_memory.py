import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tuning_store import Store, validate
from tuning_systemd import render_coder_dropin
from tuning_owner import factory_values

class MemoryTests(unittest.TestCase):
    def test_limits(self):
        argv=["/srv/swrlz/runtime/llama.cpp/build/bin/llama-server","-t","8"]
        result=render_coder_dropin(argv,{"ram_mib":6144,"swap_mib":2048})
        self.assertIn("MemoryMax=6442450944\n",result)
        self.assertIn("MemorySwapMax=2147483648\n",result)
        self.assertNotIn("MemoryMax=",render_coder_dropin(argv,{}))
        for model,settings in [("vision",{"ram_mib":1024}),("coder",{"ram_mib":0}),("coder",{"ram_mib":True})]:
            with self.assertRaises(ValueError):
                validate(model,settings)

    def test_factory_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"store.sqlite"
            store=Store(path)
            original={"ram_mib":"Unlimited","observed_ram_mib":2048,"threads":8}
            self.assertEqual(store.factory_metadata("coder",original),original)
            self.assertEqual(Store(path).factory_metadata("coder",{"ram_mib":6144}),original)
            factory=store.save("coder",{})
            store.select("coder","factory",factory)
            store.select("coder","high_memory",store.save("coder",{"ram_mib":6144}))
            self.assertEqual(store.reset("coder"),factory)
            self.assertEqual(store.get("coder",factory)["settings"],{})

    def test_factory_unlimited(self):
        with patch("tuning_owner.trusted_baseline",return_value=["llama-server","-t","8","--ctx-size=4096"]), patch("tuning_owner.DROPIN") as dropin, patch("tuning_owner.subprocess.check_output",side_effect=["infinity","infinity","2147483648"]):
            dropin.exists.return_value=False
            self.assertEqual(factory_values(),{"threads":8,"context":4096,"ram_mib":"Unlimited","swap_mib":"Unlimited","observed_ram_mib":2048})
