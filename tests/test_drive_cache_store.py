import hashlib
import tempfile
import unittest
from unittest.mock import patch
from api.drive_cache_store import DriveCache

class CacheTests(unittest.TestCase):
    def test_revision_and_isolation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict("os.environ",{"SWRLZ_DRIVE_CACHE_DIR":d}):
            a=DriveCache("a","g","full")
            b=DriveCache("b","g","full")
            c=DriveCache("a","g","limited")
            raw=b"test asset"
            m={"id":"file","version":"1","size":str(len(raw)),"sha256Checksum":hashlib.sha256(raw).hexdigest()}
            calls=[]
            def download():
                calls.append(1)
                yield raw
            path=a.fetch_asset(m,download,lambda:m)
            self.assertEqual(path.read_bytes(),raw)
            self.assertEqual(a.fetch_asset(m,download,lambda:m),path)
            self.assertEqual(len(calls),1)
            self.assertFalse(b.asset_path("file","1").exists())
            self.assertFalse(c.asset_path("file","1").exists())
            a.save_manifest({"files":{"file":m},"cursor":"next"})
            self.assertEqual(DriveCache("a","g","full").manifest()["cursor"],"next")
            self.assertIsNone(b.manifest()["cursor"])
            with self.assertRaises(ValueError):
                a.fetch_asset(dict(m,version="2"),download,lambda:dict(m,version="3"))
            self.assertFalse(a.asset_path("file","2").exists())

if __name__=="__main__":
    unittest.main()
