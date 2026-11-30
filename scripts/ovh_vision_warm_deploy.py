#!/usr/bin/env python3
"""Deploy benchmark-selected resident vision; preserve coder, auth and rollback."""
import ast, concurrent.futures, importlib.util, json, os, re, socket, subprocess, sys, threading, time, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ovh_vision_connect as conn
import ovh_wheely_deploy as wheel
import ovh_vision_benchmark as bench
ROOT=wheel.ROOT
RUNTIME=ROOT/"swrlz_vision_runtime.py"
APP=ROOT/"ovh_chat.py"
STATION=ROOT/"station.py"
PYTHON=conn.PYTHON
MARK="# SW_VISION_RESIDENT_V1"
def receipt(k,v=None):print("SWRLZ_WARM_"+k+(" "+json.dumps(v,separators=(",",":")) if v is not None else ""),flush=True)
def main():
    assert os.geteuid()!=0
    paths=(RUNTIME,APP,STATION)
    assert all(p.is_file() and not p.is_symlink() for p in paths)
    original={p:p.read_bytes() for p in paths}
    assert MARK not in original[APP].decode()
    runtime=(wheel.SOURCE/"ovh_vision_runtime.py").read_text()
    assert '"--threads","8","--threads-batch","8","--batch-size","512","--ubatch-size","256"' in runtime
    app=original[APP].decode()+'''
# SW_VISION_RESIDENT_V1 — attach to the serving application's existing lifespan.
from contextlib import asynccontextmanager as _sw_asynccontextmanager
from swrlz_vision_runtime import start_resident as _sw_vision_start, shutdown_resident as _sw_vision_stop
_sw_original_lifespan=app.router.lifespan_context
@_sw_asynccontextmanager
async def _sw_resident_lifespan(application):
    async with _sw_original_lifespan(application) as state:
        _sw_vision_start()
        try:yield state
        finally:_sw_vision_stop()
app.router.lifespan_context=_sw_resident_lifespan
'''
    station=original[STATION].decode()
    node=next(n for n in ast.parse(station).body if isinstance(n,ast.FunctionDef) and n.name=="_run")
    lines=station.splitlines(keepends=True);a=sum(map(len,lines[:node.lineno-1]));b=sum(map(len,lines[:node.end_lineno]))
    worker=station[a:b];anchor='        for event in event_source:\n'
    assert worker.count(anchor)==1
    worker=worker.replace(anchor,'        from swrlz_vision_runtime import measured_events\n        event_source=measured_events(event_source)\n'+anchor,1)
    station=station[:a]+worker+station[b:]
    # Station is the canonical request module. Start the manager on actual
    # service import as well as the parent lifespan; never during deploy/QA imports.
    service_hook="""
# SW_VISION_SERVICE_START_V1
from pathlib import Path as _sw_service_path
from swrlz_vision_runtime import start_resident as _sw_service_vision_start
if "swrlz-chat-preview.service" in _sw_service_path("/proc/self/cgroup").read_text():
    _sw_service_vision_start()
"""
    station+=service_hook
    candidate={RUNTIME:runtime,APP:app,STATION:station}
    for s in candidate.values():ast.parse(s)
    assert bench.req(16947,"/health").get("status")=="ok"
    coder=bench.req(16947,"/v1/models")["data"][0]["id"]
    question=[{"role":"user","content":"Reply with exactly the word OK."}]
    answer,baseline=bench.stream(16947,coder,question,max_tokens=12)
    assert re.search(r"\bok\b",answer,re.I)
    receipt("CODER_BASELINE",baseline)
    mainpid=int(subprocess.check_output(["systemctl","show",wheel.UNIT,"-p","MainPID","--value"],text=True,timeout=5).strip())
    cmd=Path(f"/proc/{mainpid}/cmdline").read_bytes().decode().split("\0")
    receipt("SERVICE_ENTRY",{"entrypoint":next((x for x in cmd if x in ("station:app","ovh_chat:app")), "other"),"stationServiceCgroup":"swrlz-chat-preview.service" in Path(f"/proc/{mainpid}/cgroup").read_text(),"bootState":subprocess.run(["systemctl","is-enabled",wheel.UNIT],capture_output=True,text=True,timeout=5).stdout.strip()[:40]})
    # Prove the exact new process flags and cache-erasure API before restarting.
    spec=importlib.util.spec_from_file_location("vision_preflight",wheel.SOURCE/"ovh_vision_runtime.py")
    rt0=importlib.util.module_from_spec(spec);spec.loader.exec_module(rt0)
    rt0.CACHE=bench.CACHE;rt0.MODEL=bench.MODEL;rt0.PROJECTOR=bench.PROJECTOR;rt0.BIN=bench.BIN
    with socket.socket() as sock:sock.bind(("127.0.0.1",0));candidate_port=sock.getsockname()[1]
    candidate_proc=None
    try:
        candidate_proc=rt0.new_model(candidate_port)
        receipt("PREFLIGHT_MODEL",{"ready":True,"vision":True})
        rt0.prewarm(candidate_port)
        # A local caller without the key must not access the inference API.
        probe=urllib.request.Request(f"http://127.0.0.1:{candidate_port}/v1/chat/completions",data=b"{}",headers={"Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(probe,timeout=5):raise RuntimeError("VISION_UNAUTHENTICATED_ACCESS")
        except urllib.error.HTTPError as e:assert e.code in (401,403)
        # A valid caller cannot persist even synthetic slot data in the erase-only directory.
        try:
            result=rt0.request(candidate_port,"/slots/0?action=save",timeout=8,body={"filename":"synthetic-denied.bin"})
            assert isinstance(result,dict) and "error" in result
        except urllib.error.HTTPError as e:assert e.code>=400
        assert not (bench.CACHE/".erase-only"/"synthetic-denied.bin").exists()
        receipt("PREFLIGHT_CACHE_ERASE",{"passed":True,"unauthenticatedRejected":True,"slotSaveBlocked":True})
    except Exception as exc:
        code=str(exc) if isinstance(exc,RuntimeError) and re.fullmatch(r"VISION_[A-Za-z0-9_]+",str(exc)) else type(exc).__name__
        receipt("PREFLIGHT_FAILED",{"error":code,"httpStatus":getattr(exc,"code",None)})
        raise
    finally:rt0.stop(candidate_proc)
    for p,data in original.items():
        backup=p.with_name(p.name+".before-resident-"+str(time.time_ns())+".bak")
        with backup.open("xb") as f:f.write(data)
        os.chmod(backup,0o600)
    try:
        for p,s in candidate.items():wheel.atomic(p,s.encode())
        subprocess.run([PYTHON,"-m","py_compile",*map(str,paths)],check=True,timeout=15)
        conn.restart();conn.ready()
        # Wait for the live service (not a detached deployment process) to prewarm.
        sys.path.insert(0,str(ROOT))
        import swrlz_vision_runtime as rt
        for _ in range(75):
            if rt.resident_pid() is not None:break
            time.sleep(1)
        else:
            diag=rt.DIAG_FILE
            receipt("PREWARM_DIAGNOSTIC",json.loads(diag.read_text()) if diag.is_file() else {"stage":"manager_not_started"})
            raise RuntimeError("live prewarm did not become ready")
        pid=rt.resident_pid();receipt("RESIDENT_READY",{"rssGiB":round(rt.proc_info(pid)[1]/bench.GIB,3),"availableGiB":round(bench.memory()/bench.GIB,3),"prewarmed":True})
        answer,idle=bench.stream(16947,coder,question,max_tokens=12)
        assert re.search(r"\bok\b",answer,re.I)
        receipt("CODER_WITH_VISION_IDLE",idle)
        # Exercise simultaneous real inference, while observing memory and swap.
        sw=bench.swap();minimum=[bench.memory()];done=threading.Event()
        def monitor():
            while not done.wait(.25):minimum[0]=min(minimum[0],bench.memory())
        monitor_thread=threading.Thread(target=monitor,daemon=True);monitor_thread.start()
        def vision():
            items=rt.validate([{"name":name,"data":bench.image(rgb)["image_url"]["url"]} for name,rgb in [("red.png",(255,0,0)),("blue.png",(0,0,255))]])
            ev=list(rt.events("Name the dominant color in image 1 then image 2. Reply only with the two color names.",items))
            assert any(e["type"]=="COMPLETE" for e in ev)
            assert bench.colors("".join(e.get("text","") for e in ev))
            stats=next(e["telemetry"] for e in ev if e["type"]=="GENERATION_TELEMETRY")
            assert stats["resident"] and rt.resident_pid()==pid
            return stats
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                vf=pool.submit(vision);cf=pool.submit(bench.stream,16947,coder,question,12)
                vs=vf.result(timeout=150);answer,cs=cf.result(timeout=150)
            assert re.search(r"\bok\b",answer,re.I)
        finally:done.set();monitor_thread.join(timeout=2)
        delta=[a-b for a,b in zip(bench.swap(),sw)]
        receipt("CONCURRENT",{"vision":vs,"coder":cs,"minAvailableGiB":round(minimum[0]/bench.GIB,3),"swapInMiB":round(delta[0]/1024**2,3),"swapOutMiB":round(delta[1]/1024**2,3)})
        assert minimum[0]>=3*bench.GIB and delta[1]<64*1024**2
        assert rt.resident_pid()==pid and bench.req(16947,"/health").get("status")=="ok"
        assert conn.api("/api/lalm_station/send",{"requestId":"resident-guest-negative","threadId":"resident-guest-negative","prompt":"test","visionImages":[]})==401
        print("SWRLZ_WARM_GUEST_REJECTION_OK",flush=True)
        subprocess.run([wheel.BROWSER,"-I",str(wheel.SOURCE/"qa_vision_isolated.py")],check=True,timeout=205)
        assert rt.resident_pid()==pid
        receipt("RESIDENT_STILL_READY",{"availableGiB":round(bench.memory()/bench.GIB,3),"rssGiB":round(rt.proc_info(pid)[1]/bench.GIB,3)})
        print("SWRLZ_WARM_DEPLOY_OK",flush=True)
    except BaseException:
        for p,data in original.items():wheel.atomic(p,data)
        conn.restart();conn.ready()
        print("SWRLZ_WARM_ROLLBACK",flush=True);raise
if __name__=="__main__":main()
