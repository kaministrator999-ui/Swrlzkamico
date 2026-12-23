#!/usr/bin/env python3
"""Root-installed, fixed-operation broker. Never run from a deploy-writable tree."""
import fcntl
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

UNIT = "swrlz-inference.service"
SYSTEMCTL = "/usr/bin/systemctl"
CACHE = Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
LOCK = CACHE / ".cpu-inference.lock"
KEY = CACHE / ".vision-api-key"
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

def idle_metrics(uid):
    # Do not call dashboard inference_details(): it reopens the held lease.
    return {name:metrics(port,uid) for name,port in (("coder",16947),("vision",16948))}

def state():
    p = subprocess.run([SYSTEMCTL,"show",UNIT,"--property=ActiveState","--property=LoadState","--property=Job"],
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
    def __init__(self, token, uid, lock=LOCK, activity=idle_metrics, get_state=state, run_restart=restart):
        self.token,self.uid,self.lock = token,uid,lock
        self.activity,self.get_state,self.run_restart = activity,get_state,run_restart
        self.guard = threading.Lock()
        self.last_attempt = None

    def handle(self, peer_uid, request):
        if peer_uid != self.uid:
            return failure(403,"Peer authorization rejected")
        if not isinstance(request,dict) or set(request)!={"operation","token"}:
            return failure(400,"Invalid request")
        operation,token = request["operation"],request["token"]
        if operation == "status" and token == "":
            return 200,{"configured":True}
        if operation != "restart":
            return failure(400,"Unsupported operation")
        if not isinstance(token,str) or not token.isascii() or len(token)>512 or not hmac.compare_digest(token.encode(),self.token):
            return failure(403,"Owner authorization rejected")
        if not self.guard.acquire(blocking=False):
            return failure(409,"Restart operation already in progress")
        try:
            if self.last_attempt is not None and time.monotonic()-self.last_attempt < MIN_INTERVAL:
                return failure(429,"Restart cooldown active")
            fd = private_fd(self.lock,self.uid)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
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
                a,b=os.fstat(fd),os.stat(self.lock,follow_symlinks=False)
                if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):
                    return failure(409,"Inference lease changed")
                self.last_attempt=time.monotonic()
                print("owner restart requested; idle guards passed",flush=True)
                try:
                    self.run_restart()
                    if self.get_state().get("ActiveState")!="active":
                        return failure(502,"Restart completed but service is not active")
                except (OSError,subprocess.SubprocessError,ValueError):
                    print("owner restart failed",flush=True)
                    return failure(502,"Restart failed; verify service state")
                finally:
                    self.last_attempt=time.monotonic()
                print("owner restart completed",flush=True)
                return 200,{"ok":True,"service":UNIT,"message":"Restart completed; verify model health"}
            finally:
                os.close(fd)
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
    with Server(SOCKET,Handler) as server:
        server.broker=Broker(token,uid)
        os.chown(SOCKET,0,gid)
        os.chmod(SOCKET,0o660)
        signal.signal(signal.SIGTERM,lambda *_:threading.Thread(target=server.shutdown,daemon=True).start())
        server.serve_forever()

if __name__=="__main__":
    main()
