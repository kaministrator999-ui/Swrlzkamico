#!/usr/bin/env python3
"""Inspect native request dispatch without changing deployed source or services.

Only fixed local source paths and a synthetic guest request. Never read account
history, environment, credentials, model weights or configuration files.
"""
import ast
import hashlib
import http.cookiejar
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import uuid

ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
FILES=("station.py","model_router.py","lfm2_700m_engine.py")
RELEVANT=re.compile(r"forge|native|model_editor|model_studio|music|coder|coding|event_source|dispatch",re.I)
SAFE_STRINGS={"","prompt","modelId","forgeContext","nativeEditorEvidence","codingTask","type","phase","reason","text","STATUS","DELTA","COMPLETE","FAILED","CANCELLED","700m","coder","large","stock","programming","model","native","standard"}
class Mask(ast.NodeTransformer):
    def visit_Constant(self,node):
        if isinstance(node.value,(str,bytes)) and node.value not in SAFE_STRINGS:
            return ast.copy_location(ast.Constant("<literal>"),node)
        return node

def emit(kind,obj):
    print("SWRLZ_NATIVE_ROUTE_"+kind+" "+json.dumps(obj,ensure_ascii=True,separators=(",",":")),flush=True)


def inspect_stage_selector(tree):
    # Inspect only control expressions and payload key names. Do not expose
    # constants from unrelated branches or any runtime session contents.
    parent={child:node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    def safe_expr(node):
        parsed=ast.parse(ast.unparse(node),mode="eval").body
        for c in ast.walk(parsed):
            if isinstance(c,ast.Constant) and isinstance(c.value,str):
                v=c.value
                if re.fullmatch(r"(?:github|forge|native|model|programming|source|artifact|project|stage|lock|intent|request|prompt|coding|repo|read|write|editor|workspace)[A-Za-z0-9_]{0,55}",v,re.I):
                    SAFE_STRINGS.add(v)
        return ast.unparse(Mask().visit(parsed))[:1200]
    keys=set()
    for node in ast.walk(tree):
        if not isinstance(node,ast.Constant) or node.value!="GITHUB_STAGE_LOCKED":continue
        current=node;conditions=[];fn=None
        while current in parent:
            p=parent[current]
            if isinstance(p,ast.If):
                conditions.append({"line":p.lineno,"branch":"then" if current in p.body else "else" if current in p.orelse else "test","test":safe_expr(p.test)})
                for n in ast.walk(p.test):
                    if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value in SAFE_STRINGS:keys.add(n.value)
            if isinstance(p,(ast.FunctionDef,ast.AsyncFunctionDef)):fn=p.name;break
            current=p
        emit("LOCK_SELECTOR",{"function":fn,"line":node.lineno,"conditions":conditions})
    for fn in tree.body:
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) or fn.name!="send":continue
        count=0
        for n in ast.walk(fn):
            if not isinstance(n,(ast.Assign,ast.AnnAssign)):continue
            targets=n.targets if isinstance(n,ast.Assign) else [n.target]
            match=False
            for t in targets:
                if isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=="payload" and isinstance(t.slice,ast.Constant) and isinstance(t.slice.value,str):
                    if t.slice.value in keys or re.search(r"github|forge|native|stage|intent",t.slice.value,re.I):
                        match=True
                        SAFE_STRINGS.add(t.slice.value)
            if not match:continue
            conditions=[];current=n
            while current in parent and parent[current] is not fn:
                p=parent[current]
                if isinstance(p,ast.If):
                    conditions.append({"line":p.lineno,"branch":"then" if current in p.body else "else" if current in p.orelse else "test","test":safe_expr(p.test)})
                current=p
                if len(conditions)>=5:break
            emit("INGRESS_SELECTOR",{"line":n.lineno,"targets":[safe_expr(t) for t in targets],"conditions":conditions})
            count+=1
            if count>=35:break

