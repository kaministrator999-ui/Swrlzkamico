#!/usr/bin/env python3
"""§E Codex client. Uses only the existing selected-project grant API."""
import argparse
import contextlib
import fcntl
import getpass
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import ssl
import stat
import sys
import tempfile
import time
import urllib.request
import urllib.error

ORIGIN="https://swrlz-chat.duckdns.org:8443"
PREFIX="/api/forge/agent"
MAX=96*1024*1024
STATE=Path.home()/".config/swrlz-forge-codex/session.json"
TOKEN=re.compile(r"(?:sfa1_[A-Za-z0-9_-]{43}|swa2_[0-9a-f]{32}_[0-9a-f]{32}_[A-Za-z0-9_-]{43})")
REFRESH=re.compile(r"swr2_[0-9a-f]{32}_[0-9a-f]{32}_[A-Za-z0-9_-]{43}")
DEVICE=re.compile(r"[A-Za-z0-9_-]{43}")
ID=re.compile(r"[a-f0-9]{32}")
SHA=re.compile(r"[a-f0-9]{64}")

class ClientError(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None

def request(path,method="GET",payload=None,token=None,revision=None,project=None):
    if path in ("/device/start","/device/token","/session","/project"):
        endpoint=PREFIX+path
    elif path in ("/connections/device/start","/connections/device/token","/connections/refresh","/connections/invitations/claim"):
        endpoint="/api/forge"+path
    else:raise ClientError("Unknown API operation")
    if project is not None:
        if path not in ("/project","/session") or not ID.fullmatch(project):
            raise ClientError("Invalid selected project")
        endpoint+="?projectId="+project
    headers={"Accept":"application/json"}
    user=os.environ.get("SWRLZ_INGRESS_USER")
    password=os.environ.get("SWRLZ_INGRESS_PASSWORD")
    if bool(user)!=bool(password):
        raise ClientError("Configure both ingress environment variables in the authorized client environment.")
    if user and password:
        headers["Authorization"]="Basic "+base64.b64encode((user+":"+password).encode()).decode("ascii")
    if token:
        if not TOKEN.fullmatch(token):raise ClientError("Invalid stored agent grant")
        headers["X-Swrlz-Agent-Session"]=token
    data=None
    if payload is not None:
        headers["Content-Type"]="application/json"
        data=payload if isinstance(payload,bytes) else json.dumps(payload,separators=(",",":")).encode()
    if revision is not None:headers["If-Match"]=str(revision)
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    req=urllib.request.Request(ORIGIN+endpoint,data=data,headers=headers,method=method)
    try:
        with opener.open(req,timeout=60) as result:
            raw=result.read(MAX+1)
            if len(raw)>MAX:raise ClientError("Server response exceeds native project limit")
            return result.status,raw,result.headers
    except urllib.error.HTTPError as exc:
        code=exc.code
        detail=exc.read(8192)
        if code==401 and exc.headers.get("WWW-Authenticate","").lower().startswith("basic"):
            raise ClientError("Server ingress requires its existing Basic credentials. Configure them privately in the Codex environment; never paste them into chat.")
        try:
            label=json.loads(detail).get("detail","")
        except (ValueError,AttributeError):label=""
        if not isinstance(label,str) or not re.fullmatch(r"[A-Z0-9_]{1,100}",label):label=""
        raise ClientError("Request rejected: HTTP "+str(code)+(" "+label if label else "")) from None
    except (urllib.error.URLError,TimeoutError) as exc:
        raise ClientError("Could not reach §E with verified HTTPS. Check network permissions and server certificate.") from None

def read_state(path=STATE):
    if path.parent.is_symlink() or path.is_symlink():raise ClientError("Unsafe session path")
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    except FileNotFoundError:raise ClientError("No local session; run start first.")
    with os.fdopen(fd,"r",encoding="utf-8") as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or stat.S_IMODE(st.st_mode)&0o077:
            raise ClientError("Session file must be private (0600).")
        data=json.load(stream)
    if not isinstance(data,dict):raise ClientError("Invalid session file")
    return data

def write_state(data,path=STATE):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.parent.is_symlink() or path.parent.stat().st_uid!=os.getuid() or stat.S_IMODE(path.parent.stat().st_mode)&0o077:
        raise ClientError("Session directory must be owned by you and private (0700).")
    fd,tmp=tempfile.mkstemp(prefix=".session-",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as out:
            json.dump(data,out);out.flush();os.fsync(out.fileno())
        os.replace(tmp,path)
        directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(directory)
        finally:os.close(directory)
    finally:Path(tmp).unlink(missing_ok=True)

@contextlib.contextmanager
def session_lock(path=STATE):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.parent.is_symlink() or path.parent.stat().st_uid!=os.getuid() or stat.S_IMODE(path.parent.stat().st_mode)&0o077:
        raise ClientError("Session directory must be private (0700).")
    fd=os.open(path.parent/"session.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or stat.S_IMODE(st.st_mode)&0o077:
            raise ClientError("Unsafe session lock")
        fcntl.flock(fd,fcntl.LOCK_EX)
        yield
    finally:os.close(fd)

def parsed(raw):
    try:data=json.loads(raw)
    except (UnicodeError,ValueError):raise ClientError("Unexpected server reply") from None
    if not isinstance(data,dict):raise ClientError("Unexpected server reply")
    return data

def start(write=False,persistent=False):
    if persistent:
        scopes=["project.read","project.write"] if write else ["project.read"]
        _,raw,_=request("/connections/device/start","POST",{"kind":"codex","persistent":True,"scopes":scopes})
        d=parsed(raw)
        if not DEVICE.fullmatch(d.get("deviceCode","")) or not re.fullmatch(r"[A-Z2-9]{5}-[A-Z2-9]{5}",d.get("userCode","")):
            raise ClientError("Unexpected device request")
        write_state({"version":2,"deviceCode":d["deviceCode"],"expiresAt":time.time()+min(300,int(d["expiresIn"])),"requested":scopes})
        print("Open "+ORIGIN+"/forge/connections")
        print("Enter this code: "+d["userCode"])
        print("Review selected projects and persistent access, then run finish.")
        return
    _,raw,_=request("/device/start","POST",{"agentName":"Codex","scopes":["project.read","project.write"] if write else ["project.read"]})
    d=parsed(raw)
    if not DEVICE.fullmatch(d.get("deviceCode","")) or not re.fullmatch(r"[A-Z2-9]{5}-[A-Z2-9]{5}",d.get("userCode","")) or d.get("verificationUri")!=ORIGIN+"/forge/agent":
        raise ClientError("Unexpected device request")
    write_state({"deviceCode":d["deviceCode"],"expiresAt":time.time()+min(300,int(d["expiresIn"]))})
    print("Open "+ORIGIN+"/forge/agent")
    print("Enter this code: "+d["userCode"])
    print("Approve a saved project, then run finish. Code expires in five minutes.")

def finish():
    s=read_state()
    if time.time()>=s.get("expiresAt",0) or not DEVICE.fullmatch(s.get("deviceCode","")):raise ClientError("No valid pending request; run start again.")
    status,raw,_=request("/connections/device/token" if s.get("version")==2 else "/device/token","POST",{"deviceCode":s["deviceCode"]})
    if status==202:
        print("Approval pending. Try finish after the owner approves (at least three seconds between attempts).")
        return
    d=parsed(raw)
    if s.get("version")==2:
        state=v2_state(d,s)
        write_state(state)
        print("Connected · "+str(len(state["projects"]))+" approved project(s) · "+", ".join(state["scopes"]))
        if state["projectId"] is None:print("Choose a project with select PROJECT_ID.")
        return
    if not TOKEN.fullmatch(d.get("accessToken","")) or not ID.fullmatch(d.get("projectId","")) or not ID.fullmatch(d.get("grantId","")):
        raise ClientError("Invalid grant reply")
    scopes=d.get("scopes",[])
    if "project.read" not in scopes or not set(scopes)<={"project.read","project.write"}:raise ClientError("Unexpected grant scopes")
    write_state({"accessToken":d["accessToken"],"expiresAt":time.time()+min(3600,int(d["expiresIn"])),"projectId":d["projectId"],"grantId":d["grantId"],"scopes":scopes})
    print("Connected to selected project "+d["projectId"]+" · "+", ".join(scopes))

def v2_state(d,prior):
    access=d.get("accessToken","");refresh=d.get("refreshToken")
    projects=d.get("projects");scopes=d.get("scopes");grant=d.get("grantId","")
    if (not isinstance(access,str) or not access.startswith("swa2_") or not TOKEN.fullmatch(access)
        or not isinstance(grant,str) or not ID.fullmatch(grant)
        or not isinstance(projects,list) or not projects or len(projects)>32
        or not all(isinstance(p,str) and ID.fullmatch(p) for p in projects)
        or len(set(projects))!=len(projects) or not isinstance(scopes,list)
        or not all(isinstance(p,str) for p in scopes)
        or set(scopes) not in ({"project.read"},{"project.read","project.write"})
        or not set(scopes)<=set(prior.get("requested",prior.get("scopes",[])))
        or type(d.get("persistent")) is not bool):
        raise ClientError("Invalid v2 grant reply")
    if d["persistent"]:
        if not isinstance(refresh,str) or not REFRESH.fullmatch(refresh):
            raise ClientError("Invalid refresh credential")
    elif refresh is not None:raise ClientError("Unexpected refresh credential")
    if access.split("_")[2]!=grant or (refresh and refresh.split("_")[1:3]!=access.split("_")[1:3]):
        raise ClientError("Credential binding mismatch")
    if "grantId" in prior and (grant!=prior["grantId"] or projects!=prior["projects"] or scopes!=prior["scopes"] or d["persistent"]!=prior["persistent"]):
        raise ClientError("Renewed grant changed its approved authority")
    expiry=min(time.time()+3600,float(d["accessUntil"]))
    if expiry<=time.time():raise ClientError("Grant already expired")
    selected=prior.get("projectId")
    if selected not in projects:selected=projects[0] if len(projects)==1 else None
    return {"version":2,"accessToken":access,"refreshToken":refresh,"expiresAt":expiry,
            "grantId":grant,"projects":projects,"projectId":selected,"scopes":scopes,"persistent":d["persistent"]}

def read_invitation():
    if not sys.stdin.isatty():
        raise ClientError("Use a private interactive terminal for the invitation.")
    code=getpass.getpass("Private one-time invitation: ").strip()
    if not re.fullmatch(r"swi2_[A-Za-z0-9_-]{43}",code):
        raise ClientError("Invalid invitation format")
    return code

def claim():
    code=read_invitation()
    _,raw,_=request("/connections/invitations/claim","POST",{"invitationCode":code,"kind":"codex"})
    state=v2_state(parsed(raw),{"requested":["project.read","project.write"]})
    write_state(state)
    print("Connected · "+str(len(state["projects"]))+" approved project(s) · "+", ".join(state["scopes"]))
    if state["projectId"] is None:print("Choose a project with select PROJECT_ID.")

def active():
    s=read_state()
    if s.get("version")==2 and s.get("persistent") and time.time()+60>=s.get("expiresAt",0):
        refresh=s.get("refreshToken","")
        if not isinstance(refresh,str) or not REFRESH.fullmatch(refresh):
            raise ClientError("No valid refresh credential; reconnect with owner approval.")
        _,raw,_=request("/connections/refresh","POST",{"refreshToken":refresh})
        s=v2_state(parsed(raw),s);write_state(s)
    if time.time()>=s.get("expiresAt",0) or not TOKEN.fullmatch(s.get("accessToken","")):
        raise ClientError("No active grant. Start a new connection.")
    return s

def selection(s,required=True):
    if s.get("version")!=2:return {}
    project=s.get("projectId")
    if project is None and required:raise ClientError("Choose an approved project using select PROJECT_ID.")
    return {"project":project} if project else {}

def select_project(project):
    s=active()
    if s.get("version")!=2 or project not in s.get("projects",[]):raise ClientError("Project outside approved connection")
    s["projectId"]=project;write_state(s);print("Selected project "+project)

def status():
    s=active();_,raw,_=request("/session",token=s["accessToken"],**selection(s,False));d=parsed(raw)
    if s.get("version")==2 and (d.get("projects")!=s.get("projects") or d.get("grantId")!=s.get("grantId")):
        raise ClientError("Project grant mismatch")
    if d.get("projectId")!=s.get("projectId"):raise ClientError("Project grant mismatch")
    print(json.dumps({k:d.get(k) for k in ("projectId","grantId","scopes","expiresAt","projects","persistent") if k in d},indent=2))

def pull(destination):
    s=active();_,raw,h=request("/project",token=s["accessToken"],**selection(s))
    checksum=h.get("X-SWRLZ-Project-SHA256","");revision=h.get("X-SWRLZ-Project-Revision","")
    if not SHA.fullmatch(checksum) or hashlib.sha256(raw).hexdigest()!=checksum or not revision.isdecimal():
        raise ClientError("Project integrity or revision check failed")
    with open(destination,"xb") as out:out.write(raw)
    print("Saved "+str(destination)+" · revision "+revision+" · SHA256 "+checksum)

def push(source,revision):
    s=active()
    if "project.write" not in s.get("scopes",[]):raise ClientError("Grant is read-only")
    with open(source,"rb") as f:raw=f.read(MAX+1)
    if not raw or len(raw)>MAX:raise ClientError("Invalid project size")
    d=parsed(raw)
    if not all(k in d for k in ("engine","version","project","editor","scene")):raise ClientError("Not a complete native project")
    _,result,_=request("/project","PUT",raw,token=s["accessToken"],revision=revision,**selection(s))
    receipt=parsed(result);p=receipt.get("project",{})
    if receipt.get("durable") is not True or p.get("id")!=s["projectId"] or p.get("revision")!=revision+1 or p.get("rawSha256")!=hashlib.sha256(raw).hexdigest():
        raise ClientError("Publication receipt not confirmed; inspect server state before retrying")
    print("Saved revision "+str(p["revision"])+" · SHA256 "+p["rawSha256"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("start");a.add_argument("--write",action="store_true");a.add_argument("--persistent",action="store_true")
    a=sub.add_parser("select");a.add_argument("project")
    sub.add_parser("finish");sub.add_parser("status");sub.add_parser("claim",help="Enter a private owner-created invitation")
    a=sub.add_parser("pull");a.add_argument("destination",type=Path)
    a=sub.add_parser("push");a.add_argument("source",type=Path);a.add_argument("--revision",required=True,type=int)
    a.add_argument("--confirm",action="store_true",required=True,help="Explicit owner-authorized publication")
    sub.add_parser("forget",help="Remove local credentials; revoke server grant on approval page")
    a=p.parse_args()
    try:
        with session_lock():
            if a.command=="start":start(a.write,a.persistent)
            elif a.command=="select":select_project(a.project)
            elif a.command=="finish":finish()
            elif a.command=="claim":claim()
            elif a.command=="status":status()
            elif a.command=="pull":pull(a.destination)
            elif a.command=="push":
                if a.revision<1:raise ClientError("Revision must be positive")
                push(a.source,a.revision)
            elif a.command=="forget":
                STATE.unlink(missing_ok=True);print("Local session removed. To revoke server access, use "+ORIGIN+"/forge/connections or "+ORIGIN+"/forge/agent")
    except (ClientError,OSError,ValueError) as e:
        print(str(e) if isinstance(e,ClientError) else "Local file or input operation failed.",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":sys.exit(main())
