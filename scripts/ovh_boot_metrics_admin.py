#!/usr/bin/env python3
"""Operator-only OVH boot persistence + loopback metrics migration (live-source verified).
Run as root from the reviewed, hash-pinned bytes. No sudo policy changes.
Never log unit contents, credentials, or response bodies.
"""
import fcntl, json, os, re, shlex, shutil, subprocess, tempfile, time, urllib.error, urllib.request
from pathlib import Path

CHAT="swrlz-chat-preview.service"
CODER="swrlz-inference.service"
SYSTEM=Path("/etc/systemd/system")
CHAT_FILE=SYSTEM/CHAT
CODER_FILE=SYSTEM/CODER
DROP=SYSTEM/(CODER+".d")/"95-metrics.conf"
BOOT_LINK=SYSTEM/"multi-user.target.wants"/CHAT
TRANSIENT=Path("/run/systemd/transient")/CHAT
RUNTIME_FALLBACK=Path("/run/systemd/system")/CHAT
CACHE=Path("/srv/swrlz/staging/chat-ovh-preview/vision-models")
LOCK=CACHE/".cpu-inference.lock"

def ctl(*args,check=True,timeout=45):
    p=subprocess.run(["/usr/bin/systemctl",*args],capture_output=True,text=True,timeout=timeout)
    if check and p.returncode:raise RuntimeError("systemctl "+args[0]+" failed")
    return p.stdout.strip() if check else p.returncode
def prop(unit,name):return ctl("show",unit,"-p",name,"--value")
def require(condition,message):
    if not condition:raise RuntimeError(message)
def report(message):print("SWRLZ_BOOT_ADMIN "+message,flush=True)
def request(port,path,body=None,timeout=4):
    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=timeout) as r:return r.status,r.read(131072)
def healthy(port,path="/health"):
    try:
        status,data=request(port,path)
        return status==200 and (json.loads(data).get("status")=="ok" if path=="/health" else True)
    except (OSError,ValueError):return False
def wait_for(fn,seconds,label):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            if fn():return
        except (OSError,ValueError,RuntimeError):pass
        time.sleep(1)
    raise RuntimeError(label+" timed out")
def read_unit(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_uid==0,"Unexpected unit file ownership or type")
    require(not path.stat().st_mode&0o022,"Unit file is writable by non-root")
    return path.read_text()
def logical_lines(text):
    pending=""
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith(("#",";")):continue
        pending+=line
        if pending.endswith("\\"):
            pending=pending[:-1]+" "
            continue
        yield pending
        pending=""
    require(not pending,"Incomplete unit continuation")
def exec_start(text):
    section="";commands=[]
    for line in logical_lines(text):
        if line.startswith("[") and line.endswith("]"):section=line[1:-1]
        elif section=="Service" and line.startswith("ExecStart="):
            value=line.split("=",1)[1].strip()
            if value:commands.append(value)
            else:commands=[]
    require(len(commands)==1,"Expected exactly one effective ExecStart")
    return commands[0]
def flag_value(args,*names):
    for i,x in enumerate(args):
        for flag in names:
            if x==flag and i+1<len(args):return args[i+1]
            if x.startswith(flag+"="):return x.split("=",1)[1]
    return None
def candidate_chat(original):
    require("[Install]" not in original,"Transient fragment unexpectedly contains Install")
    require("[Unit]" in original and "[Service]" in original,"Unexpected chat fragment")
    require("NoNewPrivileges=yes" in original,"Chat privilege guard missing")
    cmd=shlex.split(exec_start(original))
    require("ovh_chat:app" in cmd and flag_value(cmd,"--host")=="127.0.0.1" and flag_value(cmd,"--port")=="8766","Unexpected chat executable")
    # Preserve all original directives, except the generated transient-only comment.
    base="\n".join(l for l in original.splitlines() if not (l.startswith("#") and "transient" in l.lower())).rstrip()+"\n"
    return base+"""
[Unit]
Wants=network-online.target swrlz-inference.service postgresql@15-swrlzaccounts.service
After=network-online.target swrlz-inference.service postgresql@15-swrlzaccounts.service
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
Restart=on-failure
RestartSec=10s
TimeoutStartSec=180s
ExecStartPre=/usr/bin/timeout 150 /bin/sh -c 'until /usr/bin/curl --fail --silent --max-time 2 http://127.0.0.1:16947/health >/dev/null; do /usr/bin/sleep 2; done'

[Install]
WantedBy=multi-user.target
"""
def candidate_metrics(original):
    cmd=exec_start(original)
    args=shlex.split(cmd)
    require(Path(args[0]).name=="llama-server" and flag_value(args,"--host")=="127.0.0.1" and flag_value(args,"--port")=="16947","Unexpected inference listener")
    require("--metrics" not in args,"Metrics flag already present")
    return "[Service]\nExecStart=\nExecStart="+cmd+" --metrics\n"
