"""Revise the exact previous native document, never regenerate a fresh base.
Only bounded typed edits in this first revision lane. Prior packets remain
immutable in their existing owner/thread chat history.
"""
import base64
import bisect
import copy
import gzip
import hashlib
import io
import json
import re
from swrlz_native_geometry import validate

REFERENCE=re.compile(r"\b(?:it|this|that|same|previous|current|existing|blade[s]?|sword|cube|crystal|model|render|grip|guard|pommel|eclipse sovereign)\b",re.I)
ACTION=re.compile(r"^\s*(?:please\s+)?(?:can you\s+)?(?:now\s+)?(?:make|add|remove|extend|shorten|enlarge|shrink|move|rotate|replace|widen|broaden|thicken|change|recolor|colour|color|improve|refine|revise|adjust|render|rerender|re-render|continue|keep working|try again|fix)\b",re.I)
NEW=re.compile(r"\b(?:new|another|different|from scratch|start over)\b",re.I)
UNRELATED=re.compile(r"\b(?:github|repository|deploy|code|script|function|api|website|song|lyrics|music)\b",re.I)
COLORS={"red":"#b83039","blue":"#416bd9","purple":"#9746e8","green":"#2aab73","gold":"#c7a050","silver":"#c4d0e2","black":"#171822","white":"#e9e6df"}

def render_command(prompt):
    """Leading explicit mode; return None for ordinary chat, '' for empty mode."""
    if not isinstance(prompt,str):return None
    match=re.match(r"^\s*@render(?=$|\s|:)(?:\s*:\s*|\s*)",prompt,re.I)
    return prompt[match.end():].strip() if match else None

def guided_continuation(prompt):
    if not isinstance(prompt,str) or len(prompt)>16000:return False
    first=prompt.split("\n",1)[0]
    return bool(re.match(r"^\s*(?:please\s+)?(?:continue\s+(?:refining|editing|improving|working\s+on)|refine|improve|revise)\s+(?:the\s+)?(?:existing|previous|current|same)\b[^.!?\n]{0,140}\b(?:model|geometry|mesh|asset)\b",first,re.I)) and not UNRELATED.search(first)

def modeling_continuation(prompt):
    if not isinstance(prompt,str):return False
    return guided_continuation(prompt) or bool(re.fullmatch(r"\s*(?:please\s+)?(?:continue|try again|keep working|keep refining|keep improving|continue refining|continue improving)(?:\s*[,;]?\s*(?:continue|refining|improving|the model|where you left off|from where you left off|where we left off))*\s*[.!]?\s*",prompt.split("\n",1)[0],re.I))

def revision_request(prompt):
    if modeling_continuation(prompt):return True
    if not isinstance(prompt,str) or len(prompt)>2000 or NEW.search(prompt) or UNRELATED.search(prompt):
        return False
    return bool(ACTION.search(prompt) and (REFERENCE.search(prompt) or re.fullmatch(r"\s*(?:continue|try again|keep working)\s*[.!]?\s*",prompt,re.I)))

def last_packet(history):
    # The caller must provide server-resolved messages for the current thread.
    from swrlz_native_job import PACKET_START, PACKET_END, packet_from_output
    if not isinstance(history,list):return None
    for row in reversed(history[-40:]):
        if not isinstance(row,dict) or row.get("role")!="assistant":continue
        text=row.get("text") or row.get("content")
        if not isinstance(text,str):continue
        if PACKET_START not in text:continue
        start=text.rfind(PACKET_START)+len(PACKET_START)
        end=text.find(PACKET_END,start)
        if end<0 or end-start>2600000:raise ValueError("PRIOR_ARTIFACT_INCOMPLETE")
        return packet_from_output(text[start:end].encode())
    return None

