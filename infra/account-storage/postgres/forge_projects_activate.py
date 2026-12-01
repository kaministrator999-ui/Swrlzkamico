#!/usr/bin/env python3
"""Activate tested native project storage on the existing verified account resolver."""
import hashlib,os,subprocess,sys,tempfile,stat
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forge_account_activate import atomic,restart,check_ready,get,verify,LIVE,PYTHON,CHAT,ENGINE

BASE="fea9707afb37e6b2c8be29fcbd5e39bca27a221ab42afa5f54bc98900f29eb54"
ANCHOR="_ovh_forge.install(app, _legacy_account_session, account_chat_store.load_login, account_only=True)"
MODULE="forge_project_runtime.py"

def main():
    assert os.geteuid()!=0
    live=LIVE/"station.py"
    raw=live.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==BASE
    original=raw.decode("utf-8")
    assert original.count(ANCHOR)==1
    after=original.replace(ANCHOR,ANCHOR+"\nimport forge_project_runtime as _ovh_projects\n_ovh_projects.install(app, _account_session, _ovh_forge.require_write_origin)",1)
    module=(HERE/MODULE).read_bytes()
    assert hashlib.sha1(b"blob "+str(len(module)).encode()+b"\x00"+module).hexdigest()=="d1252a1e73f470469bf49c7b41d6a2d79d66d3ea"
    compile(after,str(live),"exec")
    compile(module,MODULE,"exec")
    target=LIVE/MODULE
    assert not target.exists() and not target.is_symlink() and not live.is_symlink()
    mode=stat.S_IMODE(live.stat().st_mode)
    backup=Path(tempfile.mkdtemp(prefix="forge-project-backup-",dir=LIVE.parent))
    atomic(backup/live.name,raw,0o600)
    restarted=False
    try:
        atomic(target,module,0o644)
        atomic(live,after.encode("utf-8"),mode)
        subprocess.run([PYTHON,"-m","py_compile",str(live),str(target)],check=True,timeout=30)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=LIVE,check=True,timeout=60)
        restarted=True
        restart()
        verify({})
        assert get("/api/forge/projects")[0]==401
        assert get("/api/forge/projects",headers={"X-Swrlz-Forge-Session":"Bearer invalid"})[0]==401
        assert get("/api/forge/projects/uploads",{},{"Origin":CHAT})[0]==401
        assert get("/api/forge/projects/"+"a"*32)[0]==401
        print("SWRLZ_FORGE_PROJECT_LIVE_GUEST_GUARDS_OK",flush=True)
    except BaseException:
        atomic(live,raw,mode);target.unlink(missing_ok=True)
        if restarted:restart();check_ready()
        print("SWRLZ_FORGE_PROJECT_ROLLBACK",flush=True)
        raise
    print("SWRLZ_FORGE_PROJECT_STATION_SHA256",hashlib.sha256(after.encode("utf-8")).hexdigest(),flush=True)
    print("SWRLZ_FORGE_PROJECT_LIVE_OK",flush=True)

if __name__=="__main__":main()
