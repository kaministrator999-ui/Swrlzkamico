#!/usr/bin/env python3
"""Real OVH Chromium, exact engine candidate and live Chat assets, synthetic identity.

All requests are intercepted with no external network. The account fixture
models the already-tested pair API; it never creates or uses a production login.
"""
import base64, hashlib, json, mimetypes, os, re, secrets, socket, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

ENGINE="https://swrlz-engine.duckdns.org"
CHAT="https://swrlz-chat.duckdns.org:8443"
LIVE=Path("/var/www/swrlz-engine")
SOURCE=Path("/srv/swrlz/source/.deploy")
CHAT_ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
RUNTIME="swrlz-engine-v11.552.js"
USER={"id":"google:chromium-fixture","displayName":"Account QA fixture"}
PAIR="1"*32
TOKEN="sfe1_"+"a"*43

def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(root,rel):
    p=root/rel
    if not p.resolve().is_relative_to(root.resolve()) or not p.is_file() or p.stat().st_size>16*1024*1024:
        raise FileNotFoundError(rel)
    return p.read_bytes()
def mime(path):
    return {".js":"text/javascript",".mjs":"text/javascript",".glb":"model/gltf-binary"}.get(Path(path).suffix,mimetypes.guess_type(path)[0] or "application/octet-stream")
def b64url(raw):return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


# This fixture is network-isolated and uses only synthetic account data.
# Record UI input without collecting text, credentials, or request payloads.
INPUT_TRACE = """() => {
  window.__swrlzQaInput = [];
  for (const type of ['pointerdown','pointerup','click','touchstart','touchend']) {
    document.addEventListener(type, e => {
      const p = e.changedTouches?.[0] || e;
      const n = e.target.closest?.('button,a,[role=button]') || e.target;
      const row = {type, x:p.clientX, y:p.clientY, pointer:e.pointerType ||
        (type.startsWith('touch') ? 'touch' : null), tag:n.tagName, id:n.id || '',
        role:n.getAttribute?.('role') || '', trusted:e.isTrusted};
      window.__swrlzQaInput.push(row);
      if(window.__swrlzQaInput.length > 20) window.__swrlzQaInput.shift();
    }, true);
  }
}"""

def capture_action(page, target, label, mobile, expected, evidence):
    evidence.clear()
    evidence.update({"label":label,"expected":expected,"input":"touch" if mobile else "mouse"})
    for fr in page.frames:
        try:fr.evaluate("()=>{window.__swrlzQaInput=[]}")
        except Exception:pass
    target.scroll_into_view_if_needed(timeout=5000)
    box=target.bounding_box(timeout=5000)
    assert box and box["width"]>0 and box["height"]>0, label
    evidence.update({"label":label,"expected":expected,"input":"touch" if mobile else "mouse",
                     "box":box,"x":box["x"]+box["width"]/2,"y":box["y"]+box["height"]/2})
    try:evidence["before"]=annotated_capture(page,evidence,"BEFORE (intended target)")
    except Exception as exc:evidence["beforeCaptureError"]=type(exc).__name__
    if mobile:target.tap(timeout=5000)
    else:target.click(timeout=5000)

def annotated_capture(page, evidence, phase):
    # Screenshot-only overlay, removed before any real input is dispatched.
    page.evaluate("""d => {
      const n=document.createElement('div'); n.id='swrlz-qa-pointer-marker';
      n.style.cssText='position:fixed;inset:0;z-index:2147483647;pointer-events:none;';
      const ring=document.createElement('div');
      ring.style.cssText='position:absolute;width:30px;height:30px;border:3px solid #ff5050;box-shadow:0 0 0 2px white;border-radius:50%;transform:translate(-50%,-50%);';
      ring.style.left=d.x+'px';ring.style.top=d.y+'px';
      const t=document.createElement('div');
      t.style.cssText='position:absolute;top:8px;left:8px;background:#111;color:white;font:14px monospace;padding:8px;max-width:90%;border:2px solid #ff5050;';
      t.textContent=d.phase+' | '+d.input+' | '+d.label+' @ '+Math.round(d.x)+','+Math.round(d.y)+' | expected: '+d.expected;
      n.append(ring,t);document.documentElement.append(n);
    }""",{"x":evidence["x"],"y":evidence["y"],"phase":phase,"input":evidence["input"],
          "label":evidence["label"],"expected":evidence["expected"]})
    try:return page.screenshot(type="jpeg",quality=72,timeout=5000)
    finally:page.evaluate("document.getElementById('swrlz-qa-pointer-marker')?.remove()")

