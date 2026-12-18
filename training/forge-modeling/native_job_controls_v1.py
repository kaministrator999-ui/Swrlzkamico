"""Same-origin, owner-checked controls for native §C modeling checkpoint jobs.

The existing Station /sync endpoint is authoritative for the calling browser's
session/thread; no client-supplied account identifier grants permission.
No access to §E live scenes or privileged execution is introduced.
"""
from __future__ import annotations

import asyncio
import ast
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

_ID = re.compile(r"[A-Za-z0-9._:-]{1,160}\Z")
_MARKER = "# SWRLZ_NATIVE_CHECKPOINT_CONTROLS_V1"
_SYNC = "http://127.0.0.1:8766/api/lalm_station/sync"
_lock = threading.RLock()
_jobs = {}
_LIMIT = 128
_TTL = 3600


def _clean():
    now = time.monotonic()
    with _lock:
        for key in list(_jobs):
            if now - _jobs[key]["at"] > _TTL:
                del _jobs[key]
        if len(_jobs) > _LIMIT:
            for key in sorted(_jobs, key=lambda x: _jobs[x]["at"])[:len(_jobs)-_LIMIT]:
                del _jobs[key]


def set_control(request_id: str, thread_id: str, mode: str, instruction: str = "") -> dict:
    if not isinstance(request_id, str) or not _ID.fullmatch(request_id):
        raise ValueError("INVALID_REQUEST_ID")
    if not isinstance(thread_id, str) or not _ID.fullmatch(thread_id):
        raise ValueError("INVALID_THREAD_ID")
    if mode not in ("pause_next", "stop_next", "clear", "steer"):
        raise ValueError("INVALID_CONTROL")
    if mode == "steer" and (not isinstance(instruction, str) or
                            not instruction.strip() or len(instruction) > 1000):
        raise ValueError("INVALID_STEERING")
    _clean()
    with _lock:
        item = _jobs.setdefault(request_id, {"threadId": thread_id, "mode": "", "steer": [], "at": 0})
        if item["threadId"] != thread_id:
            raise ValueError("CONTROL_THREAD_MISMATCH")
        if mode == "steer":
            if len(item["steer"]) >= 8:
                raise ValueError("STEERING_QUEUE_FULL")
            item["steer"].append(instruction.strip())
        else:
            item["mode"] = "" if mode == "clear" else mode
        item["at"] = time.monotonic()
        return {"mode": item["mode"], "steeringQueued": len(item["steer"])}


def checkpoint_control(request_id: str, thread_id: str) -> dict:
    """Consume pending checkpoint actions atomically. Only the job itself calls this."""
    if not request_id or not thread_id:
        return {"mode": "", "steer": []}
    with _lock:
        item = _jobs.get(request_id)
        if item is None or item["threadId"] != thread_id:
            return {"mode": "", "steer": []}
        mode, steer = item["mode"], list(item["steer"])
        item["mode"] = ""
        item["steer"].clear()
        item["at"] = time.monotonic()
        return {"mode": mode, "steer": steer}


def job_finished(request_id: str, thread_id: str) -> None:
    with _lock:
        if _jobs.get(request_id, {}).get("threadId") == thread_id:
            del _jobs[request_id]


def _read_owner_sync(cookie: str, auth: str) -> dict:
    # Send credentials only to the fixed loopback address of this same Station.
    headers = {"Accept": "application/json"}
    if cookie:
        headers["Cookie"] = cookie[:8192]
    if auth:
        headers["Authorization"] = auth[:2048]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request(_SYNC, headers=headers, method="GET")
    with opener.open(request, timeout=7) as response:
        if response.status != 200:
            raise ValueError("OWNER_SYNC_UNAVAILABLE")
        data = response.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError("OWNER_SYNC_TOO_LARGE")
    result = json.loads(data)
    return result if isinstance(result, dict) else {}


def _active_from_sync(data):
    for candidate in (data.get("activeGeneration"), (data.get("state") or {}).get("activeGeneration")):
        if isinstance(candidate, dict):
            return candidate
    return {}