def inspect():
    for name in FILES:
        p=ROOT/name
        if not p.is_file():
            emit("SOURCE",{"file":name,"available":False});continue
        data=p.read_bytes()
        if len(data)>8*1024*1024:raise RuntimeError("Source inspection budget exceeded")
        tree=ast.parse(data)
        emit("SOURCE",{"file":name,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)})
        if name=="station.py":inspect_stage_selector(tree)
        rows=[]
        for fn in ast.walk(tree):
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            if name=="station.py" and fn.name not in ("send","_run","_worker","worker") and not RELEVANT.search(fn.name):continue
            if name=="lfm2_700m_engine.py" and fn.name!="generate_events" and not RELEVANT.search(fn.name):continue
            for n in ast.walk(fn):
                if isinstance(n,ast.If):
                    test=ast.unparse(n.test)
                    if not RELEVANT.search(test):continue
                    vals=[]
                    for stmt in n.body[:12]:
                        if isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.Return,ast.Expr)):
                            line=ast.unparse(Mask().visit(ast.parse(ast.unparse(stmt)).body[0]))
                            if RELEVANT.search(line):vals.append(line[:400])
                    rows.append({"fn":fn.name,"line":n.lineno,"condition":ast.unparse(Mask().visit(ast.parse(test,mode="eval").body))[:550],"actions":vals[:5]})
                elif isinstance(n,ast.Assign):
                    lhs=" ".join(ast.unparse(x) for x in n.targets)
                    if lhs not in ("event_source","music_policy","programming","guarded_turn"):continue
                    rows.append({"fn":fn.name,"line":n.lineno,"assignment":ast.unparse(Mask().visit(ast.parse(ast.unparse(n)).body[0]))[:500]})
        for row in rows[:90]:emit("BRANCH",{"file":name,**row})
        emit("COUNT",{"file":name,"matched":len(rows),"shown":min(90,len(rows))})

def guest_probe():
    prompt="Create a native §E cube model. Give a one-sentence construction recipe only."
    base="http://127.0.0.1:8766"
    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    rid=str(uuid.uuid4())
    body={"modelId":"700m","prompt":prompt,"threadId":"ovh-native-audit-"+str(uuid.uuid4()),"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
    start=time.monotonic()
    req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"},method="POST")
    with opener.open(req,timeout=15) as r:
        if r.status!=202:raise RuntimeError("Synthetic request not accepted")
        r.read()
    events=[];parts=[];terminal=None
    try:
        with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=25) as r:
            for raw in r:
                if time.monotonic()-start>35:break
                try:e=json.loads(raw)
                except ValueError:continue
                kind=e.get("type")
                if kind=="STATUS" and len(events)<40:
                    # Only known phase identifiers; never print arbitrary status detail.
                    phase=str(e.get("phase") or "")
                    if re.fullmatch(r"[A-Z0-9_]{1,80}",phase):events.append(phase)
                if kind=="DELTA" and sum(map(len,parts))<600:parts.append(str(e.get("text") or "")[:600])
                if kind in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):terminal=kind;break
    except TimeoutError:pass
    answer="".join(parts)[:600]
    # Emit a bounded semantic classification, not arbitrary generated text.
    flags={k:bool(re.search(v,answer,re.I)) for k,v in {
        "auth":r"sign in|log in|authentication|account|authoriz",
        "workspace":r"workspace|viewer|model studio|forge|editor|active project",
        "unavailable":r"unavailable|not available|cannot|can't|couldn't|unable|not connected",
        "recipe":r"cube|vertices|geometry|primitive|recipe",
        "validator":r"programming contract|rejected code|validation",
        "music":r"lyrics|song|melody",
        "source":r"repository|github|source code"
    }.items()}
    emit("GUEST",{"terminal":terminal,"seconds":round(time.monotonic()-start,3),"phases":events,"answerChars":len(answer),"answerFlags":flags})