def atomic(path,text,mode=0o644):
    fd,tmp=tempfile.mkstemp(prefix=".swrlz-",dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,"w") as f:f.write(text);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def lock_cpu(seconds=90):
    fd=os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    end=time.monotonic()+seconds
    while True:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);return fd
        except BlockingIOError:
            if time.monotonic()>=end:
                os.close(fd);raise RuntimeError("Inference busy; no changes made")
            time.sleep(1)
def unlock(fd):
    if fd is not None:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
def vision_ready():
    ready=CACHE/".resident-ready.json"
    try:
        d=json.loads(ready.read_text())
        pid=int(d["pid"]);args=Path(f"/proc/{pid}/cmdline").read_bytes().decode().split("\0")
        return d.get("prewarmed") is True and Path(args[0]).name=="llama-server" and "qwen3-vl-4b" in args and flag_value(args,"--port")=="16948" and healthy(16948)
    except (OSError,ValueError,KeyError,IndexError):return False
def guest_rejected():
    try:request(8766,"/api/account/me");return False
    except urllib.error.HTTPError as e:return e.code==401
def metrics_ready():
    try:
        status,data=request(16947,"/metrics")
        return status==200 and b"llamacpp:requests_processing" in data
    except OSError:return False
def source_kind(transient,fragment):
    if transient=="yes" and fragment==str(TRANSIENT):return TRANSIENT
    if transient=="no" and fragment==str(RUNTIME_FALLBACK):return RUNTIME_FALLBACK
    raise RuntimeError("Chat source is neither audited transient nor runtime-only recovery unit")
def current_chat_source():
    source=source_kind(prop(CHAT,"Transient"),prop(CHAT,"FragmentPath"))
    require(not any(p.exists() or p.is_symlink() for p in (CHAT_FILE,DROP,BOOT_LINK)),"Persistent unit or override already exists; no changes made")
    if source==TRANSIENT:
        require(not RUNTIME_FALLBACK.exists() and not RUNTIME_FALLBACK.is_symlink(),"Unexpected runtime fallback")
    else:
        require(not TRANSIENT.exists() and not TRANSIENT.is_symlink(),"Unexpected transient fragment")
        require(prop(CHAT,"UnitFileState")=="static" and prop(CHAT,"Restart")=="no","Runtime fallback policy changed")
    require(prop(CHAT,"ActiveState")=="active","Chat not active")
    read_unit(source)
    return source