def source_document(packet):
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(packet["modelGzip"],validate=True))) as stream:
        raw=stream.read(9000001)
    if len(raw)>9000000 or hashlib.sha256(raw).hexdigest()!=packet["geometry"]["sha256"]:
        raise ValueError("PRIOR_ARTIFACT_HASH")
    doc=json.loads(raw)
    validate(doc)
    return doc

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def plan(prompt,doc):
    s=prompt.lower()
    if re.fullmatch(r"\s*(?:please\s+)?(?:re-?render|render)(?:\s+(?:it|the same model|the model|this model|again|the same render)){1,3}\s*[.!]?\s*",s):
        return {"op":"rerender"}
    # Never silently apply only one piece of a compound instruction.
    if re.search(r"\b(?:and|also|then|but)\b",s):
        raise ValueError("MULTIPLE_CHANGES_UNSUPPORTED")
    if re.search(r"\bblades?\b",s) and re.search(r"\b(?:wider|widen|broaden|broader)\b",s):
        if not any(p["group"]=="Blade" for p in doc["parts"]):raise ValueError("TARGET_NOT_FOUND")
        numbers=re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|percent)",s)
        factor=1+float(numbers[0])/100 if len(numbers)==1 else 1.25
        if len(numbers)>1 or not 1.05<=factor<=1.6:raise ValueError("WIDTH_OUT_OF_RANGE")
        return {"op":"blade_width","factor":factor}
    color=[v for k,v in COLORS.items() if re.search(r"\b"+k+r"\b",s)]
    hexes=re.findall(r"#[a-f0-9]{6}\b",s)
    if hexes:color=hexes
    targets=[g for g in ("Blade","Crystal","Handle","Guard","Pommel","Cube") if re.search(r"\b"+g.lower()+r"s?\b",s)]
    if not targets and re.search(r"\bgrip\b",s):targets=["Handle"]
    if len(color)==1 and len(targets)==1 and re.search(r"\b(?:make|change|recolor|color|colour)\b",s):
        group=targets[0]
        if not any(p["group"]==group for p in doc["parts"]):raise ValueError("TARGET_NOT_FOUND")
        return {"op":"color","group":group,"color":color[0]}
    raise ValueError("REVISION_NOT_SUPPORTED")

def apply(doc,edit):
    result=copy.deepcopy(doc)
    if edit["op"]=="color":
        for p in result["parts"]:
            if p["group"]==edit["group"]:p["color"]=edit["color"]
    elif edit["op"]=="blade_width":
        # Derive each blade's existing centerline from its actual surface rings.
        # Apply the same continuous mapping to silver, obsidian and inlay.
        for side in ("left","right"):
            parts=[p for p in result["parts"] if p["group"]=="Blade" and p["id"].startswith(side+"-")]
            surface=[p for p in parts if p["id"].endswith(("-obsidian","-silver-edge"))]
            if not surface:raise ValueError("BLADE_SURFACE_MISSING")
            rings={}
            for p in surface:
                xyz=p["topologyMesh"]["positions"]
                for x,y,z in zip(xyz[::3],xyz[1::3],xyz[2::3]):
                    rings.setdefault(y,[]).append(x)
            ys=sorted(rings)
            cs=[(min(rings[y])+max(rings[y]))/2 for y in ys]
            def center(y):
                i=bisect.bisect_left(ys,y)
                if i==0:return cs[0]
                if i==len(ys):return cs[-1]
                return cs[i-1]+(cs[i]-cs[i-1])*(y-ys[i-1])/(ys[i]-ys[i-1])
            for p in parts:
                xyz=p["topologyMesh"]["positions"]
                for i in range(0,len(xyz),3):
                    c=center(xyz[i+1])
                    xyz[i]=round(c+(xyz[i]-c)*edit["factor"],5)
    elif edit["op"]!="rerender":raise ValueError("UNKNOWN_REVISION")
    stats,raw=validate(result)
    old={p["id"]:digest(p) for p in doc["parts"]}
    new={p["id"]:digest(p) for p in result["parts"]}
    if old.keys()!=new.keys():raise ValueError("PART_IDENTITY_CHANGED")
    changed=sorted(k for k in old if old[k]!=new[k])
    return result,stats,raw,changed