def inspect_handoff_contract():
    # Read-only source contract: fixed files, no runtime state or account data.
    pattern=re.compile(r"authorize_generation|forgeLeaseId|forge_context|forgeContext|FORGE_BATCH_READY|forwardBatch|beforeSend|native_events|create_native_model_batch|invalidate_generation|account_only|context_request_matches|_ovh_forge")
    for name in ("station.py","model_router.py","forge_embed_runtime.py","forge_embed_client.js","chat/§wyrlz/index.html"):
        p=ROOT/name
        if not p.is_file():
            emit("HANDOFF_SOURCE",{"file":name,"available":False});continue
        data=p.read_bytes()
        if len(data)>8*1024*1024:raise RuntimeError("Handoff inspection budget exceeded")
        text=data.decode("utf-8")
        rows=[]
        if name.endswith(".py"):
            tree=ast.parse(text)
            for fn in ast.walk(tree):
                if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
                for node in ast.walk(fn):
                    if not isinstance(node,(ast.Call,ast.Assign,ast.AnnAssign,ast.YieldFrom,ast.If)):continue
                    if isinstance(node,ast.If):node=node.test
                    raw=ast.unparse(node)
                    if not pattern.search(raw):continue
                    masked=ast.unparse(Mask().visit(ast.parse(raw).body[0]))
                    rows.append({"function":fn.name,"line":node.lineno,"source":masked[:600]})
                    if len(rows)>=45:break
                if len(rows)>=45:break
            if name=="station.py":
                for node in tree.body:
                    if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and pattern.search(ast.unparse(node)):
                        rows.append({"line":node.lineno,"source":ast.unparse(Mask().visit(ast.parse(ast.unparse(node)).body[0]))[:600]})
        else:
            for i,line in enumerate(text.splitlines(),1):
                for match in pattern.finditer(line):
                    rows.append({"line":i,"marker":match.group(0)})
                    if len(rows)>=45:break
                if len(rows)>=45:break
        emit("HANDOFF_SOURCE",{"file":name,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"matches":rows})
    print("SWRLZ_NATIVE_ROUTE_HANDOFF_CONTRACT_OK",flush=True)


def live_chat_visual_qa():
    import base64
    from playwright.sync_api import sync_playwright
    base="http://127.0.0.1:8766"
    prompt="Create an original legendary weapon called Eclipse Sovereign, a two-handed fantasy sword with curved obsidian blades, polished silver edges, engraved gold ornamentation and a glowing purple crystal. Use native §E geometry and rendering. Preserve the final model as editable §E native JSON. Render front, side, rear and three-quarter views. Do not use Blender."
    def capture(page,kind,profile,locator=None):
        raw=(locator or page).screenshot(type="jpeg",quality=72,timeout=10000)
        if len(raw)>240000:raise RuntimeError("Screenshot exceeds evidence budget")
        print("SWRLZ_NATIVE_ROUTE_VISUAL_JPEG",kind,profile,base64.b64encode(raw).decode(),flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,args=["--disable-dev-shm-usage","--disable-background-networking"])
        try:
            # A new guest browser: no user account, persisted personal history or injected reply.
            ctx=browser.new_context(viewport={"width":1440,"height":1000},device_scale_factor=1,accept_downloads=True,service_workers="block")
            ctx.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda err:errors.append(type(err).__name__))
            phase="open"
            try:
                page.goto(base+"/",wait_until="domcontentloaded",timeout=30000)
                page.locator("#prompt").wait_for(state="visible",timeout=20000)
                phase="send"
                page.locator("#prompt").fill(prompt)
                started=time.monotonic()
                page.locator("#sendButton").click(timeout=15000)
                phase="render"
                card=page.locator(".assistant-body [data-native-packet][data-verified='true']").last
                card.wait_for(state="visible",timeout=125000)
                page.wait_for_function("()=>Array.from(document.querySelectorAll('[data-native-packet] img')).some(i=>i.naturalWidth>0&&i.naturalHeight>0)",timeout=12000)
                phase="desktop"
                card.scroll_into_view_if_needed()
                evidence=card.evaluate("""e=>{const i=e.querySelector('img'),r=e.getBoundingClientRect(),a=e.closest('.assistant-body');return {verified:e.dataset.verified,image:[i.naturalWidth,i.naturalHeight],cardWidth:r.width,overflow:e.scrollWidth>e.clientWidth+2,buttons:Array.from(e.querySelectorAll('button')).map(b=>({text:b.textContent,disabled:b.disabled})),rawVisible:!!a&&Array.from(a.querySelectorAll('pre')).some(p=>!p.hidden&&p.innerText.includes('modelGzip')),responseChars:a?.innerText.length||0,notes:e.querySelector('small')?.textContent}}""")
                assert evidence["verified"]=="true" and not evidence["overflow"] and not evidence["rawVisible"]
                assert all(not b["disabled"] for b in evidence["buttons"])
                capture(page,"response","desktop")
                capture(page,"card","desktop",card)
                emit("VISUAL_RESULT",{"profile":"desktop","seconds":round(time.monotonic()-started,2),**evidence})
                phase="download"
                with page.expect_download(timeout=15000) as event:
                    card.get_by_role("button",name="Download editable §E JSON").click()
                model=json.loads(Path(event.value.path()).read_text())
                assert model.get("schema")=="swyrl-model-atelier-v1" and len(model.get("parts",[]))>0
                emit("VISUAL_DOWNLOAD",{"parts":len(model["parts"]),"sha256":hashlib.sha256(Path(event.value.path()).read_bytes()).hexdigest()})
                phase="mobile"
                # Resize the actual same live response; do not regenerate or inject content.
                page.set_viewport_size({"width":412,"height":915})
                card.scroll_into_view_if_needed()
                page.wait_for_timeout(350)
                bounds=card.evaluate("""e=>{const r=e.getBoundingClientRect(),i=e.querySelector('img').getBoundingClientRect();return {cardWidth:r.width,imageWidth:i.width,viewport:innerWidth,overflow:e.scrollWidth>e.clientWidth+2||r.left<0||r.right>innerWidth+2,imageClipped:i.left<r.left-1||i.right>r.right+1}}""")
                assert not bounds["overflow"] and not bounds["imageClipped"]
                capture(page,"response","mobile")
                capture(page,"card","mobile",card)
                emit("VISUAL_RESULT",{"profile":"mobile-resize",**bounds})
                print("SWRLZ_NATIVE_ROUTE_LIVE_CHAT_VISUAL_OK",flush=True)
            except Exception as exc:
                emit("VISUAL_FAILURE",{"phase":phase,"errorType":type(exc).__name__,"pageErrors":errors[:8],"cardCount":page.locator("[data-native-packet]").count(),"verifiedCount":page.locator("[data-native-packet][data-verified='true']").count()})
                try:capture(page,"failure",phase)
                except Exception:pass
                raise
            finally:ctx.close()
        finally:browser.close()