def main():
    require(os.geteuid()==0,"Must be run by the server administrator")
    source=current_chat_source()
    report("SOURCE_RUNTIME_RECOVERY" if source==RUNTIME_FALLBACK else "SOURCE_TRANSIENT")
    require(prop(CODER,"FragmentPath")==str(CODER_FILE) and prop(CODER,"UnitFileState")=="enabled","Coder service drift; no changes made")
    require(not prop(CODER,"DropInPaths"),"Existing inference overrides require review")
    require(prop(CHAT,"ActiveState")=="active" and prop(CODER,"ActiveState")=="active","Existing services are not both active")
    require(prop(CHAT,"User") not in ("","root","0") and prop(CODER,"User") not in ("","root","0"),"Unexpected privileged workload")
    require(healthy(16947) and healthy(16948) and guest_rejected(),"Existing services did not pass baseline")
    pg=Path("/etc/postgresql/15/swrlzaccounts/start.conf").read_text()
    require(next((x.strip() for x in pg.splitlines() if x.strip() and not x.lstrip().startswith("#")),"")=="auto","Account database boot mode changed")
    original=read_unit(source);coder_original=read_unit(CODER_FILE)
    chat=candidate_chat(original);metrics=candidate_metrics(coder_original)
    # Verify both exact candidate service definitions before disrupting anything.
    with tempfile.TemporaryDirectory(prefix="swrlz-unit-preflight-",dir="/root") as tmp:
        p=Path(tmp)
        (p/CHAT).write_text(chat)
        # Add the effective override to a temporary copy for the systemd parser.
        (p/CODER).write_text(coder_original+"\n"+metrics)
        result=subprocess.run(["/usr/bin/systemd-analyze","verify",str(p/CHAT),str(p/CODER)],capture_output=True,timeout=30)
        require(result.returncode==0,"systemd-analyze rejected the candidate; no changes made")
    report("PREFLIGHT_OK")
    backup=Path(tempfile.mkdtemp(prefix="swrlz-boot-backup-",dir="/root"))
    os.chmod(backup,0o700)
    atomic(backup/"chat.original",original,0o600)
    atomic(backup/"coder.original",coder_original,0o600)
    fd=lock_cpu();touched=False;coder_touched=False
    try:
        # Quiesce chat first; preserve account/OAuth drop-ins in place.
        touched=True
        ctl("stop",CHAT)
        # The audited runtime-only recovery fragment is retained until the
        # replacement passes every gate; /etc has precedence over /run/systemd/system.
        atomic(CHAT_FILE,chat)
        DROP.parent.mkdir(mode=0o755,exist_ok=True)
        require(not DROP.parent.is_symlink() and DROP.parent.stat().st_uid==0 and not DROP.parent.stat().st_mode&0o022,"Unexpected metrics drop-in directory")
        atomic(DROP,metrics)
        ctl("daemon-reload")
        wait_for(lambda:prop(CHAT,"FragmentPath")==str(CHAT_FILE) and prop(CHAT,"Transient")=="no",45,"Persistent service recognition")
        report("PERSISTENT_FRAGMENT_OK")
        ctl("enable",CHAT)
        require(prop(CHAT,"UnitFileState")=="enabled" and BOOT_LINK.is_symlink() and BOOT_LINK.resolve()==CHAT_FILE,"Boot activation not verified")
        coder_touched=True
        ctl("restart",CODER,timeout=180)
        wait_for(lambda:healthy(16947) and metrics_ready(),160,"Coder health and metrics")
        report("CODER_METRICS_OK")
        # Releasing the CPU lease permits vision prewarming on chat startup.
        unlock(fd);fd=None
        ctl("start",CHAT,timeout=180)
        wait_for(guest_rejected,40,"Chat authentication baseline")
        wait_for(vision_ready,120,"Resident vision prewarm")
        require(prop(CHAT,"Restart")=="on-failure" and prop(CHAT,"UnitFileState")=="enabled","Chat boot/crash policy missing")
        require(prop(CODER,"UnitFileState")=="enabled","Coder boot policy changed")
        report("CHAT_PERSISTENT_AND_PREWARM_OK")
        # Validate a real synthetic text response under the same shared CPU lease.
        fd=lock_cpu()
        model=json.loads(request(16947,"/v1/models")[1])["data"][0]["id"]
        _,data=request(16947,"/v1/chat/completions",{"model":model,"messages":[{"role":"user","content":"Reply only with the word OK."}],"temperature":0,"max_tokens":12,"stream":False},timeout=60)
        answer=json.loads(data)["choices"][0]["message"]["content"]
        require(re.search(r"\bok\b",answer,re.I) is not None,"Synthetic coder response incorrect")
        require(metrics_ready(),"Coder metrics stopped responding")
        unlock(fd);fd=None
        # Existing private dashboard should now observe the native endpoint.
        def dashboard():
            d=json.loads(request(8768,"/api/metrics")[1])
            return "active_requests" in d.get("inference",{}).get("coder",{}) and d.get("inference",{}).get("vision_ready") is True
        wait_for(dashboard,20,"Dashboard model telemetry")
        report("DASHBOARD_NATIVE_METRICS_OK")
        # Keep the old root-owned /run fragment as a recovery copy until reboot.
        # The persistent fragment must remain the loaded, enabled authority.
        require(prop(CHAT,"FragmentPath")==str(CHAT_FILE),"Persistent fragment no longer authoritative")
        require(prop(CHAT,"RestartUSec")=="10s" and prop(CHAT,"ActiveState")=="active","Final chat policy verification failed")
        report("COMPLETE; no host reboot performed")
        print("Root-only backup:",backup,flush=True)
    except BaseException as exc:
        unlock(fd);fd=None
        report("ACTIVATION_FAILED; attempting rollback ("+type(exc).__name__+")")
        if touched:
            errors=[]
            def attempt(fn):
                try:fn()
                except Exception as e:errors.append(type(e).__name__)
            attempt(lambda:ctl("stop",CHAT))
            attempt(lambda:ctl("disable",CHAT,check=False))
            attempt(lambda:BOOT_LINK.unlink(missing_ok=True))
            attempt(lambda:DROP.unlink(missing_ok=True))
            attempt(lambda:CHAT_FILE.unlink(missing_ok=True))
            # A stopped transient definition may be garbage-collected. Restore its
            # exact original directives as a runtime-only unit if necessary.
            attempt(lambda:ctl("daemon-reload"))
            if source==RUNTIME_FALLBACK or prop(CHAT,"Transient")!="yes":
                attempt(lambda:atomic(RUNTIME_FALLBACK,original))
                attempt(lambda:ctl("daemon-reload"))
            if coder_touched:
                attempt(lambda:ctl("restart",CODER,timeout=180))
                attempt(lambda:wait_for(lambda:healthy(16947),160,"Original coder recovery"))
            attempt(lambda:ctl("start",CHAT,timeout=180))
            attempt(lambda:wait_for(guest_rejected,40,"Original chat recovery"))
            attempt(lambda:wait_for(vision_ready,120,"Original vision recovery"))
            report("ROLLBACK_OK" if not errors else "ROLLBACK_INCOMPLETE; administrator inspection required")
        print("Root-only backup:",backup,flush=True)
        raise RuntimeError("Activation failed: "+str(exc)) from None
    finally:unlock(fd)
