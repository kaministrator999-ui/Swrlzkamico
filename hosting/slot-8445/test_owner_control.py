"""Real lock, thread, socket and HTTP tests; never invoke actual systemctl restart."""
import errno
import fcntl
import json
import multiprocessing
import os
from pathlib import Path
import socket
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.request
import urllib.error
import restart_broker as rb
import service_control
import telemetry

TOKEN=b"a"*48
REQUEST={"operation":"restart","token":TOKEN.decode()}
def idle(uid):
    return {n:{"active_requests":0,"queued_requests":0} for n in ("coder","vision")}
def active():
    return {"LoadState":"loaded","ActiveState":"active","Job":"0"}
def child_lock(path,ready,release):
    with open(path,"rb") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        ready.set()
        release.wait(10)

class BrokerTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/".cpu-inference.lock"
        self.path.touch(mode=0o600)
        self.uid=os.getuid()
        self.calls=[]
        self.b=rb.Broker(TOKEN,self.uid,self.path,idle,active,lambda:self.calls.append("restart"))
    def call(self):
        return self.b.handle(self.uid,REQUEST)[0]
    def test_auth_and_fixed_operation(self):
        for uid,req in [(self.uid+1,REQUEST),(self.uid,dict(REQUEST,token="wrong")),(self.uid,dict(REQUEST,operation="shell")),(self.uid,dict(REQUEST,unit="anything"))]:
            self.assertIn(self.b.handle(uid,req)[0],(400,403))
        self.assertEqual(self.calls,[])
    def test_idle_success_and_cooldown(self):
        self.assertEqual(self.call(),200)
        self.assertEqual(self.call(),429)
        self.assertEqual(self.calls,["restart"])
    def test_unknown_and_pending(self):
        for value in (None,True,1,float("nan"),-1):
            self.b.activity=lambda uid:{"coder":{"active_requests":value,"queued_requests":0},"vision":idle(uid)["vision"]}
            self.assertEqual(self.call(),409)
        self.b.activity=lambda uid:{}
        self.assertEqual(self.call(),409)
        self.b.activity=lambda uid:{**idle(uid),"vision":{"active_requests":0,"queued_requests":1}}
        self.assertEqual(self.call(),409)
        self.assertEqual(self.calls,[])
    def test_real_other_process_inference_lock(self):
        ctx=multiprocessing.get_context("spawn")
        ready,release=ctx.Event(),ctx.Event()
        p=ctx.Process(target=child_lock,args=(self.path,ready,release))
        p.start()
        try:
            self.assertTrue(ready.wait(5))
            self.assertEqual(self.call(),409)
            self.assertEqual(self.calls,[])
        finally:
            release.set()
            p.join(5)
            if p.is_alive():p.terminate();p.join()
        self.assertEqual(p.exitcode,0)
        self.assertEqual(self.call(),200)
    def test_concurrent_requests_and_lease_held_through_restart(self):
        entered,release=threading.Event(),threading.Event()
        results=[]
        def restart():
            self.calls.append("restart")
            entered.set()
            if not release.wait(5):raise RuntimeError("test timeout")
        self.b.run_restart=restart
        t=threading.Thread(target=lambda:results.append(self.call()))
        t.start()
        try:
            self.assertTrue(entered.wait(5))
            self.assertEqual(self.call(),409)
            with open(self.path,"rb") as f:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            # The original bug: dashboard telemetry observes our lease as busy.
            with patch.object(telemetry,"MODEL_CACHE",self.path.parent),patch.object(telemetry,"inference_metrics",return_value={}):
                self.assertEqual(telemetry.inference_details()["active_model"],"unknown")
        finally:
            release.set();t.join(5)
        self.assertFalse(t.is_alive())
        self.assertEqual(results,[200])
        self.assertEqual(self.calls,["restart"])
    def test_metrics_sampled_under_lease_without_reacquire(self):
        def check(uid):
            with open(self.path,"rb") as f:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
            return idle(uid)
        self.b.activity=check
        self.assertEqual(self.call(),200)
    def test_missing_symlink_and_unstable_unit(self):
        self.path.unlink()
        self.assertEqual(self.call(),409)
        other=self.path.with_name("other");other.touch(mode=0o600)
        self.path.symlink_to(other)
        self.assertEqual(self.call(),409)
        self.path.unlink();self.path.touch(mode=0o600)
        self.b.get_state=lambda:{**active(),"Job":"42"}
        self.assertEqual(self.call(),409)
        self.assertEqual(self.calls,[])
    def test_unix_socket_protocol_real_peer(self):
        path=str(self.path.parent/"broker.sock")
        try:
            server=rb.Server(path,rb.Handler)
        except PermissionError as e:
            if e.errno==errno.EPERM and not os.environ.get("GITHUB_ACTIONS"):
                self.skipTest("Execution sandbox forbids AF_UNIX sockets")
            raise
        with server:
            server.broker=self.b
            t=threading.Thread(target=server.serve_forever)
            t.start()
            try:
                with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                    sock.connect(path)
                    sock.sendall(json.dumps(dict(REQUEST,token="wrong")).encode()+b"\n")
                    self.assertEqual(json.loads(sock.makefile("rb").readline())["code"],403)
                with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                    sock.connect(path)
                    sock.sendall(json.dumps(REQUEST).encode()+b"\n")
                    self.assertEqual(json.loads(sock.makefile("rb").readline())["code"],200)
            finally:server.shutdown();t.join(5)
        self.assertEqual(self.calls,["restart"])
    def test_unprovisioned_dashboard(self):
        with patch.object(service_control,"SOCKET",str(self.path.parent/"missing")):
            self.assertEqual(service_control.restart_owner(TOKEN.decode())[0],503)

class HttpTests(unittest.TestCase):
    def test_origin_and_body_rejected_before_broker(self):
        with telemetry.ThreadingHTTPServer(("127.0.0.1",0),telemetry.Handler) as server:
            t=threading.Thread(target=server.serve_forever);t.start()
            origin="http://127.0.0.1:"+str(server.server_port)
            try:
                with patch.object(service_control,"restart_owner") as call:
                    for site,body,expected in [("https://foreign.invalid",b"{}",403),(origin,b'{"x":1}',400),("",b"{}",403)]:
                        req=urllib.request.Request(origin+"/api/control/restart",data=body,headers={"Origin":site,"Content-Type":"application/json"})
                        with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req,timeout=2)
                        self.assertEqual(e.exception.code,expected)
                    call.assert_not_called()
            finally:server.shutdown();t.join(5)

if __name__=="__main__":
    unittest.main()