def inspect_revision_history():
    p=ROOT/"station.py"
    tree=ast.parse(p.read_text(encoding="utf-8"))
    SAFE_STRINGS.update({"history","threadId","requestId","messages","role","assistant","text","content","meta"})
    for fn in tree.body:
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        if fn.name not in ("send","_run") and not re.search(r"history|thread|payload",fn.name,re.I):continue
        rows=[]
        for n in ast.walk(fn):
            if not isinstance(n,(ast.Assign,ast.AnnAssign,ast.Call,ast.Return)):continue
            raw=ast.unparse(n)
            if not re.search(r"history|thread_messages|messages",raw,re.I):continue
            if isinstance(n,ast.Call) and len(raw)>1600:continue
            safe=ast.unparse(Mask().visit(ast.parse(raw).body[0]))
            rows.append({"line":n.lineno,"source":safe[:650]})
            if len(rows)>=45:break
        if rows:emit("REVISION_HISTORY",{"function":fn.name,"matches":rows})
    print("SWRLZ_NATIVE_ROUTE_REVISION_HISTORY_OK",flush=True)

def inspect_authoring_inference():
    # Fixed live source files, source-only; no account state or configuration.
    import ast
    for name in ("station.py","model_router.py","ovh_chat.py","qwen_coder_engine.py","lfm2_700m_engine.py"):
        p=ROOT/name
        if not p.is_file():continue
        tree=ast.parse(p.read_text())
        for fn in ast.walk(tree):
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            if not re.search(r"dispatch|generate_events|coder_generate|_run|scheduler|inference|event_source",fn.name,re.I):continue
            rows=[]
            for node in ast.walk(fn):
                if not isinstance(node,(ast.Assign,ast.AnnAssign,ast.Call,ast.With,ast.YieldFrom,ast.If)):continue
                target=node.test if isinstance(node,ast.If) else node
                raw=ast.unparse(target)
                if not re.search(r"coder_generate|dispatch\(|scheduler|acquire|release|generate_events|event_source|payload.get|_generate|stream|lock|requestId|request_id|generationId|token_budget",raw,re.I):continue
                if len(raw)>1800 or isinstance(node,ast.With):continue
                masked=ast.unparse(Mask().visit(ast.parse(raw).body[0]))
                rows.append({"line":node.lineno,"source":masked[:600]})
                if len(rows)>=45:break
            if rows:emit("AUTHORING_INFERENCE",{"file":name,"function":fn.name,"args":ast.unparse(fn.args),"rows":rows})
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
def inspect_authoring_details():
    # Fixed source-only allowlist of relevant functions, mask literal contents.
    for name in ("station.py","model_router.py","qwen_coder_engine.py","ovh_chat.py","runtime_scheduler.py","inference_scheduler.py","runtime_perf.py"):
        p=ROOT/name
        if not p.is_file():continue
        tree=ast.parse(p.read_text())
        emit("DETAIL_FILE",{"file":name,"functions":[n.name for n in tree.body if isinstance(n,ast.FunctionDef)]})
        for n in tree.body:
            if not isinstance(n,ast.FunctionDef):continue
            if name=="qwen_coder_engine.py" and n.name=="generate_events":
                selected=[s for s in n.body if getattr(s,"lineno",0)>=480]
                for s in selected:
                    safe=ast.unparse(Mask().visit(ast.parse(ast.unparse(s)).body[0]))
                    emit("DETAIL",{"file":name,"function":n.name,"line":s.lineno,"source":safe[:4500]})
            elif (name=="station.py" and n.name=="_run") or (name=="model_router.py" and n.name=="dispatch"):
                for s in ast.walk(n):
                    if isinstance(s,(ast.Assign,ast.YieldFrom,ast.Call)) and re.search(r"\bdispatch\(|\bmeasured_events\(|\bcoder_generate\(",ast.unparse(s)):
                        emit("DETAIL",{"file":name,"function":n.name,"line":s.lineno,"source":ast.unparse(Mask().visit(ast.parse(ast.unparse(s)).body[0]))[:2000]})
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
def inspect_vision_readiness():
    # Read only the public operational readiness API, no user data or keys.
    import sys
    sys.path.insert(0,str(ROOT))
    import swrlz_vision_runtime as rt
    info={"availableGiB":round(rt.available()/rt.GIB,3),"weightsReady":rt.ready(),"residentReady":rt.resident_pid() is not None,"unhealthy":rt.BAD_FILE.exists(),"readyMarker":rt.READY_FILE.exists()}
    try:
        d=json.loads(rt.DIAG_FILE.read_text())
        for key in ("stage","error"):
            val=d.get(key)
            if isinstance(val,str) and re.fullmatch(r"[A-Za-z0-9_]{1,80}",val):info[key]=val
    except (OSError,ValueError):pass
    emit("VISION_READINESS",info)
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
def inspect_composer():
    # Only the fixed composer event handler and adjacent public UI text.
    source=(ROOT/"chat/§wyrlz/index.html").read_text()
    for m in re.finditer(r'(?m)^[ \t]*prompt\.addEventListener\(["\x27]keydown["\x27][^\n]*',source):
        block=source[m.start():m.start()+1800]
        emit("COMPOSER",{"line":source.count("\n",0,m.start())+1,"handler":block.split("\n      });",1)[0][:1500]})
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
def inspect_cancellation():
    # Fixed installed source paths only. No user session/transcript records.
    source=ROOT/"station.py"
    raw=source.read_bytes()
    if len(raw)>8*1024*1024:raise RuntimeError("Station audit budget")
    tree=ast.parse(raw)
    emit("CANCEL_SOURCE",{"file":"station.py","sha256":hashlib.sha256(raw).hexdigest()})
    safe_keys={"requestId","threadId","activeGeneration","activeGenerations","terminal",
        "terminalType","phase","status","updatedAt","createdAt","cancelled","canceled",
        "cancel","cancelRequested","stop","ownerId","type","reason","text","lastSeq",
        "RUNNING","RESPONDING","QUEUED","GENERATING","PERSISTING","IDLE"}
    SAFE_STRINGS.update(safe_keys)
    for node in tree.body:
        if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
        name=node.name
        route=False
        for dec in node.decorator_list:
            if isinstance(dec,ast.Call) and dec.args and isinstance(dec.args[0],ast.Constant):
                val=dec.args[0].value
                if isinstance(val,str) and re.fullmatch(r"/api/lalm_station/(?:cancel|stop|sync|stream|send)",val):
                    SAFE_STRINGS.add(val)
                    route=True
        if not route and not re.search(r"cancel|stop|sync|stream|worker|_run$|recover|orphan|active|generation",name,re.I):continue
        # Full masked AST for small functions, bounded structural excerpts for
        # larger ones. Literal strings outside the allowlist are suppressed.
        masked=ast.unparse(Mask().visit(ast.parse(ast.unparse(node)).body[0]))
        if len(masked)<=6500:
            emit("CANCEL_HANDLER",{"function":name,"line":node.lineno,"source":masked})
        else:
            rows=[]
            for s in ast.walk(node):
                if not isinstance(s,(ast.Assign,ast.AnnAssign,ast.If,ast.Return,ast.Expr,ast.Raise)):continue
                target=s.test if isinstance(s,ast.If) else s
                src=ast.unparse(target)
                if len(src)>1200 or not re.search(r"cancel|stop|terminal|active|thread|request|worker|finally|persist",src,re.I):continue
                rows.append({"line":s.lineno,"source":ast.unparse(Mask().visit(ast.parse(src).body[0]))[:800]})
                if len(rows)>=60:break
            emit("CANCEL_HANDLER",{"function":name,"line":node.lineno,"rows":rows})
    ui=ROOT/"chat/§wyrlz/index.html"
    raw=ui.read_bytes()
    if len(raw)>8*1024*1024:raise RuntimeError("Chat UI audit budget")
    emit("CANCEL_SOURCE",{"file":"chat/§wyrlz/index.html","sha256":hashlib.sha256(raw).hexdigest()})
    lines=raw.decode().splitlines()
    seen=set()
    for i,line in enumerate(lines):
        if not re.search(r"stopButton\s*\.\s*(?:addEventListener|onclick|disabled)|(?:async\s+)?function\s+\w*(?:cancel|stop)\w*\s*\(|/api/lalm_station/(?:cancel|stop)",line,re.I):continue
        for k in range(max(0,i-2),min(len(lines),i+35)):
            if k in seen or len(seen)>=150:continue
            seen.add(k)
            row=lines[k]
            if re.search(r"authorization|api.?key|secret|password|cookie|bearer",row,re.I):continue
            emit("CANCEL_UI",{"line":k+1,"source":row[:600]})
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)

