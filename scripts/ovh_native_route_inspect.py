#!/usr/bin/env python3
"""Inspect native request dispatch without changing deployed source or services.

Only fixed local source paths and a synthetic guest request. Never read account
history, environment, credentials, model weights or configuration files.
"""
import ast
import hashlib
import http.cookiejar
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import uuid

ROOT=Path("/srv/swrlz/staging/chat-ovh-preview")
FILES=("station.py","model_router.py","lfm2_700m_engine.py")
RELEVANT=re.compile(r"forge|native|model_editor|model_studio|music|coder|coding|event_source|dispatch",re.I)
SAFE_STRINGS={"","prompt","modelId","forgeContext","nativeEditorEvidence","codingTask","type","phase","reason","text","STATUS","DELTA","COMPLETE","FAILED","CANCELLED","700m","coder","large","stock","programming","model","native","standard"}
class Mask(ast.NodeTransformer):
    def visit_Constant(self,node):
        if isinstance(node.value,(str,bytes)) and node.value not in SAFE_STRINGS:
            return ast.copy_location(ast.Constant("<literal>"),node)
        return node

def emit(kind,obj):
    print("SWRLZ_NATIVE_ROUTE_"+kind+" "+json.dumps(obj,ensure_ascii=True,separators=(",",":")),flush=True)

def inspect():
    for name in FILES:
        p=ROOT/name
        if not p.is_file():
            emit("SOURCE",{"file":name,"available":False});continue
        data=p.read_bytes()
        if len(data)>8*1024*1024:raise RuntimeError("Source inspection budget exceeded")
        tree=ast.parse(data)
        emit("SOURCE",{"file":name,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)})
        rows=[]
        for fn in ast.walk(tree):
            if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            if name=="station.py" and fn.name not in ("send","_run","_worker","worker") and not RELEVANT.search(fn.name):continue
            if name=="lfm2_700m_engine.py" and fn.name!="generate_events" and not RELEVANT.search(fn.name):continue
            for n in ast.walk(fn):
                if isinstance(n,ast.If):
                    test=ast.unparse(n.test)
                    if not RELEVANT.search(test):continue
                    vals=[]
                    for stmt in n.body[:12]:
                        if isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.Return,ast.Expr)):
                            line=ast.unparse(Mask().visit(ast.parse(ast.unparse(stmt)).body[0]))
                            if RELEVANT.search(line):vals.append(line[:400])
                    rows.append({"fn":fn.name,"line":n.lineno,"condition":ast.unparse(Mask().visit(ast.parse(test,mode="eval").body))[:550],"actions":vals[:5]})
                elif isinstance(n,ast.Assign):
                    lhs=" ".join(ast.unparse(x) for x in n.targets)
                    if lhs not in ("event_source","music_policy","programming","guarded_turn"):continue
                    rows.append({"fn":fn.name,"line":n.lineno,"assignment":ast.unparse(Mask().visit(ast.parse(ast.unparse(n)).body[0]))[:500]})
        for row in rows[:90]:emit("BRANCH",{"file":name,**row})
        emit("COUNT",{"file":name,"matched":len(rows),"shown":min(90,len(rows))})

def guest_probe():
    prompt="Create a native §E cube model. Give a one-sentence construction recipe only."
    base="http://127.0.0.1:8766"
    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    rid=str(uuid.uuid4())
    body={"modelId":"700m","prompt":prompt,"threadId":"ovh-native-audit-"+str(uuid.uuid4()),"requestId":rid,"profileId":"LALM","profile":"","userProfile":"","timeZone":"UTC"}
    start=time.monotonic()
    req=urllib.request.Request(base+"/api/lalm_station/send",data=json.dumps(body).encode(),headers={"Content-Type":"application/json"},method="POST")
    with opener.open(req,timeout=15) as r:
        if r.status!=202:raise RuntimeError("Synthetic request not accepted")
        r.read()
    events=[];parts=[];terminal=None
    try:
        with opener.open(base+"/api/lalm_station/stream?"+urllib.parse.urlencode({"requestId":rid}),timeout=25) as r:
            for raw in r:
                if time.monotonic()-start>35:break
                try:e=json.loads(raw)
                except ValueError:continue
                kind=e.get("type")
                if kind=="STATUS" and len(events)<40:
                    # Only known phase identifiers; never print arbitrary status detail.
                    phase=str(e.get("phase") or "")
                    if re.fullmatch(r"[A-Z0-9_]{1,80}",phase):events.append(phase)
                if kind=="DELTA" and sum(map(len,parts))<600:parts.append(str(e.get("text") or "")[:600])
                if kind in ("COMPLETE","COMPLETED","FAILED","CANCELLED"):terminal=kind;break
    except TimeoutError:pass
    answer="".join(parts)[:600]
    # Emit a bounded semantic classification, not arbitrary generated text.
    flags={k:bool(re.search(v,answer,re.I)) for k,v in {
        "auth":r"sign in|log in|authentication|account|authoriz",
        "workspace":r"workspace|viewer|model studio|forge|editor|active project",
        "unavailable":r"unavailable|not available|cannot|can't|couldn't|unable|not connected",
        "recipe":r"cube|vertices|geometry|primitive|recipe",
        "validator":r"programming contract|rejected code|validation",
        "music":r"lyrics|song|melody",
        "source":r"repository|github|source code"
    }.items()}
    emit("GUEST",{"terminal":terminal,"seconds":round(time.monotonic()-start,3),"phases":events,"answerChars":len(answer),"answerFlags":flags})

if __name__=="__main__":
    inspect()
    guest_probe()
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
