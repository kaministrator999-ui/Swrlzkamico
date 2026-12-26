#!/usr/bin/env python3
"""Root-installed, fixed-operation broker. Never run from a deploy-writable tree."""
from contextlib import ExitStack
import fcntl
import grp
import hmac
import json
import math
import os
from pathlib import Path
import re
import socket
import signal
import socketserver
import stat
import struct
import subprocess
import threading
import time
import urllib.request
import urllib.error

UNIT = "swrlz-inference.service"
SYSTEMCTL = "/usr/bin/systemctl"
CACHE = Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
LOCK = CACHE / ".cpu-inference.lock"
KEY = CACHE / ".vision-api-key"
VISION_LOCK = CACHE / ".inference.lock"
DEPLOY_LOCK = Path("/var/lib/swrlz-revision-gate/checkout.lock")
VISION_DIAG = CACHE / ".resident-status.json"
CPU_STATE = CACHE / ".cpu-inference-state.json"
READY_FILE = CACHE / ".resident-ready.json"
BAD_FILE = CACHE / ".resident-unhealthy"
LLAMA_BIN = Path("/srv/swrlz/runtime/llama.cpp/build/bin/llama-server")
DIAG_MAX_AGE = 60
SOCKET = "/run/swrlz-owner-control/restart.sock"
TOKEN_FILE = Path("/etc/swrlz-owner-control/token")
MAX_MESSAGE = 4096
MIN_INTERVAL = 120

def private_fd(path, uid):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_mode & 0o077 or info.st_nlink != 1:
        os.close(fd)
        raise ValueError("Unsafe private file")
    return fd

def read_private(path, uid, limit):
    with os.fdopen(private_fd(path,uid),"rb") as f:
        data = f.read(limit+1)
    if len(data)>limit:
        raise ValueError("Oversized private file")
    return data.strip()

def metrics(port, uid):
    headers = {}
    if port == 16948:
        key = read_private(KEY,uid,128).decode("ascii")
        if not re.fullmatch(r"[A-Za-z0-9_-]{40,80}",key):
            raise ValueError("Invalid vision key")
        headers["Authorization"] = "Bearer "+key
    # Never inherit proxy environment or follow redirects out of loopback.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    req = urllib.request.Request(f"http://127.0.0.1:{port}/metrics",headers=headers)
    with opener.open(req,timeout=2) as response:
        body = response.read(131073)
    if len(body)>131072:
        raise ValueError("Oversized metrics")
    body = body.decode("ascii")
    out = {}
    for key,name in (("active_requests","requests_processing"),("queued_requests","requests_deferred")):
        matches = re.findall(r"^llamacpp:"+name+r"\s+([0-9.eE+-]+)[ \t]*$",body,re.M)
        if len(matches)!=1:
            raise ValueError("Missing or ambiguous activity metrics")
        value = float(matches[0])
        if not math.isfinite(value) or value != 0:
            raise ValueError("Inference active or queued")
        out[key] = value
    return out

def deployment_fd(path, uid, gid):
    # The revision gate's root-owned lock excludes pinned deploys, including
    # historical maintenance probes that do not acquire the CPU lease.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    info = os.fstat(fd)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != uid
            or info.st_gid != gid or stat.S_IMODE(info.st_mode) != 0o660
            or info.st_nlink != 1):
        os.close(fd)
        raise ValueError("Unsafe deployment lease")
    return fd


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def private_json(path, uid):
    value = json.loads(read_private(path, uid, 4096))
    if not isinstance(value, dict):
        raise ValueError("Invalid private status")
    return value


def only_coder_process(uid, main_pid, proc=Path("/proc")):
    # A cold native review uses an ephemeral port. Refusal on 16948 alone
    # therefore cannot establish absence of a loaded/starting Vision model.
    # Check the known llama executable/comm across the host, not just TCP.
    if not isinstance(main_pid, int) or main_pid <= 0:
        raise ValueError("Unknown inference service PID")
    found = []
    for directory in proc.iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            comm = (directory / "comm").read_text().strip()
            if comm != "llama-server":
                continue
            identity = directory.stat()
            executable = (directory / "exe").resolve(strict=True)
            args = (directory / "cmdline").read_bytes().split(b"\0")
            if (identity.st_uid != uid or executable != LLAMA_BIN.resolve(strict=True)
                    or not (b"--port=16947" in args or
                            any(a == b"--port" and args[i+1:i+2] == [b"16947"]
                                for i,a in enumerate(args)))):
                return False
            found.append(int(directory.name))
        except FileNotFoundError:
            # A process may exit while /proc is enumerated. Any surviving
            # model must still pass the second check and the shared leases.
            continue
    return found == [main_pid]