def prepare(packet,prompt):
    doc=source_document(packet)
    edit=plan(prompt,doc)
    next_doc,stats,raw,changed=apply(doc,edit)
    parent=packet["geometry"]["sha256"]
    previous=packet.get("lineage",{})
    revision=previous.get("revision",1)
    if type(revision) is not int or not 1<=revision<10000:raise ValueError("REVISION_NUMBER")
    lineage={"revision":revision+1,"parentSha256":parent,"operation":edit,"changedPartIds":changed,"preservedParts":len(doc["parts"])-len(changed)}
    return raw,stats,lineage


def select_prior(thread,prompt):
    if not isinstance(thread,dict):return None
    explicit=render_command(prompt)
    if explicit is not None:
        # A noun-only command creates a new model; clear edit/rerender commands
        # retain the server-owned previous document.
        if not explicit or NEW.search(explicit):return None
        if re.match(r"^\s*(?:render|rerender|re-render)\s+(?:a|an|another)\b",explicit,re.I):return None
        if not ACTION.search(explicit):return None
        prompt=explicit
    if not revision_request(prompt):
        # Implicit named edits are only accepted immediately after a model reply.
        if not isinstance(prompt,str) or len(prompt)>2000 or NEW.search(prompt) or UNRELATED.search(prompt) or not ACTION.search(prompt):return None
        rows=thread.get("messages",[])
        last=next((m for m in reversed(rows) if isinstance(m,dict) and m.get("role")=="assistant"),None)
        try:return last_packet([last])
        except (ValueError,KeyError,TypeError,OverflowError,OSError):return {"invalidPrior":True}
    history=thread.get("messages")
    if not isinstance(history,list):return None
    # Only the current owner/thread's verified packet is authoritative.
    # Skip known failed modeling/search replies but never cross a topic change.
    if modeling_continuation(prompt):
        from swrlz_native_job import PACKET_START
        for row in reversed(history[-40:]):
            if not isinstance(row,dict):continue
            value=row.get("text") or row.get("content") or ""
            if not isinstance(value,str):break
            if row.get("role")=="user":
                if modeling_continuation(value) or value==prompt:continue
                break
            if row.get("role")!="assistant":continue
            if PACKET_START in value:
                try:return last_packet([row])
                except (ValueError,KeyError,TypeError,OverflowError,OSError):return {"invalidPrior":True}
            if ("Private conversation search encountered a temporary storage or indexing error." in value
                or "[Native model and render attached to this earlier message.]" in value
                or "Refinement is incomplete." in value
                or re.search(r"The modeling program could not be completed \([A-Z_]{1,80}\)\. The previous model remains unchanged\.",value)):
                continue
            break
        return None
    try:return last_packet(history)
    except (ValueError,KeyError,TypeError,OverflowError,OSError):return {"invalidPrior":True}

def patch_station(source):
    """Use full owner-scoped thread before its bounded inference projection."""
    import ast
    marker="# SWRLZ_NATIVE_REVISION_STATION_V1"
    if marker in source:return patch_overlap_route(source)
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    hist=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and ast.unparse(n)=="history = _history_projection(t)"]
    payload=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=="payload" and isinstance(n.value,ast.Dict) and {"requestId","threadId","prompt","history"}<=set(k.value for k in n.value.keys if isinstance(k,ast.Constant))]
    if len(hist)!=1 or len(payload)!=1 or hist[0].lineno>=payload[0].lineno:raise ValueError("REVISION_STATION_SOURCE_DRIFT")
    lines=source.splitlines(keepends=True)
    ind=" "*payload[0].col_offset
    lines[payload[0].end_lineno:payload[0].end_lineno]=[ind+marker+"\n",ind+"if _native_prior is not None:\n",ind+"    payload['_native_revision_packet_v1'] = _native_prior\n"]
    ind=" "*hist[0].col_offset
    lines[hist[0].lineno-1:hist[0].lineno-1]=[ind+"from native_revision_v1 import select_prior as _select_native_prior\n",ind+"_native_prior = _select_native_prior(t,prompt)\n"]
    result="".join(lines);compile(result,"station.py","exec")
    return patch_overlap_route(result)