def emit_failure(page, evidence, mobile, exc):
    profile="mobile" if mobile else "desktop"
    metadata={k:v for k,v in evidence.items() if k!="before"}
    metadata["exception"]=type(exc).__name__
    metadata["inputEvents"]=[]
    delivered=None
    for i,fr in enumerate(page.frames):
        try:
            events=fr.evaluate("()=>window.__swrlzQaInput||[]")
            metadata["inputEvents"].append({"frame":i,"events":events})
            event=next((e for e in reversed(events) if e["type"] in ("click","pointerup","touchend")),None)
            if event:
                if fr==page.main_frame:ox=oy=0
                else:
                    el=fr.frame_element();bounds=el.bounding_box()
                    border=el.evaluate("n=>({x:n.clientLeft,y:n.clientTop})")
                    ox=bounds["x"]+border["x"];oy=bounds["y"]+border["y"]
                delivered={"x":ox+event["x"],"y":oy+event["y"],"event":event,"frame":i}
        except Exception:pass
    metadata["delivered"]=delivered
    print("SWRLZ_ACCOUNT_QA_FAILURE_JSON",profile,json.dumps(metadata),flush=True)
    for phase in ("before","failure"):
        try:
            data=evidence.get("before") if phase=="before" else (
                annotated_capture(page,{**evidence,**({"x":delivered["x"],"y":delivered["y"]} if delivered else {})},
                                  "FAILED (delivered input)" if delivered else "FAILED (intended target; no event)") if "x" in evidence else
                page.screenshot(type="jpeg",quality=72,timeout=5000))
            if data and len(data)<=1024*1024:
                print("SWRLZ_ACCOUNT_QA_FAILURE_JPEG",profile,phase,base64.b64encode(data).decode(),flush=True)
        except Exception as capture_error:
            print("SWRLZ_ACCOUNT_QA_CAPTURE_ERROR",profile,phase,type(capture_error).__name__,flush=True)

