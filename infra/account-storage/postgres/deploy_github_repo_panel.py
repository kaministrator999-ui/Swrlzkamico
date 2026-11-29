#!/usr/bin/env python3
"""Deploy simplified account panel and explicit repo reads with guarded rollback."""
import hashlib,importlib.util,json,os,stat,subprocess,sys,tempfile,time,urllib.request,urllib.error
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
SOURCE=Path(__file__).resolve().parent
PYTHON="/srv/swrlz/chat-venv/bin/python"
BROWSER="/srv/swrlz/browser-venv/bin/python"
UI=ROOT/"chat/§wyrlz/index.html"
UNIT="swrlz-chat-preview.service"
EXPECTED_UI="6dd24d844fe33f47a0ea56f1f50a9073a28459fb51d612a6a4c3b873bc9e6246"
def run(args,**kw):return subprocess.run(args,check=True,timeout=75,**kw)
def restart():run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",UNIT])
def atomic(path,data,mode):
    fd,tmp=tempfile.mkstemp(prefix=".repo-panel-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def response(path):
    try:
        with urllib.request.urlopen("http://127.0.0.1:8766"+path,timeout=10) as r:return r.status,r.read(5000000)
    except urllib.error.HTTPError as r:return r.code,r.read(1000000)
def verify():
    deadline=time.monotonic()+40
    while True:
        try:
            code,raw=response("/api/account/status");data=json.loads(raw)
            if code==200 and data.get("durable") is True and data.get("authority")=="encrypted-postgres-google-account-chat":break
        except (OSError,ValueError):pass
        if time.monotonic()>deadline:raise RuntimeError("Account readiness failed")
        time.sleep(2)
    assert response("/api/account/me")[0]==401
    assert response("/api/github/status")[0]==401
    status,html=response("/")
    assert status==200 and b"Default repository (optional)" in html and b"No default repository" in html
    assert response("/api/hf/models")[0]==200
    print("SWRLZ_GITHUB_PANEL_LIVE_HTML_OK")
def main():
    assert os.geteuid()!=0
    sys.path.insert(0,str(SOURCE))
    from patch_github_panel import patch_ui
    from patch_github_repo_dispatch import patch_github,patch_station
    live=(UI,ROOT/"github_connection.py",ROOT/"station.py")
    for p in live:assert p.is_file() and not p.is_symlink()
    original={p:(p.read_bytes(),stat.S_IMODE(p.stat().st_mode)) for p in live}
    assert hashlib.sha256(original[UI][0]).hexdigest()==EXPECTED_UI,"UI drift"
    updates={UI:patch_ui(original[UI][0].decode()).encode(),
        live[1]:patch_github(original[live[1]][0].decode()).encode(),
        live[2]:patch_station(original[live[2]][0].decode()).encode()}
    runtime=ROOT/"github_repo_request.py"
    assert not runtime.exists() and not runtime.is_symlink()
    updates[runtime]=(SOURCE/runtime.name).read_bytes()
    for p,data in updates.items():
        if p.suffix==".py":compile(data,str(p),"exec")
    import re
    node=subprocess.check_output([BROWSER,"-I","-c","from playwright._impl._driver import compute_driver_executable; print(compute_driver_executable()[0])"],text=True,timeout=10).strip()
    for block in re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>",updates[UI].decode(),re.I):
        if block.strip():
            with tempfile.NamedTemporaryFile(suffix=".js",mode="w") as f:
                f.write(block);f.flush();run([node,"--check",f.name])
    with tempfile.NamedTemporaryFile(suffix=".html") as f:
        f.write(updates[UI]);f.flush()
        run([BROWSER,"-I",str(SOURCE/"qa_github_panel.py"),f.name])
    print("SWRLZ_GITHUB_PANEL_PREFLIGHT_OK",flush=True)
    backup=Path(tempfile.mkdtemp(prefix="repo-panel-backup-",dir=ROOT.parent));os.chmod(backup,0o700)
    for p,(data,mode) in original.items():atomic(backup/p.name,data,0o600)
    changed=[];restarted=False
    try:
        for p,data in updates.items():
            atomic(p,data,original[p][1] if p in original else 0o644);changed.append(p)
        run([PYTHON,"-c","from ovh_chat import app; import github_connection as g; assert g.explicit_repo_request('Read README.md in repo owner/alpha')"],cwd=ROOT)
        restarted=True;restart();verify()
    except BaseException:
        for p in reversed(changed):
            if p in original:atomic(p,*original[p])
            else:p.unlink(missing_ok=True)
        if restarted:restart()
        print("SWRLZ_GITHUB_PANEL_ROLLBACK",flush=True);raise
    print("SWRLZ_GITHUB_REPO_PANEL_DEPLOY_OK",flush=True)
if __name__=="__main__":main()
