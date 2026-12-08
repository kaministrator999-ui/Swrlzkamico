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


def inspect_stage_selector(tree):
    # Inspect only control expressions and payload key names. Do not expose
    # constants from unrelated branches or any runtime session contents.
    parent={child:node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    def safe_expr(node):
        parsed=ast.parse(ast.unparse(node),mode="eval").body
        for c in ast.walk(parsed):
            if isinstance(c,ast.Constant) and isinstance(c.value,str):
                v=c.value
                if re.fullmatch(r"(?:github|forge|native|model|programming|source|artifact|project|stage|lock|intent|request|prompt|coding|repo|read|write|editor|workspace)[A-Za-z0-9_]{0,55}",v,re.I):
                    SAFE_STRINGS.add(v)
        return ast.unparse(Mask().visit(parsed))[:1200]
    keys=set()
    for node in ast.walk(tree):
        if not isinstance(node,ast.Constant) or node.value!="GITHUB_STAGE_LOCKED":continue
        current=node;conditions=[];fn=None
        while current in parent:
            p=parent[current]
            if isinstance(p,ast.If):
                conditions.append({"line":p.lineno,"branch":"then" if current in p.body else "else" if current in p.orelse else "test","test":safe_expr(p.test)})
                for n in ast.walk(p.test):
                    if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value in SAFE_STRINGS:keys.add(n.value)
            if isinstance(p,(ast.FunctionDef,ast.AsyncFunctionDef)):fn=p.name;break
            current=p
        emit("LOCK_SELECTOR",{"function":fn,"line":node.lineno,"conditions":conditions})
    for fn in tree.body:
        if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) or fn.name!="send":continue
        count=0
        for n in ast.walk(fn):
            if not isinstance(n,(ast.Assign,ast.AnnAssign)):continue
            targets=n.targets if isinstance(n,ast.Assign) else [n.target]
            match=False
            for t in targets:
                if isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=="payload" and isinstance(t.slice,ast.Constant) and isinstance(t.slice.value,str):
                    if t.slice.value in keys or re.search(r"github|forge|native|stage|intent",t.slice.value,re.I):
                        match=True
                        SAFE_STRINGS.add(t.slice.value)
            if not match:continue
            conditions=[];current=n
            while current in parent and parent[current] is not fn:
                p=parent[current]
                if isinstance(p,ast.If):
                    conditions.append({"line":p.lineno,"branch":"then" if current in p.body else "else" if current in p.orelse else "test","test":safe_expr(p.test)})
                current=p
                if len(conditions)>=5:break
            emit("INGRESS_SELECTOR",{"line":n.lineno,"targets":[safe_expr(t) for t in targets],"conditions":conditions})
            count+=1
            if count>=35:break

def inspect():
    for name in FILES:
        p=ROOT/name
        if not p.is_file():
            emit("SOURCE",{"file":name,"available":False});continue
        data=p.read_bytes()
        if len(data)>8*1024*1024:raise RuntimeError("Source inspection budget exceeded")
        tree=ast.parse(data)
        emit("SOURCE",{"file":name,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data)})
        if name=="station.py":inspect_stage_selector(tree)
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


def inspect_handoff_contract():
    # Read-only source contract: fixed files, no runtime state or account data.
    pattern=re.compile(r"authorize_generation|forgeLeaseId|forge_context|forgeContext|FORGE_BATCH_READY|forwardBatch|beforeSend|native_events|create_native_model_batch|invalidate_generation|account_only|context_request_matches|_ovh_forge")
    for name in ("station.py","model_router.py","forge_embed_runtime.py","forge_embed_client.js","chat/§wyrlz/index.html"):
        p=ROOT/name
        if not p.is_file():
            emit("HANDOFF_SOURCE",{"file":name,"available":False});continue
        data=p.read_bytes()
        if len(data)>8*1024*1024:raise RuntimeError("Handoff inspection budget exceeded")
        text=data.decode("utf-8")
        rows=[]
        if name.endswith(".py"):
            tree=ast.parse(text)
            for fn in ast.walk(tree):
                if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
                for node in ast.walk(fn):
                    if not isinstance(node,(ast.Call,ast.Assign,ast.AnnAssign,ast.YieldFrom,ast.If)):continue
                    if isinstance(node,ast.If):node=node.test
                    raw=ast.unparse(node)
                    if not pattern.search(raw):continue
                    masked=ast.unparse(Mask().visit(ast.parse(raw).body[0]))
                    rows.append({"function":fn.name,"line":node.lineno,"source":masked[:600]})
                    if len(rows)>=45:break
                if len(rows)>=45:break
            if name=="station.py":
                for node in tree.body:
                    if isinstance(node,ast.Expr) and isinstance(node.value,ast.Call) and pattern.search(ast.unparse(node)):
                        rows.append({"line":node.lineno,"source":ast.unparse(Mask().visit(ast.parse(ast.unparse(node)).body[0]))[:600]})
        else:
            for i,line in enumerate(text.splitlines(),1):
                for match in pattern.finditer(line):
                    rows.append({"line":i,"marker":match.group(0)})
                    if len(rows)>=45:break
                if len(rows)>=45:break
        emit("HANDOFF_SOURCE",{"file":name,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"matches":rows})
    print("SWRLZ_NATIVE_ROUTE_HANDOFF_CONTRACT_OK",flush=True)

if __name__=="__main__":
    inspect_handoff_contract()
    inspect()
    guest_probe()
    print("SWRLZ_NATIVE_ROUTE_INSPECT_OK",flush=True)
