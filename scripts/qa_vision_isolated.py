#!/usr/bin/env python3
"""Isolated browser -> exact live Station send/worker -> real vision -> browser.
No live login, account records, external network, or production writes.
Authentication, storage, and unrelated artifact/timeline helpers are simulated in a disposable subprocess.
"""
import ast,base64,copy,json,os,re,struct,subprocess,sys,threading,time,uuid,zlib
from pathlib import Path
from types import SimpleNamespace
from urllib.request import urlopen
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
ORIGIN="https://swrlz-chat.duckdns.org:8443"
PYTHON="/srv/swrlz/chat-venv/bin/python"
QUESTION="Name the dominant color in image 1 then image 2. Reply only with the two color names."
def png(rgb):
    def chunk(tag,data):return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    return bytes.fromhex("89504e470d0a1a0a")+chunk(b"IHDR",struct.pack(">IIBBBBB",96,96,8,2,0,0,0))+chunk(b"IDAT",zlib.compress((b"\0"+bytes(rgb)*96)*96))+chunk(b"IEND",b"")
def isolated_station():
    import asyncio
    from fastapi import Request,HTTPException
    from fastapi.responses import JSONResponse
    from itertools import chain
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0,str(ROOT))
    source=(ROOT/"station.py").read_text()
    assert "SW_VISION_INGRESS_V1" in source
    module=ast.parse(source)
    nodes=[n for n in module.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ("send","_run")]
    assert {n.name for n in nodes}=={"send","_run"}
    for n in nodes:n.decorator_list=[]
    state={"threads":[],"currentId":"","activeGeneration":None,"revision":0}
    user={"id":"google:isolated-vision-qa","displayName":"Vision QA"}
    commits=[]
    def commit(s):
        assert s is state
        # Raw images must never enter the persisted thread snapshot.
        assert "data:image/" not in json.dumps(s["threads"])
        s["revision"]+=1;commits.append(copy.deepcopy(s["threads"]))
    def forbidden(*a,**kw):raise AssertionError("Unexpected external tool or retrieval")
    def noop(*a,**kw):return None
    ns=dict(globals(),Request=Request,HTTPException=HTTPException,JSONResponse=JSONResponse,chain=chain,
        _session=lambda r:("test",state),_account_session=lambda r:("test",user),
        _sessions={"test":state},_lock=threading.RLock(),_refresh_account_chat=noop,
        _commit_revision=commit,_restore_chat_from_store=forbidden,routes=lambda:[],
        github_connection=SimpleNamespace(normalize_thread_context=lambda v:None),
        project_thread_memory=SimpleNamespace(relevant=forbidden,normalize=forbidden),
        _history_projection=lambda t:[],_temporal_context=lambda *a:{},
        progress_timeline_v238=SimpleNamespace(mark_new=noop,project=lambda *a,**kw:[]),CONTRACT="isolated-station-test",
        persist_runtime_diagnostic=forbidden,_container_content_tag=lambda *a,**kw:"",
        _create_code_artifact=noop,_find_artifact=forbidden,_commit_code_artifact_revision=forbidden,
        _bounded_knowledge_snapshot=noop,_generate=forbidden,_stock_generate=forbidden,_large_generate=forbidden,_coder_generate=forbidden,
        _response_prose=lambda text,*a,**kw:text)
    # Use the real Station worker and its normal event/persistence code. No other
    # Station module code or production storage credentials are imported.
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),"<live-station-functions>","exec"),ns)
    body=json.load(sys.stdin)
    raw=json.dumps(body).encode()
    async def receive():return {"type":"http.request","body":raw,"more_body":False}
    req=Request({"type":"http","method":"POST","path":"/api/lalm_station/send","headers":[(b"origin",ORIGIN.encode()),(b"content-type",b"application/json")],"scheme":"https","server":("isolated",443),"client":("127.0.0.1",1234)},receive)
    class Pool:
        def submit(self,fn,*a):
            fn(*a)
    ns["_pool"]=Pool()
    try:response=asyncio.run(ns["send"](req))
    except Exception as exc:
        import traceback
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename=="<live-station-functions>":print("Isolated source line",frame.lineno,source.splitlines()[frame.lineno-1][:300],file=sys.stderr)
        raise
    assert response.status_code==202
    ack=json.loads(response.body)
    assert ack["modelId"]=="qwen3-vl-4b" and ack["requestId"]==body["requestId"]
    g=state["activeGeneration"]
    if g.get("terminalType")!="COMPLETE" or not g.get("terminal"):
        worker=next(n for n in nodes if n.name=="_run")
        # Source-only diagnostics for the isolated synthetic response finalization.
        for n in ast.walk(worker):
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id.startswith("_") and n.id not in ns and n.id not in {"_"}:
                print("Worker dependency",n.id,"line",n.lineno,file=sys.stderr)
    assert g.get("terminalType")=="COMPLETE" and g.get("terminal"), {k:g.get(k) for k in ("phase","terminalType","status")}
    if "SW_VISION_RESIDENT_V1" in (ROOT/"ovh_chat.py").read_text():
        assert g.get("generationTelemetry",{}).get("resident") is True
        assert any(s.get("phase")=="VISION_TIMING" for s in g.get("status",[]))
        assert any(s.get("phase")=="RESPONSE_FIRST_TEXT" for s in g.get("status",[]))
    thread=state["threads"][0];msgs=thread["messages"]
    assert len(msgs)==2 and msgs[0]["role"]=="user" and msgs[1]["role"]=="assistant"
    assert msgs[0]["meta"]["imageAttachments"]==["red.png","blue.png"]
    answer=msgs[1].get("text") or ""
    assert [x for x in re.findall("[a-z]+",answer.lower()) if x in ("red","blue")]==["red","blue"],answer
    assert len(commits)>=2 and commits[-1][0]["messages"][-1]["text"]==answer
    print(json.dumps({"ack":ack,"snapshot":{"revision":state["revision"],"threads":state["threads"],"currentThread":thread,"activeGeneration":g}}))
