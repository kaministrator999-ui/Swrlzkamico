#!/usr/bin/env python3
"""Stage and verify a private vision candidate; never restart the resident coder."""
import base64, hashlib, json, os, re, shutil, socket, struct, subprocess, tempfile, time, urllib.request, zlib
from pathlib import Path

REPO="https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF/resolve/bdc46888d3da9c4578c765ca9eb9f5a385a64e6c/"
FILES={
 "Qwen3VL-4B-Instruct-Q4_K_M.gguf":"66358cb18bb6b3b1b6675aa412c7a88ef01d228f481184d13668e5201c730a0a",
 "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf":"30ba2c7dd3127a4561b6cba9d13d0f711c91bdb38742e2f56d73c8cb596bd06d",
}
CACHE=Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
BIN=Path("/srv/swrlz/runtime/llama.cpp/build/bin/llama-server")
GIB=1024**3
def available():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):return int(line.split()[1])*1024
    raise RuntimeError("Memory measurement unavailable")
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(8*1024**2),b""):h.update(b)
    return h.hexdigest()
def get(name,sha):
    dest=CACHE/name
    if dest.is_symlink():raise RuntimeError("Unexpected model symlink")
    if dest.is_file() and digest(dest)==sha:return dest
    # Download to a private temporary file, verify publisher hash, then promote.
    with tempfile.NamedTemporaryFile(prefix=".vision-",dir=CACHE,delete=False) as f:
        tmp=Path(f.name)
    try:
        subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https","--connect-timeout","12","--max-time","125","--max-filesize","3500000000","--output",str(tmp),REPO+name],check=True,timeout=135)
        if digest(tmp)!=sha:raise RuntimeError("Model SHA256 mismatch: "+name)
        os.replace(tmp,dest)
        print("SWRLZ_VISION_WEIGHT_VERIFIED",name,dest.stat().st_size,flush=True)
    finally:tmp.unlink(missing_ok=True)
    return dest
def request(port,path,payload=None,timeout=5):
    raw=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,data=raw,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
