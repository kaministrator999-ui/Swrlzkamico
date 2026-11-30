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
def main():
    assert os.geteuid()!=0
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
    print("SWRLZ_BOOT_INSPECT_OK",flush=True)
if __name__=="__main__":main()
