"""Optional app-specific device authorization, never a Google login substitute.

A requesting agent proves possession of a private device code; a first-party
Google user approves a separate user code for one existing native project.
Credentials cannot authenticate any ordinary account or provider endpoint.
"""
from __future__ import annotations
import hashlib,json,re,secrets,threading,time
from fastapi import HTTPException,Request
from fastapi.responses import JSONResponse,StreamingResponse,FileResponse
from starlette.concurrency import run_in_threadpool
from pathlib import Path
import forge_project_runtime as projects

ORIGIN="https://swrlz-chat.duckdns.org:8443"
CODE_ALPHABET="ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
DEVICE_TTL=300
GRANT_TTL=3600
POLL_INTERVAL=3
CAP=512
SCOPES={"project.read","project.write"}
_DEVICE=re.compile(r"[A-Za-z0-9_-]{43}")
_GRANT=re.compile(r"sfa1_[A-Za-z0-9_-]{43}")
_ID=re.compile(r"[0-9a-f]{32}")
_lock=threading.RLock()
_pending={}
_codes={}
_grants={}
_attempts={}

def fail(status,code):raise HTTPException(status,code)
def now():return time.time()
def digest(value):return hashlib.sha256(value.encode("ascii")).hexdigest()
def response(value,status=200):
    return JSONResponse(value,status_code=status,headers={"Cache-Control":"private, no-store"})

def prune():
    t=now()
    for key,row in tuple(_pending.items()):
        if row["expiresAt"]<=t:
            _codes.pop(row["userDigest"],None);del _pending[key]
    for key,row in tuple(_grants.items()):
        if row["expiresAt"]<=t:del _grants[key]
    for key,(_,until) in tuple(_attempts.items()):
        if until<=t:del _attempts[key]

def origin(request,*,first_party=False):
    value=request.headers.get("origin")
    if (first_party and value!=ORIGIN) or (value is not None and value!=ORIGIN):
        fail(403,"AGENT_ORIGIN_DENIED")

async def body(request,maximum=4096):
    if request.headers.get("content-type","").split(";",1)[0].strip().lower()!="application/json":
        fail(415,"AGENT_JSON_REQUIRED")
    parts=[];size=0
    async for chunk in request.stream():
        size+=len(chunk)
        if size>maximum:fail(413,"AGENT_BODY_TOO_LARGE")
        parts.append(chunk)
    try:value=json.loads(b"".join(parts))
    except (ValueError,UnicodeError):fail(400,"AGENT_INVALID_JSON")
    if not isinstance(value,dict):fail(400,"AGENT_OBJECT_REQUIRED")
    return value

def scopes(value):
    if not isinstance(value,list) or not 1<=len(value)<=2 or not all(isinstance(x,str) and x in SCOPES for x in value) or len(set(value))!=len(value) or "project.read" not in value:
        fail(400,"AGENT_SCOPE_INVALID")
    return sorted(value)

def code_key(value):
    if not isinstance(value,str):fail(400,"AGENT_CODE_INVALID")
    value=value.strip().upper().replace("-","").replace(" ","")
    if len(value)!=10 or any(c not in CODE_ALPHABET for c in value):fail(400,"AGENT_CODE_INVALID")
    return digest(value)

def bounded_attempt(owner):
    prune()
    n,until=_attempts.get(owner,(0,now()+DEVICE_TTL))
    if n>=15:fail(429,"AGENT_APPROVAL_RATE_LIMIT")
    if owner not in _attempts and len(_attempts)>=CAP:fail(503,"AGENT_CAPACITY")
    _attempts[owner]=(n+1,until)

