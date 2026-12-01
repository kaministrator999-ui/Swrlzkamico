#!/usr/bin/env python3
"""Release separately scoped optional Codex authorization with rollback."""
import hashlib,json,os,stat,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from forge_account_activate import atomic,restart,check_ready,get,verify,LIVE,PYTHON,CHAT
from forge_account_stage import syntax
STATION="2013753c2ca91ab4ac1303f4fa16ae3c2c969dc76a9c1f7cefb13056197b2d82"
UI="5b41861f52ec00147b509cf0e3aa4726212de25be4c4b3a63126dd05444613bb"
RUNTIME_BLOB="5fbd1311a79d6985b6c506105cc5079949a1af31"
HTML_BLOB="eab116d94e41977c2220b723007f6b8ba0cbc2af"

def blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,"Unexpected account integration anchor"
    return s.replace(a,b,1)
def main():
    assert os.geteuid()!=0
    station=LIVE/"station.py";ui=LIVE/"chat/§wyrlz/index.html"
    originals={}
    for p,digest in ((station,STATION),(ui,UI)):
        assert p.is_file() and not p.is_symlink()
        raw=p.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest,p.name
        originals[p]=(raw,stat.S_IMODE(p.stat().st_mode))
    raw=originals[station][0].decode()
    anchor="_ovh_projects.install(app, _account_session, _ovh_forge.require_write_origin)"
    raw=once(raw,anchor,anchor+"\nimport forge_agent_runtime as _ovh_agent\n_ovh_agent.install(app, _legacy_account_session, account_chat_store.load_login)")
    anchor="def _account_session(request: Request):\n    sid, user = _ovh_forge.resolve_account(request)"
    raw=once(raw,anchor,'def _account_session(request: Request):\n    if "x-swrlz-agent-session" in request.headers:\n        raise HTTPException(403, "AGENT_GRANT_IS_PROJECT_ONLY")\n    sid, user = _ovh_forge.resolve_account(request)')
    markup=originals[ui][0].decode()
    anchor='      accountAction.addEventListener("click",async()=>{'
    markup=once(markup,anchor,'''      // Optional agent authorization never participates in Google sign-in.
      const optionalAgentLink=document.createElement("a");
      optionalAgentLink.id="swrlzOptionalCodex";
      optionalAgentLink.href="https://swrlz-chat.duckdns.org:8443/forge/agent";
      optionalAgentLink.target="_blank";optionalAgentLink.rel="noopener noreferrer";
      optionalAgentLink.textContent="Connect Codex (optional)";
      optionalAgentLink.style.cssText="display:inline-block;margin:8px 0;font-size:.85rem;color:inherit;text-decoration:underline;overflow-wrap:anywhere";
      accountAction.insertAdjacentElement("afterend",optionalAgentLink);
'''+anchor)
    py=(HERE/"forge_agent_runtime.py").read_bytes()
    html=(HERE/"forge_agent.html").read_bytes()
    assert blob(py)==RUNTIME_BLOB and blob(html)==HTML_BLOB
    updates={station:raw.encode(),ui:markup.encode(),LIVE/"forge_agent_runtime.py":py,LIVE/"forge_agent.html":html}
    for p,data in updates.items():
        assert not p.is_symlink()
        if p not in originals:assert not p.exists()
        if p.suffix==".py":compile(data,str(p),"exec")
    syntax(updates)
    subprocess.run(["/srv/swrlz/browser-venv/bin/python","-I",str(HERE/"forge_agent_browser_qa.py"),str(HERE/"forge_agent.html")],check=True,timeout=90)
    backup=Path(tempfile.mkdtemp(prefix="forge-agent-backup-",dir=LIVE.parent))
    for p,(data,mode) in originals.items():atomic(backup/p.name,data,0o600)
    changed=[];restarted=False
    try:
        for p,data in updates.items():
            atomic(p,data,originals[p][1] if p in originals else 0o644);changed.append(p)
        subprocess.run([PYTHON,"-c","from ovh_chat import app"],cwd=LIVE,check=True,timeout=60)
        restarted=True;restart();verify({})
        status,data,_=get("/forge/agent")
        assert status==200 and data==html
        assert get("/api/forge/projects")[0]==401
        assert get("/api/forge/agent/grants")[0]==401
        assert get("/api/forge/agent/session")[0]==401
        assert get("/api/forge/agent/project")[0]==401
        assert get("/api/forge/agent/device/approve",{},{"Origin":CHAT})[0]==401
        assert get("/api/forge/agent/device/start",{},{"Origin":"https://untrusted.example"})[0]==403
        assert get("/api/account/me",headers={"X-Swrlz-Agent-Session":"invalid"})[0]==403
        status,raw,_=get("/api/forge/agent/device/start",{"agentName":"Deployment guest fixture","scopes":["project.read"]})
        assert status==200
        d=json.loads(raw)
        assert get("/api/forge/agent/device/token",{"deviceCode":d["deviceCode"]})[0]==202
        assert get("/api/forge/agent/device/token",{"deviceCode":d["deviceCode"]})[0]==429
        assert b"swrlzOptionalCodex" in get("/")[1]
        print("SWRLZ_FORGE_AGENT_GUEST_GUARDS_OK",flush=True)
    except BaseException:
        for p in reversed(changed):
            if p in originals:atomic(p,*originals[p])
            else:p.unlink(missing_ok=True)
        if restarted:restart();check_ready()
        print("SWRLZ_FORGE_AGENT_ROLLBACK",flush=True)
        raise
    print("SWRLZ_FORGE_AGENT_LIVE_OK",flush=True)

if __name__=="__main__":main()