def inspect_continuity():
    # Installed source only, not user session values, database rows or cookies.
    for name in ("station.py","model_router.py","lfm2_700m_engine.py"):
        raw=(ROOT/name).read_bytes()
        if len(raw)>8*1024*1024:raise RuntimeError("Source audit budget")
        tree=ast.parse(raw)
        emit("CONTINUITY_SOURCE",{"file":name,"sha256":hashlib.sha256(raw).hexdigest()})
        relevant=re.compile(r"overlap|declarat|project.work|account.chat|_session|_snapshot|guest|persist|restore|history_projection|native_prior",re.I)
        for node in tree.body:
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            src=ast.unparse(node)
            if not relevant.search(node.name) and not (node.name in ("send","_run","dispatch","generate_events") and relevant.search(src)):continue
            # Preserve only known structural field and route names.
            for c in ast.walk(node):
                if isinstance(c,ast.Constant) and isinstance(c.value,str) and re.fullmatch(r"(?:threads|messages|currentThreadId|activeThreadId|activeGeneration|requestId|threadId|createdAt|updatedAt|terminal|terminalType|phase|status|role|text|content|meta|id|guest|user|account|[A-Za-z0-9_-]{0,40}(?:overlap|declaration|projectWork)[A-Za-z0-9_-]{0,40})",c.value,re.I):
                    SAFE_STRINGS.add(c.value)
            masked=ast.unparse(Mask().visit(ast.parse(src).body[0]))
            if len(masked)<=8500:emit("CONTINUITY_FN",{"file":name,"name":node.name,"line":node.lineno,"source":masked})
            else:
                rows=[]
                for sub in ast.walk(node):
                    if isinstance(sub,ast.If):expr=sub.test
                    elif isinstance(sub,(ast.Assign,ast.AnnAssign,ast.Expr,ast.Return)):expr=sub
                    else:continue
                    v=ast.unparse(expr)
                    if len(v)>2200 or not relevant.search(v):continue
                    masked_row=ast.unparse(Mask().visit(ast.parse(v).body[0]))
                    rows.append({"line":sub.lineno,"source":masked_row[:1300]})
                emit("CONTINUITY_FN",{"file":name,"name":node.name,"line":node.lineno,"rows":rows[:100]})
    ui=(ROOT/"chat/§wyrlz/index.html").read_text()
    emit("CONTINUITY_UI",{"accountCard":ui.count('id="accountCard"'),"googleSlot":ui.count('id="googleSlot"'),"accountAction":ui.count('id="accountAction"'),"profilePane":ui.count('data-settings-pane="you"'),"wheelProfile":'activateSettingsPane("you")' in ui})
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)

if __name__=="__main__":
    inspect_continuity()
