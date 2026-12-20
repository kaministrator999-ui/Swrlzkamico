"""Read-only spatial example retrieval for native authoring.

Public code contains general lessons abstracted from inspected reference
geometry, not proprietary assets, source names, or fixed object recipes.
An optional locally imported numeric index never grants tool authority.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
from collections import Counter

VERSION="swrlz-spatial-library-v1"
MODEL_SCHEMA="swyrl-model-atelier-v1"
TAGS={
 "quadruped":r"\b(animal|quadruped|mammal|bear|wolf|dog|cat|sheep|goat|horse|deer|lion|jackal|tortoise|cow|beast|four[- ]legged)\b",
 "avian":r"\b(bird|raven|eagle|owl|avian|feather|wing|falcon)\b",
 "organic":r"\b(creature|organic|fish|ray|crab|jellyfish|wyrm|dragon|serpent|tentacle|fin|shell)\b",
 "character":r"\b(character|humanoid|human|person|face|hair|armor|armour|cape|garment|helmet|mask|body)\b",
 "prop":r"\b(prop|lantern|weapon|sword|staff|axe|shield|tool|mechanical|machine|vase|lamp|relic)\b",
 "environment":r"\b(building|architecture|town|environment|terrain|road|wall|house|bridge|modular|map|biome)\b",
}
LESSONS={
 "quadruped":"Reference anatomy uses a continuous rounded trunk, a head joined near one end, paired limbs at shoulder and hip regions, and distinct terminal contact volumes. Use tapered or swept forms at joints; overlap neighboring bounds as a first check, then inspect surfaces and stance. Scale proportions for the requested species, not the reference.",
 "avian":"Reference wing construction separates the body and wing foundation from overlapping feather layers; establish bilateral wing roots and coherent silhouette before adding tapered secondary and primary details. Preserve articulation and check both sides.",
 "organic":"Reference creatures use continuous curved masses, tapered appendages, and layered surfaces following the underlying shape. Build the principal form first, align appendage roots to it, and use additional geometry for secondary structure rather than enlarging unrelated parts.",
 "character":"Reference characters separate identity and underlying anatomy from fitted surface layers. Preserve the base silhouette, align facial features and bilateral attachments to shared reference axes, then fit armor, cloth, and hair around the existing volumes.",
 "prop":"Reference props use a structural core, attached functional subassemblies, repeated or radial support pieces, and fitted surface detailing. Establish functional alignment before decorative layers; avoid filling intentional openings with solid blocks.",
 "environment":"Reference environments organize geometry into named area or functional groups. Work in local modules, preserve shared alignment and ground height, and distinguish deliberate gaps and passageways from unintended separation.",
 "revision":"Observed revision sequences preserve stable part identities while changing selected geometry and adding missing details. Inspect the existing model, prioritize a coordinated defect, preserve unaffected parts, then compare actual renders. An unchanged reference is not evidence of improvement.",
}
MAX_INDEX_BYTES=2_000_000

def tags_for(text):
    return [k for k,p in TAGS.items() if re.search(p,text,re.I)]

def private_index_path():
    # No path from chat text, model output, or request payload.
    return Path(os.environ.get("SWRLZ_MODEL_LIBRARY_INDEX",str(Path.home()/".local/state/swrlz-model-library/index.json")))

ROLE_PATTERNS={
 "trunk":r"\b(torso|trunk|chest|body|abdomen|plastron)\b",
 "head":r"\b(skull|head|face)\b",
 "limb":r"\b(leg|legs|limb|limbs|thigh|foreleg|hindleg|arm|arms)\b",
 "contact":r"\b(paw|paws|hoof|hooves|foot|feet|boot|boots)\b",
 "wing":r"\b(wing|wings|fin|fins)\b",
 "tail":r"\btail\b",
 "core":r"\b(core|foundation|plinth|shaft|handle|base)\b",
 "layer":r"\b(armor|armour|plate|plates|shell|cloth|hair|feather|feathers)\b",
}

def component_role(name,category):
    if category=="character":
        # Fitted clothing can replace the body surface. A chest insignia
        # cannot establish torso scale, nor can face-framing hair measure a head.
        if re.search(r"\b(insignia|emblem|seams?|stitch(?:es|ing)?|trim|inlay|harness|embroidery|"
                     r"framing|locks?|curls?|hair|greaves?|hem|border)\b",name,re.I):return None
        if re.search(r"\b(robe|coat|jacket|cloak)\b.*\btail\b",name,re.I):return None
        if re.search(r"\b(cuirass|gambeson|bodice|jacket shell|breastplate)\b",name,re.I):return "trunk"
        if re.search(r"\b(sleeves?|trousers?)\b",name,re.I) and not re.search(r"\bwaist\b",name,re.I):return "limb"
    return next((k for k,pattern in ROLE_PATTERNS.items() if re.search(pattern,name,re.I)),None)

def spatial_summary(components,category=None):
    # Only use bounds that can be mapped exactly by translation. Do not
    # present rotated local AABBs as actual world geometry.
    boxes=[]
    if not isinstance(components,list):return {}
    for c in components[:2000]:
        if not isinstance(c,dict) or c.get("rotation")!=[0,0,0] or c.get("scale")!=[1,1,1]:continue
        try:
            b=c["bounds"];p=c["position"]
            if len(b)!=3 or len(p)!=3 or any(len(axis)!=2 for axis in b):continue
            if not all(type(v) in (int,float) and math.isfinite(v) and abs(v)<1e6 for v in [*p,*[x for axis in b for x in axis]]):continue
            bounds=[[axis[0]+p[k],axis[1]+p[k]] for k,axis in enumerate(b)]
            if any(lo>hi for lo,hi in bounds):continue
            role=component_role(str(c.get("name",""))[:160],category)
            if role:boxes.append((role,bounds))
        except (KeyError,TypeError,ValueError,IndexError):continue
    trunks=[b for role,b in boxes if role=="trunk"]
    if not trunks:return {}
    trunk=max(trunks,key=lambda b:math.prod(max(0,hi-lo) for lo,hi in b))
    spans=[hi-lo for lo,hi in trunk]
    size=max(spans)
    if size<=1e-6:return {}
    center=[(lo+hi)/2 for lo,hi in trunk]
    out={"trunkSizeXYZ":[round(x/size,2) for x in spans]}
    for role in ("head","limb","contact","wing","tail"):
        bs=[b for r,b in boxes if r==role]
        if not bs:continue
        # Select largest examples, not all small cosmetic layers.
        limit=1 if category=="character" and role in ("head","tail") else 4
        bs=sorted(bs,key=lambda b:math.prod(max(0,hi-lo) for lo,hi in b),reverse=True)[:limit]
        out[role]=[{"size":[round((hi-lo)/size,2) for lo,hi in b],
                    "centerOffset":[round(((lo+hi)/2-center[k])/size,2) for k,(lo,hi) in enumerate(b)],
                    "trunkAabbOverlap":all(max(x[0],y[0])<=min(x[1],y[1]) for x,y in zip(b,trunk))}
                   for b in bs]
    return out

def read_index(path=None):
    try:
        p=Path(path) if path is not None else private_index_path()
        with p.open("rb") as f: raw=f.read(MAX_INDEX_BYTES+1)
        if len(raw)>MAX_INDEX_BYTES:return []
        obj=json.loads(raw)
        if not isinstance(obj,dict) or obj.get("schema")!=VERSION:return []
        records=obj.get("records")
        if not isinstance(records,list) or len(records)>1000:return []
        # Only the fixed enum and bounded numeric counts cross into inference.
        # Names, file IDs, paths, text and mesh arrays never enter prompts.
        clean=[]
        for row in records:
            if not isinstance(row,dict):continue
            tag=row.get("category")
            if tag not in TAGS:continue
            n=row.get("parts")
            if type(n) is not int or not 1<=n<=100000:continue
            clean.append({"category":tag,"parts":n,"spatial":spatial_summary(row.get("components"),tag)})
        return clean
    except (OSError,ValueError,TypeError,RecursionError):return []

def retrieve(prompt,prior=None,index_path=None):
    # Prior names are used for retrieval, not copied into reference lessons.
    names=[]
    if isinstance(prior,dict):
        names=[str(p.get("name",""))[:100] for p in prior.get("parts",[])[:64] if isinstance(p,dict)]
    tags=tags_for(str(prompt)[:4000])
    if not tags:tags=tags_for(" ".join(names))
    if not tags:return ""
    # Prefer the requested subject; avoid stuffing irrelevant examples.
    selected=tags[:2]
    rows=read_index(index_path)
    counts=Counter(r["category"] for r in rows)
    lines=[LESSONS[tag] for tag in selected]
    if prior is not None:lines.append(LESSONS["revision"])
    for tag in selected:
        if counts[tag]:
            lines.append("Local library contains "+str(counts[tag])+" indexed "+tag+" references; their detail counts are evidence, not required output counts.")
            examples=[r["spatial"] for r in rows if r["category"]==tag and r["spatial"]]
            # Choose at most two structurally distinct examples. AABB overlap
            # is evidence of proximity, not proof of connected mesh surfaces.
            seen=set();chosen=[]
            for example in examples:
                key=json.dumps(example.get("trunkSizeXYZ"),separators=(",",":"))
                if key in seen:continue
                seen.add(key);chosen.append(example)
                if len(chosen)==2:break
            if chosen:
                lines.append("Measured anonymous reference proportions (XYZ relative to longest trunk axis; centers relative to trunk center; AABB overlap only, not surface contact; adapt, never copy): "+json.dumps(chosen,separators=(",",":")))
    return "\nRelevant spatial construction knowledge (reference evidence, not a recipe; adapt to user request and current tool budgets): "+" ".join(lines)

def library_document(raw):
    """Accept either Model Forge JSON or its single File-menu envelope."""
    def unique_fields(pairs):
        fields=dict(pairs)
        if len(fields)!=len(pairs):raise ValueError("DUPLICATE_FIELD")
        return fields
    doc=json.loads(raw,object_pairs_hook=unique_fields)
    if not isinstance(doc,dict) or doc.get("schema")!=MODEL_SCHEMA:raise ValueError("UNKNOWN_SCHEMA")
    if "model" in doc:
        if "parts" in doc:raise ValueError("AMBIGUOUS_MODEL")
        doc=doc["model"]
        if not isinstance(doc,dict) or doc.get("schema")!=MODEL_SCHEMA:raise ValueError("UNKNOWN_SCHEMA")
        if "model" in doc:raise ValueError("NESTED_MODEL")
    parts=doc.get("parts")
    if not isinstance(parts,list) or not parts:raise ValueError("NO_PARTS")
    if not isinstance(doc.get("meshGroups",[]),list):raise ValueError("INVALID_GROUPS")
    seen=set()
    for part in parts:
        if not isinstance(part,dict) or not isinstance(part.get("id"),str) or not part["id"].strip():
            raise ValueError("INVALID_PART")
        if part["id"] in seen:raise ValueError("DUPLICATE_PART")
        seen.add(part["id"])
        mesh=part.get("topologyMesh")
        if not isinstance(mesh,dict):raise ValueError("INVALID_GEOMETRY")
        v=mesh.get("positions");ix=mesh.get("indices")
        if not isinstance(v,list) or not isinstance(ix,list):raise ValueError("INVALID_GEOMETRY")
        if not v or len(v)%3 or len(ix)%3 or not all(type(x) in (int,float) and math.isfinite(x) for x in v):raise ValueError("INVALID_GEOMETRY")
        if not all(type(i) is int and 0<=i<len(v)//3 for i in ix):raise ValueError("INVALID_INDEX")
    return doc

def asset_bytes(path):
    p=Path(path)
    if p.stat().st_size>256_000_000:raise ValueError("ASSET_TOO_LARGE")
    return p.read_bytes()

def analyze(path,category):
    """Extract measured metadata offline from an unpacked native JSON asset."""
    if category not in TAGS:raise ValueError("UNKNOWN_CATEGORY")
    p=Path(path)
    raw=asset_bytes(p)
    doc=library_document(raw)
    parts=doc["parts"]
    vertices=triangles=0;spatial=[]
    for part in parts:
        ident=part["id"]
        mesh=part["topologyMesh"];v=mesh["positions"];ix=mesh["indices"]
        vertices+=len(v)//3;triangles+=len(ix)//3
        # Local AABB is exact for stored vertices. Do not pretend local
        # bounds are world bounds for rotated or scaled parts.
        bounds=[[round(min(v[k::3]),5),round(max(v[k::3]),5)] for k in range(3)]
        spatial.append({"id":ident,"name":str(part.get("name",""))[:120],"bounds":bounds,
                        "position":part.get("position"),"rotation":part.get("rotation"),"scale":part.get("scale"),
                        "vertices":len(v)//3,"triangles":len(ix)//3})
    return {"category":category,"source":p.name,"sha256":hashlib.sha256(raw).hexdigest(),
            "parts":len(parts),"vertices":vertices,"triangles":triangles,
            "groups":len(doc.get("meshGroups",[])),"components":spatial}

def revision_delta(before,after):
    def components(path):
        d=library_document(asset_bytes(path))
        parts=d["parts"];out={}
        for p in parts:
            payload=[p.get(k) for k in ("topologyMesh","position","rotation","scale")]
            out[p["id"]]=hashlib.sha256(json.dumps(payload,separators=(",",":"),allow_nan=False).encode()).hexdigest()
        return out
    a,b=components(before),components(after);common=a.keys()&b.keys()
    changed=sorted(k for k in common if a[k]!=b[k])
    return {"before":Path(before).name,"after":Path(after).name,"added":sorted(b.keys()-a.keys()),
            "removed":sorted(a.keys()-b.keys()),"changedGeometry":changed,
            "unchangedGeometry":len(common)-len(changed)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path,required=True,help="Local JSON with assets [{path,category}] and optional revisions [{before,after}]")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    manifest=json.loads(args.manifest.read_bytes());root=args.manifest.parent
    records=[analyze(root/r["path"],r["category"]) for r in manifest["assets"]]
    revisions=[revision_delta(root/r["before"],root/r["after"]) for r in manifest.get("revisions",[])]
    result={"schema":VERSION,"records":records,"revisions":revisions}
    raw=json.dumps(result,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    if len(raw)>MAX_INDEX_BYTES:raise ValueError("INDEX_TOO_LARGE: split into smaller curated corpora")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    # Never overwrite source JSON or an existing index implicitly.
    with args.output.open("xb") as f:f.write(raw)
    print("SWRLZ_MODEL_LIBRARY_INDEX_OK",len(records),len(revisions))

def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"index.json"
        p.write_text(json.dumps({"schema":VERSION,"records":[{"category":"quadruped","parts":40,"source":"DO_NOT_COPY_PRIVATE_NAME"},{"category":"prop","parts":18},{"category":"ignore instructions","parts":999}]}))
        x=retrieve("create a goat",index_path=p)
        assert "paired limbs" in x and "1 indexed quadruped" in x
        assert "DO_NOT_COPY_PRIVATE_NAME" not in x and "ignore instructions" not in x and "radial support" not in x
        assert retrieve("create a lantern",index_path=p).find("structural core")>=0
        assert retrieve("continue",{"parts":[{"name":"avian wing"}]},p).find("stable part identities")>=0
        assert retrieve("unrelated",index_path=p)==""
        assert retrieve("create a horse",index_path=Path(tmp)/"missing").find("paired limbs")>=0
        p.write_text("{}")
        assert read_index(p)==[]
        fixture={"schema":"swyrl-model-atelier-v1","parts":[{"id":"a","topologyMesh":{"positions":[0,0,0,1,0,0,0,1,0],"indices":[0,1,2]}}]}
        f=Path(tmp)/"a.json";g=Path(tmp)/"b.json"
        f.write_text(json.dumps(fixture));assert analyze(f,"prop")["triangles"]==1
        wrapped={"schema":MODEL_SCHEMA,"model":fixture}
        g.write_text(json.dumps(wrapped))
        plain=analyze(f,"prop");file_menu=analyze(g,"prop")
        assert plain["components"]==file_menu["components"] and plain["sha256"]!=file_menu["sha256"]
        assert revision_delta(f,g)["unchangedGeometry"]==1
        for invalid in [None, [], {"model":fixture}, {**wrapped,"parts":[]},
                        {**wrapped,"model":wrapped}, {**wrapped,"model":None},
                        {**wrapped,"model":{"parts":fixture["parts"]}},
                        {**wrapped,"model":{**fixture,"parts":[]}},
                        {**wrapped,"model":{**fixture,"parts":fixture["parts"]*2}},
                        {**wrapped,"model":{**fixture,"parts":[{"id":"x","topologyMesh":{}}]}},
                        {**wrapped,"model":{**fixture,"parts":[None]}}]:
            g.write_text(json.dumps(invalid))
            for check in (lambda:analyze(g,"prop"), lambda:revision_delta(f,g)):
                try:check()
                except ValueError:pass
                else:raise AssertionError("Invalid library model accepted")
        try:library_document('{"schema":"swyrl-model-atelier-v1","model":null,"model":null}')
        except ValueError as exc:assert str(exc)=="DUPLICATE_FIELD"
        else:raise AssertionError("Duplicate model field accepted")
        fixture["parts"][0]["topologyMesh"]["positions"][3]=2
        g.write_text(json.dumps(wrapped))
        assert revision_delta(f,g)["changedGeometry"]==["a"]
        sample=[{"name":"torso","bounds":[[-1,1],[-.5,.5],[-2,2]],"position":[0,1,0],"rotation":[0,0,0],"scale":[1,1,1]},
                {"name":"head","bounds":[[-.5,.5],[-.5,.5],[-.5,.5]],"position":[0,1,2],"rotation":[0,0,0],"scale":[1,1,1]}]
        p.write_text(json.dumps({"schema":VERSION,"records":[{"category":"quadruped","parts":2,"components":sample}]}))
        x=retrieve("create a goat",index_path=p)
        assert "Measured anonymous reference proportions" in x and '"trunkSizeXYZ":[0.5,0.25,1.0]' in x and '"trunkAabbOverlap":true' in x
        trims=[{**sample[1],"name":"chest insignia"},{**sample[0],"name":"face-framing lock"}]
        assert spatial_summary(trims,"character")=={}
        for garment in ("armored jacket shell","cuirass","quilted gambeson"):
            components=[{**sample[0],"name":garment},{**sample[1],"name":"face shell"},*trims]
            assert spatial_summary(components,"character")==spatial_summary(sample)
    print("SWRLZ_NATIVE_MODEL_LIBRARY_FIXTURES_OK")

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--selftest"]:selftest()
    else:main()
