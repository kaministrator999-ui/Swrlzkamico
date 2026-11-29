#!/usr/bin/env python3
"""Switch only the existing Station Google login/chat snapshot interface.

Requires administrator-provisioned systemd credential; no root access here.
Preserves old Redis private helper functions for separate archive migration.
All live files are hash-bound; restore originals on any failed acceptance check.
"""
from __future__ import annotations
import ast
import hashlib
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
SOURCE=Path("/srv/swrlz/source/infra/account-storage/postgres")
PYTHON="/srv/swrlz/chat-venv/bin/python"
UNIT="swrlz-chat-preview.service"
ORIGIN="https://swrlz-chat.duckdns.org:8443"
AUTHORITY="encrypted-postgres-google-account-chat"
OLD_AUTHORITY="encrypted-upstash-google-account-chat"
CREDENTIAL="LoadCredential=swrlz-account-key:/etc/swrlz-account-storage/record-key-v1.hex"
EXPECTED={
    "station.py":"33858db58f2bbb0485a7b085eb5156cae92fcbca6ef3d13df673b55b51a83408",
    "account_chat_store.py":"a40364a679c9748065dbb8b1528fe3d576447f2e7ae6cc870b036f4acdc21c52",
}
METHODS={
    "configured":"",
    "save_login":"sid, user",
    "load_login":"sid",
    "revoke_login":"sid",
    "load_chat":"owner",
    "save_chat":"owner, state, expected_revision",
}

