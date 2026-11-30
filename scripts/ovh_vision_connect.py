#!/usr/bin/env python3
"""Guarded Station + UI vision integration. Restore both on failed checks."""
import ast, base64, hashlib, importlib.util, json, os, re, subprocess, time, urllib.error, urllib.request
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ovh_wheely_deploy as wheel

ROOT=wheel.ROOT
STATION=ROOT/"station.py"
RUNTIME=ROOT/"swrlz_vision_runtime.py"
SOURCE=wheel.SOURCE
PYTHON="/srv/swrlz/chat-venv/bin/python"
ORIGIN="https://swrlz-chat.duckdns.org:8443"
def once(s,old,new):
    if s.count(old)!=1:raise RuntimeError("Station source drift: "+old[:80])
    return s.replace(old,new,1)
def patch(s):
    if "SW_VISION_INGRESS_V1" in s:raise RuntimeError("Vision integration already installed; use explicit update path")
    # Scope anchors to the existing Station send handler, not unrelated endpoints.
    nodes=[n for n in ast.parse(s).body if isinstance(n,ast.AsyncFunctionDef) and n.name=="send" and any(isinstance(x,ast.Constant) and x.value=="/api/lalm_station/send" for d in n.decorator_list for x in ast.walk(d))]
    assert len(nodes)==1 and nodes[0].col_offset==0
    lines=s.splitlines(keepends=True)
    start=sum(map(len,lines[:nodes[0].lineno-1]))
    end=sum(map(len,lines[:nodes[0].end_lineno]))
    send=s[start:end]
    send=once(send,'    body=await request.json()', '''    # SW_VISION_INGRESS_V1: bounded body, then existing Station validation.
    from swrlz_vision_runtime import MAX_BODY
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>MAX_BODY:raise HTTPException(413,"Request too large")
        raw.extend(chunk)
    try:body=__import__("json").loads(raw)
    except (ValueError,UnicodeError):raise HTTPException(400,"Invalid JSON")
    if not isinstance(body,dict):raise HTTPException(400,"Invalid request")
    del raw''')
    send=once(send,'    model_id=body.get("modelId","auto")', '''    vision_images=None
    if "visionImages" in body:
        from swrlz_vision_runtime import validate,ready
        _,vision_user=_account_session(request)
        if not str((vision_user or {}).get("id") or "").startswith("google:"):raise HTTPException(401,"Sign in to analyze images")
        if request.headers.get("origin")!="https://swrlz-chat.duckdns.org:8443":raise HTTPException(403,"Invalid vision request origin")
        if not ready():raise HTTPException(503,"Local vision unavailable")
        if not isinstance(body.get("prompt"),str) or len(body["prompt"])>8000:raise HTTPException(400,"Image question is invalid or too long")
        try:vision_images=validate(body.pop("visionImages"))
        except ValueError as exc:raise HTTPException(400,str(exc))
    model_id="qwen3-vl-4b" if vision_images else body.get("modelId","auto")''')
    send=once(send,'    if route is None or (not route.available','    if not vision_images and (route is None or (not route.available')
    send=once(send,'github_report_explain_v236.is_report_request(prompt))):','github_report_explain_v236.is_report_request(prompt)))):')
    send=once(send,'if google_owner.startswith("google:") and project_thread_memory.relevant(prompt)','if not vision_images and google_owner.startswith("google:") and project_thread_memory.relevant(prompt)')
    send=once(send,'**({"contentTag":content_tag} if content_tag else {})}})', '**({"contentTag":content_tag} if content_tag else {}),**({"imageAttachments":[x["name"] for x in vision_images],"visionModel":"qwen3-vl-4b"} if vision_images else {})}})')
    marker='    # Use only the Google session independently verified by Station; never'
    send=once(send,marker,'''    if vision_images:
        # Native Station turn already committed. Bypass text retrieval, GitHub
        # actions and text-model dispatch; only the vision worker receives pixels.
        payload["visionImages"]=vision_images
        with _lock:
            s["activeGeneration"]["selectedModelId"]="qwen3-vl-4b"
        _pool.submit(_run,key,rid,model_id,payload,str(body.get("assistantMessageId") or uuid.uuid4().hex))
        response=JSONResponse({"ok":True,"contract":CONTRACT,"requestId":rid,"modelId":"qwen3-vl-4b"},status_code=202)
        response.set_cookie("swrlz_hf_sid",key,httponly=True,samesite="lax",secure=request.url.scheme=="https",max_age=86400,path="/")
        return response
'''+marker)
    s=s[:start]+send+s[end:]
    s=once(s,'        if payload.get("verifiedWorkAnswer"):\n            event_source=iter(','''        if payload.get("visionImages"):
            from swrlz_vision_runtime import events
            event_source=events(payload["prompt"],payload.pop("visionImages"),payload.get("history") or [])
        elif payload.get("verifiedWorkAnswer"):
            event_source=iter(''')
    ast.parse(s);return s
