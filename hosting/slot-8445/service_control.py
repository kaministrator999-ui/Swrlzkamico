"""Unprivileged dashboard client for the separately provisioned root broker."""
import json
import socket
import struct
import subprocess

UNIT = "swrlz-inference.service"
SOCKET = "/run/swrlz-owner-control/restart.sock"
MAX_MESSAGE = 4096

def exchange(operation, token="", timeout=3, settings=None):
    payload = {"operation": operation, "token": token}
    if settings is not None: payload["settings"] = settings
    request = json.dumps(payload).encode()+b"\n"
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        sock.connect(SOCKET)
        _, uid, _ = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if uid != 0:
            raise OSError("Untrusted broker peer")
        sock.sendall(request)
        with sock.makefile("rb") as stream:
            raw = stream.readline(MAX_MESSAGE+1)
        if len(raw)>MAX_MESSAGE or not raw.endswith(b"\n"):
            raise ValueError("Invalid broker response")
        response = json.loads(raw)
        if not isinstance(response,dict) or type(response.get("code")) is not int or not isinstance(response.get("body"),dict):
            raise ValueError("Invalid broker response")
        return response["code"], response["body"]

def status():
    result = {"service":UNIT,"state":{"ActiveState":"unknown"},"configured":False,
              "restartPolicy":"owner-only, idle-only, 120-second cooldown","actions":[]}
    try:
        p = subprocess.run(["/usr/bin/systemctl","show",UNIT,"--property=ActiveState"],capture_output=True,text=True,timeout=2,check=True)
        result["state"]["ActiveState"] = p.stdout.strip().partition("=")[2] or "unknown"
        code, body = exchange("status")
        if code == 200 and body.get("configured") is True:
            result.update(configured=True,actions=["restart"] + (["apply_tuning"] if body.get("tuning") is True else []) + (["benchmark"] if body.get("benchmark") is True else []) + (["authorize_vision"] if body.get("vision") is True else []))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return result

def restart_owner(token):
    if not isinstance(token,str) or not 32 <= len(token) <= 512 or not token.isascii():
        return 403,{"ok":False,"error":"Owner authorization rejected"}
    try:
        return exchange("restart",token,timeout=750)
    except (OSError, ValueError):
        return 503,{"ok":False,"error":"Restart not verified; broker unavailable or still processing. Check service status before retrying."}

def apply_owner(token, settings):
    if not isinstance(token,str) or not 32 <= len(token) <= 512 or not token.isascii():
        return 403,{"ok":False,"error":"Owner authorization rejected"}
    try:
        return exchange("apply_tuning",token,timeout=1500,settings=settings)
    except (OSError,ValueError):
        return 503,{"ok":False,"error":"Application not verified; check service status before retrying."}

def benchmark_owner(token, settings):
    if not isinstance(token,str) or not 32 <= len(token) <= 512 or not token.isascii():
        return 403,{"ok":False,"error":"Owner authorization rejected"}
    try:
        return exchange("benchmark",token,timeout=600,settings=settings)
    except (OSError,ValueError):
        return 503,{"ok":False,"error":"Benchmark not verified"}


def authorize_vision(token):
    if not isinstance(token,str) or not 32<=len(token)<=512 or not token.isascii():
        return 403,{"ok":False,"error":"Owner authorization rejected"}
    try:
        return exchange("authorize_vision",token)
    except (OSError,ValueError):
        return 503,{"ok":False,"error":"Vision authorization unavailable"}
