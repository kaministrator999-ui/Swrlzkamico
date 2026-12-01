#!/usr/bin/env python3
"""§E Codex client. Uses only the existing selected-project grant API."""
import argparse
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
TOKEN=re.compile(r"sfa1_[A-Za-z0-9_-]{43}")
DEVICE=re.compile(r"[A-Za-z0-9_-]{43}")
ID=re.compile(r"[a-f0-9]{32}")
SHA=re.compile(r"[a-f0-9]{64}")

class ClientError(Exception):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None

def request(path,method="GET",payload=None,token=None,revision=None):
    if path not in ("/device/start","/device/token","/session","/project"):
        raise ClientError("Unknown API operation")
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
    req=urllib.request.Request(ORIGIN+PREFIX+path,data=data,headers=headers,method=method)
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
    finally:Path(tmp).unlink(missing_ok=True)

def parsed(raw):
    try:data=json.loads(raw)
    except (UnicodeError,ValueError):raise ClientError("Unexpected server reply") from None
    if not isinstance(data,dict):raise ClientError("Unexpected server reply")
    return data

def start(write=False):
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
    status,raw,_=request("/device/token","POST",{"deviceCode":s["deviceCode"]})
    if status==202:
        print("Approval pending. Try finish after the owner approves (at least three seconds between attempts).")
        return
    d=parsed(raw)
    if not TOKEN.fullmatch(d.get("accessToken","")) or not ID.fullmatch(d.get("projectId","")) or not ID.fullmatch(d.get("grantId","")):
        raise ClientError("Invalid grant reply")
    scopes=d.get("scopes",[])
    if "project.read" not in scopes or not set(scopes)<={"project.read","project.write"}:raise ClientError("Unexpected grant scopes")
    write_state({"accessToken":d["accessToken"],"expiresAt":time.time()+min(3600,int(d["expiresIn"])),"projectId":d["projectId"],"grantId":d["grantId"],"scopes":scopes})
    print("Connected to selected project "+d["projectId"]+" · "+", ".join(scopes))

def active():
    s=read_state()
    if time.time()>=s.get("expiresAt",0) or not TOKEN.fullmatch(s.get("accessToken","")):
        raise ClientError("No active grant. Start a new connection.")
    return s

def status():
    s=active();_,raw,_=request("/session",token=s["accessToken"]);d=parsed(raw)
    if d.get("projectId")!=s.get("projectId"):raise ClientError("Project grant mismatch")
    print(json.dumps({k:d.get(k) for k in ("projectId","grantId","scopes","expiresAt")},indent=2))

def pull(destination):
    s=active();_,raw,h=request("/project",token=s["accessToken"])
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
    _,result,_=request("/project","PUT",raw,token=s["accessToken"],revision=revision)
    receipt=parsed(result);p=receipt.get("project",{})
    if receipt.get("durable") is not True or p.get("id")!=s["projectId"] or p.get("revision")!=revision+1 or p.get("rawSha256")!=hashlib.sha256(raw).hexdigest():
        raise ClientError("Publication receipt not confirmed; inspect server state before retrying")
    print("Saved revision "+str(p["revision"])+" · SHA256 "+p["rawSha256"])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("start");a.add_argument("--write",action="store_true")
    sub.add_parser("finish");sub.add_parser("status")
    a=sub.add_parser("pull");a.add_argument("destination",type=Path)
    a=sub.add_parser("push");a.add_argument("source",type=Path);a.add_argument("--revision",required=True,type=int)
    a.add_argument("--confirm",action="store_true",required=True,help="Explicit owner-authorized publication")
    sub.add_parser("forget",help="Remove local credentials; revoke server grant on approval page")
    a=p.parse_args()
    try:
        if a.command=="start":start(a.write)
        elif a.command=="finish":finish()
        elif a.command=="status":status()
        elif a.command=="pull":pull(a.destination)
        elif a.command=="push":
            if a.revision<1:raise ClientError("Revision must be positive")
            push(a.source,a.revision)
        elif a.command=="forget":
            STATE.unlink(missing_ok=True);print("Local session removed. To revoke server access, use "+ORIGIN+"/forge/agent")
    except (ClientError,OSError,ValueError) as e:
        print(str(e) if isinstance(e,ClientError) else "Local file or input operation failed.",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":sys.exit(main())
