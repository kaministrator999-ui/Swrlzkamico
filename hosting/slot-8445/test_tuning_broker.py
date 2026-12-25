import unittest
import tempfile
import os
import fcntl
from pathlib import Path
from restart_broker import Broker

class TuningBrokerTests(unittest.TestCase):
    def test_guarded_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/name for name in ("cpu","vision","deploy")]
            for p in paths: p.touch(mode=0o600)
            paths[2].chmod(0o660)
            uid=os.getuid()
            token=b"a"*48
            calls=[]
            def apply(settings):
                for p in paths:
                    with p.open("rb") as f:
                        with self.assertRaises(BlockingIOError):
                            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                calls.append(settings)
            idle=lambda uid:{n:{"active_requests":0,"queued_requests":0} for n in ("coder","vision")}
            state=lambda:{"LoadState":"loaded","ActiveState":"active","Job":"0"}
            broker=Broker(token,uid,paths[0],idle,state,lambda: self.fail("Unexpected restart"),vision_lock=paths[1],deploy_lock=paths[2],deploy_uid=uid,deploy_gid=os.getgid())
            req={"operation":"apply_tuning","token":token.decode(),"settings":{"threads":4}}
            self.assertEqual(broker.handle(uid,req)[0],400)
            broker.apply_tuning=apply
            self.assertEqual(broker.handle(uid+1,req)[0],403)
            self.assertEqual(broker.handle(uid,dict(req,token="bad"))[0],403)
            with paths[0].open("rb") as f:
                fcntl.flock(f,fcntl.LOCK_EX)
                self.assertEqual(broker.handle(uid,req)[0],409)
            self.assertEqual(calls,[])
            self.assertEqual(broker.handle(uid,req)[0],200)
            self.assertEqual(calls,[{"threads":4}])
            self.assertEqual(broker.handle(uid,req)[0],429)
