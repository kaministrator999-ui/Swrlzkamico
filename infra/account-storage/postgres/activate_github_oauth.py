#!/usr/bin/env python3
"""Activate reviewed GitHub OAuth storage only; rollback on failed acceptance."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
SOURCE=Path(__file__).resolve().parent
PYTHON="/srv/swrlz/chat-venv/bin/python"
UNIT="swrlz-chat-preview.service"
AUTHORITY="encrypted-postgres-google-account-chat"
DSN="host=/var/run/postgresql port=55432 dbname=swrlz_accounts user=swrlz_account_app"

def run(args,**kw):
    return subprocess.run(args,check=True,timeout=60,**kw)

def atomic(path,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".github-oauth-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def restart():
    run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",UNIT])

def request(path,method="GET"):
    req=urllib.request.Request("http://127.0.0.1:8766"+path,method=method,
        data=b"{}" if method=="POST" else None,
        headers={"Accept":"application/json","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as r:
            return r.status,r.read(5000000)
    except urllib.error.HTTPError as r:
        return r.code,r.read(1000000)

def verify():
    deadline=time.monotonic()+40
    while True:
        try:
            status,raw=request("/api/account/status")
            data=json.loads(raw)
            if status==200 and data.get("durable") is True and data.get("authority")==AUTHORITY:
                break
        except (OSError,ValueError): pass
        if time.monotonic()>deadline: raise RuntimeError("Account service readiness failed")
        time.sleep(2)
    assert request("/api/account/me")[0]==401
    for path,method in (("/api/github/status","GET"),("/api/github/start","GET"),
                        ("/api/github/callback","GET"),("/api/github/disconnect","POST")):
        assert request(path,method)[0]==401,"Unauthenticated GitHub route was not rejected: "+path
    assert request("/")[0]==200
    assert request("/api/hf/models")[0]==200
    for url in ("https://swrlz-engine.duckdns.org/","https://swrlz-chat.duckdns.org:8443/"):
        result=subprocess.check_output(["curl","--noproxy","*","-sS","--max-time","15","-o","/dev/null","-w","%{http_code} %{ssl_verify_result}",url],text=True,timeout=20)
        assert result=="401 0","Ingress protection changed"
    print("SWRLZ_GITHUB_OAUTH_LIVE_GUEST_GUARDS_OK",flush=True)
    print("SWRLZ_GOOGLE_ACCOUNT_PRESERVED",flush=True)

def main():
    assert os.geteuid()!=0
    # Check the schema staged by a separate tested operation.
    row=subprocess.check_output(["/usr/bin/psql","-X",DSN,"-At","-v","ON_ERROR_STOP=1","-c",
        "SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid=to_regclass('swrlz_account.github_oauth')"],text=True,timeout=15).strip()
    assert row=="t"
    live=ROOT/"github_connection.py"
    assert live.is_file() and not live.is_symlink()
    original=live.read_bytes()
    mode=stat.S_IMODE(live.stat().st_mode)
    spec=importlib.util.spec_from_file_location("github_patch",SOURCE/"patch_github_oauth.py")
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    updates={live:p.patch_source(original.decode()).encode()}
    for name in ("github_oauth_store.py","github_oauth_runtime.py"):
        target=ROOT/name
        assert not target.exists() and not target.is_symlink()
        updates[target]=(SOURCE/name).read_bytes()
    for path,data in updates.items(): compile(data,str(path),"exec")
    backup=Path(tempfile.mkdtemp(prefix="github-oauth-backup-",dir=ROOT.parent))
    os.chmod(backup,0o700)
    atomic(backup/live.name,original,0o600)
    changed=[]
    restarted=False
    try:
        for path,data in updates.items():
            atomic(path,data,mode if path==live else 0o644)
            changed.append(path)
        run([PYTHON,"-m","py_compile",*map(str,updates)])
        # Check real status contract in an isolated process with a synthetic
        # identity and empty OAuth configuration. No user token is minted.
        probe="""import github_connection as g
from unittest.mock import patch
with patch.object(g,'_google',return_value='google:synthetic'), patch.object(g,'_settings',return_value={'client':'','secret':'','callback':'','fernet':'','redis':'','redis_token':''}):
    s=g.status(None)
    assert s['configured'] is False and s['linked'] is False
    assert set(s['missingNames'])=={'SWRLZ_GITHUB_OAUTH_CLIENT_ID','SWRLZ_GITHUB_OAUTH_CLIENT_SECRET'}
print('SWRLZ_GITHUB_OAUTH_STATUS_CONTRACT_OK')
"""
        run([PYTHON,"-c",probe],cwd=ROOT)
        run([PYTHON,"-c","from ovh_chat import app"],cwd=ROOT)
        restarted=True
        restart()
        verify()
    except BaseException:
        for path in reversed(changed):
            if path==live: atomic(path,original,mode)
            else: path.unlink(missing_ok=True)
        if restarted: restart()
        print("SWRLZ_GITHUB_OAUTH_ROLLBACK",flush=True)
        raise
    print("SWRLZ_GITHUB_OAUTH_STORAGE_LIVE_OK",flush=True)
    print("OAuth app credentials and real owner consent still required.",flush=True)

if __name__=="__main__": main()