def install(router, route="/api/lalm_station/native-model-control"):
    """Mount on the SAME FastAPI router as authenticated Station /sync."""
    from fastapi import Request
    from fastapi.responses import JSONResponse

    async def control(request: Request):
        origin = request.headers.get("origin", "")
        host = request.headers.get("host", "").split(":")[0].lower()
        source_host = urllib.parse.urlsplit(origin).hostname if origin else None
        if (not origin or not source_host or source_host.lower() != host or
                request.headers.get("content-type", "").split(";")[0].lower() != "application/json"):
            return JSONResponse({"ok": False, "code": "SAME_ORIGIN_REQUIRED"}, status_code=403)
        body = await request.body()
        if len(body) > 2048:
            return JSONResponse({"ok": False, "code": "BODY_TOO_LARGE"}, status_code=413)
        try:
            payload = json.loads(body)
            if not isinstance(payload, dict):
                raise ValueError("INVALID_PAYLOAD")
            request_id = payload.get("requestId")
            thread_id = payload.get("threadId")
            mode = payload.get("mode")
            instruction = payload.get("instruction", "")
            if (not isinstance(request_id, str) or not _ID.fullmatch(request_id) or
                    not isinstance(thread_id, str) or not _ID.fullmatch(thread_id)):
                raise ValueError("INVALID_ID")
            # Delegate owner authorization to the existing authenticated /sync.
            state = await asyncio.to_thread(_read_owner_sync,
                request.headers.get("cookie", ""), request.headers.get("authorization", ""))
            active = _active_from_sync(state)
            if (active.get("requestId") != request_id or active.get("threadId") != thread_id or
                    active.get("terminal") or active.get("terminalType")):
                return JSONResponse({"ok": False, "code": "NOT_ACTIVE_OWNER_JOB"}, status_code=409)
            receipt = set_control(request_id, thread_id, mode, instruction)
            return JSONResponse({"ok": True, "requestId": request_id, "threadId": thread_id,
                                 "mode": receipt["mode"], "steeringQueued": receipt["steeringQueued"]})
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return JSONResponse({"ok": False, "code": str(exc)[:100]}, status_code=400)
        except (urllib.error.URLError, TimeoutError, OSError):
            return JSONResponse({"ok": False, "code": "OWNER_SYNC_UNAVAILABLE"}, status_code=503)

    # With postponed annotations (from __future__) the locally imported
    # Request would otherwise stay the unresolved string "Request". FastAPI
    # then treats it as a missing QUERY argument and rejects POSTs with 422.
    # Give route registration the actual Request class while retaining the
    # deferred local import for offline CI environments without FastAPI.
    control.__annotations__["request"] = Request
    router.add_api_route(route, control, methods=["POST"], name="native-model-checkpoint-control")



# Scope blocking native HTTP reads to the Station object already authorized by
# /cancel. Request IDs alone can be reused across unrelated browser sessions.
from contextvars import ContextVar
_current = ContextVar("native_station_generation",default=None)
_sockets = {}

def station_events(events,session,rid):
    iterator=iter(events)
    try:
        while True:
            g=session.get("activeGeneration")
            if not g or g.get("requestId")!=rid:return
            if g.get("cancelRequested"):
                yield {"type":"STATUS","phase":"CANCEL_REQUESTED"}
                return
            token=_current.set(g)
            try:
                try:event=next(iterator)
                except StopIteration:return
                except Exception:
                    if not g.get("cancelRequested"):raise
                    event={"type":"STATUS","phase":"CANCEL_REQUESTED"}
            finally:_current.reset(token)
            yield event
    finally:
        close=getattr(iterator,"close",None)
        if close:close()

def interrupt_native(g):
    import socket
    with _lock:
        sock=_sockets.get(id(g))
        if sock is not None:
            try:sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass

from contextlib import contextmanager

@contextmanager
def native_http(opener,req,timeout):
    """Only the local coder and Vision POST streams use this handler."""
    import http.client
    g=_current.get()
    if g is None:
        with opener.open(req,timeout=timeout) as response:yield response
        return
    class Connection(http.client.HTTPConnection):
        def connect(self):
            super().connect()
            with _lock:
                if g.get("cancelRequested"):
                    self.close()
                    raise InterruptedError("Stop requested")
                _sockets[id(g)]=self.sock
    class Handler(urllib.request.HTTPHandler):
        def http_open(self,request):
            return self.do_open(Connection,request)
    try:
        local=urllib.request.build_opener(urllib.request.ProxyHandler({}),Handler())
        with local.open(req,timeout=timeout) as response:yield response
    finally:
        with _lock:_sockets.pop(id(g),None)

