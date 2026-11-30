#!/usr/bin/env python3
"""Bounded synthetic model benchmarking, no production conversation access."""
import base64, json, os, re, socket, struct, subprocess, threading, time, urllib.request, zlib
from pathlib import Path
ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
CACHE=ROOT/"vision-models"
BIN=Path("/srv/swrlz/runtime/llama.cpp/build/bin/llama-server")
MODEL=CACHE/"Qwen3VL-4B-Instruct-Q4_K_M.gguf"
PROJECTOR=CACHE/"mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf"
GIB=1024**3
PROFILES=[(2,2,128,64),(4,8,512,256),(6,8,512,256),(8,8,512,256)]
def receipt(label,data):
    print("SWRLZ_PERF_"+label,json.dumps(data,separators=(",",":")),flush=True)
def memory():
    return int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
def swap():
    v=dict(x.split() for x in Path("/proc/vmstat").read_text().splitlines())
    return [int(v[k])*os.sysconf("SC_PAGE_SIZE") for k in ("pswpin","pswpout")]
def req(port,path,body=None,timeout=5):
    r=urllib.request.Request(f"http://127.0.0.1:{port}"+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=timeout) as response:return json.load(response)
def coder_settings():
    props=req(16947,"/props")
    settings=props.get("default_generation_settings") or {}
    allowed={"--threads","-t","--threads-batch","-tb","--ctx-size","-c","--batch-size","-b","--ubatch-size","-ub","--parallel","-np","--n-gpu-layers","-ngl","--gpu-layers"}
    rows=[]
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():continue
        try:
            a=(p/"cmdline").read_bytes().decode().split("\0")
            if not a or Path(a[0]).name!="llama-server" or not ("16947" in a or "--port=16947" in a):continue
            flags={}
            for i,x in enumerate(a):
                k,sep,v=x.partition("=")
                if k in allowed:
                    val=v if sep else (a[i+1] if i+1<len(a) else "")
                    if re.fullmatch(r"-?\d+",val):flags[k]=int(val)
            status=(p/"status").read_text().splitlines()
            affinity=next((x.split(":",1)[1].strip() for x in status if x.startswith("Cpus_allowed_list:")),None)
            rows.append({"flags":flags,"cpuAffinity":affinity})
        except (OSError,UnicodeError):continue
    receipt("CODER_CONFIG",{"settings":{k:settings[k] for k in ("n_ctx","n_batch","n_ubatch","n_threads","n_threads_batch") if k in settings},"processes":rows,"slots":props.get("total_slots")})
