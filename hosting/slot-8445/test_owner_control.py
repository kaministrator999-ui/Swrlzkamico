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
import time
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
        self.vision=self.path.with_name(".inference.lock")
        self.vision.touch(mode=0o600)
        self.deploy=self.path.with_name("checkout.lock")
        self.deploy.touch()
        self.deploy.chmod(0o660)
        self.calls=[]
        self.b=rb.Broker(TOKEN,self.uid,self.path,idle,active,lambda:self.calls.append("restart"),
                         vision_lock=self.vision,deploy_lock=self.deploy,
                         deploy_uid=self.uid,deploy_gid=os.getgid())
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
            for path in (self.path,self.vision,self.deploy):
                with open(path,"rb") as f:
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
    def test_real_other_process_vision_and_deploy_leases(self):
        ctx=multiprocessing.get_context("spawn")
        for path in (self.vision,self.deploy):
            ready,release=ctx.Event(),ctx.Event()
            p=ctx.Process(target=child_lock,args=(path,ready,release))
            p.start()
            try:
                self.assertTrue(ready.wait(5))
                self.assertEqual(self.call(),409)
                self.assertEqual(self.calls,[])
            finally:
                release.set();p.join(5)
                if p.is_alive():p.terminate();p.join()
            self.assertEqual(p.exitcode,0)
        self.assertEqual(self.call(),200)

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

class ColdVisionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.uid=os.getuid()
        self.diag={"stage":"waiting_for_capacity","error":None,"availableGiB":3.817,"at":time.time()}
        self.scheduler={"active":None,"at":time.time()}
        for key,name in (("VISION_DIAG","status"),("CPU_STATE","scheduler"),
                         ("READY_FILE","ready"),("BAD_FILE","bad")):
            p=patch.object(rb,key,self.root/name);p.start();self.addCleanup(p.stop)
        self.write(rb.VISION_DIAG,self.diag)
        self.write(rb.CPU_STATE,self.scheduler)
        self.original_process=rb.only_coder_process
        p=patch.object(rb,"only_coder_process",return_value=True)
        self.process=p.start();self.addCleanup(p.stop)
        p=patch.object(rb.socket,"create_connection",side_effect=ConnectionRefusedError())
        self.probe=p.start();self.addCleanup(p.stop)

    def write(self,path,value):
        path.write_text(json.dumps(value));path.chmod(0o600)

    def metrics(self,port,uid):
        if port==16947:return idle(uid)["coder"]
        raise urllib.error.URLError(ConnectionRefusedError())

    def test_capacity_wait_is_verified_not_assumed(self):
        with patch.object(rb,"metrics",side_effect=self.metrics),patch.object(rb,"state",return_value={**active(),"MainPID":"123"}):
            self.assertEqual(rb.idle_metrics(self.uid),idle(self.uid))
        self.assertEqual(self.process.call_count,2)
        self.probe.assert_called_once_with(("127.0.0.1",16948),timeout=1)

    def test_capacity_branch_through_real_broker_leases(self):
        cpu,vision,deploy=(self.root/n for n in ("cpu.lock","vision.lock","deploy.lock"))
        for path in (cpu,vision,deploy):
            path.touch(mode=0o600)
        deploy.chmod(0o660)
        calls=[]
        current={**active(),"MainPID":"123"}
        def check(uid):
            for path in (cpu,vision,deploy):
                with path.open("rb") as f:
                    with self.assertRaises(BlockingIOError):
                        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            return rb.idle_metrics(uid)
        b=rb.Broker(TOKEN,self.uid,cpu,check,lambda:current,lambda:calls.append("restart"),
                    vision_lock=vision,deploy_lock=deploy,deploy_uid=self.uid,deploy_gid=os.getgid())
        with patch.object(rb,"metrics",side_effect=self.metrics),patch.object(rb,"state",return_value=current):
            self.write(rb.CPU_STATE,{"active":"vision"})
            self.assertEqual(b.handle(self.uid,REQUEST)[0],409)
            self.assertEqual(calls,[])
            self.write(rb.CPU_STATE,self.scheduler)
            self.assertEqual(b.handle(self.uid,REQUEST)[0],200)
            self.assertEqual(calls,["restart"])

    def test_other_metrics_errors_never_become_idle(self):
        errors=(urllib.error.URLError(TimeoutError()),urllib.error.HTTPError("http://localhost",401,"unauthorized",{},None),ValueError("invalid metrics"))
        for error in errors:
            with patch.object(rb,"metrics",side_effect=[idle(self.uid)["coder"],error]),patch.object(rb,"cold_vision_idle") as cold:
                with self.assertRaises(type(error)):
                    rb.idle_metrics(self.uid)
                cold.assert_not_called()

    def test_stale_invalid_and_active_state_fail_closed(self):
        for override in ({"stage":"loading"},{"stage":"failed"},{"stage":"waiting_for_cpu"},{"error":"bad"},{"at":time.time()-70},{"at":time.time()+10},{"availableGiB":8},{"availableGiB":True},{"availableGiB":float("nan")}):
            with self.subTest(override=override):
                self.write(rb.VISION_DIAG,{**self.diag,**override})
                with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)
        self.write(rb.VISION_DIAG,self.diag)
        for value in ({},{"active":"text"},{"active":"vision"},{"active":"reference-model"}):
            self.write(rb.CPU_STATE,value)
            with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)

    def test_ready_unhealthy_or_unexpected_process_rejected(self):
        for path in (rb.READY_FILE,rb.BAD_FILE):
            path.symlink_to(self.root/"missing")
            with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)
            path.unlink()
        self.process.return_value=False
        with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)
        self.process.side_effect=[True,False]
        with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)

    def test_listener_appearance_and_unsafe_status_file_rejected(self):
        from unittest.mock import MagicMock
        self.probe.side_effect=None
        self.probe.return_value=MagicMock()
        with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)
        rb.VISION_DIAG.chmod(0o644)
        with self.assertRaises(ValueError):rb.cold_vision_idle(self.uid,123)

    def test_real_proc_fixture_rejects_dynamic_model(self):
        # Exercise actual /proc parser independently of the patched check.
        binary=self.root/"llama-server";binary.touch()
        proc=self.root/"proc";proc.mkdir()
        def model(pid,port):
            d=proc/str(pid);d.mkdir()
            (d/"comm").write_text("llama-server\n")
            (d/"exe").symlink_to(binary)
            (d/"cmdline").write_bytes(b"llama-server\0--port\0"+str(port).encode()+b"\0")
        model(123,16947)
        with patch.object(rb,"LLAMA_BIN",binary):
            # The mock wraps the original via the module reload-free helper.
            original=self.original_process
            self.assertTrue(original(self.uid,123,proc))
            model(456,49152)
            self.assertFalse(original(self.uid,123,proc))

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