def retained_text(text):
    from swrlz_native_job import PACKET_START,PACKET_END
    end=0
    while True:
        start=text.find(PACKET_START,end)
        if start<0:break
        close=text.find(PACKET_END,start+len(PACKET_START))
        if close<0:break
        try:
            packet=json.loads(text[start+len(PACKET_START):close])
            if packet.get("schema")!="swrlz-native-production-packet-v1":break
        except (ValueError,AttributeError):break
        end=close+len(PACKET_END)
    if not end:return ""
    return text[:end]+"\nStopped at your request. The last complete model is available above.\n"

def patch_station(source: str) -> str:
    if _MARKER in source:
        return source
    tree = ast.parse(source)
    matches = []
    for node in tree.body:
        if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
            continue
        for dec in node.decorator_list:
            if (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and
                isinstance(dec.func.value, ast.Name) and dec.func.attr == "get" and
                dec.args and isinstance(dec.args[0], ast.Constant) and
                isinstance(dec.args[0].value, str) and dec.args[0].value.endswith("/sync")):
                matches.append((dec.func.value.id, dec.args[0].value))
    if len(matches) != 1:
        raise ValueError("NATIVE_CONTROL_SYNC_ROUTE_DRIFT")
    owner, sync_path = matches[0]
    route = sync_path[:-len("/sync")] + "/native-model-control"
    snippet = "\n" + _MARKER + "\nfrom native_job_controls_v1 import install as _install_native_model_control\n"
    snippet += "_install_native_model_control(" + owner + "," + repr(route) + ")\n"
    result = source + snippet
    compile(result, "station.py", "exec")
    return result


def selftest():
    assert set_control("req-1", "thread-1", "steer", "Make the blade longer")["steeringQueued"] == 1
    assert set_control("req-1", "thread-1", "pause_next")["mode"] == "pause_next"
    one = checkpoint_control("req-1", "thread-1")
    assert one == {"mode": "pause_next", "steer": ["Make the blade longer"]}
    assert checkpoint_control("req-1", "thread-1") == {"mode": "", "steer": []}
    try:
        set_control("req-1", "other-thread", "stop_next")
    except ValueError:
        pass
    else:
        raise AssertionError("cross-thread control admitted")
    job_finished("req-1", "thread-1")
    source = 'from fastapi import FastAPI\napp=FastAPI()\n@app.get("/api/lalm_station/sync")\ndef sync():return {}\n'
    patched = patch_station(source)
    assert patch_station(patched) == patched and "native-model-control" in patched
    compile(patched, "station.py", "exec")
    # Simulate route registration without requiring FastAPI on CI runners.
    # This caught the deployed 422 regression: a postponed string annotation
    # is not recognized as the special Request injection type.
    import sys
    from types import ModuleType
    fake_fastapi = ModuleType("fastapi")
    class FakeRequest:
        pass
    fake_fastapi.Request = FakeRequest
    fake_responses = ModuleType("fastapi.responses")
    fake_responses.JSONResponse = lambda content,status_code=200: (content,status_code)
    old_fastapi = sys.modules.get("fastapi")
    old_responses = sys.modules.get("fastapi.responses")
    class FakeRouter:
        def add_api_route(self,route,handler,**kwargs):
            self.route=route
            self.handler=handler
            self.kwargs=kwargs
    router=FakeRouter()
    try:
        sys.modules["fastapi"]=fake_fastapi
        sys.modules["fastapi.responses"]=fake_responses
        install(router)
        assert router.route=="/api/lalm_station/native-model-control"
        assert router.handler.__annotations__["request"] is FakeRequest
    finally:
        if old_fastapi is None:sys.modules.pop("fastapi",None)
        else:sys.modules["fastapi"]=old_fastapi
        if old_responses is None:sys.modules.pop("fastapi.responses",None)
        else:sys.modules["fastapi.responses"]=old_responses
    print("SWRLZ_NATIVE_CHECKPOINT_CONTROLS_OK")


if __name__ == "__main__":
    selftest()
