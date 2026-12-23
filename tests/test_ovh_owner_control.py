"""Offline fail-closed checks; never invoke live systemctl."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

SOURCE=Path(__file__).resolve().parents[1]/"hosting/slot-8445/service_control.py"
spec=importlib.util.spec_from_file_location("service_control_under_test",SOURCE)
control=importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)

class ServiceControlTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        control.LOCK=Path(self.temp.name)/"worker.lock"
        control.LOCK.touch()
        control.LOG=Path(self.temp.name)/"operations.jsonl"
        control.LAST_ATTEMPT=0
        self.env=mock.patch.dict(os.environ,{"SWRLZ_OWNER_CONTROL_TOKEN":"a"*48})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.state=mock.patch.object(control,"_state",return_value={"ActiveState":"active"})
        self.state.start()
        self.addCleanup(self.state.stop)
    @staticmethod
    def idle():
        return {"coder":{"active_requests":0,"queued_requests":0},
                "vision":{"active_requests":0,"queued_requests":0},"active_model":None}
    def test_requires_owner_token(self):
        with mock.patch.object(control.subprocess,"run") as run:
            for token in ("","wrong"):
                code,_=control.restart_owner(token,self.idle)
                self.assertEqual(code,403)
            run.assert_not_called()
    def test_unprovisioned_is_read_only(self):
        os.environ.pop("SWRLZ_OWNER_CONTROL_TOKEN")
        code,_=control.restart_owner("a"*48,self.idle)
        self.assertEqual(code,503)
    def test_unknown_activity_fails_closed(self):
        with mock.patch.object(control.subprocess,"run") as run:
            for metrics in (lambda:{},lambda:{"coder":{"active_requests":1,"queued_requests":0},"vision":{"active_requests":0,"queued_requests":0}},
                            lambda:{**self.idle(),"active_model":"vision"}):
                code,_=control.restart_owner("a"*48,metrics)
                self.assertEqual(code,409)
            run.assert_not_called()
    def test_exact_allowlisted_restart_only(self):
        with mock.patch.object(control.subprocess,"run",return_value=mock.Mock(returncode=0)) as run:
            code,result=control.restart_owner("a"*48,self.idle)
            self.assertEqual(code,200)
            self.assertTrue(result["ok"])
            self.assertEqual(run.call_args.args[0],["/usr/bin/sudo","-n","/usr/bin/systemctl","restart","swrlz-inference.service"])
            code,_=control.restart_owner("a"*48,self.idle)
            self.assertEqual(code,429)
            self.assertEqual(run.call_count,1)
    def test_restart_denied_without_sudo(self):
        with mock.patch.object(control.subprocess,"run",return_value=mock.Mock(returncode=1)):
            code,_=control.restart_owner("a"*48,self.idle)
            self.assertEqual(code,502)
    def test_busy_lock_rejected(self):
        import fcntl
        fd=os.open(control.LOCK,os.O_RDONLY)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with mock.patch.object(control.subprocess,"run") as run:
                code,_=control.restart_owner("a"*48,self.idle)
                self.assertEqual(code,409)
                run.assert_not_called()
        finally:
            os.close(fd)

if __name__=="__main__":
    unittest.main()