def _functions(source):
    return {n.name:n for n in ast.parse(source).body
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

def patch_store(source):
    functions=_functions(source)
    assert "station_account_adapter" not in source
    lines=source.splitlines(keepends=True)
    for name,args in sorted(METHODS.items(),key=lambda item:functions[item[0]].lineno,reverse=True):
        node=functions[name]
        assert isinstance(node,ast.FunctionDef) and not node.decorator_list
        assert [a.arg for a in node.args.args]==[x.strip() for x in args.split(",") if x]
        assert not node.args.defaults and not node.args.kwonlyargs
        lines[node.lineno-1:node.end_lineno]=[
            f"def {name}({args}):\n",
            f"    from station_account_adapter import {name} as postgres_impl\n",
            f"    return postgres_impl({args})\n",
        ]
    result="".join(lines)
    ast.parse(result)
    return result

def patch_station(source):
    assert source.count(OLD_AUTHORITY)==1
    source=source.replace(OLD_AUTHORITY,AUTHORITY,1)
    functions=_functions(source)
    lines=source.splitlines(keepends=True)
    for name in ("account_logout","account_google"):
        pass
    guards={
        "account_google":(
            f'    if request.headers.get("origin") != {ORIGIN!r}:\n'
            '        return JSONResponse({"ok": False, "code": "ACCOUNT_ORIGIN_INVALID"}, status_code=403)\n'
            '    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":\n'
            '        return JSONResponse({"ok": False, "code": "ACCOUNT_CONTENT_TYPE_INVALID"}, status_code=415)\n'
        ),
        "account_logout":(
            f'    if request.headers.get("origin") != {ORIGIN!r}:\n'
            '        return JSONResponse({"ok": False, "code": "ACCOUNT_ORIGIN_INVALID"}, status_code=403)\n'
        ),
    }
    for name,guard in sorted(guards.items(),key=lambda item:functions[item[0]].lineno,reverse=True):
        node=functions[name]
        assert node.args.args[0].arg=="request"
        body=node.body[0]
        if isinstance(body,ast.Expr) and isinstance(body.value,ast.Constant) and isinstance(body.value.value,str):
            body=node.body[1]
        lines[body.lineno-1:body.lineno-1]=[guard]
    result="".join(lines)
    ast.parse(result)
    return result

def run(args,**kwargs):
    return subprocess.run(args,check=True,timeout=60,**kwargs)

def write_atomic(path,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".account-cutover-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def restart():
    run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",UNIT])

def request(path,body=None,origin=None,cookie=None):
    headers={"Accept":"application/json"}
    if origin is not None:
        headers["Origin"]=origin
    if body is not None:
        headers["Content-Type"]="application/json"
    if cookie is not None:
        headers["Cookie"]=cookie
    req=urllib.request.Request("http://127.0.0.1:8766"+path,
            data=None if body is None else json.dumps(body).encode(),headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=10) as response:
            return response.status,json.loads(response.read(1000000))
    except urllib.error.HTTPError as response:
        return response.code,json.loads(response.read(1000000))

def verify():
    deadline=time.monotonic()+40
    while True:
        try:
            status,data=request("/api/account/status")
            if (status==200 and data.get("durable") is True and data.get("authority")==AUTHORITY
                and str(data.get("googleClientId","")).endswith(".apps.googleusercontent.com")):
                break
        except (OSError,ValueError):
            pass
        if time.monotonic()>deadline:
            raise RuntimeError("PostgreSQL account status never became ready")
        time.sleep(2)
    assert request("/api/account/me")[0]==401
    assert request("/api/account/me",cookie="swrlz_hf_account="+"0"*32)[0]==401
    assert request("/api/account/google",{},origin=ORIGIN)[0]==400
    assert request("/api/account/google",{},origin="https://example.invalid")[0]==403
    assert request("/api/account/logout",{},origin="https://example.invalid")[0]==403
    assert request("/api/account/logout",{},origin=ORIGIN)[0]==200
    with urllib.request.urlopen("http://127.0.0.1:8766/",timeout=10) as response:
        assert response.status==200
    with urllib.request.urlopen("http://127.0.0.1:8766/api/hf/models",timeout=10) as response:
        assert response.status==200
    for url in ("https://swrlz-engine.duckdns.org/","https://swrlz-chat.duckdns.org:8443/"):
        result=subprocess.check_output(["curl","--noproxy","*","-sS","--max-time","15",
            "-o","/dev/null","-w","%{http_code} %{ssl_verify_result}",url],text=True,timeout=20)
        assert result=="401 0","HTTPS or ingress protection regression"
    print("SWRLZ_ACCOUNT_POSTGRES_LIVE_API_OK",flush=True)
    print("SWRLZ_ACCOUNT_GUEST_REJECTION_AND_ORIGIN_GUARD_OK",flush=True)
    print("SWRLZ_ACCOUNT_HTTPS_INGRESS_PRESERVED",flush=True)

def main():
    assert os.geteuid()!=0
    unit=subprocess.check_output(["systemctl","cat",UNIT],text=True,timeout=10)
    assert CREDENTIAL in unit.splitlines(),"Administrator credential configuration required"
    assert subprocess.check_output(["systemctl","show",UNIT,"-p","NeedDaemonReload","--value"],text=True,timeout=10).strip()=="no"
    originals={}
    for name,digest in EXPECTED.items():
        p=ROOT/name
        assert p.is_file() and not p.is_symlink()
        data=p.read_bytes()
        assert hashlib.sha256(data).hexdigest()==digest,"Live source drift: "+name
        originals[p]=(data,stat.S_IMODE(p.stat().st_mode))
    updates={
        ROOT/"account_chat_store.py":patch_store(originals[ROOT/"account_chat_store.py"][0].decode()).encode(),
        ROOT/"station.py":patch_station(originals[ROOT/"station.py"][0].decode()).encode(),
    }
    for name in ("account_store.py","station_account_adapter.py"):
        p=ROOT/name
        assert not p.exists() and not p.is_symlink(),"Unexpected existing adapter: "+name
        updates[p]=(SOURCE/name).read_bytes()
    for data in updates.values():
        ast.parse(data)
    backup=Path(tempfile.mkdtemp(prefix="account-cutover-",dir=ROOT.parent))
    os.chmod(backup,0o700)
    for p,(data,mode) in originals.items():
        write_atomic(backup/p.name,data,0o600)
    changed=[]
    restarted=False
    try:
        for p,data in updates.items():
            write_atomic(p,data,originals[p][1] if p in originals else 0o644)
            changed.append(p)
        run([PYTHON,"-m","py_compile",*map(str,updates)])
        run([PYTHON,"-c","from ovh_chat import app"],cwd=ROOT)
        restarted=True
        restart()
        verify()
    except BaseException:
        for p in reversed(changed):
            if p in originals:
                write_atomic(p,*originals[p])
            else:
                p.unlink(missing_ok=True)
        if restarted:
            restart()
        print("SWRLZ_ACCOUNT_CUTOVER_ROLLBACK",flush=True)
        raise
    print("SWRLZ_ACCOUNT_CUTOVER_OK",flush=True)
    print("Real owner Google sign-in and Engine pairing still require acceptance.",flush=True)

if __name__=="__main__":
    main()