def image(rgb):
    def chunk(tag,b):return struct.pack(">I",len(b))+tag+b+struct.pack(">I",zlib.crc32(tag+b)&0xffffffff)
    n=96
    raw=b"".join(b"\0"+bytes(rgb)*n for _ in range(n))
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
    return {"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode(png).decode()}}
def payload():
    return {"model":"swrlz-vision-candidate","messages":[{"role":"user","content":[{"type":"text","text":"Name the dominant color of the first image and then the second image. Reply only with the two color names in order."},image((255,0,0)),image((0,0,255))]}],"temperature":0,"max_tokens":24,"stream":False}
def main():
    assert os.geteuid()!=0 and BIN.is_file()
    if available()<8*GIB:raise RuntimeError("Not enough free RAM to test a second model safely")
    assert request(16947,"/health").get("status")=="ok"
    if CACHE.is_symlink():raise RuntimeError("Unexpected cache symlink")
    CACHE.mkdir(mode=0o700,exist_ok=True)
    if shutil.disk_usage(CACHE).free<6*GIB:raise RuntimeError("Insufficient staging storage")
    helptext=subprocess.check_output([str(BIN),"--help"],stderr=subprocess.STDOUT,text=True,timeout=15)
    assert "--mmproj" in helptext, "Resident llama.cpp build lacks projector support"
    model,projector=[get(name,sha) for name,sha in FILES.items()]
    if available()<8*GIB:raise RuntimeError("Not enough RAM after download")
    # Use a temporary free loopback port, a single slot, and two CPU threads.
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    command=[str(BIN),"-m",str(model),"--mmproj",str(projector),"--host","127.0.0.1","--port",str(port),"--ctx-size","4096","--parallel","1","--threads","2","--batch-size","128","--ubatch-size","64","--n-gpu-layers","0","--no-mmproj-offload","--alias","swrlz-vision-candidate"]
    with tempfile.TemporaryFile() as log:
        p=subprocess.Popen(command,stdout=log,stderr=log)
        try:
            deadline=time.monotonic()+40
            while time.monotonic()<deadline:
                if p.poll() is not None:raise RuntimeError("Vision candidate exited during startup")
                if available()<3*GIB:raise RuntimeError("Vision candidate exceeded safe RAM headroom")
                try:
                    if request(port,"/health",timeout=2).get("status")=="ok":break
                except OSError:pass
                time.sleep(1)
            else:raise RuntimeError("Vision candidate startup timed out")
            props=request(port,"/props")
            assert props.get("modalities",{}).get("vision") is True, "Projector not active"
            print("SWRLZ_VISION_CANDIDATE_MODALITY_OK",flush=True)
            answer=request(port,"/v1/chat/completions",payload(),timeout=70)["choices"][0]["message"]["content"]
            colors=re.findall(r"\b(?:red|blue)\b",answer.lower())
            assert colors==["red","blue"],"Multi-image color acceptance failed"
            print("SWRLZ_VISION_TWO_IMAGE_INFERENCE_OK",flush=True)
        finally:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
    assert request(16947,"/health").get("status")=="ok"
    print("SWRLZ_VISION_CODER_PRESERVED",flush=True)
    print("SWRLZ_VISION_STAGE_OK",flush=True)
def inspect_station_contract():
    # Inspect source structure only, never account records or process environment.
    import ast
    root=CACHE.parent
    for name in ("station.py","ovh_chat.py"):
        p=root/name
        if not p.is_file():continue
        source=p.read_text()
        mod=ast.parse(source)
        print("SWRLZ_VISION_ROUTE_SOURCE",name,hashlib.sha256(source.encode()).hexdigest(),flush=True)
        for node in ast.walk(mod):
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            routes=[x.value for d in node.decorator_list for x in ast.walk(d) if isinstance(x,ast.Constant) and isinstance(x.value,str) and x.value.startswith("/api/")]
            if any(r in ("/api/lalm_station/send","/api/account/me","/api/lalm_station/sync") for r in routes):
                print("SWRLZ_VISION_ROUTE_CONTRACT",name,node.name,json.dumps(routes),flush=True)
                if "/api/lalm_station/send" in routes:
                    print("SWRLZ_VISION_SEND_SOURCE_BEGIN",flush=True)
                    print(ast.get_source_segment(source,node)[15000:],flush=True)
                    # Identify exact background-generation dispatch and lifecycle helpers.
                    names={n.id for n in ast.walk(node) if isinstance(n,ast.Name)}
                    for fn in mod.body:
                        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) or fn.name==node.name:continue
                        if fn.name in names and any(k in fn.name.lower() for k in ("generat","worker","run","queue","start","event","commit")):
                            print("SWRLZ_VISION_WORKER_SOURCE_BEGIN",fn.name,flush=True)
                            print(ast.get_source_segment(source,fn)[:24000],flush=True)
                            print("SWRLZ_VISION_WORKER_SOURCE_END",fn.name,flush=True)
                    print("SWRLZ_VISION_SEND_SOURCE_END",flush=True)
                else:
                    calls=sorted({ast.unparse(x.func) for x in ast.walk(node) if isinstance(x,ast.Call)})
                    print("SWRLZ_VISION_AUTH_CALLS",node.name,json.dumps(calls)[:2500],flush=True)
            if node.name in ("_require_vision_account","_require_account","_account_user","_require_user"):
                print("SWRLZ_VISION_AUTH_HELPER",name,node.name,ast.unparse(node.args),flush=True)
    user=subprocess.check_output(["systemctl","show","swrlz-chat-preview.service","-p","User","--value"],text=True,timeout=10).strip()
    import pwd,importlib.util
    uid=pwd.getpwnam(user).pw_uid if user else 0
    print("SWRLZ_VISION_RUNTIME_CACHE_ACCESS",uid==CACHE.stat().st_uid,"runtime_uid",uid,"cache_uid",CACHE.stat().st_uid,"pillow",bool(importlib.util.find_spec("PIL")),flush=True)
if __name__=="__main__":
    inspect_station_contract()
    main()