def browser_test():
    from playwright.sync_api import sync_playwright
    with urlopen("http://127.0.0.1:8766/",timeout=10) as r:html=r.read().decode()
    assert "visionImages:swDraft.images" in html
    snap={"revision":0,"threads":[],"currentThread":None,"activeGeneration":None}
    errors=[];receipt={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,args=["--disable-dev-shm-usage"])
        try:
            page=browser.new_page(viewport={"width":393,"height":740})
            def handle(route):
                nonlocal snap
                url=route.request.url
                if url==ORIGIN+"/":
                    route.fulfill(status=200,content_type="text/html",body=html);return
                if url.startswith(ORIGIN+"/api/account/me"):
                    route.fulfill(json={"user":{"id":"google:isolated-vision-qa","displayName":"Vision QA"},"durable":False});return
                if url.startswith(ORIGIN+"/api/lalm_station/sync"):
                    route.fulfill(json=snap);return
                if url==ORIGIN+"/api/lalm_station/send":
                    try:
                        body=route.request.post_data_json
                        assert body["prompt"]==QUESTION
                        assert [x["name"] for x in body["visionImages"]]==["red.png","blue.png"]
                        for item,rgb in zip(body["visionImages"],[(255,0,0),(0,0,255)]):
                            assert base64.b64decode(item["data"].split(",",1)[1])==png(rgb)
                        result=subprocess.run([PYTHON,"-I",str(Path(__file__).resolve()),"--station"],input=json.dumps(body),text=True,capture_output=True,timeout=165)
                        if result.returncode:raise RuntimeError(result.stderr[-5000:])
                        receipt.update(json.loads(result.stdout.splitlines()[-1]));snap=receipt["snapshot"]
                        route.fulfill(status=202,json=receipt["ack"]);return
                    except Exception as e:
                        errors.append(str(e));route.fulfill(status=500,json={"error":"isolated acceptance failed"});return
                # Everything other than the isolated app contract is blocked,
                # including Google, telemetry, tools and production chat APIs.
                route.fulfill(status=404,body="")
            page.route("**/*",handle)
            page.goto(ORIGIN+"/",wait_until="domcontentloaded")
            page.locator("#swWheelyLaunch").click(timeout=15000)
            page.locator(".sw-utility-tab[data-mode=tools]").click()
            with page.expect_file_chooser() as chooser:page.get_by_role("button",name="Upload image",exact=True).click()
            chooser.value.set_files([{"name":name,"mimeType":"image/png","buffer":png(rgb)} for name,rgb in [("red.png",(255,0,0)),("blue.png",(0,0,255))]])
            page.get_by_text("Ready for vision",exact=True).nth(1).wait_for(timeout=10000)
            page.locator("#swWheely").wait_for(state="hidden")
            page.locator("#prompt").fill(QUESTION)
            with page.expect_response(lambda r:r.url==ORIGIN+"/api/lalm_station/send",timeout=190000) as response:
                page.locator("#sendButton").click()
            assert not errors,errors
            assert response.value.status==202 and receipt
            page.locator(".sw-attachment-tray").wait_for(state="hidden",timeout=10000)
            answer=snap["threads"][0]["messages"][-1]["text"]
            page.locator(".assistant-body").filter(has_text=answer).first.wait_for(timeout=12000)
            assert not page.locator(".sw-attachment-tray").is_visible()
            print("SWRLZ_VISION_ISOLATED_BROWSER_STATION_OK",flush=True)
            print("SWRLZ_VISION_ISOLATED_REPLY_JPEG",base64.b64encode(page.screenshot(type="jpeg",quality=78)).decode(),flush=True)
        finally:browser.close()
if __name__=="__main__":
    if "--station" in sys.argv:isolated_station()
    else:browser_test()
