"""Inference-authored native modeling programs.

Programs are JSON data, never eval/exec, shell, imports or arbitrary Python.
The reviewed Python interpreter owns all geometry arithmetic and emits the
same Model Atelier root JSON as production references. Bounded first release:
indexed geometry and material presets, not embedded production-sized maps.
"""
import copy
import json
import math
import re
import hashlib
from swrlz_native_geometry import part, strips, lathe, document, validate

MATERIALS={"matte","metal","silk","gloss","emissive"}
MAX_PROGRAM=24000
MAX_PARTS=32
MAX_POINTS=32
ID=re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
HEX=re.compile(r"#[0-9a-fA-F]{6}\Z")
LESSON="""You are the native §E model author. Return ONLY a compact JSON modeling program, not prose, not vertex arrays or executable Python.
Root {"name":"asset title","ops":[...]}.
Every new geometry op has id, group, color (#RRGGBB), material (matte,metal,silk,gloss,emissive). Optional name. Y up; Z faces forward. Dimensions in native units. Build coherent 3D silhouettes with distinct named parts, not a single generic primitive.
Supported operations:
{"op":"box","id":"base","group":"Body","center":[0,0.2,0],"size":[1,0.4,1],"color":"#384057","material":"metal"}
{"op":"ellipsoid","id":"orb","group":"Core","center":[0,1,0],"radii":[0.3,0.4,0.3],"color":"#8040e0","material":"gloss"}
{"op":"lathe","id":"shaft","group":"Handle","center":[0,0,0],"profile":[[0.1,0.15],[0.2,0.21],[1.0,0.1]],"sides":12,"color":"#998144","material":"metal"} profile rows are [y,radius] strictly increasing y, positive radii.
{"op":"tube","id":"arc","group":"Trim","points":[[0,0.5,0],[0.5,0.9,0],[0.7,1.1,0.1]],"radius":0.04,"sides":8,"color":"#ddaa66","material":"metal"}
{"op":"mesh","id":"fin","group":"Blade","positions":[0,0,0,1,0,0,0,1,0],"uvs":[0,0,1,0,0,1],"indices":[0,1,2],"color":"#998899","material":"metal"} for custom surfaces, use nondegenerate indexed triangles and one UV pair per vertex.
{"op":"rings","id":"shell","group":"Armor","rings":[[[0,0,0],[1,0,0],[0,0,1]],[[0,1,0],[1,1,0],[0,1,1]]],"cap":true,"color":"#606070","material":"metal"} custom swept equal-sized polygon rings.
Revisions: root name optional, ops can also use {"op":"recolor","target":"exact existing part id","color":"#ff0000"}, {"op":"translate","target":"id","offset":[0,0.1,0]}, {"op":"resize","target":"id","factor":[1.3,1,1]}, {"op":"remove","target":"id"}, {"op":"material","target":"id","material":"metal"}. To replace geometry use the original id plus "replace":true, maintaining its identity; other parts are untouched. For purely unchanged rerender use ops:[] only in revision. Existing parts are listed separately. Add new parts with unique ids. Never re-create unrelated parts.
Limit 32 operations per request, 32 points per curve, 6-24 sides, 10000 total vertices and 200KB native JSON. Prefer compact math-based constructions. No file access, network access, imports, arbitrary code or external renderer. Output JSON only."""
def fail(reason):raise ValueError(reason)
def scalar(x,lo=-20,hi=20):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:fail("NUMBER_RANGE")
    return float(x)
def vec(x,positive=False):
    if not isinstance(x,list) or len(x)!=3:fail("VECTOR")
    return [scalar(v,.002,20) if positive else scalar(v) for v in x]
def label(s,limit=100):
    if not isinstance(s,str) or not 1<=len(s)<=limit or any(ord(c)<32 for c in s):fail("LABEL")
    return s
def key(s):
    if not isinstance(s,str) or not ID.fullmatch(s):fail("ID")
    return s