def cold_vision_idle(uid, main_pid):
    # Called only after explicit ECONNREFUSED and while all three leases
    # are held. A timeout, auth error, malformed metrics or other failure
    # never enters this branch.
    diagnostic = private_json(VISION_DIAG, uid)
    scheduler = private_json(CPU_STATE, uid)
    now = time.time()
    at = diagnostic.get("at")
    available = diagnostic.get("availableGiB")
    if (diagnostic.get("stage") != "waiting_for_capacity"
            or "error" not in diagnostic or diagnostic["error"] is not None
            or type(at) not in (int,float) or not math.isfinite(at)
            or not 0 <= now-at <= DIAG_MAX_AGE
            or type(available) not in (int,float) or not math.isfinite(available)
            or not 0 <= available < 7.125
            or "active" not in scheduler or scheduler["active"] is not None
            or not absent(READY_FILE) or not absent(BAD_FILE)
            or not only_coder_process(uid, main_pid)):
        raise ValueError("Unverified unloaded Vision state")
    # Recheck refusal; an unexpected listener or network error rejects.
    try:
        with socket.create_connection(("127.0.0.1",16948),timeout=1):
            raise ValueError("Vision listener appeared")
    except ConnectionRefusedError:
        pass
    if not only_coder_process(uid, main_pid):
        raise ValueError("Unexpected model process")
    return {"active_requests":0,"queued_requests":0}


def idle_metrics(uid):
    # Do not call dashboard inference_details(): it reopens the held lease.
    coder = metrics(16947,uid)
    try:
        vision = metrics(16948,uid)
    except urllib.error.URLError as exc:
        if not isinstance(exc.reason, ConnectionRefusedError):
            raise
        current = state()
        if (current.get("ActiveState") != "active" or current.get("Job") not in ("","0")):
            raise ValueError("Inference service not stable")
        vision = cold_vision_idle(uid, int(current["MainPID"]))
    return {"coder":coder,"vision":vision}

def state():
    p = subprocess.run([SYSTEMCTL,"show",UNIT,"--property=ActiveState","--property=LoadState","--property=Job","--property=MainPID"],
                       capture_output=True,text=True,check=True,timeout=5)
    return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)

def restart():
    # Wait for the systemd job to finish even if the HTTP client disconnects.
    # A killed systemctl client does not necessarily cancel its systemd job.
    subprocess.run([SYSTEMCTL,"--no-ask-password","restart",UNIT],check=True,
                   stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def failure(code, message):
    return code,{"ok":False,"error":message}

class Broker:
    def __init__(self, token, uid, lock=LOCK, activity=idle_metrics, get_state=state, run_restart=restart,
                 *, vision_lock=VISION_LOCK, deploy_lock=DEPLOY_LOCK, deploy_uid=0, deploy_gid=None, apply_tuning=None, benchmark=None, vision_authorize=False):
        self.token,self.uid,self.lock = token,uid,lock
        self.activity,self.get_state,self.run_restart = activity,get_state,run_restart
        self.vision_lock,self.deploy_lock = vision_lock,deploy_lock
        self.deploy_uid,self.deploy_gid = deploy_uid,deploy_gid
        self.apply_tuning = apply_tuning
        self.benchmark = benchmark
        self.vision_authorize = vision_authorize
        self.guard = threading.Lock()
        self.last_attempt = None

    def handle(self, peer_uid, request):
        if peer_uid != self.uid:
            return failure(403,"Peer authorization rejected")
        if not isinstance(request,dict) or set(request) not in ({"operation","token"},{"operation","token","settings"}):
            return failure(400,"Invalid request")
        operation,token = request["operation"],request["token"]
        if operation == "status" and token == "" and set(request)=={"operation","token"}:
            body={"configured":True,"tuning":self.apply_tuning is not None,"benchmark":self.benchmark is not None,"vision":self.vision_authorize}
            if self.apply_tuning is not None and self.apply_tuning.__module__ == "tuning_owner":
                try:
                    from tuning_owner import factory_values
                    body["factory_values"]=factory_values()
                except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
                    pass
            return 200,body
        if operation == "apply_tuning":
            if self.apply_tuning is None or set(request)!={"operation","token","settings"} or not isinstance(request["settings"],dict):
                return failure(400,"Tuning unavailable or invalid request")
        elif operation == "benchmark":
            if self.benchmark is None or set(request)!={"operation","token","settings"} or not isinstance(request["settings"],dict):
                return failure(400,"Benchmark unavailable or invalid request")
        elif operation == "authorize_vision":
            if not self.vision_authorize or set(request)!={"operation","token"}:
                return failure(400,"Vision tuning unavailable")
        elif operation != "restart" or set(request)!={"operation","token"}:
            return failure(400,"Unsupported operation")
        if not isinstance(token,str) or not token.isascii() or len(token)>512 or not hmac.compare_digest(token.encode(),self.token):
            return failure(403,"Owner authorization rejected")
        if operation == "authorize_vision":
            return 200,{"ok":True}
        if not self.guard.acquire(blocking=False):
            return failure(409,"Restart operation already in progress")
        try:
            if operation != "benchmark" and self.last_attempt is not None and time.monotonic()-self.last_attempt < MIN_INTERVAL:
                return failure(429,"Restart cooldown active")
            with ExitStack() as stack:
                leases = []
                for path, opener in (
                    (self.deploy_lock, lambda p: deployment_fd(p,self.deploy_uid,self.deploy_gid)),
                    (self.lock, lambda p: private_fd(p,self.uid)),
                    (self.vision_lock, lambda p: private_fd(p,self.uid)),
                ):
                    fd = opener(path)
                    stack.callback(os.close,fd)
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    leases.append((path,fd))
                current = self.get_state()
                if current.get("LoadState")!="loaded" or current.get("ActiveState")!="active" or current.get("Job") not in ("","0"):
                    return failure(409,"Inference service not stably active")
                values = self.activity(self.uid)
                for name in ("coder","vision"):
                    for key in ("active_requests","queued_requests"):
                        v=values[name][key]
                        if type(v) not in (int,float) or not math.isfinite(v) or v!=0:
                            return failure(409,"Inference active or queued")
                # Ensure the shared pathname still refers to the leased inode.
                for path,fd in leases:
                    a,b=os.fstat(fd),os.stat(path,follow_symlinks=False)
                    if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):
                        return failure(409,"Inference lease changed")
                if operation == "benchmark":
                    try:
                        result=self.benchmark(request["settings"])
                        return 200,{"ok":True,"benchmark":result}
                    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
                        return failure(502,"Benchmark failed")
                self.last_attempt=time.monotonic()
                print("owner restart requested; idle guards passed",flush=True)
                try:
                    if operation == "apply_tuning":
                        self.apply_tuning(request["settings"])
                    else:
                        self.run_restart()
                    if self.get_state().get("ActiveState")!="active":
                        return failure(502,"Restart completed but service is not active")
                except (OSError,subprocess.SubprocessError,ValueError,RuntimeError):
                    print("owner restart failed",flush=True)
                    return failure(502,"Restart failed; verify service state")
                finally:
                    self.last_attempt=time.monotonic()
                print("owner restart completed",flush=True)
                return 200,{"ok":True,"service":UNIT,"message":"Restart completed; verify model health"}
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
            return failure(409,"Inference lease, activity or service state unavailable/busy")
        finally:
            self.guard.release()

