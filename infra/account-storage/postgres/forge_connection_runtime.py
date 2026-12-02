"""Candidate owner-approved v2 device routes and restricted QA projections.

Install explicitly with the production first-party login verifier, encrypted
grant store and existing native-project service. Does not mint account cookies,
change the legacy Codex API, or authorize ordinary account routes.
"""
from __future__ import annotations
import re
import secrets
import threading
import time
from fastapi import HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from pathlib import Path
from starlette.concurrency import run_in_threadpool
from forge_agent_runtime import origin, body, code_key, digest, response, fail, CODE_ALPHABET
from forge_connection_policy import Denied, Conflict, PROJECT_ID, READ, WRITE, QA
from forge_connection_invites import Invitations

PREFIX = "/api/forge/connections"
DEVICE = re.compile(r"[A-Za-z0-9_-]{43}")
TTL = 300
CAP = 128

def guarded(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except Denied:fail(403,"CONNECTION_DENIED")
    except Conflict:fail(409,"CONNECTION_CONFLICT")

def install_station(app, *, station_store, legacy_authenticate, load_login):
    """Register the candidate using the existing StationStore instance.

    The caller supplies a configured StationStore or its lazy factory and existing
    first-party verifier. This function does not migrate storage, start a
    service, change login behavior, or create credentials.
    Replace the previous standalone agent registration; do not append to it.
    """
    from forge_connection_store import PostgresGrantCAS
    from forge_connection_policy import Grants
    import forge_agent_runtime as legacy
    import forge_project_runtime as projects
    occupied = {getattr(route, "path", "") for route in app.routes}
    if any(path == "/forge/agent" or path == "/forge/connections"
           or path == "/forge/qa"
           or path.startswith(("/api/forge/agent/", "/api/forge/connections/", "/api/forge/qa/"))
           for path in occupied):
        raise RuntimeError("Connected Agents routes already registered")
    owners = PostgresGrantCAS(lambda: (station_store() if callable(station_store) else station_store).store)
    grants = Grants(owners)
    legacy.install(app, legacy_authenticate, load_login,
                   connection_grants=grants, connection_owners=owners)
    install(app, grants=grants, owners=owners, projects=projects,
            legacy_authenticate=legacy_authenticate, load_login=load_login)


def install(app, *, grants, owners, projects, legacy_authenticate, load_login, clock=time.time):
    lock = threading.RLock()
    pending = {}
    codes = {}
    attempts = {}
    invites = Invitations(clock)

    def prune():
        t = clock()
        for key,row in tuple(pending.items()):
            if row["expiresAt"]<=t:
                codes.pop(row["codeDigest"],None)
                del pending[key]
        for owner,(_,until) in tuple(attempts.items()):
            if until<=t:del attempts[owner]

    def root(request):
        if any(h in request.headers for h in ("x-swrlz-agent-session","x-swrlz-forge-session","x-swrlz-qa-session")):
            fail(403,"CONNECTION_FIRST_PARTY_REQUIRED")
        sid,user=legacy_authenticate(request)
        if not isinstance(sid,str) or not isinstance(user,dict) or not isinstance(user.get("id"),str):
            fail(401,"CONNECTION_LOGIN_REQUIRED")
        verified=load_login(sid)
        if not verified or verified.get("id")!=user["id"]:fail(401,"CONNECTION_LOGIN_REQUIRED")
        return sid,guarded(owners.resolve_owner,user["id"])

    def review(owner,code):
        prune()
        n,until=attempts.get(owner,(0,clock()+TTL))
        if n>=15:fail(429,"CONNECTION_REVIEW_LIMIT")
        if owner not in attempts and len(attempts)>=CAP:fail(503,"CONNECTION_CAPACITY")
        attempts[owner]=(n+1,until)
        key=codes.get(code_key(code));row=pending.get(key)
        if not row or row["state"]!="pending":fail(404,"CONNECTION_REQUEST_NOT_FOUND")
        return key,row

    @app.get("/forge/connections")
    def connections_page():
        return FileResponse(Path(__file__).with_name("forge_connections.html"),media_type="text/html",
            headers={"Cache-Control":"private, no-store","Content-Security-Policy":"frame-ancestors 'none'",
                     "Referrer-Policy":"no-referrer"})

    @app.post(PREFIX+"/device/start")
    async def start(request:Request):
        origin(request);data=await body(request)
        if set(data)!={"kind","persistent","scopes"}:fail(400,"CONNECTION_FIELDS")
        kind=data["kind"];persistent=data["persistent"];values=data["scopes"]
        if type(persistent) is not bool or not isinstance(values,list) or not all(isinstance(v,str) for v in values):
            fail(400,"CONNECTION_FIELDS")
        scopes=frozenset(values)
        if len(scopes)!=len(values):fail(400,"CONNECTION_SCOPE")
        if kind=="chromium":
            if persistent or scopes!=QA:fail(400,"CONNECTION_SCOPE")
        elif kind=="codex":
            if scopes not in (READ,WRITE):fail(400,"CONNECTION_SCOPE")
        else:fail(400,"CONNECTION_KIND")
        with lock:
            prune()
            if len(pending)>=CAP:fail(503,"CONNECTION_CAPACITY")
            device=secrets.token_urlsafe(32);key=digest(device)
            while True:
                code="".join(secrets.choice(CODE_ALPHABET) for _ in range(10));hashed=digest(code)
                if hashed not in codes:break
            pending[key]={"codeDigest":hashed,"kind":kind,"persistentRequested":persistent,
                "requested":sorted(scopes),"expiresAt":clock()+TTL,"nextPoll":0,"state":"pending"}
            codes[hashed]=key
        return response({"deviceCode":device,"userCode":code[:5]+"-"+code[5:],
                         "expiresIn":TTL,"interval":3})

    @app.post(PREFIX+"/device/inspect")
    async def inspect(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode"}:fail(400,"CONNECTION_FIELDS")
        with lock:
            _,row=review(owner,data["userCode"])
            return response({k:row[k] for k in ("kind","persistentRequested","requested","expiresAt")})

    @app.post(PREFIX+"/device/approve")
    async def approve(request:Request):
        origin(request,first_party=True);sid,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode","projects","scopes","persistent"}:fail(400,"CONNECTION_FIELDS")
        chosen=data["projects"];values=data["scopes"];persistent=data["persistent"]
        if (not isinstance(chosen,list) or len(chosen)>32 or
            not all(isinstance(p,str) and PROJECT_ID.fullmatch(p) for p in chosen) or
            len(set(chosen))!=len(chosen) or not isinstance(values,list) or
            not all(isinstance(v,str) for v in values) or len(set(values))!=len(values) or
            type(persistent) is not bool):fail(400,"CONNECTION_FIELDS")
        allowed=frozenset(values)
        with lock:
            key,row=review(owner,data["userCode"])
            if not allowed<=set(row["requested"]) or (persistent and not row["persistentRequested"]):
                fail(403,"CONNECTION_SCOPE")
            if row["kind"]=="chromium":
                if persistent or allowed!=QA:fail(403,"CONNECTION_SCOPE")
            elif allowed not in (READ,WRITE) or not chosen:fail(403,"CONNECTION_SCOPE")
        google=await run_in_threadpool(guarded,owners.google_owner,owner)
        listing=await run_in_threadpool(projects.list_projects,google) if chosen else {"projects":[]}
        if not set(chosen)<={p["id"] for p in listing["projects"]}:fail(404,"CONNECTION_PROJECT_NOT_FOUND")
        with lock:
            prune()
            if pending.get(key) is not row or row["state"]!="pending":fail(409,"CONNECTION_REQUEST_CHANGED")
            row.update(state="approved",owner=owner,rootSid=sid,projects=chosen,scopes=sorted(allowed),persistent=persistent)
            codes.pop(row["codeDigest"],None)
        return response({"approved":True})

    @app.post(PREFIX+"/device/deny")
    async def deny(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode"}:fail(400,"CONNECTION_FIELDS")
        with lock:
            _,row=review(owner,data["userCode"])
            row["state"]="denied";codes.pop(row["codeDigest"],None)
        return response({"denied":True})

    @app.post(PREFIX+"/device/token")
    async def token(request:Request):
        origin(request);data=await body(request)
        if set(data)!={"deviceCode"} or not isinstance(data["deviceCode"],str) or not DEVICE.fullmatch(data["deviceCode"]):
            fail(400,"CONNECTION_DEVICE_INVALID")
        key=digest(data["deviceCode"])
        with lock:
            prune();row=pending.get(key)
            if not row:fail(404,"CONNECTION_DEVICE_EXPIRED")
            if row["nextPoll"]>clock():fail(429,"CONNECTION_POLL_LIMIT")
            row["nextPoll"]=clock()+3
            if row["state"]=="pending":return response({"status":"authorization_pending"},202)
            if row["state"]!="approved":fail(403,"CONNECTION_DENIED")
            # Consume before grant issuance. If issuance/response fails the owner
            # can revoke any resulting grant; no duplicate redeem is possible.
            del pending[key]
        verified=await run_in_threadpool(load_login,row["rootSid"])
        google=await run_in_threadpool(guarded,owners.google_owner,row["owner"])
        if not verified or verified.get("id")!=google:fail(401,"CONNECTION_LOGIN_REQUIRED")
        if row["projects"]:
            listing=await run_in_threadpool(projects.list_projects,google)
            if not set(row["projects"])<={p["id"] for p in listing["projects"]}:fail(404,"CONNECTION_PROJECT_NOT_FOUND")
        result=await run_in_threadpool(guarded,grants.issue,row["owner"],kind=row["kind"],
            projects=row["projects"],scopes=row["scopes"],persistent=row["persistent"])
        return response(result)

    @app.post(PREFIX+"/invitations")
    async def create_invitation(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"kind","projects","scopes","persistent"}:fail(400,"CONNECTION_FIELDS")
        chosen=data["projects"]
        if (not isinstance(chosen,list) or len(chosen)>32
            or not all(isinstance(p,str) and PROJECT_ID.fullmatch(p) for p in chosen)
            or len(set(chosen))!=len(chosen)):fail(400,"CONNECTION_FIELDS")
        google=await run_in_threadpool(guarded,owners.google_owner,owner)
        if chosen:
            listing=await run_in_threadpool(projects.list_projects,google)
            if not set(chosen)<={p["id"] for p in listing["projects"]}:fail(404,"CONNECTION_PROJECT_NOT_FOUND")
        result=guarded(invites.create,owner,kind=data["kind"],projects=chosen,
                       scopes=data["scopes"],persistent=data["persistent"])
        return response(result)

    @app.get(PREFIX+"/invitations")
    def list_invitations(request:Request):
        _,owner=root(request)
        return response({"invitations":guarded(invites.list,owner)})

    @app.post(PREFIX+"/invitations/cancel")
    async def cancel_invitation(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"invitationId"}:fail(400,"CONNECTION_FIELDS")
        guarded(invites.cancel,owner,data["invitationId"])
        return response({"cancelled":True})

    @app.post(PREFIX+"/invitations/claim")
    async def claim_invitation(request:Request):
        origin(request);data=await body(request)
        if set(data)!={"invitationCode","kind"}:fail(400,"CONNECTION_FIELDS")
        # The invitation is consumed before issuing a capability. The caller
        # cannot request or override authority during redemption.
        row=guarded(invites.consume,data["invitationCode"],data["kind"])
        google=await run_in_threadpool(guarded,owners.google_owner,row["owner"])
        if row["projects"]:
            listing=await run_in_threadpool(projects.list_projects,google)
            if not set(row["projects"])<={p["id"] for p in listing["projects"]}:fail(404,"CONNECTION_PROJECT_NOT_FOUND")
        result=await run_in_threadpool(guarded,grants.issue,row["owner"],kind=row["kind"],
            projects=row["projects"],scopes=row["scopes"],persistent=row["persistent"])
        return response(result)

    @app.post(PREFIX+"/refresh")
    async def refresh(request:Request):
        origin(request);data=await body(request)
        if set(data)!={"refreshToken"}:fail(400,"CONNECTION_FIELDS")
        return response(await run_in_threadpool(guarded,grants.rotate,data["refreshToken"]))

    @app.get(PREFIX+"/grants")
    def list_connections(request:Request):
        _,owner=root(request)
        return response({"grants":guarded(grants.list,owner)})

    @app.post(PREFIX+"/grants/revoke")
    async def revoke(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"grantId"}:fail(400,"CONNECTION_FIELDS")
        await run_in_threadpool(guarded,grants.revoke,owner,data["grantId"])
        return response({"revoked":True})

    def qa(request,project=None):
        # Only this dedicated header and exact allowlisted QA routes work.
        # A browser with an ordinary login or agent token cannot substitute it.
        if "x-swrlz-agent-session" in request.headers or "x-swrlz-forge-session" in request.headers:
            fail(403,"QA_CREDENTIAL_REQUIRED")
        origin(request)
        row=guarded(grants.authorize,request.headers.get("x-swrlz-qa-session",""),
                    method=request.method,path=request.url.path,project=project)
        if row["kind"]!="chromium":fail(403,"QA_CREDENTIAL_REQUIRED")
        return row

    @app.get("/forge/qa")
    def qa_page():
        return FileResponse(Path(__file__).with_name("forge_qa_view.html"),media_type="text/html",
            headers={"Cache-Control":"private, no-store","Content-Security-Policy":"frame-ancestors 'none'; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'",
                     "Referrer-Policy":"no-referrer"})

    @app.get("/api/forge/qa/session")
    def qa_session(request:Request):
        row=qa(request)
        return response({"kind":"chromium","mode":"view-only","expiresAt":row["accessUntil"],
                         "scopes":row["scopes"]})

    @app.get("/api/forge/qa/profile")
    def qa_profile(request:Request):
        qa(request)
        # Deliberate minimum projection: no email, identity key, chats, cookies,
        # profile text, provider tokens or general account authentication.
        return response({"accountConnected":True,"mode":"view-only"})

    @app.get("/api/forge/qa/projects")
    def qa_projects(request:Request):
        row=qa(request);google=guarded(owners.google_owner,row["owner"])
        listing=projects.list_projects(google)
        return response({"projects":[{k:p[k] for k in ("id","name","revision")}
                      for p in listing["projects"] if p["id"] in row["projects"]]})

    @app.get("/api/forge/qa/project")
    def qa_project(request:Request,projectId:str):
        row=qa(request,projectId);google=guarded(owners.google_owner,row["owner"])
        raw,meta=projects.load_project(google,projectId)
        qa(request,projectId)
        return StreamingResponse((raw[i:i+65536] for i in range(0,len(raw),65536)),
            media_type="application/json",headers={"Cache-Control":"private, no-store",
            "Vary":"X-Swrlz-QA-Session","X-SWRLZ-Project-Revision":str(meta["revision"]),
            "X-SWRLZ-Project-SHA256":meta["rawSha256"]})
