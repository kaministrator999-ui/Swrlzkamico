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
ACTION=re.compile(r"^\s*(?:please\s+)?(?:can you\s+)?(?:now\s+)?(?:make|widen|broaden|thicken|change|recolor|colour|color|improve|refine|revise|adjust|render|rerender|re-render|continue|keep working|try again|fix)\b",re.I)
NEW=re.compile(r"\b(?:new|another|different|from scratch|start over)\b",re.I)
UNRELATED=re.compile(r"\b(?:github|repository|deploy|code|script|function|api|website|song|lyrics|music)\b",re.I)
COLORS={"red":"#b83039","blue":"#416bd9","purple":"#9746e8","green":"#2aab73","gold":"#c7a050","silver":"#c4d0e2","black":"#171822","white":"#e9e6df"}

def revision_request(prompt):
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
        if end<0 or end-start>110000:raise ValueError("PRIOR_ARTIFACT_INCOMPLETE")
        return packet_from_output(text[start:end].encode())
    return None

def source_document(packet):
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(packet["modelGzip"],validate=True))) as stream:
        raw=stream.read(200001)
    if len(raw)>200000 or hashlib.sha256(raw).hexdigest()!=packet["geometry"]["sha256"]:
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
    assert not revision_request("Create another sword") and not revision_request("Fix the GitHub code")
    try:prepare(p2,"Improve it")
    except ValueError:pass
    else:raise AssertionError("Unsupported edit must not fabricate a revision")
    print("SWRLZ_NATIVE_REVISION_FIXTURES_OK")

if __name__=="__main__":selftest()