class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            _,uid,_=struct.unpack("3i",self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            raw=self.rfile.readline(MAX_MESSAGE+1)
            if len(raw)>MAX_MESSAGE or not raw.endswith(b"\n"):
                return
            code,body=self.server.broker.handle(uid,json.loads(raw))
            self.wfile.write(json.dumps({"code":code,"body":body}).encode()+b"\n")
        except (OSError,ValueError):
            return

class Server(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
    daemon_threads=False
    request_queue_size=8
    # Bound concurrent clients, including stalled or unauthenticated requests.
    slots=threading.BoundedSemaphore(8)
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

def main():
    if os.geteuid()!=0:
        raise RuntimeError("Root installation required")
    uid=int(os.environ["SWRLZ_DASHBOARD_UID"])
    gid=int(os.environ["SWRLZ_DASHBOARD_GID"])
    if uid<=0 or gid<=0:
        raise ValueError("Dedicated nonroot peer required")
    token=read_private(TOKEN_FILE,0,512)
    if not re.fullmatch(rb"[A-Za-z0-9_-]{32,128}",token):
        raise ValueError("Invalid owner token")
    # RuntimeDirectory is created and owned by root via systemd.
    parent=Path(SOCKET).parent
    info=parent.stat()
    if info.st_uid!=0 or info.st_mode&0o022 or parent.is_symlink():
        raise ValueError("Unsafe socket directory")
    os.umask(0o077)
    Path(SOCKET).unlink(missing_ok=True)
    callback=None
    benchmark_callback=None
    if os.environ.get("SWRLZ_ENABLE_CODER_TUNING")=="1":
        import sys
        module_dir=Path("/usr/local/libexec/swrlz-tuning")
        info=module_dir.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise RuntimeError("Untrusted tuning module directory")
        for name in ("tuning_owner","tuning_systemd","tuning_transaction","tuning_runtime","tuning_store","tuning_benchmark","tuning_live","tuning_resources"):
            info=(module_dir/(name+".py")).lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
                raise RuntimeError("Untrusted tuning module")
        sys.path.insert(0,str(module_dir))
        from tuning_owner import apply_coder, benchmark_coder
        benchmark_callback=benchmark_coder
        callback=apply_coder
    with Server(SOCKET,Handler) as server:
        server.broker=Broker(token,uid,deploy_gid=grp.getgrnam("swrlz-deploy").gr_gid,apply_tuning=callback,benchmark=benchmark_callback,vision_authorize=False)
        os.chown(SOCKET,0,gid)
        os.chmod(SOCKET,0o660)
        signal.signal(signal.SIGTERM,lambda *_:threading.Thread(target=server.shutdown,daemon=True).start())
        server.serve_forever()

if __name__=="__main__":
    main()