def main():
    assert os.geteuid()!=0
    r=SOURCE/"engine-runtime/payload";u=SOURCE/"engine-uv/payload"
    m=json.loads((r/"manifest.json").read_text());uv=json.loads((u/"manifest.json").read_text())
    assert m["qaOnly"] is True and m["accountBridge"]["backendRun"]==46574822316
    assets={}
    for root,manifest in ((r,m),(u,uv)):
        for rel,rec in manifest["assets"].items():
            data=read(root/"overlay",rel)
            assert sha(data)==rec["sha256"] and len(data)==rec["bytes"],rel
            assets[rel]=data
    # Read the actual active §C guest response through the local listener.
    with urllib.request.urlopen("http://127.0.0.1:8766/",timeout=10) as response:
        chat_html=response.read(2_000_000)
    assert b"OVH_FORGE_SHARED_ACCOUNT_V1" in chat_html
    broker=read(CHAT_ROOT,"forge_embed_client.js")
    popup=read(CHAT_ROOT,"forge_connect.html")
    assert sha(broker)=="3f69e2f8de4cd48d255abf851b6811126cfe76b53dae9f076e614eec5fcf9161"
    assert sha(popup)=="26505e8defa6729b3685773e27eb076068ce7a0af16f0edde1ea1f55f589c1ae"
    failures=[]
    for mobile in (False,True):
        state={"binding":None,"approved":False,"exchanged":False,"revoked":False,"authenticatedReads":0}
        errors=[]
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
                proxy={"server":"http://127.0.0.1:9","bypass":""},
                args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking"],timeout=20000)
            page=None;evidence={}
            try:
                viewport={"width":412,"height":915} if mobile else {"width":1440,"height":900}
                ctx=browser.new_context(viewport=viewport,screen=viewport,is_mobile=mobile,has_touch=mobile,
                    device_scale_factor=1,service_workers="block",accept_downloads=False)
                ctx.set_default_timeout(20000)
                ctx.add_init_script("("+INPUT_TRACE+")()")
                def route(q):
                    req=q.request;parsed=urlsplit(req.url);origin=parsed.scheme+"://"+parsed.netloc
                    path=unquote(parsed.path)
                    def answer(value,status=200):
                        q.fulfill(status=status,json=value,headers={"Cache-Control":"no-store"})
                    def file(data,kind):
                        q.fulfill(status=200,body=data,headers={"Content-Type":kind,"Cache-Control":"no-store"})
                    if origin==ENGINE and req.method=="GET":
                        rel=path.lstrip("/") or "index.html"
                        if not re.fullmatch(r"[A-Za-z0-9_. /§-]+",rel) or ".." in rel.split("/") or rel.startswith("."):
                            q.abort();return
                        try:file(assets[rel] if rel in assets else read(LIVE,rel),mime(rel))
                        except FileNotFoundError:q.fulfill(status=404,body="Not found")
                        return
                    if origin!=CHAT:
                        q.abort();return
                    if path=="/" and req.method=="GET":file(chat_html,"text/html");return
                    if path=="/forge/embed-client.js":file(broker,"text/javascript");return
                    if path=="/forge/login":file(popup,"text/html");return
                    if path=="/api/forge/embed/pair" and req.method=="POST":
                        body=req.post_data_json
                        assert body["parentOrigin"]==ENGINE and len(body["challenge"])==43
                        state["binding"]={k:body[k] for k in ("parentOrigin","hostId","channelId")}
                        state["challenge"]=body["challenge"];state["expiresAt"]=time.time()+300
                        answer({"pairId":PAIR,"loginUrl":"/forge/login?pairId="+PAIR,
                            "binding":state["binding"],"expiresAt":state["expiresAt"]});return
                    if path=="/api/forge/embed/pair/"+PAIR:
                        if not state["binding"]:answer({},404);return
                        answer({"pairId":PAIR,**state["binding"],"approved":state["approved"],"expiresAt":state["expiresAt"]});return
                    if path=="/api/forge/embed/pair/approve":
                        body=req.post_data_json
                        assert set(body)=={"pairId","parentOrigin","hostId","channelId"} and body["pairId"]==PAIR
                        assert all(body[k]==v for k,v in state["binding"].items())
                        assert req.headers.get("origin")==CHAT
                        state["approved"]=True;answer({"approved":True});return
                    if path=="/api/forge/embed/pair/exchange":
                        body=req.post_data_json
                        assert state["approved"] and not state["exchanged"] and body["pairId"]==PAIR
                        assert b64url(hashlib.sha256(body["verifier"].encode()).digest())==state["challenge"]
                        assert all(body[k]==state["binding"][k] for k in ("hostId","channelId"))
                        state["exchanged"]=True
                        answer({"token":TOKEN,"user":USER,"expiresAt":time.time()+3600,**state["binding"]});return
                    if path=="/api/account/me":
                        token=req.headers.get("x-swrlz-forge-session")
                        if token=="Bearer "+TOKEN and state["exchanged"] and not state["revoked"]:
                            state["authenticatedReads"]+=1;answer({"user":USER,"profile":{"version":0},"durable":True});return
                        # Simulated root Google login is only visible to the top-level popup.
                        if req.frame.url.startswith(CHAT+"/forge/login") and not token:
                            answer({"user":USER,"profile":{"version":0},"durable":True});return
                        answer({"code":"ACCOUNT_SESSION_INVALID"},401);return
                    if path=="/api/forge/embed/logout":
                        assert req.headers.get("x-swrlz-forge-session")=="Bearer "+TOKEN
                        state["revoked"]=True;answer({"ok":True});return
                    if path=="/api/account/status":
                        answer({"googleClientId":"","durable":True});return
                    if path=="/api/forge/projects":
                        answer({"detail":"Cloud projects not yet enabled"},503);return
                    if path.startswith("/api/"):
                        # Never proxy a synthetic session to the real server.
                        # No backend state is changed by this browser fixture.
                        answer({},200);return
                    if req.method=="GET":
                        rel=path.lstrip("/")
                        if rel.startswith("chat/§wyrlz/"):rel=rel[len("chat/§wyrlz/"):]
                        try:file(read(CHAT_ROOT/"chat/§wyrlz",rel),mime(rel));return
                        except FileNotFoundError:pass
                    q.fulfill(status=404,body="Fixture asset not found")
                ctx.route("**/*",route)
                ctx.route_web_socket("**/*",lambda ws:ws.close())
                page=ctx.new_page()
                page.on("pageerror",lambda e:errors.append(str(e)[:160]))
                page.on("dialog",lambda d:d.dismiss())
                page.goto(ENGINE+"/modeler.html",wait_until="domcontentloaded",timeout=60000)
                page.wait_for_function("window.SWYRL_ENGINE_STARTUP_ACCOUNT_476?.ready?.()===true",timeout=60000)
                assert page.locator("#seChatFrame").count()==1
                assert page.locator("#se476SignIn").is_visible()
                shortcut_mode=bool(m["accountBridge"].get("optionalAgentShortcuts"))
                if shortcut_mode:
                    shortcut=page.locator("#seAgentStartupLink")
                    assert shortcut.is_visible() and shortcut.get_attribute("href")==CHAT+"/forge/agent"
                    assert shortcut.get_attribute("target")=="_blank"
                with page.expect_popup(timeout=20000) as event:
                    page.locator("#se476SignIn").click()
                pop=event.value
                pop.wait_for_url(CHAT+"/forge/login?pairId="+PAIR,timeout=20000)
                pop.locator("#connect").wait_for(state="visible")
                pop.wait_for_function("document.querySelector('#connect').disabled===false")
                assert pop.locator("input").count()==0,"Normal sign-in unexpectedly requires a code"
                pop.locator("#connect").click()
                page.wait_for_function("window.SWYRL_ENGINE_STARTUP_ACCOUNT_476?.connected?.()===true",timeout=30000)
                assert state["approved"] and state["exchanged"]
                assert not page.locator("#se536LoginProof").is_visible()
                frame=page.frame_locator("#seChatFrame")
                page.wait_for_function("document.getElementById('se476AccountLabel')?.textContent.includes('Google account connected')")
                # Existing real Chat refresh must consume the same owner, not a
                # separate synthetic browser login.
                deadline=time.monotonic()+12
                while state["authenticatedReads"]==0 and time.monotonic()<deadline:
                    page.wait_for_timeout(250)
                assert state["authenticatedReads"]>=1,"Integrated Chat did not refresh the approved identity"
                if shortcut_mode:
                    assert page.locator("#seAgentStartupLink").is_visible(),"Codex link disappeared after Google login"
                    page.locator("#se476ContinueLocal").click()
                    page.wait_for_function("document.getElementById('se476StartupGate')?.hidden===true && document.documentElement.classList.contains('se127-editor-ready')",timeout=45000)
                    if page.locator("#seReleaseNotesDialog[open]").count():page.locator("#seReleaseNotesClose").click()
                    page.evaluate("()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se236StarterTab-models').click()}")
                    card=page.locator('#se236StarterModels button[data-project-template="clean-topology-humanoid"]')
                    card.wait_for(state="visible");card.click()
                    page.wait_for_function("window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().active===true&&!window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().busy&&!document.getElementById('projectHub').classList.contains('show')",timeout=45000)
                    capture_action(page,page.locator("#seModelWheelLaunch"),"Open Studio wheel",mobile,"Studio wheel visible",evidence)
                    capture_action(page,page.locator('#seModelWheel [data-family="Studio"]'),"Studio category",mobile,"Account shortcut visible",evidence)
                    capture_action(page,page.locator('#seModelWheel .se-wheel-tool').filter(has_text="Account"),"Studio Account",mobile,"Account dialog visible",evidence)
                    dialog=page.locator("#seAgentAccountDialog")
                    dialog.wait_for(state="visible")
                    assert page.locator("#seAgentManage").get_attribute("href")==CHAT+"/forge/agent"
                    assert page.locator("#seAgentGoogleStatus").inner_text()=="Google account connected to §E and §C"
                    assert not page.locator("#seAgentGoogleSignIn").is_visible()
                    dialog.get_by_role("button",name="Back to studio").click()
                    assert not dialog.is_visible()
                    if not page.locator("#seChatFrame").is_visible():
                        page.locator("#seChatToggle").click()
                    launcher=frame.locator("#swWheelyLaunch")
                    launcher.wait_for(state="visible")
                    if launcher.get_attribute("aria-expanded")!="true":
                        capture_action(page,launcher,"Open Chat wheel",mobile,"#swWheely visible",evidence)
                    wheel=frame.locator("#swWheely")
                    try:
                        wheel.wait_for(state="visible",timeout=5000)
                    except Exception:
                        # The fixture has no real account data. Report only UI state
                        # and exception names, not messages or source credentials.
                        print("SWRLZ_CHAT_WHEEL_DIAGNOSTIC",json.dumps({
                            "launcherExpanded":launcher.get_attribute("aria-expanded"),
                            "wheel":wheel.evaluate("n=>({hidden:n.hidden,inert:n.inert,display:getComputedStyle(n).display,classes:n.className,rect:{w:n.getBoundingClientRect().width,h:n.getBoundingClientRect().height}})"),
                            "errors":errors,
                            "frame":frame.locator("body").evaluate("n=>({w:innerWidth,h:innerHeight,classes:n.className})")
                        }),file=sys.stderr,flush=True)
                        raise
                    print("SWRLZ_CHAT_WHEEL_CONTROLS",wheel.locator("button.sw-wheel-shortcut").evaluate_all("nodes=>nodes.map(n=>({label:n.getAttribute('aria-label'),text:n.querySelector('.sw-wheel-label')?.textContent,mode:n.dataset.utilityPage,hidden:n.hidden}))"),flush=True)
                    tabs=wheel.locator('button[data-mode="navigation"]')
                    if tabs.count() and tabs.first.is_visible():
                        capture_action(page,tabs.first,"Chat navigation tab",mobile,"Profile shortcut visible",evidence)
                    profile=wheel.locator('button.sw-down[data-utility-page="navigation"]')
                    profile.wait_for(state="visible")
                    assert "Profile" in (profile.get_attribute("aria-label") or profile.inner_text())
                    capture_action(page,profile,"Chat Profile",mobile,"Connected agents link visible",evidence)
                    pane=frame.locator('[data-settings-pane="you"]')
                    pane.wait_for(state="visible",timeout=10000)
                    link=pane.locator("#swrlzProfileCodex")
                    link.wait_for(state="visible",timeout=10000)
                    assert link.get_attribute("href")==CHAT+"/forge/agent"
                    print("SWRLZ_ENGINE_AGENT_SHORTCUTS_BROWSER_OK",("mobile" if mobile else "desktop"),"startup, signed-in Studio Account and Chat Profile",flush=True)
                assert not errors,"Native engine page error"
                print("SWRLZ_ENGINE_SHARED_ACCOUNT_BROWSER_OK",("mobile" if mobile else "desktop"),
                      "same-owner code-free popup and Chat refresh; synthetic identity",flush=True)
                ctx.close()
            except Exception as exc:
                if page is not None:
                    try:emit_failure(page,evidence,mobile,exc)
                    except Exception as capture_error:print("SWRLZ_ACCOUNT_QA_CAPTURE_ERROR",type(capture_error).__name__,flush=True)
                failures.append(("mobile" if mobile else "desktop",type(exc).__name__))
            finally:browser.close()
    assert not failures,failures
    print("SWRLZ_ENGINE_SHARED_ACCOUNT_FIXTURE_OK",socket.gethostname(),flush=True)

if __name__=="__main__":main()