def color(s):
    if not isinstance(s,str) or not HEX.fullmatch(s):fail("COLOR")
    return s
def material(s):
    if s not in MATERIALS:fail("MATERIAL")
    return s
def sides(x):
    if type(x) is not int or not 6<=x<=24:fail("SIDES")
    return x
def exact(op,required,optional=()):
    if set(op)-set(required)-set(optional) or not set(required)<=set(op):fail("OP_FIELDS")
def mesh_box(center,size):
    x,y,z=center;a,b,c=[v/2 for v in size]
    faces=[((-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)),((a,-b,-c),(-a,-b,-c),(-a,b,-c),(a,b,-c)),((a,-b,c),(a,-b,-c),(a,b,-c),(a,b,c)),((-a,-b,-c),(-a,-b,c),(-a,b,c),(-a,b,-c)),((-a,b,c),(a,b,c),(a,b,-c),(-a,b,-c)),((-a,-b,-c),(a,-b,-c),(a,-b,c),(-a,-b,c))]
    pos=[];uv=[];ix=[]
    for f in faces:
        k=len(pos)//3
        for v,t in zip(f,((0,0),(1,0),(1,1),(0,1))):
            pos.extend((v[0]+x,v[1]+y,v[2]+z));uv.extend(t)
        ix.extend((k,k+1,k+2,k,k+2,k+3))
    return pos,uv,ix
def mesh_ellipsoid(center,radii):
    x,y,z=center;a,b,c=radii;n=16;rows=10;pos=[];uv=[];ix=[]
    # Rings exclude poles; triangles at pole are explicit, not degenerate quads.
    for j in range(1,rows):
        phi=math.pi*j/rows
        for k in range(n+1):
            theta=2*math.pi*k/n
            pos.extend((x+a*math.sin(phi)*math.cos(theta),y+b*math.cos(phi),z+c*math.sin(phi)*math.sin(theta)))
            uv.extend((k/n,j/rows))
    for j in range(rows-2):
        for k in range(n):
            s=j*(n+1)+k;t=s+n+1
            ix.extend((s,s+1,t,s+1,t+1,t))
    top=len(pos)//3;pos.extend((x,y+b,z));uv.extend((.5,0))
    bottom=len(pos)//3;pos.extend((x,y-b,z));uv.extend((.5,1))
    for k in range(n):
        end=(rows-2)*(n+1)+k
        ix.extend((top,k+1,k,bottom,end,end+1))
    return pos,uv,ix
def norm(v):
    s=math.sqrt(sum(a*a for a in v))
    if s<1e-7:fail("ZERO_VECTOR")
    return [a/s for a in v]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def tube_rings(points,radius,n):
    rings=[]
    for i,p in enumerate(points):
        a=points[max(0,i-1)];b=points[min(len(points)-1,i+1)]
        t=norm([b[j]-a[j] for j in range(3)])
        ref=[0,1,0] if abs(t[1])<.85 else [1,0,0]
        u=norm(cross(t,ref));v=cross(t,u)
        rings.append([[p[j]+radius*(u[j]*math.cos(2*math.pi*k/n)+v[j]*math.sin(2*math.pi*k/n)) for j in range(3)] for k in range(n)])
    return rings
def sequence(v,minn=2,maxn=MAX_POINTS):
    if not isinstance(v,list) or not minn<=len(v)<=maxn:fail("SEQUENCE")
    return v
