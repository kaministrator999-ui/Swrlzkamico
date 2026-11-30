#!/usr/bin/env python3
"""Guarded shared CPU scheduler deployment on the resident vision release."""
import ast, concurrent.futures, json, os, re, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import ovh_vision_connect as conn
import ovh_wheely_deploy as wheel
import ovh_vision_benchmark as bench
ROOT=wheel.ROOT;RUNTIME=ROOT/"swrlz_vision_runtime.py";STATION=ROOT/"station.py";APP=ROOT/"ovh_chat.py"
def receipt(k,v=None):print("SWRLZ_SCHED_"+k+(" "+json.dumps(v,separators=(",",":")) if v is not None else ""),flush=True)
def main():
    assert os.geteuid()!=0 and all(p.is_file() and not p.is_symlink() for p in (RUNTIME,STATION,APP))
    assert "SW_VISION_RESIDENT_V1" in APP.read_text()
    original={p:p.read_bytes() for p in (RUNTIME,STATION)}
    runtime=(wheel.SOURCE/"ovh_vision_runtime.py").read_text()
    station=original[STATION].decode()
    anchor="        event_source=measured_events(event_source)\n"
    replacement='        event_source=measured_events(event_source,coordinate=(model_id!="qwen3-vl-4b" and not any(payload.get(k) for k in ("verifiedWorkAnswer","verifiedPrivateAnswer","suppliedGitHubReportExplanation","githubDirectTestTxt","githubChatFileAction"))))\n'
    if station.count(anchor)==1:station=station.replace(anchor,replacement,1)
    else:assert station.count(replacement)==1
    for source in (runtime,station):ast.parse(source)
    for p,data in original.items():
        backup=p.with_name(p.name+".before-scheduler-"+str(time.time_ns())+".bak")
        with backup.open("xb") as f:f.write(data)
        os.chmod(backup,0o600)
    try:
        wheel.atomic(RUNTIME,runtime.encode());wheel.atomic(STATION,station.encode())
        conn.restart();conn.ready()
        sys.path.insert(0,str(ROOT))
        import swrlz_vision_runtime as rt
        for _ in range(90):
            if rt.resident_pid() is not None:break
            time.sleep(1)
        else:raise RuntimeError("resident prewarm unavailable")
        pid=rt.resident_pid()
        # Cancel after the admission event, before the source is consumed.
        for kind in ("text","vision"):
            held=rt.cpu_take("text");assert held is not None
            if kind=="text":
                def untouched():
                    raise AssertionError("cancelled source was consumed")
                    yield {}
                gen=rt.measured_events(untouched())
            else:gen=rt.events("synthetic cancellation",[])
            try:assert next(gen).get("phase")=="INFERENCE_QUEUED"
            finally:rt.cpu_release(held)
            assert next(gen).get("phase")=="INFERENCE_ADMITTED"
            gen.close()
            fd=rt.cpu_take("text");assert fd is not None
            rt.cpu_release(fd)
        receipt("CANCEL_RELEASE_OK")
        coder=bench.req(16947,"/v1/models")["data"][0]["id"]
        question=[{"role":"user","content":"Reply with exactly the word OK."}]
        started=threading.Event();begin=time.monotonic();sw=bench.swap()
        def vision():
            items=rt.validate([{"name":name,"data":bench.image(rgb)["image_url"]["url"]} for name,rgb in [("red.png",(255,0,0)),("blue.png",(0,0,255))]])
            ev=[]
            for e in rt.events("Name the dominant color in image 1 then image 2. Reply only with the two color names.",items):
                ev.append(e)
                if e.get("phase")=="VISION_ANALYZING":started.set()
            assert any(e["type"]=="COMPLETE" for e in ev)
            assert bench.colors("".join(e.get("text","") for e in ev))
            return next(e["telemetry"] for e in ev if e["type"]=="GENERATION_TELEMETRY")
        def text():
            assert started.wait(25)
            report={}
            def source():
                answer,stats=bench.stream(16947,coder,question,max_tokens=12)
                assert re.search(r"\bok\b",answer,re.I)
                report.update(stats)
                yield {"type":"GENERATION_TELEMETRY","telemetry":{"completionTokens":stats["completionTokens"],"tokensPerSecond":stats["tokensPerSecond"],"prefillMs":stats["prefillMs"],"decodeMs":stats["decodeMs"]}}
                yield {"type":"DELTA","text":answer}
                yield {"type":"COMPLETE"}
            ev=list(rt.measured_events(source(),coordinate=True))
            assert any(e.get("phase")=="INFERENCE_QUEUED" for e in ev)
            assert any(e.get("phase")=="INFERENCE_ADMITTED" for e in ev)
            assert any(e["type"]=="COMPLETE" for e in ev)
            return report
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            vf=pool.submit(vision);cf=pool.submit(text);vs=vf.result(timeout=100);cs=cf.result(timeout=100)
        duration=time.monotonic()-begin
        vm=json.loads((bench.CACHE/".last-vision-perf.json").read_text())
        tm=json.loads((bench.CACHE/".last-text-perf.json").read_text())
        assert vm["resident"] and tm["queueMs"]>0
        assert duration<35 and cs["totalS"]<10,(duration,cs)
        assert rt.resident_pid()==pid
        delta=[a-b for a,b in zip(bench.swap(),sw)]
        assert bench.memory()>=3*bench.GIB and delta[1]<64*1024**2
        receipt("SERIALIZED",{"combinedWallS":round(duration,3),"vision":vs,"coder":cs,"coderQueueMs":tm["queueMs"],"swapInMiB":round(delta[0]/1024**2,3),"swapOutMiB":round(delta[1]/1024**2,3),"availableGiB":round(bench.memory()/bench.GIB,3)})
        assert conn.api("/api/lalm_station/send",{"requestId":"scheduler-guest-negative","threadId":"scheduler-guest-negative","prompt":"test","visionImages":[]})==401
        subprocess.run([wheel.BROWSER,"-I",str(wheel.SOURCE/"qa_vision_isolated.py")],check=True,timeout=205)
        assert rt.resident_pid()==pid and bench.req(16947,"/health").get("status")=="ok"
        receipt("DEPLOY_OK")
    except BaseException:
        for p,data in original.items():wheel.atomic(p,data)
        conn.restart();conn.ready();receipt("ROLLBACK");raise
if __name__=="__main__":main()