def install(app,legacy_authenticate,load_login,*,connection_grants=None,connection_owners=None):
    if (connection_grants is None)!=(connection_owners is None):
        raise ValueError("Both v2 authorization dependencies required")
    def root(request):
        if "x-swrlz-forge-session" in request.headers or "x-swrlz-agent-session" in request.headers:
            fail(403,"AGENT_FIRST_PARTY_LOGIN_REQUIRED")
        sid,user=legacy_authenticate(request)
        if not isinstance(sid,str) or not isinstance(user,dict) or not str(user.get("id","")).startswith("google:"):
            fail(401,"AGENT_GOOGLE_LOGIN_REQUIRED")
        verified=load_login(sid)
        if not verified or verified.get("id")!=user["id"]:fail(401,"AGENT_GOOGLE_LOGIN_REQUIRED")
        return sid,user["id"]

    def grant(request,required="project.read"):
        token=request.headers.get("x-swrlz-agent-session","")
        if connection_grants is not None and token.startswith("swa2_"):
            from forge_connection_policy import Denied, Conflict
            origin(request)
            try:
                # Resolve approved projects without accepting a general account login.
                session=connection_grants.authorize(token,method="GET",path="/api/forge/agent/session")
                if session["kind"]!="codex":fail(403,"AGENT_SCOPE_DENIED")
                selected=request.query_params.get("projectId")
                if selected is None and len(session["projects"])==1:selected=session["projects"][0]
                row=connection_grants.authorize(token,method=request.method,path=request.url.path,project=selected)
                if required not in row["scopes"]:fail(403,"AGENT_SCOPE_DENIED")
                owner=connection_owners.google_owner(row["owner"])
            except Denied:fail(403,"AGENT_GRANT_INVALID")
            except Conflict:fail(409,"AGENT_GRANT_CHANGED")
            return {"grantId":row["grantId"],"agentName":"Codex","owner":owner,
                    "projectId":selected,"scopes":list(row["scopes"]),"expiresAt":row["accessUntil"],
                    "projects":list(row["projects"]),"persistent":row["persistent"]}
        if not _GRANT.fullmatch(token):fail(401,"AGENT_GRANT_REQUIRED")
        key=digest(token)
        with _lock:
            prune();row=_grants.get(key)
            if row is None:fail(401,"AGENT_GRANT_INVALID")
            if required not in row["scopes"]:fail(403,"AGENT_SCOPE_DENIED")
            snapshot=dict(row)
        verified=load_login(snapshot["rootSid"])
        if not verified or verified.get("id")!=snapshot["owner"]:
            with _lock:_grants.pop(key,None)
            fail(401,"AGENT_ROOT_LOGIN_REVOKED")
        with _lock:
            if _grants.get(key)!=row or row["expiresAt"]<=now():fail(401,"AGENT_GRANT_INVALID")
        return snapshot

    @app.get("/forge/agent")
    def agent_page():
        return FileResponse(Path(__file__).with_name("forge_agent.html"),media_type="text/html",
            headers={"Cache-Control":"no-store","Content-Security-Policy":"frame-ancestors 'none'","Referrer-Policy":"no-referrer"})

    @app.post("/api/forge/agent/device/start")
    async def start(request:Request):
        origin(request)
        data=await body(request)
        if set(data)-{"agentName","scopes"}:fail(400,"AGENT_FIELDS_INVALID")
        name=data.get("agentName","Codex")
        if not isinstance(name,str) or not 1<=len(name.strip())<=80 or any(ord(c)<32 for c in name):fail(400,"AGENT_NAME_INVALID")
        requested=scopes(data.get("scopes",["project.read"]))
        with _lock:
            prune()
            if len(_pending)>=CAP:fail(503,"AGENT_CAPACITY")
            device=secrets.token_urlsafe(32);key=digest(device)
            while True:
                code="".join(secrets.choice(CODE_ALPHABET) for _ in range(10));hashed=digest(code)
                if hashed not in _codes:break
            _pending[key]={"userDigest":hashed,"agentName":name.strip(),"requested":requested,
                "state":"pending","expiresAt":now()+DEVICE_TTL,"nextPoll":0}
            _codes[hashed]=key
        return response({"deviceCode":device,"userCode":code[:5]+"-"+code[5:],
            "verificationUri":ORIGIN+"/forge/agent","expiresIn":DEVICE_TTL,"interval":POLL_INTERVAL})

    @app.post("/api/forge/agent/device/inspect")
    async def inspect_code(request:Request):
        origin(request,first_party=True)
        _,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode"}:fail(400,"AGENT_FIELDS_INVALID")
        with _lock:
            bounded_attempt(owner);key=_codes.get(code_key(data["userCode"]));row=_pending.get(key)
            if row is None or row["state"]!="pending":fail(404,"AGENT_REQUEST_NOT_FOUND")
            view={k:row[k] for k in ("agentName","requested","expiresAt")}
        return response(view)

    @app.post("/api/forge/agent/device/approve")
    async def approve(request:Request):
        origin(request,first_party=True)
        sid,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode","projectId","scopes"}:fail(400,"AGENT_FIELDS_INVALID")
        selected=data["projectId"]
        if not isinstance(selected,str) or not _ID.fullmatch(selected):fail(400,"AGENT_PROJECT_INVALID")
        allowed=scopes(data["scopes"])
        with _lock:
            bounded_attempt(owner);key=_codes.get(code_key(data["userCode"]));row=_pending.get(key)
            if row is None or row["state"]!="pending":fail(404,"AGENT_REQUEST_NOT_FOUND")
            if not set(allowed)<=set(row["requested"]):fail(403,"AGENT_SCOPE_DENIED")
        listing=await run_in_threadpool(projects.list_projects,owner)
        if not any(p["id"]==selected for p in listing["projects"]):fail(404,"AGENT_PROJECT_NOT_FOUND")
        with _lock:
            prune()
            if _pending.get(key) is not row or row["state"]!="pending":fail(409,"AGENT_REQUEST_CHANGED")
            row.update(state="approved",rootSid=sid,owner=owner,projectId=selected,scopes=allowed)
            _codes.pop(row["userDigest"],None)
        return response({"approved":True,"projectId":selected,"scopes":allowed})

    @app.post("/api/forge/agent/device/deny")
    async def deny(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"userCode"}:fail(400,"AGENT_FIELDS_INVALID")
        with _lock:
            bounded_attempt(owner);key=_codes.get(code_key(data["userCode"]));row=_pending.get(key)
            if not row or row["state"]!="pending":fail(404,"AGENT_REQUEST_NOT_FOUND")
            row["state"]="denied";_codes.pop(row["userDigest"],None)
        return response({"denied":True})

    @app.post("/api/forge/agent/device/token")
    async def redeem(request:Request):
        origin(request)
        data=await body(request)
        if set(data)!={"deviceCode"} or not isinstance(data["deviceCode"],str) or not _DEVICE.fullmatch(data["deviceCode"]):fail(400,"AGENT_DEVICE_CODE_INVALID")
        key=digest(data["deviceCode"])
        with _lock:
            prune();row=_pending.get(key)
            if not row:fail(404,"AGENT_DEVICE_EXPIRED_OR_CONSUMED")
            if row["nextPoll"]>now():fail(429,"AGENT_POLL_TOO_FAST")
            row["nextPoll"]=now()+POLL_INTERVAL
            if row["state"]=="pending":return response({"status":"authorization_pending"},202)
            if row["state"]=="denied":
                del _pending[key];fail(403,"AGENT_ACCESS_DENIED")
            root_sid,owner=row["rootSid"],row["owner"]
        verified=await run_in_threadpool(load_login,root_sid)
        if not verified or verified.get("id")!=owner:fail(401,"AGENT_ROOT_LOGIN_REVOKED")
        with _lock:
            prune()
            if _pending.get(key) is not row or row["state"]!="approved":fail(409,"AGENT_REQUEST_CHANGED")
            if len(_grants)>=CAP:fail(503,"AGENT_CAPACITY")
            token="sfa1_"+secrets.token_urlsafe(32);grant_id=secrets.token_hex(16)
            record={k:row[k] for k in ("agentName","rootSid","owner","projectId","scopes")}
            record.update(grantId=grant_id,expiresAt=now()+GRANT_TTL)
            _grants[digest(token)]=record;del _pending[key]
        return response({"accessToken":token,"tokenType":"Swrlz-Agent","grantId":grant_id,"expiresIn":GRANT_TTL,
            "projectId":record["projectId"],"scopes":record["scopes"]})

    @app.get("/api/forge/agent/grants")
    def grants(request:Request):
        _,owner=root(request)
        with _lock:
            prune()
            return response({"grants":[{k:r[k] for k in ("grantId","agentName","projectId","scopes","expiresAt")}
                for r in _grants.values() if r["owner"]==owner]})

    @app.post("/api/forge/agent/grants/revoke")
    async def revoke(request:Request):
        origin(request,first_party=True);_,owner=await run_in_threadpool(root,request)
        data=await body(request)
        if set(data)!={"grantId"} or not isinstance(data["grantId"],str) or not _ID.fullmatch(data["grantId"]):fail(400,"AGENT_GRANT_INVALID")
        with _lock:
            prune()
            match=next((k for k,r in _grants.items() if r["grantId"]==data["grantId"] and r["owner"]==owner),None)
            if not match:fail(404,"AGENT_GRANT_NOT_FOUND")
            del _grants[match]
        return response({"revoked":True})

    @app.get("/api/forge/agent/session")
    def agent_session(request:Request):
        row=grant(request)
        return response({k:row[k] for k in ("grantId","agentName","projectId","scopes","expiresAt","projects","persistent") if k in row})

    @app.get("/api/forge/agent/project")
    async def agent_read(request:Request):
        row=await run_in_threadpool(grant,request)
        raw,meta=await run_in_threadpool(projects.load_project,row["owner"],row["projectId"])
        return StreamingResponse((raw[i:i+65536] for i in range(0,len(raw),65536)),media_type="application/json",
            headers={"Cache-Control":"no-store, private","Vary":"X-Swrlz-Agent-Session",
              "X-SWRLZ-Project-Revision":str(meta["revision"]),"X-SWRLZ-Project-SHA256":meta["rawSha256"]})

    @app.put("/api/forge/agent/project")
    async def agent_write(request:Request):
        origin(request)
        row=await run_in_threadpool(grant,request,"project.write")
        expected=request.headers.get("if-match","")
        if not expected.isascii() or not expected.isdigit() or len(expected)>16 or int(expected)<1:fail(400,"AGENT_EXPECTED_REVISION_REQUIRED")
        if request.headers.get("content-type","").split(";",1)[0].strip().lower()!="application/json":fail(415,"AGENT_JSON_REQUIRED")
        parts=[];size=0
        async for chunk in request.stream():
            size+=len(chunk)
            if size>projects.RAW_MAX:fail(413,"AGENT_PROJECT_TOO_LARGE")
            parts.append(chunk)
        raw=b"".join(parts)
        listing=await run_in_threadpool(projects.list_projects,row["owner"])
        current=next((p for p in listing["projects"] if p["id"]==row["projectId"]),None)
        if current is None:fail(404,"AGENT_PROJECT_NOT_FOUND")
        if current["revision"]!=int(expected):fail(409,"AGENT_PROJECT_REVISION_CHANGED")
        checksum=hashlib.sha256(raw).hexdigest()
        plan={"name":current["name"],"projectId":row["projectId"],"expectedRevision":int(expected),"codec":"identity",
            "rawBytes":len(raw),"encodedBytes":len(raw),"rawSha256":checksum,"encodedSha256":checksum}
        await run_in_threadpool(projects._decode_native,raw,plan)
        await run_in_threadpool(grant,request,"project.write")
        upload=await run_in_threadpool(projects.begin_upload,row["owner"],plan)
        try:
            for index in range(upload["parts"]):
                await run_in_threadpool(grant,request,"project.write")
                await run_in_threadpool(projects.put_part,row["owner"],upload["uploadId"],index,
                    raw[index*projects.PART_BYTES:(index+1)*projects.PART_BYTES])
            await run_in_threadpool(grant,request,"project.write")
            result=await run_in_threadpool(projects.commit_upload,row["owner"],upload["uploadId"])
            return response(result)
        except BaseException:
            try:await run_in_threadpool(projects.cancel_upload,row["owner"],upload["uploadId"])
            except Exception:pass
            raise