def restart():
    subprocess.run(["/usr/bin/sudo","-n","/usr/bin/systemctl","restart",wheel.UNIT],check=True,timeout=45)
def api(path,body=None):
    req=urllib.request.Request("http://127.0.0.1:8766"+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json","Origin":ORIGIN})
    try:
        with urllib.request.urlopen(req,timeout=8) as r:return r.status
    except urllib.error.HTTPError as e:return e.code
def ready():
    for _ in range(20):
        try:
            if api("/api/account/me")==401:return
        except OSError:pass
        time.sleep(1)
    raise RuntimeError("Station did not recover")
def main():
    assert os.geteuid()!=0 and STATION.is_file() and not STATION.is_symlink()
    original=STATION.read_bytes();ui_original=wheel.UI.read_bytes()
    assert not RUNTIME.exists() and not RUNTIME.is_symlink()
    candidate=patch(original.decode()).encode()
    runtime=(SOURCE/"ovh_vision_runtime.py").read_bytes();ast.parse(runtime)
    # Preflight the exact live UI patch before changing the Station service.
    wheel.patch(ui_original.decode())
    # Verify actual image events and authentication before promoting UI.
    backup=STATION.with_name("station.py.pre-vision-"+str(time.time_ns())+".bak")
    with backup.open("xb") as f:f.write(original)
    os.chmod(backup,0o600)
    try:
        fd=os.open(RUNTIME,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:f.write(runtime)
        # Test the exact runtime module with actual image inference, not a mock.
        subprocess.run([PYTHON,"-c",'''import sys,re
sys.path.insert(0,''' + repr(str(SOURCE)) + ''')
from ovh_vision_stage import image
sys.path.insert(0,''' + repr(str(ROOT)) + ''')
from swrlz_vision_runtime import validate,events
items=validate([{"name":"one.png","data":image((255,0,0))["image_url"]["url"]},{"name":"two.png","data":image((0,0,255))["image_url"]["url"]}])
result=list(events("Name the dominant color in image 1 then image 2. Reply only with the two color names.",items))
assert any(x["type"]=="COMPLETE" for x in result),result
text="".join(x.get("text","") for x in result)
assert [x for x in re.findall("[a-z]+",text.lower()) if x in ("red","blue")]==["red","blue"],"Vision result wrong"
print("SWRLZ_VISION_RUNTIME_INFERENCE_OK",flush=True)'''],check=True,timeout=120,cwd=ROOT)
        wheel.atomic(STATION,candidate)
        subprocess.run([PYTHON,"-m","py_compile",str(STATION),str(RUNTIME)],check=True,timeout=15)
        restart();ready()
        # Real guest request cannot access vision or mutate the authenticated store.
        guest_status=api("/api/lalm_station/send",{"requestId":"vision-guest-negative","threadId":"vision-guest-negative","prompt":"test","visionImages":[]})
        print("SWRLZ_VISION_GUEST_STATUS",guest_status,flush=True)
        assert guest_status==401
        print("SWRLZ_VISION_GUEST_REJECTION_OK",flush=True)
        wheel.main()
        print("SWRLZ_VISION_CONNECT_OK",flush=True)
    except BaseException:
        wheel.atomic(STATION,original);wheel.atomic(wheel.UI,ui_original)
        RUNTIME.unlink(missing_ok=True);restart();ready()
        print("SWRLZ_VISION_CONNECT_ROLLBACK",flush=True);raise
if __name__=="__main__":main()
