#!/usr/bin/env python3
"""Activate precisely staged shared-account bridge. Roll back on any failed guard."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forge_account_stage import prepare, syntax, LIVE, PYTHON

EXPECTED={
    "station.py": (122062,"fea9707afb37e6b2c8be29fcbd5e39bca27a221ab42afa5f54bc98900f29eb54"),
    "index.html": (442069,"5b41861f52ec00147b509cf0e3aa4726212de25be4c4b3a63126dd05444613bb"),
    "forge_embed_runtime.py": (34775,"696ee8bf34f3e6c5c759757f140d086ab5d23b9233db0f4bad0a43b021165690"),
    "forge_embed_client.js": (16578,"3f69e2f8de4cd48d255abf851b6811126cfe76b53dae9f076e614eec5fcf9161"),
    "forge_connect.html": (6738,"26505e8defa6729b3685773e27eb076068ce7a0af16f0edde1ea1f55f589c1ae"),
}
CHAT="https://swrlz-chat.duckdns.org:8443"
ENGINE="https://swrlz-engine.duckdns.org"
BASE="http://127.0.0.1:8766"

def run(args, **kwargs):
    return subprocess.run(args,check=True,timeout=60,**kwargs)

def atomic(path,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".forge-account-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as out:
            out.write(data);out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)

def restart():
    run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart","swrlz-chat-preview.service"])

def get(path, body=None, headers=None):
    h={"Accept":"application/json"}
    if body is not None:
        h["Content-Type"]="application/json"
    h.update(headers or {})
    req=urllib.request.Request(BASE+path,data=None if body is None else json.dumps(body).encode(),headers=h)
    try:
        with urllib.request.urlopen(req,timeout=10) as r:
            return r.status,r.read(2_000_000),dict(r.headers)
    except urllib.error.HTTPError as r:
        return r.code,r.read(100_000),dict(r.headers)

def check_ready():
    deadline=time.monotonic()+45
    while True:
        try:
            status,raw,_=get("/api/account/status")
            data=json.loads(raw)
            if status==200 and data.get("durable") is True and data.get("googleClientId") and data.get("authority")=="encrypted-postgres-google-account-chat":
                break
        except (OSError,ValueError): pass
        if time.monotonic()>deadline:
            raise RuntimeError("Existing account authority did not recover")
        time.sleep(2)

def verify(files):
    check_ready()
    assert get("/api/account/me")[0]==401
    assert get("/api/account/me",headers={"X-Swrlz-Forge-Session":"Bearer invalid"})[0]==401
    assert get("/api/account/google",{},{"Origin":CHAT})[0]==400
    assert get("/api/account/google",{},{"Origin":ENGINE})[0]==403
    assert get("/api/forge/embed/pair",{},{"Origin":ENGINE})[0]==403
    assert get("/api/forge/embed/pair",{},{"Origin":CHAT})[0]==403
    assert get("/api/forge/embed/pair/approve",{},{"Origin":CHAT})[0]==401
    assert get("/api/forge/embed/logout",{},{"Origin":CHAT})[0]==401
    assert get("/api/forge/embed/presence",{},{"Origin":CHAT})[0]==403
    assert get("/api/hf/models")[0]==200
    for path,name in (("/forge/login","forge_connect.html"),("/forge/embed-client.js","forge_embed_client.js")):
        status,raw,headers=get(path)
        assert status==200 and hashlib.sha256(raw).hexdigest()==EXPECTED[name][1],path
    status,raw,headers=get("/")
    assert status==200 and b'OVH_FORGE_SHARED_ACCOUNT_V1' in raw and b'/forge/embed-client.js' in raw
    for origin in (CHAT,ENGINE):
        result=subprocess.check_output(["curl","--noproxy","*","-sS","--max-time","15","-o","/dev/null","-w","%{http_code} %{ssl_verify_result}",origin+"/"],text=True,timeout=20)
        assert result=="401 0","TLS or ingress protection changed"
    print("SWRLZ_FORGE_ACCOUNT_LIVE_GUEST_GUARDS_OK",flush=True)
    print("SWRLZ_FORGE_ACCOUNT_ROOT_PRESERVED",flush=True)

def main():
    assert os.geteuid()!=0
    files=prepare()
    assert {p.name:(len(b),hashlib.sha256(b).hexdigest()) for p,b in files.items()}==EXPECTED,"Staged candidate drift"
    syntax(files)
    backup=Path(tempfile.mkdtemp(prefix="forge-account-backup-",dir=LIVE.parent))
    os.chmod(backup,0o700)
    originals={}
    for p in files:
        if p.exists():
            originals[p]=(p.read_bytes(),stat.S_IMODE(p.stat().st_mode))
            atomic(backup/p.name,originals[p][0],0o600)
    changed=[]
    restarted=False
    try:
        for p,data in files.items():
            atomic(p,data,originals[p][1] if p in originals else 0o644)
            changed.append(p)
        run([PYTHON,"-m","py_compile",str(LIVE/"station.py"),str(LIVE/"forge_embed_runtime.py")])
        run([PYTHON,"-c","from ovh_chat import app"],cwd=LIVE)
        restarted=True
        restart()
        verify(files)
    except BaseException:
        for p in reversed(changed):
            if p in originals:
                atomic(p,*originals[p])
            else:
                p.unlink(missing_ok=True)
        if restarted:
            restart()
            check_ready()
        print("SWRLZ_FORGE_ACCOUNT_ROLLBACK",flush=True)
        raise
    print("SWRLZ_FORGE_ACCOUNT_BACKEND_LIVE_OK",flush=True)

if __name__=="__main__":
    main()