def patch_overlap_route(source):
    import ast
    marker="# SWRLZ_NATIVE_MODEL_OVERLAP_GATE_V1"
    if marker in source:return source
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    calls=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=="project_work_registry.is_overlap_question"]
    if not calls:return source
    if len(calls)!=2 or any(ast.unparse(c)!="project_work_registry.is_overlap_question(prompt)" for c in calls):raise ValueError("NATIVE_OVERLAP_SOURCE_DRIFT")
    lines=source.splitlines(keepends=True)
    for n in sorted(calls,key=lambda n:(n.lineno,n.col_offset),reverse=True):
        if n.lineno!=n.end_lineno:raise ValueError("NATIVE_OVERLAP_MULTILINE_DRIFT")
        line=lines[n.lineno-1];original="project_work_registry.is_overlap_question(prompt)"
        if line.count(original)!=1:raise ValueError("NATIVE_OVERLAP_CALL_DRIFT")
        lines[n.lineno-1]=line.replace(original,"(_native_prior is None and not _explicit_native_request(prompt) and "+original+")",1)
    s="".join(lines)
    tree=ast.parse(s);fn=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name=="send")
    goals=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and ast.unparse(n.func)=="project_work_registry.declared_goal"]
    if len(goals)!=1 or ast.unparse(goals[0])!="project_work_registry.declared_goal(prompt)":raise ValueError("NATIVE_DECLARATION_SOURCE_DRIFT")
    lines=s.splitlines(keepends=True);n=goals[0]
    lines[n.lineno-1]=lines[n.lineno-1].replace("project_work_registry.declared_goal(prompt)","(_native_prior is None and not _explicit_native_request(prompt) and project_work_registry.declared_goal(prompt))",1)
    anchors=[n for n in ast.walk(fn) if isinstance(n,ast.Assign) and ast.unparse(n).startswith("_native_prior = _select_native_prior(")]
    if len(anchors)!=1:raise ValueError("NATIVE_PRIOR_ROUTE_DRIFT")
    n=anchors[0];ind=" "*n.col_offset
    lines[n.lineno:n.lineno]=[ind+marker+"\n",ind+"from native_revision_v1 import explicit_native_request as _explicit_native_request\n"]
    result="".join(lines);compile(result,"station.py","exec");return result

def explicit_native_request(prompt):
    from swrlz_native_route import native_intent,RECIPE_ONLY
    return render_command(prompt) is not None or guided_continuation(prompt) or bool(native_intent(prompt) and not RECIPE_ONLY.search(prompt))

def patch_router(source):
    from swrlz_native_route import _insert
    return _insert(source,"dispatch", """if isinstance(payload,dict):
    payload=dict(payload)
    _prior=payload.pop('_native_revision_packet_v1',None)
    if _prior is not None and not any(payload.get(k) for k in ('githubAction','githubStart','githubSourceChangeTask','sourceChangeIdentity','githubChatFileAction','githubDirectTestTxt')):
        yield from _native_revise(payload.get('prompt',''),_prior)
        return""","revise_events as _native_revise","SWRLZ_NATIVE_REVISION_ROUTER_V1",module="swrlz_native_job")