def image(rgb,n=224):
    def chunk(tag,b):return struct.pack(">I",len(b))+tag+b+struct.pack(">I",zlib.crc32(tag+b)&0xffffffff)
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,2,0,0,0))+chunk(b"IDAT",zlib.compress((b"\0"+bytes(rgb)*n)*n))+chunk(b"IEND",b"")
    return {"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode(png).decode()}}
def question():
    return [{"role":"user","content":[{"type":"text","text":"Name the dominant color of image one and image two, in order. Reply with just the two color names."},image((255,0,0)),image((0,0,255))]}]
def stream(port,model,messages,max_tokens=24):
    body={"model":model,"messages":messages,"max_tokens":max_tokens,"temperature":0,"stream":True,"stream_options":{"include_usage":True},"cache_prompt":False}
    request=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    start=time.monotonic();first=None;answer="";timings={};usage={}
    with urllib.request.urlopen(request,timeout=100) as r:
        for line in r:
            if time.monotonic()-start>110:raise TimeoutError("inference deadline")
            if not line.startswith(b"data:"):continue
            raw=line[5:].strip()
            if raw==b"[DONE]":break
            obj=json.loads(raw)
            if isinstance(obj.get("timings"),dict):timings=obj["timings"]
            if isinstance(obj.get("usage"),dict):usage=obj["usage"]
            delta=(obj.get("choices") or [{}])[0].get("delta",{}).get("content")
            if delta:
                if first is None:first=time.monotonic()-start
                answer+=delta
    if first is None:raise RuntimeError("empty output")
    return answer,{"firstTokenS":round(first,3),"totalS":round(time.monotonic()-start,3),"completionTokens":usage.get("completion_tokens",timings.get("predicted_n")),"prefillMs":timings.get("prompt_ms"),"decodeMs":timings.get("predicted_ms"),"tokensPerSecond":timings.get("predicted_per_second")}
def colors(answer):return [x for x in re.findall("[a-z]+",answer.lower()) if x in ("red","blue")]==["red","blue"]
def stop(p):
    if p.poll() is None:
        p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
def trial(profile):
    if memory()<7*GIB:raise RuntimeError("insufficient memory before benchmark")
    threads,bthreads,batch,ubatch=profile
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    args=[str(BIN),"-m",str(MODEL),"--mmproj",str(PROJECTOR),"--host","127.0.0.1","--port",str(port),"--ctx-size","8192","--parallel","1","--threads",str(threads),"--threads-batch",str(bthreads),"--batch-size",str(batch),"--ubatch-size",str(ubatch),"--n-gpu-layers","0","--no-mmproj-offload","--alias","swrlz-vision-bench"]
    begin=time.monotonic();sw=swap();done=threading.Event();minmem=[memory()];guard=[False]
    p=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def watch():
        while not done.wait(.25):
            m=memory();minmem[0]=min(minmem[0],m)
            if m<3*GIB:
                guard[0]=True
                if p.poll() is None:p.terminate()
                return
    watcher=threading.Thread(target=watch,daemon=True);watcher.start()
    try:
        for _ in range(100):
            if p.poll() is not None:raise RuntimeError("candidate stopped")
            try:
                if req(port,"/health",timeout=1).get("status")=="ok":break
            except OSError:pass
            time.sleep(.4)
        else:raise TimeoutError("startup")
        load=time.monotonic()-begin
        assert req(port,"/props").get("modalities",{}).get("vision") is True
        answer,cold=stream(port,"swrlz-vision-bench",question())
        assert colors(answer),"cold accuracy"
        # Swap image order so the warm test cannot simply repeat the previous answer.
        q=question();q[0]["content"][1:]=q[0]["content"][1:][::-1]
        answer,warm=stream(port,"swrlz-vision-bench",q)
        assert colors(" ".join(reversed(re.findall("[a-z]+",answer.lower())))),"warm accuracy"
        assert req(16947,"/health").get("status")=="ok"
        delta=[a-b for a,b in zip(swap(),sw)]
        rss=next((int(x.split()[1])*1024 for x in Path(f"/proc/{p.pid}/status").read_text().splitlines() if x.startswith("VmRSS:")),None)
        result={"profile":profile,"startupS":round(load,3),"cold":cold,"warm":warm,"minAvailableGiB":round(minmem[0]/GIB,3),"rssGiB":round(rss/GIB,3) if rss else None,"swapInMiB":round(delta[0]/1024**2,3),"swapOutMiB":round(delta[1]/1024**2,3),"safe":not guard[0] and minmem[0]>=3*GIB and delta[1]<64*1024**2}
        receipt("PROFILE",result);return result
    finally:
        done.set();watcher.join(timeout=2);stop(p)
def main():
    assert os.geteuid()!=0 and MODEL.is_file() and PROJECTOR.is_file()
    assert req(16947,"/health").get("status")=="ok"
    coder_settings()
    results=[]
    for profile in PROFILES:
        try:results.append(trial(profile))
        except Exception as exc:receipt("TRIAL_FAILED",{"profile":profile,"error":type(exc).__name__})
        if memory()<7*GIB:break
    valid=[r for r in results if r["safe"]]
    assert valid,"no safe benchmark profile"
    best=min(valid,key=lambda r:r["warm"]["totalS"])
    receipt("WINNER",best)
    # The receipt contains only synthetic benchmark numbers. No service modifications.
    receipt("BENCH_OK",{"tested":len(results),"safe":len(valid)})

def resident_resolution():
    """Compare the same synthetic scene at each size using the actual resident.
    Never read conversation data or overwrite user generation telemetry."""
    import sys
    sys.path.insert(0,str(ROOT))
    import swrlz_vision_runtime as rt
    assert os.geteuid()!=0 and rt.resident_pid() is not None
    def scene(height):
        width=round(height*9/16)
        def chunk(tag,b):return struct.pack(">I",len(b))+tag+b+struct.pack(">I",zlib.crc32(tag+b)&0xffffffff)
        half=width//2
        top=b"\0"+bytes((230,20,20))*half+bytes((20,180,20))*(width-half)
        bottom=b"\0"+bytes((250,220,20))*half+bytes((20,20,230))*(width-half)
        raw=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(top*(height//2)+bottom*(height-height//2)))+chunk(b"IEND",b"")
        return {"type":"image_url","image_url":{"url":"data:image/png;base64,"+base64.b64encode(raw).decode()}}
    results=[]
    for height in (768,1600):
        fd=rt.cpu_take("vision-benchmark")
        if fd is None:raise RuntimeError("Shared inference slot busy; benchmark deferred")
        lease_fd=None;safe=False
        try:
            lease_fd=rt.lease()
            assert lease_fd is not None and rt.resident_pid() is not None
            assert memory()>=4*GIB
            rt.erase(rt.PORT)
            body={"model":rt.MODEL_ID,"messages":[{"role":"user","content":[{"type":"text","text":"Name the top-left and bottom-right colors, in that order. Reply only with the two color names."},scene(height)]}],"temperature":0,"max_tokens":24,"stream":True,"stream_options":{"include_usage":True},"cache_prompt":False}
            request=urllib.request.Request(f"http://127.0.0.1:{rt.PORT}/v1/chat/completions",data=json.dumps(body).encode(),headers=rt.headers())
            start=time.monotonic();first=None;answer="";timings={};usage={};sw=swap()
            with urllib.request.urlopen(request,timeout=175) as response:
                for line in response:
                    if memory()<3*GIB:raise RuntimeError("Memory guard")
                    if not line.startswith(b"data:"):continue
                    raw=line[5:].strip()
                    if raw==b"[DONE]":break
                    obj=json.loads(raw)
                    if isinstance(obj.get("timings"),dict):timings=obj["timings"]
                    if isinstance(obj.get("usage"),dict):usage=obj["usage"]
                    part=(obj.get("choices") or [{}])[0].get("delta",{}).get("content")
                    if part:
                        if first is None:first=time.monotonic()-start
                        answer+=part
            assert first is not None and colors(answer),"Synthetic visual accuracy failed"
            stats={"height":height,"width":round(height*9/16),"firstTokenS":round(first,3),"totalS":round(time.monotonic()-start,3),"prefillMs":timings.get("prompt_ms"),"decodeMs":timings.get("predicted_ms"),"completionTokens":usage.get("completion_tokens",timings.get("predicted_n")),"tokensPerSecond":timings.get("predicted_per_second"),"swapOutMiB":round((swap()[1]-sw[1])/1024**2,3),"correct":True}
            assert stats["swapOutMiB"]<64 and rt.resident_pid() is not None
            results.append(stats);receipt("PROFILE",stats);safe=True
        finally:
            try:
                if lease_fd is not None:
                    try:rt.erase(rt.PORT)
                    except Exception:rt.BAD_FILE.touch(mode=0o600,exist_ok=True);raise
            finally:rt.release(lease_fd);rt.cpu_release(fd)
        assert safe
    receipt("WINNER",min(results,key=lambda v:v["firstTokenS"]))
    receipt("BENCH_OK",{"tested":len(results),"mode":"resident_resolution","speedupFirstToken":round(results[1]["firstTokenS"]/max(.001,results[0]["firstTokenS"]),2)})
if __name__=="__main__":resident_resolution()