def geometry(op):
    typ=op["op"];base={"op","id","group","color","material"};opt={"name","replace"}
    fields={"box":{"center","size"},"ellipsoid":{"center","radii"},"lathe":{"center","profile","sides"},"tube":{"points","radius","sides"},"rings":{"rings","cap"},"mesh":{"positions","uvs","indices"}}
    exact(op,base|fields[typ],opt)
    id=key(op["id"]);name=label(op.get("name",id));group=label(op["group"]);col=color(op["color"]);mat=material(op["material"])
    args=(id,name,group)
    if typ=="box":p=part(*args,*mesh_box(vec(op["center"]),vec(op["size"],True)),col,mat)
    elif typ=="ellipsoid":p=part(*args,*mesh_ellipsoid(vec(op["center"]),vec(op["radii"],True)),col,mat)
    elif typ=="lathe":
        profile=[]
        for row in sequence(op["profile"]):
            if not isinstance(row,list) or len(row)!=2:fail("PROFILE")
            profile.append((scalar(row[0]),scalar(row[1],.002,20)))
        if any(a[0]>=b[0] for a,b in zip(profile,profile[1:])):fail("PROFILE_ORDER")
        p=lathe(*args,profile,col,mat,sides(op["sides"]))
        center=vec(op["center"]);xyz=p["topologyMesh"]["positions"]
        for i in range(len(xyz)):xyz[i]=round(xyz[i]+center[i%3],5)
    elif typ=="tube":
        pts=[vec(x) for x in sequence(op["points"])]
        p=strips(*args,tube_rings(pts,scalar(op["radius"],.002,2),sides(op["sides"])),col,mat)
    elif typ=="rings":
        rings=[[vec(v) for v in sequence(row,3,24)] for row in sequence(op["rings"])]
        if type(op["cap"]) is not bool or len({len(r) for r in rings})!=1:fail("RINGS")
        p=strips(*args,rings,col,mat,cap=op["cap"])
    else:
        pos=[scalar(x) for x in sequence(op["positions"],9,4500)]
        uv=[scalar(x,0,1) for x in sequence(op["uvs"],6,3000)]
        ix=sequence(op["indices"],3,9000)
        if any(type(i) is not int or not 0<=i<len(pos)//3 for i in ix):fail("INDEX")
        p=part(*args,pos,uv,ix,col,mat)
    return p
def parse(text):
    if not isinstance(text,str) or len(text)>MAX_PROGRAM:fail("PROGRAM_BUDGET")
    text=text.strip()
    m=re.fullmatch(r"\x60{3}(?:json|JSON)?\s*(.*?)\s*\x60{3}",text,re.S)
    if m:text=m.group(1)
    def unique(items):
        d={}
        for k,v in items:
            if k in d:fail("DUPLICATE_KEY")
            d[k]=v
        return d
    p=json.loads(text,object_pairs_hook=unique,parse_constant=lambda _:fail("NONFINITE"))
    if not isinstance(p,dict) or set(p)-{"name","ops"} or not isinstance(p.get("ops"),list) or len(p["ops"])>MAX_PARTS:fail("PROGRAM_SHAPE")
    return p
def apply(program,prior=None):
    if prior is None and (not program.get("name") or not program["ops"]):fail("EMPTY_NEW")
    model=copy.deepcopy(prior) if prior else None
    parts={p["id"]:p for p in model["parts"]} if model else {}
    original=copy.deepcopy(parts)
    for op in program["ops"]:
        if not isinstance(op,dict):fail("OP_SHAPE")
        typ=op.get("op")
        if typ in ("box","ellipsoid","lathe","tube","rings","mesh"):
            p=geometry(op);id=p["id"]
            if id in parts and op.get("replace") is not True:fail("EXISTING_ID")
            if id not in parts and "replace" in op:fail("REPLACEMENT_TARGET")
            if id in parts:
                # New mesh coordinates use the old local origin and keep transform.
                for k in ("position","rotation","scale"):p[k]=copy.deepcopy(parts[id][k])
            elif model:
                # Place additions in the established world frame.
                p["position"]=[0,0,0]
            parts[id]=p
        else:
            if not model:fail("EDIT_WITHOUT_PRIOR")
            keys={"recolor":{"color"},"translate":{"offset"},"resize":{"factor"},"remove":set(),"material":{"material"}}
            if typ not in keys:fail("UNKNOWN_OP")
            exact(op,{"op","target"}|keys[typ]);id=key(op["target"])
            if id not in parts:fail("TARGET_NOT_FOUND")
            p=parts[id]
            if typ=="recolor":p["color"]=color(op["color"])
            elif typ=="material":p["material"]=material(op["material"])
            elif typ=="translate":p["position"]=[round(a+b,5) for a,b in zip(p["position"],vec(op["offset"]))]
            elif typ=="resize":
                f=vec(op["factor"],True)
                if any(not .2<=v<=5 for v in f):fail("RESIZE_RANGE")
                # Scale around current mesh's own bounding-box center.
                xyz=p["topologyMesh"]["positions"]
                center=[(min(xyz[k::3])+max(xyz[k::3]))/2 for k in range(3)]
                for i in range(len(xyz)):xyz[i]=round(center[i%3]+(xyz[i]-center[i%3])*f[i%3],5)
            else:del parts[id]
        if len(parts)>64:fail("PART_BUDGET")
    if not parts:fail("EMPTY_MODEL")
    if model:
        model["parts"]=list(parts.values())
        groups={}
        for p in model["parts"]:groups.setdefault(p["group"],[]).append(p["id"])
        prior_groups={g["name"]:g for g in model.get("meshGroups",[])}
        model["meshGroups"]=[{**prior_groups.get(k,{"id":"group-"+hashlib.sha256(k.encode()).hexdigest()[:16],"name":k}),"members":v} for k,v in groups.items()]
    else:model=document(label(program["name"]),list(parts.values()))
    stats,raw=validate(model)
    changed=sorted(k for k in original.keys()&parts.keys() if original[k]!=parts[k])
    return model,stats,raw,{"changedPartIds":changed,"addedPartIds":sorted(parts.keys()-original.keys()),"removedPartIds":sorted(original.keys()-parts.keys()),"preservedParts":len(original.keys()&parts.keys())-len(changed)}
def context(prior):
    if prior is None:return "No existing model. Build a new asset."
    rows=[]
    for p in prior["parts"]:
        xyz=p["topologyMesh"]["positions"]
        rows.append({"id":p["id"],"name":p["name"],"group":p["group"],"color":p["color"],"material":p["material"],"position":p["position"],"bounds":[[round(min(xyz[k::3]),3),round(max(xyz[k::3]),3)] for k in range(3)]})
    return json.dumps(rows,ensure_ascii=False,separators=(",",":"))
def selftest():
    plan={"name":"synthetic fixture","ops":[{"op":"box","id":"base","group":"Base","center":[0,0.2,0],"size":[1,.4,1],"color":"#aabbcc","material":"metal"},{"op":"ellipsoid","id":"orb","group":"Core","center":[0,1,0],"radii":[.2,.3,.2],"color":"#1122aa","material":"gloss"},{"op":"tube","id":"trim","group":"Trim","points":[[0,.5,0],[.3,.7,0],[.5,.9,.1]],"radius":.03,"sides":8,"color":"#aaccaa","material":"silk"}]}
    doc,stats,raw,_=apply(parse(json.dumps(plan)))
    assert stats["parts"]==3
    d,s,r,changes=apply(parse('{"ops":[{"op":"recolor","target":"orb","color":"#ff0000"}]}'),doc)
    assert changes["changedPartIds"]==["orb"] and changes["preservedParts"]==2 and doc["parts"][0]==d["parts"][0]
    assert apply({"ops":[]},d)[2]==r
    for bad in ('{"ops":[{"op":"exec","code":"import os"}]}','{"ops":[],"ops":[]}','{"ops":[{"op":"remove","target":"missing"}]}'):
        try:apply(parse(bad),doc)
        except (ValueError,AssertionError):pass
        else:raise AssertionError("unsafe operation accepted")
    print("SWRLZ_NATIVE_AUTHORING_PROGRAM_FIXTURES_OK")
if __name__=="__main__":selftest()
