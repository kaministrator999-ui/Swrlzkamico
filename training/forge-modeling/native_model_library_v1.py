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
            clean.append({"category":tag,"parts":n})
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
    return "\nRelevant spatial construction knowledge (reference evidence, not a recipe; adapt to user request and current tool budgets): "+" ".join(lines)

def analyze(path,category):
    """Extract measured metadata offline from an unpacked native JSON asset."""
    if category not in TAGS:raise ValueError("UNKNOWN_CATEGORY")
    p=Path(path)
    if p.stat().st_size>256_000_000:raise ValueError("ASSET_TOO_LARGE")
    raw=p.read_bytes()
    doc=json.loads(raw)
    if doc.get("schema")!="swyrl-model-atelier-v1":raise ValueError("UNKNOWN_SCHEMA")
    parts=doc.get("parts")
    if not isinstance(parts,list) or not parts:raise ValueError("NO_PARTS")
    seen=set();vertices=triangles=0;spatial=[]
    for part in parts:
        ident=part["id"]
        if ident in seen:raise ValueError("DUPLICATE_PART")
        seen.add(ident)
        mesh=part["topologyMesh"];v=mesh["positions"];ix=mesh["indices"]
        if not v or len(v)%3 or len(ix)%3 or not all(type(x) in (int,float) and math.isfinite(x) for x in v):raise ValueError("INVALID_GEOMETRY")
        if not all(type(i) is int and 0<=i<len(v)//3 for i in ix):raise ValueError("INVALID_INDEX")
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
        d=json.loads(Path(path).read_bytes())
        if d.get("schema")!="swyrl-model-atelier-v1":raise ValueError("UNKNOWN_SCHEMA")
        parts=d["parts"];out={}
        for p in parts:
            if p["id"] in out:raise ValueError("DUPLICATE_PART")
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
        fixture["parts"][0]["topologyMesh"]["positions"][3]=2
        g.write_text(json.dumps(fixture))
        assert revision_delta(f,g)["changedGeometry"]==["a"]
    print("SWRLZ_NATIVE_MODEL_LIBRARY_FIXTURES_OK")

if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--selftest"]:selftest()
    else:main()
