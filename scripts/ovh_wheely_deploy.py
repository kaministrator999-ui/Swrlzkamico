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
    s=re.sub(r"\n?// SW_WHEELY_JS_BEGIN[\s\S]*?// SW_WHEELY_JS_END\n?", "", s)
    if "/* §wheely v1 — account-scoped" in s: raise RuntimeError("Unexpected legacy §wheely block")
    assert s.count(ANCHOR)==1 and s.count("</head>")==1
    assert all(x in s for x in ("let chatThreads =","const setCurrentThreadMetadata","const startDraft","const setMenu","const settingsGear","const threadList","const renderConversation"))
    hooks=(
        ('      // SW_ATTACH_PREP_BEGIN\n','      // SW_ATTACH_PREP_END\n','        const text=prompt.value.trim(); if(!text||sending)return false;\n'),
        ('      // SW_ATTACH_ACK_BEGIN\n','      // SW_ATTACH_ACK_END\n',''),
        ('      // SW_ATTACH_FAIL_BEGIN\n','      // SW_ATTACH_FAIL_END\n',''),
    )
    for begin,end,original in hooks:
        if begin in s:
            assert s.count(begin)==1 and s.count(end)==1
            s=s[:s.index(begin)]+original+s[s.index(end)+len(end):]
    old='        const text=prompt.value.trim(); if(!text||sending)return false;\n'
    assert s.count(old)==1
    s=s.replace(old,'      // SW_ATTACH_PREP_BEGIN\n        if(sending)return false;\n        const swDraft=swWheel.attachment.prepare(prompt.value);if(!swDraft.ok)return false;\n        const text=swDraft.text;\n      // SW_ATTACH_PREP_END\n',1)
    ack='          if(accepted.requestId!==requestId)throw new Error("SEND_ACK_REQUEST_MISMATCH");\n'
    assert s.count(ack)==1
    s=s.replace(ack,ack+'      // SW_ATTACH_ACK_BEGIN\n          swWheel.attachment.accepted(swDraft);\n      // SW_ATTACH_ACK_END\n',1)
    fail='          setCompanionState("error","client-transport");\n'
    assert s.count(fail)==1
    s=s.replace(fail,fail+'      // SW_ATTACH_FAIL_BEGIN\n          if(swWheel.attachment.failed(swDraft)&&!prompt.value){prompt.value=swDraft.original;prompt.dispatchEvent(new Event("input"));}\n      // SW_ATTACH_FAIL_END\n',1)
    # Insert at the start of the actual Station send JSON object; the live
    # request may contain extra fields not present in the repository mirror.
    extra='...(swDraft.images?.length?{visionImages:swDraft.images}:{}),'
    s=s.replace(extra,"")
    # Remove the older trailing hook if a prior revision installed it.
    s=s.replace(',...(swDraft.images?.length?{visionImages:swDraft.images}:{})','')
    send_start=s.index("const commitDraftFromPrompt")
    send_end=s.index('sendButton.addEventListener("click",commitDraftFromPrompt)',send_start)
    send=s[send_start:send_end]
    candidates=list(re.finditer(r'fetch\(\s*(?:sendPath|["\x27]/api/lalm_station/send["\x27])\s*,',send))
    if len(candidates)!=1:
        print("SWRLZ_VISION_UI_SEND_CANDIDATES",len(candidates),flush=True)
        # Source code only, no runtime data: show matching request construction.
        for line in send.splitlines():
            if "lalm_station/send" in line or ("fetch(" in line and "JSON.stringify" in line):
                print("SWRLZ_VISION_UI_SEND_SHAPE",line[:1200],flush=True)
        raise RuntimeError("Unexpected Station send fetch shape")
    tail=send[candidates[0].end():]
    match=re.search(r'body\s*:\s*JSON\.stringify\(\s*\{',tail[:3000])
    if not match:
        print("SWRLZ_VISION_UI_SEND_SHAPE",tail[:1000],flush=True)
        raise RuntimeError("Station send JSON object not found")
    pos=send_start+candidates[0].end()+match.end()
    s=s[:pos]+extra+s[pos:]
    css=(SOURCE/"wheely.css").read_text()
    js=(SOURCE/"wheely.js").read_text()
    adapter="""
      // The wheel Profile is the You pane, not the separate management account card.
      const swProfilePane=document.querySelector('[data-settings-pane="you"]');
      const swAccountAgent=document.getElementById("swrlzOptionalCodex");
      if(swProfilePane&&swAccountAgent&&!document.getElementById("swrlzProfileCodex")){
        const group=document.createElement("div");group.className="setting-group";
        const row=document.createElement("div");row.className="setting-row";
        const details=document.createElement("div");
        const label=document.createElement("div");label.className="setting-label";label.textContent="Connected agents";
        const help=document.createElement("div");help.className="setting-help";help.textContent="Optional project-scoped Codex connection. Google sign-in remains independent.";
        details.append(label,help);
        const control=document.createElement("div");control.className="setting-control";
        const link=swAccountAgent.cloneNode(true);link.id="swrlzProfileCodex";link.textContent="Connect Codex / manage agents";
        control.append(link);row.append(details,control);group.append(row);
        const lead=swProfilePane.querySelector(".settings-pane-lead");
        if(lead)lead.after(group);else swProfilePane.prepend(group);
      }
      // Restore an in-flight turn on a real reload only. Never navigate over
      // typed text or a deliberate new-chat or history selection.
      if(performance.getEntriesByType("navigation")[0]?.type==="reload"){
        const resume=new MutationObserver(()=>{
          const job=stationGeneration;
          if(!draftThread||activeThreadId||sending||prompt.value){resume.disconnect();return}
          if(!job?.threadId||job.terminal)return;
          const thread=chatThreads.find(t=>t.id===job.threadId);
          if(!thread)return;
          resume.disconnect();
          draftThread=false;activeThreadId=thread.id;
          renderThreads();renderConversation(thread);renderStationGeneration();
        });
        resume.observe(threadList,{childList:true});
        const cancel=()=>resume.disconnect();
        document.addEventListener("pointerdown",cancel,{once:true});
        document.addEventListener("keydown",cancel,{once:true});
        setTimeout(cancel,15000);
      }
      const swWheel = installWheely({
        attachments:{scope:()=>String(chatAccountUser?.id||"guest")+":"+String(activeThreadId||"draft"),busy:()=>sending,account:()=>String(chatAccountUser?.id||"guest"),canVision:()=>String(chatAccountUser?.id||"").startsWith("google:")},
        theme:true, manage:()=>{setMenu(true);document.getElementById("swManageDismiss")?.focus({preventScroll:true})}, closeManage:()=>setMenu(false),
        threads:()=>chatThreads, generation:()=>stationGeneration, active:()=>activeThreadId, historyNode:threadList,
        closeOther:()=>{setMenu(false);setWorkSurfaceOpen(false);prompt.blur()},
        newChat:()=>{swWheel.attachment.clear();startDraft()},
        settings:()=>settingsGear.click(),
        profile:()=>{setWorkSurfaceOpen(false);setMenu(false);setSettingsOpen(true);activateSettingsPane("you")},
        select:async id=>{const t=chatThreads.find(x=>x.id===id);if(!t)return;swWheel.attachment.clear();draftThread=false;activeThreadId=t.id;renderThreads();renderConversation(t);renderStationGeneration();setMenu(false);await setCurrentThreadMetadata(t.id)}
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
    # Static compatibility inventory only. Never read request or account state.
    for kind,src,pattern in [
        ("ui",original.decode(),r"scrollTop|scrollTo\(|followLatest|stickTo|autoScroll|jumpToLatest|stationGeneration\s*=|stopButton\.|[Cc]ancelGeneration|/cancel|renderStationGeneration\s*=|assistant[Bb]ody\.innerHTML|[Bb]ody\.innerHTML|syncedGeneration|stopPath|stopStation"),
        ("station",(ROOT/"station.py").read_text(),r"cancel|CANCEL|event_source|^def .*generat|^def .*stream|^async def .*stream|^def .*finish|^def .*worker")]:
        for i,line in enumerate(src.splitlines()):
            n=i+1
            relevant=(kind=="ui" and (2735<=n<=2761 or 2808<=n<=2830 or 2961<=n<=2990 or 3305<=n<=3340 or 3376<=n<=3392 or re.search(r"(?:cancel|stopButton|scrollToLatest|scrollIntoView|anchorResponse|innerHTML=render|scheduleStationSync\()",line,re.I))) or (kind=="station" and (1174<=n<=1184 or 1359<=n<=1379 or 1737<=n<=1748 or 674<=n<=701))
            if relevant and len(line)<520 and not re.search(r"password|authorization|cookie|secret|bearer|token|data:image",line,re.I):
                print("CHAT_HOOK",kind,n,line.strip()[:350])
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
