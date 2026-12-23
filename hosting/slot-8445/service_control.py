"""Owner-only, fail-closed inference restart for OVH dashboard slot 8445.

This process has no privileged capabilities by default. A server administrator
must provision a separate control token and exact-command sudoers grant.
Never accepts shell text, a unit name, or a dynamic operation from clients.
"""
import fcntl
import hmac
import json
import math
import os
import subprocess
import time
from pathlib import Path

UNIT="swrlz-inference.service"
SYSTEMCTL="/usr/bin/systemctl"
SUDO="/usr/bin/sudo"
LOCK=Path("/srv/swrlz/staging/chat-ovh-preview/vision-models/.cpu-inference.lock")
LOG=Path.home()/".local/share/swrlz-hosting/8445/service-operations.jsonl"
TOKEN_ENV="SWRLZ_OWNER_CONTROL_TOKEN"
RESTART_ARGS=[SUDO,"-n",SYSTEMCTL,"restart",UNIT]
LAST_ATTEMPT=0.0
MIN_INTERVAL=120.0

def _state():
    try:
        p=subprocess.run([SYSTEMCTL,"show",UNIT,"--property=LoadState","--property=ActiveState",
                          "--property=SubState","--property=MainPID"],capture_output=True,text=True,
                         timeout=5,check=True)
        d=dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)
        return {k:d.get(k,"unknown") for k in ("LoadState","ActiveState","SubState","MainPID")}
    except (OSError,subprocess.SubprocessError):
        return {"LoadState":"unknown","ActiveState":"unknown","SubState":"unknown","MainPID":"unknown"}

def status():
    return {"service":UNIT,"state":_state(),"configured":len(os.environ.get(TOKEN_ENV,""))>=32,
            "restartPolicy":"owner-only, idle-only, 120-second cooldown",
            "actions":["restart"]}

def _audit(event,details):
    LOG.parent.mkdir(parents=True,exist_ok=True)
    row={"at":round(time.time(),3),"event":event,"service":UNIT,"detail":str(details)[:160]}
    with LOG.open("a",encoding="utf-8") as fp:
        fp.write(json.dumps(row,separators=(",",":"))+"\n")
    try:os.chmod(LOG,0o600)
    except OSError:pass

def _metrics(metrics):
    inference=metrics()
    coder=inference.get("coder",{})
    vision=inference.get("vision",{})
    # Unknown metrics are *not* evidence that the service is idle.
    for m in (coder,vision):
        for key in ("active_requests","queued_requests"):
            v=m.get(key)
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v!=0:
                raise RuntimeError("Activity unknown or inference requests pending: "+key)
    if inference.get("active_model") is not None:
        raise RuntimeError("Shared CPU inference slot is occupied")
    return True

def restart_owner(token,metrics):
    """Use only from authenticated same-origin POST. No caller-supplied command."""
    global LAST_ATTEMPT
    configured=os.environ.get(TOKEN_ENV,"")
    if len(configured)<32:
        return 503,{"ok":False,"error":"Owner control is not provisioned on this server"}
    if not token or not hmac.compare_digest(token,configured):
        return 403,{"ok":False,"error":"Owner authorization rejected"}
    now=time.monotonic()
    if now-LAST_ATTEMPT<MIN_INTERVAL:
        return 429,{"ok":False,"error":"Restart cooldown active"}
    if _state().get("ActiveState")!="active":
        return 409,{"ok":False,"error":"Inference service is not currently active"}
    try:
        # Hold the same lease used to serialize text and vision inference.
        # No restart occurs if the lock is held or cannot be obtained.
        fd=os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            _metrics(metrics)
            LAST_ATTEMPT=time.monotonic()
            _audit("restart-requested","idle validation passed")
            proc=subprocess.run(RESTART_ARGS,capture_output=True,text=True,timeout=180,check=False)
        finally:
            os.close(fd)
        if proc.returncode:
            _audit("restart-failed","systemctl nonzero exit")
            return 502,{"ok":False,"error":"Restart denied or failed; administrator grant may be missing"}
        state=_state()
        if state.get("ActiveState")!="active":
            _audit("restart-incomplete","service not active")
            return 502,{"ok":False,"error":"Restart command finished but service is not active","state":state}
        _audit("restart-completed","service active")
        return 200,{"ok":True,"service":UNIT,"state":state,"message":"Restart completed; verify model health"}
    except BlockingIOError:
        return 409,{"ok":False,"error":"Inference is busy; no restart performed"}
    except (OSError,subprocess.SubprocessError,RuntimeError) as exc:
        _audit("restart-rejected",type(exc).__name__)
        return 409,{"ok":False,"error":"Idle/permission/health guard rejected restart","reason":str(exc)[:120]}