def selftest():
    from swrlz_native_geometry import build
    doc,stats,raw=build("sword")
    p={"modelGzip":base64.b64encode(gzip.compress(raw)).decode(),"geometry":stats}
    raw2,s2,l2=prepare(p,"Make the blades 40% wider")
    d2=json.loads(raw2)
    assert l2["revision"]==2 and l2["parentSha256"]==stats["sha256"] and l2["changedPartIds"]
    assert len(d2["parts"])==len(doc["parts"])
    assert all(a==b for a,b in zip(doc["parts"],d2["parts"]) if a["group"]!="Blade")
    p2={"modelGzip":base64.b64encode(gzip.compress(raw2)).decode(),"geometry":s2,"lineage":l2}
    raw3,s3,l3=prepare(p2,"Make the crystal red")
    d3=json.loads(raw3)
    assert l3["revision"]==3 and l3["parentSha256"]==s2["sha256"]
    assert l3["changedPartIds"]==["crystal"] and all(a==b for a,b in zip(d2["parts"],d3["parts"]) if a["id"]!="crystal")
    assert prepare(p2,"Render it again")[0]==raw2
    assert revision_request("Make the blades wider") and revision_request("continue")
    assert modeling_continuation("Keep refining continue where you left off")
    assert not modeling_continuation("Continue checking my imported conversations")
    from swrlz_native_job import PACKET_START,PACKET_END
    row={"role":"assistant","text":PACKET_START+"fixture"+PACKET_END}
    history=[row,{"role":"user","text":"Keep refining continue where you left off"},{"role":"assistant","text":"Private conversation search encountered a temporary storage or indexing error."},{"role":"user","text":"Continue"},{"role":"assistant","text":"[Native model and render attached to this earlier message.]"}]
    original=globals()["last_packet"]
    try:
        globals()["last_packet"]=lambda rows:p if rows==[row] else None
        assert select_prior({"messages":history},"Continue")==p
        assert select_prior({"messages":history},"Keep refining continue where you left off")==p
        assert select_prior({"messages":history+[{"role":"user","text":"What is the weather?"},{"role":"assistant","text":"A weather answer."}]},"Continue") is None
        assert select_prior({"messages":history+[{"role":"user","text":"@render a new model"}]},"Continue") is None
    finally:globals()["last_packet"]=original
    print("SWRLZ_NATIVE_CONTEXT_RESUME_FIXTURES_OK")
    assert modeling_continuation("Continue refining the existing editable sheep model toward realistic animal anatomy.\n"+("Correct geometry and compare. "*100))
    assert not modeling_continuation("Continue refining the existing GitHub project model")
    assert not modeling_continuation("Continue checking whether our projects overlap")
    assert render_command("  @Render: dragon\nstone wings")=="dragon\nstone wings"
    assert render_command("@render") == "" and render_command("@renderer test") is None and render_command("Explain @render") is None
    assert select_prior({"messages":[]},"@render a lantern") is None
    assert not revision_request("Create another sword") and not revision_request("Fix the GitHub code")
    try:prepare(p2,"Improve it")
    except ValueError:pass
    else:raise AssertionError("Unsupported edit must not fabricate a revision")
    station="def send():\n    history = _history_projection(t)\n    payload = {'requestId':rid,'threadId':tid,'prompt':prompt,'history':history}\n    return payload\n"
    patched=patch_station(station)
    assert patch_station(patched)==patched and "_select_native_prior(t,prompt)" in patched
    router="def dispatch(model_id,payload):\n    yield {'type':'DELTA','text':'ordinary'}\n"
    patched=patch_router(router)
    assert patch_router(patched)==patched
    assert "payload.pop('_native_revision_packet_v1',None)" in patched
    fixture="def send(prompt,t):\n    _native_prior = _select_native_prior(t,prompt)\n    if project_work_registry.is_overlap_question(prompt):return 'overlap'\n    if not project_work_registry.is_overlap_question(prompt) and project_work_registry.declared_goal(prompt):return 'declared'\n    return 'native'\n"
    candidate=patch_overlap_route(fixture)
    assert patch_overlap_route(candidate)==candidate
    from types import SimpleNamespace
    ns={"_select_native_prior":lambda t,p:t,"project_work_registry":SimpleNamespace(is_overlap_question=lambda p:True,declared_goal=lambda p:True)}
    exec(candidate,ns)
    assert ns["send"]("Continue refining the existing editable sheep model.",{})=="native"
    assert ns["send"]("Do our project declarations overlap?",None)=="overlap"
    print("SWRLZ_NATIVE_OVERLAP_GATE_FIXTURES_OK")
    print("SWRLZ_NATIVE_REVISION_FIXTURES_OK")

if __name__=="__main__":selftest()
