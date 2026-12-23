#!/usr/bin/env python3
"""Read-only inspection of boot and metrics authority; never print credentials."""
import json,os,re,subprocess,urllib.request,urllib.error
from pathlib import Path
def run(*args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=10)
    return p.returncode,p.stdout.strip()
def emit(label,value):print("SWRLZ_BOOT_"+label+" "+json.dumps(value,separators=(",",":")),flush=True)
def show(unit,*props):
    rc,out=run("/usr/bin/systemctl","show",unit,*["-p"+x for x in props])
    return dict(x.split("=",1) for x in out.splitlines() if "=" in x)
def status(port,route):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/{route}",timeout=3) as r:return r.status
    except urllib.error.HTTPError as e:return e.code
    except OSError:return None
def memory_inventory():
    """Read-only capacity evidence. Never read process args, env, or user data."""
    from collections import Counter
    allowed={"MemTotal","MemAvailable","AnonPages","Cached","SReclaimable","SwapTotal","SwapFree","Shmem"}
    mem={}
    for row in Path("/proc/meminfo").read_text().splitlines():
        key,_,value=row.partition(":")
        if key in allowed:mem[key]=round(int(value.split()[0])/1024,1)
    emit("MEMORY_HOST",mem)
    # A single sample cannot distinguish a transient browser peak from a
    # sustained native review shortfall. No models, leases or restarts.
    import time
    samples=[mem["MemAvailable"]]
    for _ in range(5):
        time.sleep(2)
        available=next(line for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:"))
        samples.append(round(int(available.split()[1])/1024,1))
    emit("MEMORY_NATIVE_WINDOW",{"samplesMiB":samples,"minMiB":min(samples),"maxMiB":max(samples)})
    units=("swrlz-inference.service","swrlz-chat-preview.service",
           "postgresql@15-swrlzaccounts.service","nginx.service")
    for unit in units:
        state=show(unit,"ActiveState","MainPID","MemoryCurrent","MemoryPeak","MemorySwapCurrent","TasksCurrent")
        values={}
        for key in ("MemoryCurrent","MemoryPeak","MemorySwapCurrent"):
            value=state.get(key,"")
            if value.isdecimal() and int(value)<2**63:
                values[key+"MiB"]=round(int(value)/1024**2,1)
        emit("MEMORY_UNIT",{"unit":unit,"active":state.get("ActiveState")=="active",**values})
    # RSS can double-count shared pages; prefer proportional/anonymous values
    # for readable processes. Report only allowlisted executable families.
    groups={}
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():continue
        try:
            fields=dict(row.split(":",1) for row in (proc/"status").read_text().splitlines() if ":" in row)
            name=fields.get("Name","").strip()
            family=("llama-server" if name=="llama-server" else
                    "chromium" if name in ("chromium","chrome","chrome_crashpad") else
                    "python" if name.startswith(("python","uvicorn")) else
                    "postgres" if name=="postgres" else "other")
            def kib(key):return int(fields.get(key,"0").split()[0])
            rss=kib("VmRSS")
            if rss==0:continue
            key=family
            try:
                cgroup=(proc/"cgroup").read_text()
                unit=next((u for u in units if "/"+u in cgroup),None)
                if unit:key=unit+"/"+family
            except OSError:pass
            g=groups.setdefault(key,Counter())
            g.update(count=1,rssKiB=rss,anonKiB=kib("RssAnon"),swapKiB=kib("VmSwap"))
            try:
                sm=dict(row.split(":",1) for row in (proc/"smaps_rollup").read_text().splitlines() if ":" in row)
                g.update(pssKiB=int(sm["Pss"].split()[0]),pssCount=1)
            except (OSError,ValueError,KeyError):pass
        except (OSError,ValueError,IndexError):continue
    for group,stats in sorted(groups.items(),key=lambda x:x[1]["anonKiB"],reverse=True)[:15]:
        emit("MEMORY_GROUP",{"group":group,"count":stats["count"],"rssMiB":round(stats["rssKiB"]/1024,1),
             "anonMiB":round(stats["anonKiB"]/1024,1),"swapMiB":round(stats["swapKiB"]/1024,1),
             "pssMiB":round(stats["pssKiB"]/1024,1) if stats["pssCount"] else None,"pssCount":stats["pssCount"]})

def main():
    assert os.geteuid()!=0
    memory_inventory()
    rc,out=run("/usr/bin/systemctl","list-units","--type=service","--all","--no-legend","--plain")
    units=[x.split()[0] for x in out.splitlines() if x and re.match(r"^[\w.@-]+\.service$",x.split()[0]) and re.search(r"swrlz|llama|postgres|nginx|redis",x.split()[0],re.I)]
    props=("Id","LoadState","ActiveState","SubState","UnitFileState","FragmentPath","DropInPaths","Transient","MainPID","User","Group","Type","Restart","RestartUSec","WorkingDirectory","EnvironmentFiles","After","Requires","Wants","WantedBy","PartOf")
    for unit in units:
        info=show(unit,*props)
        # EnvironmentFiles is only a file path, never its contents. Filter any unrecognized data.
        info.pop("EnvironmentFiles",None)
        emit("UNIT",info)
        pid=int(info.get("MainPID") or 0)
        if pid and re.search(r"chat|llama|infer|coder",unit,re.I):
            try:
                args=Path(f"/proc/{pid}/cmdline").read_bytes().decode().split("\0")
                flags={}
                for i,a in enumerate(args):
                    if a in ("--metrics","--slots","--no-mmap","--mlock"):flags[a]=True
                    elif a in ("--host","--port","-t","--threads","-tb","--threads-batch","-c","--ctx-size","--parallel","-ngl","--n-gpu-layers","-b","--batch-size","-ub","--ubatch-size"):
                        if i+1<len(args) and re.fullmatch(r"[\d.:,-]+",args[i+1]):flags[a]=args[i+1]
                emit("PROCESS",{"unit":unit,"exe":Path(args[0]).name,"flags":flags})
            except (OSError,ValueError,UnicodeError):pass
        if re.search(r"chat|llama|infer|coder",unit,re.I):
            for args in [("restart",unit),("enable",unit),("daemon-reload",),("edit",unit)]:
                rc,_=run("/usr/bin/sudo","-n","-l","/usr/bin/systemctl",*args)
                emit("AUTH",{"command":"systemctl "+" ".join(args),"allowed":rc==0})
    rc,out=run("/usr/bin/loginctl","show-user",str(os.getuid()),"-p","Linger","--value")
    emit("USER_MANAGER",{"linger":out if out in ("yes","no") else "unknown"})
    for port in (16947,16948):
        emit("HTTP",{"port":port,"health":status(port,"health"),"metrics":status(port,"metrics")})
    for p in [Path("/etc/systemd/system"),Path("/run/systemd/transient"),Path("/srv/swrlz"),Path("/usr/local/sbin")]:
        emit("PATH",{"path":str(p),"writable":os.access(p,os.W_OK)})
    # Only enumerate names of existing SWRLZ service helpers, not unrelated executables or content.
    for root in (Path("/usr/local/sbin"),Path("/usr/local/bin")):
        if root.is_dir():
            for p in root.glob("swrlz*"):
                if re.fullmatch(r"swrlz[-\w.]+",p.name):
                    emit("HELPER",{"name":p.name,"path":str(p),"owner":p.stat().st_uid,"writable":os.access(p,os.W_OK)})
    for unit in ("swrlz-chat-preview.service","swrlz-inference.service"):
        info=show(unit,"FragmentPath","DropInPaths")
        p=Path(info["FragmentPath"])
        result={"unit":unit,"readable":os.access(p,os.R_OK),"mode":oct(p.stat().st_mode&0o777)}
        if result["readable"]:
            s=p.read_text()
            result["directives"]=[x.split("=",1)[0] for x in s.splitlines() if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*",x.split("=",1)[0]) and "=" in x]
            result["sections"]=re.findall(r"^\[([A-Za-z]+)\]$",s,re.M)
            result["execStartLines"]=len(re.findall(r"^ExecStart=",s,re.M))
            result["continuedExecStart"]=bool(re.search(r"^ExecStart=.*\\$",s,re.M))
            result["hasMetricsFlag"]=bool(re.search(r"^ExecStart=.*(?:^|\s)--metrics(?:\s|$)",s,re.M))
            result["hasLoopbackFlag"]=bool(re.search(r"^ExecStart=.*--host\s+127\.0\.0\.1(?:\s|$)",s,re.M))
        emit("FRAGMENT_SHAPE",result)
    p=Path("/etc/postgresql/15/swrlzaccounts/start.conf")
    if p.is_file() and os.access(p,os.R_OK):
        mode=next((x.strip() for x in p.read_text().splitlines() if x.strip() and not x.lstrip().startswith("#")),"")
        emit("PG_BOOT",{"mode":mode if mode in ("auto","manual","disabled") else "unknown"})
    # Post-activation latency audit: export only bounded numeric receipts.
    import math, time
    cache=Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
    for filename,label,keys in (
        (".last-vision-perf.json","VISION_PERF",("at","resident","cpuQueueWaitMs","modelAcquireMs","firstTokenLatencyMs","inferenceMs","totalMs","completionTokens","prefillMs","decodeMs","tokensPerSecond","minAvailableGiB","rssGiB","cpuCoreEquivalents")),
        (".resident-status.json","VISION_RESIDENT",("at","availableGiB")),
    ):
        p=cache/filename
        try:
            if p.is_symlink() or not p.is_file() or p.stat().st_size>8192:raise ValueError("receipt unavailable")
            data=json.loads(p.read_text())
            result={k:data[k] for k in keys if k in data and (data[k] is None or isinstance(data[k],bool) or (isinstance(data[k],(int,float)) and math.isfinite(data[k])))}
            if isinstance(result.get("at"),(int,float)):result["ageSeconds"]=round(max(0,time.time()-result["at"]),1)
            emit(label,result)
        except (OSError,ValueError,TypeError):emit(label,{"available":False})
    # Verify effective policy and dashboard integration, not just fragment text.
    chat=show("swrlz-chat-preview.service","FragmentPath","UnitFileState","Restart","RestartUSec","ActiveState","After","Wants")
    coder=show("swrlz-inference.service","UnitFileState","ActiveState")
    try:
        with urllib.request.urlopen("http://127.0.0.1:8768/api/metrics",timeout=4) as response:
            d=json.load(response).get("inference",{})
        dashboard={"available":True,"coderNativeMetrics":"active_requests" in d.get("coder",{}),"visionReady":d.get("vision_ready") is True}
    except (OSError,ValueError,TypeError,AttributeError):dashboard={"available":False}
    emit("EFFECTIVE",{"chatPersistent":chat.get("FragmentPath")=="/etc/systemd/system/swrlz-chat-preview.service" and chat.get("UnitFileState")=="enabled","chatCrashRecovery":chat.get("Restart")=="on-failure" and chat.get("RestartUSec")=="10s","chatActive":chat.get("ActiveState")=="active","dependenciesConfigured":all(u in chat.get("After","").split() and u in chat.get("Wants","").split() for u in ("swrlz-inference.service","postgresql@15-swrlzaccounts.service")),"coderEnabled":coder.get("UnitFileState")=="enabled","coderActive":coder.get("ActiveState")=="active","coderMetricsHttp":status(16947,"metrics"),"dashboard":dashboard})
    # Phase-one recovery confirmation; retain actual status codes, never bodies.
    emit("CHAT_PHASE_ONE",{"chatGuestStatus":status(8766,"api/account/me"),"coderHealth":status(16947,"health"),"visionHealth":status(16948,"health"),"coderPid":int(show("swrlz-inference.service","MainPID").get("MainPID") or 0),"chatPid":int(show("swrlz-chat-preview.service","MainPID").get("MainPID") or 0)})
    # Report only the numeric native counters; never print raw metric responses.
    try:
        with urllib.request.urlopen("http://127.0.0.1:16947/metrics",timeout=4) as response:
            raw=response.read(131072).decode()
        counters={}
        for name in ("requests_processing","requests_deferred","predicted_tokens_seconds","prompt_tokens_seconds"):
            match=re.search(r"^llamacpp:"+name+r"\s+([0-9.eE+-]+)\s*$",raw,re.M)
            if match:
                value=float(match.group(1))
                if math.isfinite(value) and value>=0:counters[name]=value
        emit("NATIVE_COUNTERS",{"available":True,"counters":counters})
    except (OSError,ValueError,UnicodeError):emit("NATIVE_COUNTERS",{"available":False})
    # Validate the actual cached public Actions feed without logging workflow names or payloads.
    try:
        with urllib.request.urlopen("http://127.0.0.1:8768/api/deployments",timeout=5) as response:
            raw=response.read(262145)
        if len(raw)>262144:raise ValueError("Deployment feed too large")
        d=json.loads(raw);runs=d.get("runs")
        if not isinstance(runs,list) or len(runs)>50:raise ValueError("Unexpected deployment feed shape")
        states=("queued","in_progress","completed","waiting","requested","pending")
        if any(not isinstance(r,dict) or type(r.get("id"))!=int or r.get("status") not in states for r in runs):raise ValueError("Unexpected workflow record")
        stamp=d.get("fetched_at")
        age=round(max(0,time.time()-stamp),1) if isinstance(stamp,(int,float)) and math.isfinite(stamp) else None
        emit("DEPLOYMENT_FEED",{"state":d.get("state") if d.get("state") in ("live","stale","loading","unavailable") else "unknown","ageSeconds":age,"count":len(runs),"chatRuns":sum(r.get("component")=="§C" for r in runs),"engineRuns":sum(r.get("component")=="§E" for r in runs),"infrastructureRuns":sum(r.get("component")=="Infrastructure" for r in runs),"active":sum(r["status"]=="in_progress" for r in runs),"queued":sum(r["status"] in ("queued","waiting","requested","pending") for r in runs),"jobDetails":sum(isinstance(r.get("jobs"),list) for r in runs)})
    except (OSError,ValueError,TypeError,KeyError,AttributeError):emit("DEPLOYMENT_FEED",{"state":"unavailable"})
    # Observe recovery without restarting services or invoking a repair.
    uptime=float(Path("/proc/uptime").read_text().split()[0])
    services={}
    for unit in ("nginx.service","postgresql@15-swrlzaccounts.service","swrlz-inference.service","swrlz-chat-preview.service"):
        info=show(unit,"ActiveState","UnitFileState","ActiveEnterTimestampMonotonic")
        services[unit]={"active":info.get("ActiveState")=="active","enabled":info.get("UnitFileState"),"activeSinceBootSeconds":int(info.get("ActiveEnterTimestampMonotonic") or 0)/1e6}
    try:
        with urllib.request.urlopen("http://127.0.0.1:8768/api/metrics",timeout=5) as response:
            m=json.load(response)
        gateway=next((x.get("state") for x in m.get("services",[]) if x.get("name")=="§E protected gateway"),None)
        dashboardUp=True
    except (OSError,ValueError,TypeError,AttributeError):gateway=None;dashboardUp=False
    emit("REBOOT_RECOVERY",{"uptimeSeconds":round(uptime,1),"bootEpoch":int(time.time()-uptime),"services":services,"dashboardUp":dashboardUp,"engineGateway":gateway,"coderHealth":status(16947,"health"),"coderMetrics":status(16947,"metrics"),"visionHealth":status(16948,"health"),"guestStatus":status(8766,"api/account/me")})
    print("SWRLZ_BOOT_INSPECT_OK",flush=True)
if __name__=="__main__":main()