def check_live_sources():
    require(os.geteuid()!=0,"Read-only check must use deploy account")
    source=current_chat_source()
    print("SWRLZ_BOOT_ADMIN_SOURCE_"+("RUNTIME_RECOVERY" if source==RUNTIME_FALLBACK else "TRANSIENT"),flush=True)
    require(prop(CODER,"FragmentPath")==str(CODER_FILE) and not prop(CODER,"DropInPaths"),"Unexpected coder source")
    original=read_unit(source);coder=read_unit(CODER_FILE)
    chat=candidate_chat(original);metrics=candidate_metrics(coder)
    require(exec_start(chat)==exec_start(original),"Chat launch changed")
    require("Restart=on-failure" in chat and "RestartSec=10s" in chat and "WantedBy=multi-user.target" in chat,"Missing intended boot policy")
    require("Wants=network-online.target swrlz-inference.service postgresql@15-swrlzaccounts.service" in chat and "After=network-online.target swrlz-inference.service postgresql@15-swrlzaccounts.service" in chat,"Missing startup dependency policy")
    require("ExecStartPre=" in chat and "127.0.0.1:16947/health" in chat,"Missing inference readiness gate")
    require(prop(CODER,"UnitFileState")=="enabled","Coder boot policy changed")
    print("SWRLZ_BOOT_ADMIN_POLICY_CANDIDATE_OK",flush=True)
    require(exec_start(coder+"\n"+metrics)==exec_start(coder)+" --metrics","Coder launch changed")
    require(all(Path(x).is_file() for x in ("/usr/bin/timeout","/usr/bin/curl","/usr/bin/sleep","/usr/bin/systemd-analyze")),"Required startup executable missing")
    print("SWRLZ_BOOT_ADMIN_LIVE_SOURCE_OK",flush=True)
if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--check-live-sources"]:check_live_sources()
    elif not sys.argv[1:]:main()
    else:raise SystemExit("Unsupported arguments")
