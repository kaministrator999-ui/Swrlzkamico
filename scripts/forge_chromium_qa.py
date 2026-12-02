#!/usr/bin/env python3
"""Owner-approved read-only Chromium inspection client. Linux/OVH candidate.

The device and access tokens remain in a private local file; only the public
approval code is printed. Chromium never inherits a general account session.
"""
import argparse
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit,parse_qs
import forge_codex as transport

STATE=Path.home()/".config/swrlz-chromium-qa/session.json"
ID=transport.ID
ORIGIN=transport.ORIGIN
BASE=urlsplit(ORIGIN)
ALLOWED={"/forge/qa","/api/forge/qa/session","/api/forge/qa/profile","/api/forge/qa/projects","/api/forge/qa/project"}

def permitted(url,method,projects):
    try:
        parts=urlsplit(url)
        if (method!="GET" or parts.scheme!=BASE.scheme or parts.netloc!=BASE.netloc
            or parts.fragment or parts.path not in ALLOWED):
            return False
        if parts.path=="/api/forge/qa/project":
            query=parse_qs(parts.query,keep_blank_values=True,strict_parsing=True)
            return set(query)=={"projectId"} and len(query["projectId"])==1 and query["projectId"][0] in projects
        return not parts.query
    except ValueError:return False

def start():
    _,raw,_=transport.request("/connections/device/start","POST",{"kind":"chromium","persistent":False,"scopes":["qa.view"]})
    data=transport.parsed(raw)
    if not transport.DEVICE.fullmatch(data.get("deviceCode","")) or not re.fullmatch(r"[A-Z2-9]{5}-[A-Z2-9]{5}",data.get("userCode","")):
        raise transport.ClientError("Invalid device reply")
    transport.write_state({"deviceCode":data["deviceCode"],"expiresAt":time.time()+min(300,int(data["expiresIn"]))},STATE)
    print("Open "+ORIGIN+"/forge/connections")
    print("Enter this code: "+data["userCode"])
    print("Approve view-only access, then run finish.")

def finish():
    s=transport.read_state(STATE)
    if s.get("expiresAt",0)<=time.time() or not transport.DEVICE.fullmatch(s.get("deviceCode","")):
        raise transport.ClientError("No pending request; start a new connection.")
    status,raw,_=transport.request("/connections/device/token","POST",{"deviceCode":s["deviceCode"]})
    if status==202:print("Owner approval pending.");return
    accept_grant(transport.parsed(raw))

def claim():
    code=transport.read_invitation()
    _,raw,_=transport.request("/connections/invitations/claim","POST",{"invitationCode":code,"kind":"chromium"})
    accept_grant(transport.parsed(raw))

def accept_grant(data):
    token=data.get("accessToken","");projects=data.get("projects");grant=data.get("grantId","")
    if (not isinstance(token,str) or not token.startswith("swa2_") or not transport.TOKEN.fullmatch(token)
        or not isinstance(grant,str) or not ID.fullmatch(grant) or token.split("_")[2]!=grant
        or data.get("persistent") is not False or data.get("refreshToken") is not None
        or data.get("scopes")!=["qa.view"] or not isinstance(projects,list) or len(projects)>32
        or not all(isinstance(p,str) and ID.fullmatch(p) for p in projects)):
        raise transport.ClientError("Unexpected QA authorization")
    expires=min(time.time()+3600,float(data["accessUntil"]))
    if expires<=time.time():raise transport.ClientError("QA grant expired")
    transport.write_state({"accessToken":token,"projects":projects,"grantId":grant,"expiresAt":expires},STATE)
    print("Chromium view-only connection ready · "+str(len(projects))+" approved projects.")

def private_image(path,raw):
    if path.suffix.lower()!=".png":raise transport.ClientError("Use a PNG filename.")
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.parent.is_symlink() or path.parent.stat().st_uid!=os.getuid() or path.parent.stat().st_mode&0o077:
        raise transport.ClientError("Screenshot directory must be private (0700).")
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw)

def inspect(output,project=None,mobile=False):
    from playwright.sync_api import sync_playwright
    s=transport.read_state(STATE)
    token=s.get("accessToken","");projects=s.get("projects",[])
    if time.time()>=s.get("expiresAt",0) or not transport.TOKEN.fullmatch(token) or not token.startswith("swa2_"):
        raise transport.ClientError("QA grant expired; owner approval required.")
    if project is not None and project not in projects:raise transport.ClientError("Project outside approved grant")
    user=os.environ.get("SWRLZ_INGRESS_USER");password=os.environ.get("SWRLZ_INGRESS_PASSWORD")
    if bool(user)!=bool(password):raise transport.ClientError("Configure ingress privately in this environment.")
    credentials={"username":user,"password":password,"origin":ORIGIN} if user else None
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,args=["--disable-dev-shm-usage"])
        try:
            ctx=browser.new_context(viewport={"width":412,"height":915} if mobile else {"width":1440,"height":900},
                    is_mobile=mobile,has_touch=mobile,device_scale_factor=1,service_workers="block",
                    accept_downloads=False,http_credentials=credentials)
            def route(r):
                req=r.request
                if not permitted(req.url,req.method,projects):r.abort();return
                headers={"Accept":"text/html" if urlsplit(req.url).path=="/forge/qa" else "application/json"}
                if urlsplit(req.url).path!="/forge/qa":headers["X-Swrlz-QA-Session"]=token
                # No redirects, no arbitrary request paths, no normal cookie.
                upstream=r.fetch(headers=headers,max_redirects=0,timeout=20000)
                try:
                    if 300<=upstream.status<400:r.abort();return
                    safe={k:v for k,v in upstream.headers.items() if k.lower() not in ("set-cookie","location")}
                    r.fulfill(response=upstream,headers=safe)
                finally:upstream.dispose()
            ctx.route("**/*",route)
            ctx.route_web_socket("**/*",lambda ws:ws.close())
            page=ctx.new_page()
            page.goto(ORIGIN+"/forge/qa",wait_until="domcontentloaded")
            page.get_by_text("Restricted account view ready.",exact=True).wait_for(timeout=20000)
            if project:
                button=page.locator('button[data-project-id="'+project+'"]')
                button.wait_for(state="visible")
                if mobile:button.tap()
                else:button.click()
                page.get_by_text("Project checksum verified",exact=True).wait_for(timeout=20000)
            private_image(output,page.screenshot(type="png"))
            print("Read-only Chromium inspection captured to private PNG.")
        finally:browser.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("start","finish","claim","forget"):sub.add_parser(name)
    a=sub.add_parser("inspect");a.add_argument("--output",type=Path,required=True);a.add_argument("--project");a.add_argument("--mobile",action="store_true")
    args=parser.parse_args()
    try:
        with transport.session_lock(STATE):
            if args.command=="start":start()
            elif args.command=="finish":finish()
            elif args.command=="claim":claim()
            elif args.command=="inspect":inspect(args.output,args.project,args.mobile)
            elif args.command=="forget":
                STATE.unlink(missing_ok=True);print("Local QA credential removed. Revoke on the owner approval page.")
        return 0
    except transport.ClientError as e:print(str(e),file=sys.stderr)
    except Exception:print("Read-only inspection or local operation failed; no credentials printed.",file=sys.stderr)
    return 1
if __name__=="__main__":sys.exit(main())
