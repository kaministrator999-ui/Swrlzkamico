#!/usr/bin/env python3
"""Deploy §C Spectral R6 with guarded Chromium, multiline and compact viewport QA."""
import os,re,subprocess,tempfile,time,urllib.request,sys,hashlib
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
UI=ROOT/"chat/§wyrlz/index.html"
SOURCE=Path(__file__).resolve().parent
BROWSER="/srv/swrlz/browser-venv/bin/python"
UNIT="swrlz-chat-preview.service"
ANCHOR='      syncComposerCompanionState("boot");'
def patch(s):
    # Refresh only the delimited component; preserve all other live UI.
    s=re.sub(r"<!-- SW_WHEELY_STYLE_BEGIN -->[\s\S]*?<!-- SW_WHEELY_STYLE_END -->\n?", "", s)
    s=re.sub(r"// SW_WHEELY_JS_BEGIN[\s\S]*?// SW_WHEELY_JS_END\n?", "", s)
    if "/* §wheely v1 — account-scoped" in s: raise RuntimeError("Unexpected legacy §wheely block")
    assert s.count(ANCHOR)==1 and s.count("</head>")==1
    assert all(x in s for x in ("let chatThreads =","const setCurrentThreadMetadata","const startDraft","const setMenu","const settingsGear","const threadList","const renderConversation"))
    css=(SOURCE/"wheely.css").read_text()
    js=(SOURCE/"wheely.js").read_text()
    adapter="""
      installWheely({
        theme:true, manage:()=>{setMenu(true);document.getElementById("swManageDismiss")?.focus({preventScroll:true})}, closeManage:()=>setMenu(false),
        threads:()=>chatThreads, active:()=>activeThreadId, historyNode:threadList,
        closeOther:()=>{setMenu(false);setWorkSurfaceOpen(false);prompt.blur()},
        newChat:()=>startDraft(),
        settings:()=>settingsGear.click(),
        profile:()=>{settingsGear.click();document.querySelector('[data-settings-section="you"]')?.click()},
        select:async id=>{const t=chatThreads.find(x=>x.id===id);if(!t)return;draftThread=false;activeThreadId=t.id;renderThreads();renderConversation(t);setMenu(false);await setCurrentThreadMetadata(t.id)}
      });
"""
    return s.replace("</head>","<!-- SW_WHEELY_STYLE_BEGIN -->\n<style>\n"+css+"\n</style>\n<!-- SW_WHEELY_STYLE_END -->\n</head>",1).replace(ANCHOR,ANCHOR+"\n// SW_WHEELY_JS_BEGIN\n"+js+"\n"+adapter+"\n// SW_WHEELY_JS_END\n",1)
def atomic(path,data):
    mode=path.stat().st_mode&0o777
    fd,tmp=tempfile.mkstemp(prefix=".wheely-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def main():
    assert os.geteuid()!=0 and UI.is_file() and not UI.is_symlink()
    original=UI.read_bytes(); candidate=patch(original.decode()).encode()
    node=subprocess.check_output([BROWSER,"-I","-c","from playwright._impl._driver import compute_driver_executable; print(compute_driver_executable()[0])"],text=True).strip()
    for block in re.findall(r"<script\b[^>]*>([\s\S]*?)</script\s*>",candidate.decode(),re.I):
        if block.strip():
            with tempfile.NamedTemporaryFile(suffix=".js",mode="w") as f:
                f.write(block);f.flush();subprocess.run([node,"--check",f.name],check=True,timeout=30)
    subprocess.run([BROWSER,"-I",str(SOURCE/"qa_wheely.py")],check=True,timeout=95)
    backup=UI.with_name(UI.name+".pre-wheely-"+str(time.time_ns())+".bak")
    with backup.open("xb") as f:f.write(original)
    try:
        atomic(UI,candidate)
        # The station may transform the surrounding HTML at request time.
        # Require exact equality of BOTH installed component blocks instead.
        patterns=(rb"<!-- SW_WHEELY_STYLE_BEGIN -->[\s\S]*?<!-- SW_WHEELY_STYLE_END -->",rb"// SW_WHEELY_JS_BEGIN[\s\S]*?// SW_WHEELY_JS_END")
        expected=[re.findall(p,candidate) for p in patterns]
        assert all(len(v)==1 for v in expected)
        def live():
            req=urllib.request.Request("http://127.0.0.1:8766/",headers={"Cache-Control":"no-cache"})
            with urllib.request.urlopen(req,timeout=10) as r:return r.read()
        def matches(raw):
            return all(re.findall(p,raw)==v for p,v in zip(patterns,expected))
        raw=live()
        print("SWRLZ_WHEELY_LIVE_BEFORE",len(raw),hashlib.sha256(raw).hexdigest(),[len(re.findall(p,raw)) for p in patterns],flush=True)
        if not matches(raw):
            subprocess.run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",UNIT],check=True,timeout=45)
            for _ in range(15):
                try:
                    raw=live()
                    if matches(raw):break
                except OSError:pass
                time.sleep(2)
        print("SWRLZ_WHEELY_LIVE_AFTER",len(raw),hashlib.sha256(raw).hexdigest(),[len(re.findall(p,raw)) for p in patterns],flush=True)
        assert matches(raw), "Live component blocks missing or differ from candidate"
        print("SWRLZ_WHEELY_LIVE_COMPONENT_BYTES_OK",flush=True)
        subprocess.run([BROWSER,"-I",str(SOURCE/"qa_wheely.py"),"--live"],check=True,timeout=70)
    except BaseException:
        atomic(UI,original)
        subprocess.run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",UNIT],check=True,timeout=45)
        backup.unlink(missing_ok=True)
        print("SWRLZ_WHEELY_ROLLBACK",flush=True);raise
    print("SWRLZ_WHEELY_DEPLOY_OK",flush=True)
if __name__=="__main__":main()
