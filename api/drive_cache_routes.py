"""Authenticated Drive cache API. Google access tokens are request-scoped."""
import requests
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse
from api.google_account import verify_session, SESSION_COOKIE, AuthenticationError, google_client_id
from api.drive_cache_store import DriveCache
import re

router=APIRouter(prefix="/api/drive-cache")
BASE="https://www.googleapis.com/drive/v3"
FIELDS="id,name,mimeType,size,version,modifiedTime,sha256Checksum,trashed,parents,appProperties,capabilities(canDownload)"

def context(request):
    try:
        session=verify_session(request.cookies.get(SESSION_COOKIE))
    except AuthenticationError:
        raise HTTPException(401,"Account session required")
    token=request.headers.get("X-Drive-Token","")
    if not token or len(token)>4096:
        raise HTTPException(401,"Drive authorization required")
    try:
        info=requests.get("https://oauth2.googleapis.com/tokeninfo",params={"access_token":token},timeout=15).json()
        if (info.get("aud") or info.get("audience"))!=google_client_id() or not info.get("sub") or info["sub"]!=session.get("identity",{}).get("providerSubject"):
            raise HTTPException(403,"Drive identity does not match account")
        scopes=set(info.get("scope","").split())
        scope="full" if "https://www.googleapis.com/auth/drive.readonly" in scopes else "limited"
        if scope=="limited" and "https://www.googleapis.com/auth/drive.file" not in scopes:
            raise HTTPException(403,"Drive scope required")
        return DriveCache(session["sub"],info["sub"],scope),{"Authorization":"Bearer "+token}
    except requests.RequestException:
        raise HTTPException(503,"Drive identity verification unavailable")

def google(headers,path,params=None,stream=False):
    try:
        r=requests.get(BASE+path,headers=headers,params=params,stream=stream,timeout=(10,60),allow_redirects=False)
        if r.status_code!=200:
            status=r.status_code
            r.close()
            raise HTTPException(status if status in (401,403,404,410,429) else 502,"Drive request failed")
        return r
    except requests.RequestException:
        raise HTTPException(502,"Drive unavailable")

def data(headers,path,params=None):
    with google(headers,path,params) as r:
        return r.json()

def eligible(m):
    return not m.get("trashed") and (m.get("mimeType")=="application/vnd.google-apps.folder" or (m.get("name","").lower().endswith((".json",".zip")) and m.get("capabilities",{}).get("canDownload") is not False))

@router.get("/manifest")
def manifest(request:Request):
    cache,_=context(request)
    return cache.manifest()

@router.post("/sync")
def sync(request:Request):
    cache,h=context(request)
    with cache.lock("manifest"):
        state=cache.manifest()
        cursor=state.get("cursor")
        files=state.get("files",{})
        if cursor:
            try:data(h,"/changes",{"pageToken":cursor,"pageSize":1,"fields":"nextPageToken,newStartPageToken"})
            except HTTPException as exc:
                if exc.status_code!=410:raise
                cursor=None
        if not cursor:
            cursor=data(h,"/changes/startPageToken")["startPageToken"]
            files={}
            page=None
            for _ in range(1000):
                params={"q":"trashed = false","fields":"nextPageToken,files("+FIELDS+")","pageSize":1000}
                if page:params["pageToken"]=page
                body=data(h,"/files",params)
                files.update({m["id"]:m for m in body["files"] if eligible(m)})
                page=body.get("nextPageToken")
                if not page:break
            else:raise HTTPException(503,"Listing page limit")
        for _ in range(1000):
            body=data(h,"/changes",{"pageToken":cursor,"fields":"nextPageToken,newStartPageToken,changes(fileId,removed,file("+FIELDS+"))","pageSize":1000})
            for c in body.get("changes",[]):
                m=c.get("file") or {}
                if c.get("removed") or not eligible(m):files.pop(c["fileId"],None)
                else:files[c["fileId"]]=m
            cursor=body.get("nextPageToken")
            if not cursor:
                state={"files":files,"cursor":body["newStartPageToken"]}
                cache.save_manifest(state)
                return state
        raise HTTPException(503,"Changes page limit")

@router.get("/asset/{file_id}")
def asset(file_id:str,request:Request):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",file_id):raise HTTPException(400,"Invalid file ID")
    cache,h=context(request)
    def meta():return data(h,"/files/"+file_id,{"fields":FIELDS})
    m=meta()
    if not eligible(m) or not m.get("size"):raise HTTPException(400,"Unsupported asset")
    def download():
        with google(h,"/files/"+file_id,{"alt":"media"},stream=True) as r:
            yield from r.iter_content(1024*1024)
    try:path=cache.fetch_asset(m,download,meta)
    except ValueError as e:raise HTTPException(409,str(e))
    return FileResponse(path,media_type="application/octet-stream",headers={"Cache-Control":"private, no-store","X-Drive-Version":m["version"]})
