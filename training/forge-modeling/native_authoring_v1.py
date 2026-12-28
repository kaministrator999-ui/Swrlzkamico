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
For human heads use ["head","head","#c99580","matte",[0,1,0],[0.65,1,0.72],1] (center, size, facial depth multiplier). Continuous cranial, jaw, cheek, orbital and nose surface; do not build skin from floating primitives. Eyes and lips must follow the surface; inspect front and profile. Depth is geometry, not shading.
{"op":"box","id":"base","group":"Body","center":[0,0.2,0],"size":[1,0.4,1],"color":"#384057","material":"metal"}
{"op":"ellipsoid","id":"orb","group":"Core","center":[0,1,0],"radii":[0.3,0.4,0.3],"color":"#8040e0","material":"gloss"}
{"op":"lathe","id":"shaft","group":"Handle","center":[0,0,0],"profile":[[0.1,0.15],[0.2,0.21],[1.0,0.1]],"sides":12,"color":"#998144","material":"metal"} profile rows are [y,radius] strictly increasing y, positive radii.
{"op":"tube","id":"arc","group":"Trim","points":[[0,0.5,0],[0.5,0.9,0],[0.7,1.1,0.1]],"radius":0.04,"sides":8,"color":"#ddaa66","material":"metal"}
{"op":"mesh","id":"fin","group":"Blade","positions":[0,0,0,1,0,0,0,1,0],"uvs":[0,0,1,0,0,1],"indices":[0,1,2],"color":"#998899","material":"metal"} for custom surfaces, use nondegenerate indexed triangles and one UV pair per vertex.
{"op":"rings","id":"shell","group":"Armor","rings":[[[0,0,0],[1,0,0],[0,0,1]],[[0,1,0],[1,1,0],[0,1,1]]],"cap":true,"color":"#606070","material":"metal"} custom swept equal-sized polygon rings.
Revisions: root name optional, ops can also use {"op":"recolor","target":"exact existing part id","color":"#ff0000"}, {"op":"translate","target":"id","offset":[0,0.1,0]}, {"op":"resize","target":"id","factor":[1.3,1,1]}, {"op":"remove","target":"id"}, {"op":"material","target":"id","material":"metal"}. To replace geometry use the original id plus "replace":true, maintaining its identity; other parts are untouched. For purely unchanged rerender use ops:[] only in revision. Existing parts are listed separately. Add new parts with unique ids. Never re-create unrelated parts.
For local surface corrections use ["deform","existing-id",[0,1,0.3],0.2,[0,0,0.04]] (local center, radius, offset). Smooth falloff moves actual vertices, retaining UVs and indices. Offset magnitude must not exceed half radius.
Limit 32 operations per request, 32 points per curve, 6-24 sides, 100000 total vertices and 9MB native JSON. Prefer compact math-based constructions. No file access, network access, imports, arbitrary code or external renderer. Output JSON only."""
class GeometryIdentityError(ValueError):
    """Stable public error code plus bounded, structured repair data."""
    def __init__(self,reason,op,part_id):
        super().__init__(reason)
        self.repair_data={"id":part_id,"op":op.get("op"),"replace":op.get("replace") is True,
                          "rejectedOperation":json.dumps(op,ensure_ascii=False,separators=(",",":"))[:1600]}

RESIZE_MIN=.2
RESIZE_MAX=5

class ResizeRangeError(ValueError):
    def __init__(self,part_id,factors):
        super().__init__("RESIZE_RANGE")
        self.repair_data={"op":"resize","target":part_id,"factor":factors,
                          "allowedMultiplierRange":[RESIZE_MIN,RESIZE_MAX]}

def resize_factors(part_id,value):
    if not isinstance(value,list) or len(value)!=3:fail("VECTOR")
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in value):fail("NUMBER_RANGE")
    if any(not RESIZE_MIN<=v<=RESIZE_MAX for v in value):
        raise ResizeRangeError(part_id,list(value))
    return [float(v) for v in value]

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
def mesh_head(center,size,depth,*,n=40):
    """Continuous bounded anatomical surface; localized depth fields.
    Inspired by the Nyxen contour/depth workflow, not a copy of its mesh.
    Y up, positive Z anterior. Nonuniform latitude sampling near features.
    """
    ys=[-.49,-.47,-.44,-.40,-.36,-.32,-.28,-.24,-.20,-.16,-.12,-.08,-.04,0,.04,.08,.12,.16,.20,.25,.30,.35,.40,.44,.47,.49]
    pos=[];uv=[];ix=[]
    def g(x,y,cx,cy,sx,sy):
        return math.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
    for j,y in enumerate(ys):
        radial=math.sqrt(max(0,1-4*y*y))
        jaw=.78+.22/(1+math.exp(-18*(y+.19)))
        for k in range(n+1):
            t=2*math.pi*k/n
            x=.5*radial*jaw*math.cos(t)
            z=.5*radial*math.sin(t)
            front=max(0,math.sin(t))**4
            a=abs(x)
            delta=(.115*g(x,y,0,-.035,.075,.14)
                   +.055*g(x,y,0,-.14,.12,.055)
                   -.075*g(a,y,.19,.075,.105,.075)
                   +.045*g(a,y,.23,-.065,.13,.095)
                   +.025*g(a,y,.18,.16,.13,.055)
                   +.035*g(x,y,0,-.23,.17,.07)
                   +.025*g(x,y,0,-.36,.14,.065))
            z+=front*depth*delta
            pos.extend((center[0]+size[0]*x,center[1]+size[1]*y,center[2]+size[2]*z))
            uv.extend((k/n,j/(len(ys)-1)))
    for j in range(len(ys)-1):
        for k in range(n):
            a=j*(n+1)+k;b=a+1;c=a+n+1;d=c+1
            ix.extend((a,c,b,b,c,d))
    for j,y,reverse in ((0,-.5,False),(len(ys)-1,.5,True)):
        pole=len(pos)//3
        pos.extend((center[0],center[1]+size[1]*y,center[2]));uv.extend((.5,float(reverse)))
        for k in range(n):
            a=j*(n+1)+k;b=a+1
            ix.extend((pole,b,a) if reverse else (pole,a,b))
    return pos,uv,ix

def norm(v):
    s=math.sqrt(sum(a*a for a in v))
    if s<1e-7:fail("ZERO_VECTOR")
    return [a/s for a in v]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def normalize_tube_path(points):
    # Avoid coincident rings at the native coordinate precision.
    clean=[]
    for p in points:
        if not clean or math.dist(p,clean[-1])>1e-5:clean.append(list(p))
    if len(clean)<2:fail("TUBE_PATH_NO_DIRECTION")
    return clean

def tube_rings(points,radius,n):
    points=normalize_tube_path(points)
    rings=[];previous_u=None
    for i,p in enumerate(points):
        a=points[max(0,i-1)];b=points[min(len(points)-1,i+1)]
        tangent=[b[j]-a[j] for j in range(3)]
        # At a reversal the centered tangent can cancel. Use the adjacent
        # nonzero segment rather than abandoning the whole component.
        if sum(x*x for x in tangent)<1e-14:
            tangent=[b[j]-p[j] for j in range(3)] if i+1<len(points) else [p[j]-a[j] for j in range(3)]
        t=norm(tangent)
        u=None
        if previous_u is not None:
            dot=sum(x*y for x,y in zip(previous_u,t))
            projected=[x-dot*y for x,y in zip(previous_u,t)]
            if sum(x*x for x in projected)>1e-10:u=norm(projected)
        if u is None:
            axis=min(range(3),key=lambda k:abs(t[k]))
            u=norm(cross(t,[float(k==axis) for k in range(3)]))
        v=cross(t,u);previous_u=u
        rings.append([[p[j]+radius*(u[j]*math.cos(2*math.pi*k/n)+v[j]*math.sin(2*math.pi*k/n)) for j in range(3)] for k in range(n)])
    return rings
def sequence(v,minn=2,maxn=MAX_POINTS):
    if not isinstance(v,list) or not minn<=len(v)<=maxn:fail("SEQUENCE")
    return v
# Compact positional syntax reduces repeated JSON key tokens.
# One signature table drives both argument decoding and the token grammar.
# Native source validation is independent of grammar enforcement by the server.
GEOMETRY_SIGNATURES={
    "head":(("center","vec3"),("size","pos3"),("depth","positive")),
    "box":(("center","vec3"),("size","pos3")),
    "ellipsoid":(("center","vec3"),("radii","pos3")),
    "lathe":(("center","vec3"),("profile","profile"),("sides","sides")),
    "tube":(("points","path3"),("radius","positive"),("sides","sides")),
    "plate":(("outline","outline"),("depth","positive"),("z","number")),
    "helix":(("center","vec3"),("height","positive"),("radius","positive"),("turns","positive"),("wire","positive")),
    # Available to the interpreter; not offered in the bounded inference grammar.
    "rings":(("rings","rings"),("cap","boolean")),
    "mesh":(("positions","floats"),("uvs","floats"),("indices","integers")),
}
EDIT_SIGNATURES={
    "deform":(("target","id"),("center","vec3"),("radius","positive"),("offset","vec3")),
    "recolor":(("target","id"),("color","color")),
    "translate":(("target","id"),("offset","vec3")),
    "resize":(("target","id"),("factor","resize3")),
    "material":(("target","id"),("material","material")),
    "remove":(("target","id"),),
}
BASE_SIGNATURE=(("id","id"),("color","color"),("material","material"))
INFERRED_SHAPES=("head","box","ellipsoid","lathe","tube","plate","helix")
def expand(op):
    if isinstance(op,dict):return op
    if not isinstance(op,list) or not op or not isinstance(op[0],str):fail("OP_SHAPE")
    kind=op[0]
    if kind in EDIT_SIGNATURES:
        keys=[k for k,_ in EDIT_SIGNATURES[kind]]
        if len(op)!=len(keys)+1:fail("COMPACT_EDIT_ARITY_"+kind.upper())
        return {"op":kind,**dict(zip(keys,op[1:]))}
    replace=kind.startswith("replace:")
    if replace:kind=kind[len("replace:"):]
    if kind not in GEOMETRY_SIGNATURES:fail("UNKNOWN_OP")
    keys=[k for k,_ in BASE_SIGNATURE+GEOMETRY_SIGNATURES[kind]]
    if len(op)!=len(keys)+1:fail("COMPACT_GEOMETRY_ARITY_"+kind.upper())
    d={"op":kind,**dict(zip(keys,op[1:]))}
    d["group"]=d["id"]
    if replace:d["replace"]=True
    return d

def refinement_id_prefix(prior_ids):
    ids=sorted(set(key(v) for v in prior_ids))
    n=1
    while any(v.startswith("add"+str(n)+"-") for v in ids):n+=1
    return "add"+str(n)+"-"

def modeling_grammar(revision=False,prior_ids=None,*,slots=MAX_PARTS):
    """GBNF constrains the existing llama-server at decode time.
    Derive every operation's arity from the exact interpreter signature.
    Numeric and topological semantics are still checked by apply().
    """
    def lit(v):return json.dumps(json.dumps(v,ensure_ascii=True))
    def rule(name,kind,sig):
        return name+' ::= "[" ws '+lit(kind)+' ws'+''.join(' "," ws '+typ for _,typ in sig)+' "]" ws'
    scoped=revision and prior_ids is not None
    ids=sorted(set(key(v) for v in prior_ids)) if scoped else []
    if scoped and not ids:fail("EMPTY_MODEL")
    defs=[];names=[];shared=[]
    for kind in INFERRED_SHAPES:
        sig=BASE_SIGNATURE+GEOMETRY_SIGNATURES[kind]
        if not scoped:
            name="shape-"+kind
            names.append(name);defs.append(rule(name,kind,sig))
        if revision:
            name="replace-"+kind;names.append(name);shared.append(name)
            defs.append(rule(name,"replace:"+kind,(("id","existing-id"),)+sig[1:] if scoped else sig))
    if revision:
        for kind,sig in EDIT_SIGNATURES.items():
            if scoped and kind=="remove":continue
            name="edit-"+kind;names.append(name);shared.append(name)
            defs.append(rule(name,kind,tuple((k,"existing-id" if k=="target" else t) for k,t in sig) if scoped else sig))
    prefix=r'''root ::= "{" ws "\"name\"" ws ":" ws title "," ws "\"ops\"" ws ":" ws "[" ws op ("," ws op){0,8} "]" ws "}" ws
ws ::= [ \t\r\n]?
title ::= "\"" [^"\\\x00-\x1f]{1,80} "\"" ws
id ::= "\"" [A-Za-z0-9_-]{1,40} "\"" ws
color ::= "\"#" [0-9a-fA-F]{6} "\"" ws
material ::= ("\"matte\"" | "\"metal\"" | "\"silk\"" | "\"gloss\"" | "\"emissive\"") ws
number ::= "-"? ("0" | [1-9] [0-9]?) ("." [0-9]{1,3})? ws
positive ::= ("0" "." [0-9]{1,3} | [1-9] [0-9]? ("." [0-9]{1,3})?) ws
sides ::= ([6-9] | "1" [0-9] | "2" [0-4]) ws
vec3 ::= "[" ws number "," ws number "," ws number "]" ws
pos3 ::= "[" ws positive "," ws positive "," ws positive "]" ws
resizefactor ::= ("0." [2-9] [0-9]{0,2} | [1-4] ("." [0-9]{1,3})? | "5" ("." "0"{1,3})?) ws
resize3 ::= "[" ws resizefactor "," ws resizefactor "," ws resizefactor "]" ws
vec2 ::= "[" ws number "," ws number "]" ws
profilepair ::= "[" ws number "," ws positive "]" ws
profile ::= "[" ws profilepair "," ws profilepair ("," ws profilepair){0,6} "]" ws
radiusprofile ::= "[" ws positive "," ws positive ("," ws positive){0,6} "]" ws
path3 ::= "[" ws vec3 "," ws vec3 ("," ws vec3){0,8} "]" ws
outline ::= "[" ws vec2 "," ws vec2 "," ws vec2 ("," ws vec2){0,9} "]" ws
'''
    if scoped:
        # Preserve the existing program budget, with a disjoint ID namespace
        # for every operation slot, rather than only two operations.
        stem=refinement_id_prefix(ids)
        defs.append("existing-id ::= ("+" | ".join(lit(v) for v in ids)+") ws")
        prefix=prefix.replace('op ("," ws op){0,8}','slot-1',1)
        if not 1<=slots<=MAX_PARTS:fail("INVALID_SLOT_COUNT")
        for slot in range(1,slots+1):
            suffix=str(slot);id_rule="new-id-"+suffix
            defs.append(id_rule+" ::= "+json.dumps('"'+stem+suffix+"-")+' [A-Za-z0-9_-]{1,32} '+json.dumps('"')+" ws")
            choices=list(shared)
            for kind in INFERRED_SHAPES:
                name="shape-"+kind+"-"+suffix
                defs.append(rule(name,kind,(("id",id_rule),)+(BASE_SIGNATURE+GEOMETRY_SIGNATURES[kind])[1:]))
                choices.append(name)
            defs.append("operation-"+suffix+" ::= "+" | ".join(choices))
            tail=' ("," ws slot-'+str(slot+1)+')?' if slot<slots else ""
            defs.append("slot-"+suffix+" ::= operation-"+suffix+tail)
        return prefix+"\n".join(defs)+"\n"
    return prefix+"op ::= "+" | ".join(names)+"\n"+"\n".join(defs)+"\n"

# Design first, geometry second. Palette words carry a stable meaning through
# both stages; the geometry decoder cannot accidentally change a planned color.
PALETTE={
    "obsidian":"#20232C","black":"#171822","white":"#ECE8E0",
    "silver":"#C4D0E2","gold":"#C7A050","crimson":"#B82038",
    "red":"#D33138","emerald":"#18C969","green":"#36A95C",
    "blue":"#387BE8","cyan":"#33BCD4","purple":"#9746E8",
    "orange":"#E57932","yellow":"#F2CE43","brown":"#75472C",
    "gray":"#858892","pink":"#D96D9F","teal":"#269F99",
}
def palette_requirements(prompt):
    # Extract explicit adjective cues from affirmative requests, not filenames,
    # negated directions, alternatives, or all possible mentions of a color.
    if re.search(r"\b(?:not|without|avoid|instead|rather than|except|either|or)\b",prompt,re.I):
        return []
    aliases={"golden":"gold","grey":"gray","emerald-green":"emerald"}
    names=sorted(set(PALETTE)|set(aliases),key=len,reverse=True)
    result=[]
    for m in re.finditer(r"\b("+"|".join(names)+r")\b(?=\s+(?:[a-z][a-z-]*\s+){0,2}[a-z][a-z-]*)",prompt,re.I):
        name=aliases.get(m.group(1).lower(),m.group(1).lower())
        if name not in result:result.append(name)
    return result

def _grammar_literal(v):return json.dumps(json.dumps(v,ensure_ascii=True))

def design_grammar():
    base=modeling_grammar(False).split("op ::= ",1)[0]
    lines=base.splitlines()
    # Use only shared lexical rules, replace the root.
    lines[0]=r'root ::= "{" ws "\"name\"" ws ":" ws title "," ws "\"parts\"" ws ":" ws "[" ws component ("," ws component){0,11} "]" ws "}" ws'
    lines.append('shape ::= ('+' | '.join(_grammar_literal(x) for x in INFERRED_SHAPES)+') ws')
    lines.append('palette ::= color | ('+' | '.join(_grammar_literal(x) for x in PALETTE)+') ws')
    lines.append('component ::= "[" ws id "," ws shape "," ws palette "," ws material "," ws vec3 "," ws pos3 "]" ws')
    return "\n".join(lines)+"\n"

def spatial_requirements(prompt):
    # These are shape/placement hints for explicit modeling terminology, not
    # prebuilt assets. Do not impose planar semantics on arbitrary character heads.
    text=prompt.casefold()
    if re.search(r"\b(?:axe|hatchet)\s+heads?\b|\b(?:cutting|axe|sword|curved|obsidian)\s+blades?\b",text):
        return "Cutting surfaces must be broad, thin, custom plate profiles. Named left/right cutting components extend in negative/positive X, respectively, rather than opposite Z. Attach them near the working end of the handle."
    return ""

def resolve_spatial_design(rows,prompt):
    """Correct explicit dimensional constraints, not generate asset templates.
    Only the plan's inferred components are used. Keep the same IDs/materials.
    """
    if not spatial_requirements(prompt):return False
    heads=[r for r in rows if re.search(r"blade|head|cutting",r[0],re.I) and not re.search(r"ornament|trim|cap|pommel|decor",r[0],re.I)]
    handles=[r for r in rows if re.search(r"handle|haft|shaft|grip",r[0],re.I) and not re.search(r"trim|wrap|ornament",r[0],re.I)]
    if not heads:return False
    extent=max(r[4][1]+r[5][1]/2 for r in rows)-min(r[4][1]-r[5][1]/2 for r in rows)
    axis=max(handles,key=lambda r:r[5][1],default=None)
    changed=False
    for row in heads:
        before=copy.deepcopy(row)
        row[1]="plate"
        w,h,d=row[5]
        span=max(.16*extent,min(20, max(w,h)*.45),.025)
        w=max(w,span);h=max(h,span)
        row[5]=[round(w,5),round(h,5),round(max(.005,min(d,.22*min(w,h))),5)]
        if axis and re.search(r"head|axe",row[0],re.I):
            # Anchor a working head to the existing inferred handle's upper end.
            row[4][1]=round(axis[4][1]+axis[5][1]/2-.28*h,5)
            row[4][2]=axis[4][2]
            side=re.search(r"(?:^|[_-])(left|right|l|r)$",row[0],re.I)
            if side:
                sign=-1 if side.group(1).casefold() in ("l","left") else 1
                row[4][0]=round(axis[4][0]+sign*(w*.46+axis[5][0]*.2),5)
        changed|=row!=before
    # Paired details should not be stacked on top of one another. Reflect
    # explicitly named paired components about their inferred assembly center.
    groups={}
    for row in rows:
        m=re.fullmatch(r"(.+?)[_-](left|right|l|r)",row[0],re.I)
        if m:groups.setdefault(m.group(1).casefold(),{})["l" if m.group(2).casefold() in ("l","left") else "r"]=row
    center=axis[4][0] if axis else 0
    for pair in groups.values():
        if set(pair)!={"l","r"}:continue
        l,r=pair["l"],pair["r"]
        if l[1]!=r[1] or l[4][0]<r[4][0]-.05*min(l[5][0],r[5][0]):continue
        delta=max(abs(l[4][0]-center),abs(r[4][0]-center),min(l[5][0],r[5][0])*.38)
        l[4][0]=round(center-delta,5);r[4][0]=round(center+delta,5);changed=True
    return changed

def validate_spatial_design(rows,prompt):
    extent=max(r[4][1]+r[5][1]/2 for r in rows)-min(r[4][1]-r[5][1]/2 for r in rows)
    # Shape classification is based on the explicit request and inferred IDs.
    # No coordinates, component count, or mesh profile are supplied by this check.
    if spatial_requirements(prompt):
        heads=[r for r in rows if re.search(r"blade|head|cutting",r[0],re.I) and not re.search(r"ornament|trim|cap|pommel|decor",r[0],re.I)]
        if not heads:fail("DESIGN_CUTTING_COMPONENT_MISSING")
        for r in heads:
            w,h,d=r[5]
            if r[1]!="plate":fail("DESIGN_CUTTING_NEEDS_PLATE")
            if min(w,h)<extent*.12 or d>=min(w,h)*.6:fail("DESIGN_CUTTING_NEEDS_BROAD_THIN_PROFILE")
    groups={}
    for r in rows:
        m=re.fullmatch(r"(.+?)[_-](left|right|l|r)",r[0],re.I)
        if not m:continue
        side="l" if m.group(2).casefold() in ("l","left") else "r"
        groups.setdefault(m.group(1).casefold(),{})[side]=r
    for pair in groups.values():
        if set(pair)!={"l","r"}:continue
        l,r=pair["l"],pair["r"]
        if l[1]!=r[1]:continue
        # Named left/right pieces must actually occupy distinct X positions.
        # Asymmetric sizes or offsets are allowed.
        if l[4][0]>=r[4][0] or r[4][0]-l[4][0]<.05*min(l[5][0],r[5][0]):
            fail("DESIGN_LEFT_RIGHT_REQUIRES_X_SEPARATION")

def validate_design(design,prompt):
    if not isinstance(design,dict) or set(design)!={"name","parts"}:fail("DESIGN_SHAPE")
    label(design["name"],80)
    rows=sequence(design["parts"],1,12)
    ids=set();palette=set()
    # IDs are compiler-owned for newly created models. Keep the first name,
    # reserve other original names, and suffix collisions without losing parts.
    reserved={row[0] for row in rows if isinstance(row,list) and len(row)==6 and isinstance(row[0],str)}
    for row in rows:
        if not isinstance(row,list) or len(row)!=6:fail("DESIGN_COMPONENT_SHAPE")
        ident,shape,shade,mat,center,size=row
        vec(center);vec(size,True)
        key(ident);material(mat)
        if ident in ids:
            index=2
            while True:
                suffix="-"+str(index)
                candidate=ident[:64-len(suffix)]+suffix
                if candidate not in ids and candidate not in reserved:break
                index+=1
            row[0]=ident=candidate
        ids.add(ident)
        if shape not in INFERRED_SHAPES:fail("DESIGN_UNKNOWN_SHAPE")
        if shade in PALETTE:palette.add(shade)
        else:
            color(shade)
            palette.update(k for k,v in PALETTE.items() if v.casefold()==shade.casefold())
    missing=[c for c in palette_requirements(prompt) if c not in palette]
    if missing:fail("DESIGN_MISSING_PALETTE_"+"_".join(c.upper() for c in missing))
    resolve_spatial_design(rows,prompt)
    validate_spatial_design(rows,prompt)
    return design

# Shape-local parameters exclude global dimensions and translations.
# The component layout owns world-space bounds; geometry is fitted to it.
LOCAL_SIGNATURES={
    "head":("positive",),"box":(),"ellipsoid":(),
    "lathe":("radiusprofile","sides"),
    "tube":("path3","positive","sides"),
    "plate":("outline",),
    "helix":("positive",),
}
def parameter_grammar(design):
    lines=modeling_grammar(False).split("op ::= ",1)[0].splitlines()
    rows=design["parts"]
    lines[0]=r'root ::= "{" ws "\"params\"" ws ":" ws "[" ws '+ ' "," ws '.join("part-"+str(i) for i in range(len(rows)))+' "]" ws "}" ws'
    for i,row in enumerate(rows):
        sig=LOCAL_SIGNATURES[row[1]]
        lines.append("part-"+str(i)+' ::= "[" ws '+ ' "," ws '.join(sig)+' "]" ws')
    return "\n".join(lines)+"\n"

class LocalShapeError(ValueError):
    """Preserve the exact failing component for inference repair."""
    def __init__(self,reason,row,args):
        super().__init__(reason)
        self.repair_data={"id":row[0],"shape":row[1],"parameters":args}

def normalize_local_plate(outline):
    # Only inferred local shape parameters for a NEW asset use this repair.
    # Explicit geometry operations and replacements remain strictly checked.
    original=[]
    for p in sequence(outline,3,24):
        if not isinstance(p,list) or len(p)!=2:fail("PLATE_POINT")
        original.append(tuple(scalar(v) for v in p))
    pts=list(dict.fromkeys(original))
    if len(pts)<3:fail("PLATE_DUPLICATE_POINT")
    def orient(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    # A proper crossing admits a strictly shorter two-edge exchange.
    # Preserve the unique point set; never invent a hull or substitute a box.
    n=len(pts)
    for _ in range(n*n):
        crossed=False
        for i in range(n):
            for k in range(i+2,n):
                if i==0 and k==n-1:continue
                a,b,c,d=pts[i],pts[(i+1)%n],pts[k],pts[(k+1)%n]
                if orient(a,b,c)*orient(a,b,d)<0 and orient(c,d,a)*orient(c,d,b)<0:
                    pts[i+1:k+1]=reversed(pts[i+1:k+1])
                    crossed=True
                    break
            if crossed:break
        if not crossed:break
    result=[list(p) for p in pts]
    # An edge can pass through another vertex without a proper crossing.
    # Try radial perimeter order around interior points, preserving every
    # distinct vertex. Only the original strict triangulator may accept it.
    try:mesh_plate(result,.1,0)
    except ValueError as exc:
        if str(exc)!="PLATE_SELF_INTERSECTION":raise
        cx=sum(x for x,y in pts)/n
        cy=sum(y for x,y in pts)/n
        for x,y in pts:
            ox,oy=.93*cx+.07*x,.93*cy+.07*y
            if (ox,oy) in pts:continue
            ordered=sorted(pts,key=lambda p:(math.atan2(p[1]-oy,p[0]-ox),math.dist(p,(ox,oy))))
            candidate=[list(p) for p in ordered]
            try:mesh_plate(candidate,.1,0)
            except ValueError:continue
            result=candidate
            break
        else:raise
    assert set(pts)==set(original)
    return result

def fitted_geometry(row,args,repairs=None):
    ident,shape,shade,mat,center,size=row
    center=vec(center);size=vec(size,True)
    if not isinstance(args,list) or len(args)!=len(LOCAL_SIGNATURES[shape]):fail("PARAMETER_ARITY_"+shape.upper())
    if shape=="lathe":
        # The local radial profile is a sequence of radii, bottom to top.
        # Y is generated by the compiler; inference cannot repeat/reverse Y.
        # The world-space fit below owns the full height and width.
        radii=[scalar(v,.002,20) for v in sequence(args[0],2,8)]
        args=[[[i/(len(radii)-1),v] for i,v in enumerate(radii)],args[1]]
    local={
        "head":lambda:[[0,0,0],[1,1,1],args[0]],
        "box":lambda:[[0,0,0],[1,1,1]],
        "ellipsoid":lambda:[[0,0,0],[.5,.5,.5]],
        "lathe":lambda:[[0,0,0],*args],
        "tube":lambda:args,
        "plate":lambda:[args[0],.1,0],
        "helix":lambda:[[0,0,0],1,.2,args[0],.025],
    }[shape]()
    if shape=="tube":
        pts=[vec(x) for x in sequence(local[0])]
        try:clean=normalize_tube_path(pts)
        except ValueError as exc:
            if str(exc)!="TUBE_PATH_NO_DIRECTION":raise
            # A validated spatial plan supplies the missing axis.
            axis=max(range(3),key=lambda k:size[k])
            clean=[[(-.5 if k==axis else 0) for k in range(3)],[(.5 if k==axis else 0) for k in range(3)]]
            if repairs is not None:repairs.append({"id":ident,"reason":"TUBE_PATH_PLAN_AXIS","vertices":len(clean)})
        else:
            if len(clean)!=len(pts) and repairs is not None:repairs.append({"id":ident,"reason":"TUBE_PATH_DUPLICATE_POINT","vertices":len(clean)})
        local=[clean,*local[1:]]
    if shape=="plate":
        try:mesh_plate(local[0],.1,0)
        except ValueError as exc:
            if str(exc) not in ("PLATE_DUPLICATE_POINT","PLATE_SELF_INTERSECTION"):raise
            corrected=normalize_local_plate(local[0])
            local=[corrected,.1,0]
            if repairs is not None:repairs.append({"id":ident,"reason":str(exc),"vertices":len(corrected)})
    p=geometry(expand([shape,ident,PALETTE.get(shade,shade),mat,*local]))
    xyz=p["topologyMesh"]["positions"]
    for axis in range(3):
        lo=min(xyz[axis::3]);hi=max(xyz[axis::3])
        if hi-lo<1e-6:fail("LOCAL_ZERO_EXTENT")
        for i in range(axis,len(xyz),3):
            xyz[i]=round(center[axis]+size[axis]*((xyz[i]-lo)/(hi-lo)-.5),5)
    return p

def assemble_design(design,parameters,repairs=None):
    if not isinstance(parameters,dict) or set(parameters)!={"params"}:fail("PARAMETER_SHAPE")
    rows=parameters["params"]
    if not isinstance(rows,list) or len(rows)!=len(design["parts"]):fail("PARAMETER_COUNT")
    ops=[]
    for row,args in zip(design["parts"],rows):
        try:p=fitted_geometry(row,args,repairs)
        except ValueError as exc:
            if not re.fullmatch(r"[A-Z_]{1,80}",str(exc)):raise
            raise LocalShapeError(str(exc),row,copy.deepcopy(args)) from exc
        # This is trusted interpreter output, not a model-supplied native mesh.
        ops.append({"op":"fitted","part":p})
    return {"name":design["name"],"ops":ops}

def mesh_plate(outline,depth,z):
    # Ear-clipped simple XY polygon, closed front/back and side walls.
    pts=[]
    for v in sequence(outline,3,24):
        if not isinstance(v,list) or len(v)!=2:fail("PLATE_POINT")
        pts.append([scalar(v[0]),scalar(v[1])])
    if len({tuple(v) for v in pts})!=len(pts):fail("PLATE_DUPLICATE_POINT")
    def cross2(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def between(a,b,c):return min(a[0],b[0])-1e-9<=c[0]<=max(a[0],b[0])+1e-9 and min(a[1],b[1])-1e-9<=c[1]<=max(a[1],b[1])+1e-9
    def intersects(a,b,c,d):
        u,v,w,x=cross2(a,b,c),cross2(a,b,d),cross2(c,d,a),cross2(c,d,b)
        if u*v<0 and w*x<0:return True
        return any(abs(k)<1e-9 and between(l,m,n) for k,l,m,n in ((u,a,b,c),(v,a,b,d),(w,c,d,a),(x,c,d,b)))
    n=len(pts)
    for i in range(n):
        for j in range(i+1,n):
            if j==i+1 or (i==0 and j==n-1):continue
            if intersects(pts[i],pts[(i+1)%n],pts[j],pts[(j+1)%n]):fail("PLATE_SELF_INTERSECTION")
    area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))
    if abs(area)<1e-7:fail("PLATE_AREA")
    if area<0:pts.reverse()
    left=list(range(n));tris=[]
    def inside(p,a,b,c):
        return min(cross2(a,b,p),cross2(b,c,p),cross2(c,a,p))>=-1e-9
    while len(left)>3:
        for j,b in enumerate(left):
            a=left[j-1];c=left[(j+1)%len(left)]
            if cross2(pts[a],pts[b],pts[c])<=1e-8:continue
            if any(inside(pts[k],pts[a],pts[b],pts[c]) for k in left if k not in (a,b,c)):continue
            tris.append((a,b,c));del left[j];break
        else:fail("PLATE_TRIANGULATION")
    tris.append(tuple(left))
    xmin=min(p[0] for p in pts);ymin=min(p[1] for p in pts)
    w=max(p[0] for p in pts)-xmin;h=max(p[1] for p in pts)-ymin
    pos=[];uv=[];ix=[]
    for zz in (z+depth/2,z-depth/2):
        for x,y in pts:pos.extend((x,y,zz));uv.extend(((x-xmin)/w,(y-ymin)/h))
    for a,b,c in tris:ix.extend((a,b,c,n+a,n+c,n+b))
    for i in range(n):
        a=pts[i];b=pts[(i+1)%n];k=len(pos)//3
        pos.extend((*a,z+depth/2,*a,z-depth/2,*b,z-depth/2,*b,z+depth/2))
        uv.extend((0,0,0,1,1,1,1,0));ix.extend((k,k+1,k+2,k,k+2,k+3))
    return pos,uv,ix

def geometry(op):
    typ=op["op"];base={"op","id","group","color","material"};opt={"name","replace"}
    fields={"head":{"center","size","depth"},"box":{"center","size"},"ellipsoid":{"center","radii"},"lathe":{"center","profile","sides"},"tube":{"points","radius","sides"},"rings":{"rings","cap"},"mesh":{"positions","uvs","indices"},"plate":{"outline","depth","z"},"helix":{"center","height","radius","turns","wire"}}
    exact(op,base|fields[typ],opt)
    id=key(op["id"]);name=label(op.get("name",id));group=label(op["group"]);col=color(op["color"]);mat=material(op["material"])
    args=(id,name,group)
    if typ=="head":p=part(*args,*mesh_head(vec(op["center"]),vec(op["size"],True),scalar(op["depth"],.2,2)),col,mat)
    elif typ=="box":p=part(*args,*mesh_box(vec(op["center"]),vec(op["size"],True)),col,mat)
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
    elif typ=="plate":p=part(*args,*mesh_plate(op["outline"],scalar(op["depth"],.005,5),scalar(op["z"])),col,mat)
    elif typ=="helix":
        center=vec(op["center"]);height=scalar(op["height"],.05,15);radius=scalar(op["radius"],.01,3);turns=scalar(op["turns"],.25,8);wire=scalar(op["wire"],.005,.5)
        if wire>=radius or height/turns<=2*wire:fail("HELIX_SPACING")
        samples=max(12,math.ceil(turns*12));pts=[[center[0]+radius*math.cos(2*math.pi*turns*i/samples),center[1]+height*i/samples,center[2]+radius*math.sin(2*math.pi*turns*i/samples)] for i in range(samples+1)]
        p=strips(*args,tube_rings(pts,wire,8),col,mat)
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
STUDIO_FLOOR=.04

class StudioFloorError(ValueError):
    def __init__(self,part,operation=None):
        super().__init__("BELOW_STUDIO_FLOOR")
        local_min=min(part["topologyMesh"]["positions"][1::3])
        y=part["position"][1]
        self.repair_data={"id":part["id"],"op":operation,"localMinY":round(local_min,5),
                          "positionY":round(y,5),"studioMinY":round(local_min+y,5),
                          "minimumStudioY":STUDIO_FLOOR,"requiredUpwardShift":round(max(0,STUDIO_FLOOR-local_min-y),5)}

def apply(program,prior=None,*,trusted_fitted=False,refinement=False,floor_repairs=None):
    if prior is None and (not program.get("name") or not program["ops"]):fail("EMPTY_NEW")
    model=copy.deepcopy(prior) if prior else None
    parts={p["id"]:p for p in model["parts"]} if model else {}
    original=copy.deepcopy(parts)
    touched={}
    for op in program["ops"]:
        if trusted_fitted and isinstance(op,dict) and set(op)=={"op","part"} and op["op"]=="fitted":
            if prior is not None:fail("FITTED_NEW_ONLY")
            p=copy.deepcopy(op["part"])
            if p["id"] in parts:fail("EXISTING_ID")
            parts[p["id"]]=p
            continue
        op=expand(op)
        if not isinstance(op,dict):fail("OP_SHAPE")
        typ=op.get("op")
        touched[op.get("id") or op.get("target")]=typ
        if refinement and typ=="remove":fail("REFINEMENT_REMOVE")
        if typ in ("head","box","ellipsoid","lathe","tube","rings","mesh","plate","helix"):
            p=geometry(op);id=p["id"]
            if id in parts and op.get("replace") is not True:raise GeometryIdentityError("EXISTING_ID",op,id)
            if id not in parts and "replace" in op:raise GeometryIdentityError("REPLACEMENT_TARGET",op,id)
            if id in parts:
                # New mesh coordinates use the old local origin and keep transform.
                for k in ("position","rotation","scale"):p[k]=copy.deepcopy(parts[id][k])
            elif model:
                # Place additions in the established world frame.
                p["position"]=[0,0,0]
            parts[id]=p
        else:
            if not model:fail("EDIT_WITHOUT_PRIOR")
            keys={"deform":{"center","radius","offset"},"recolor":{"color"},"translate":{"offset"},"resize":{"factor"},"remove":set(),"material":{"material"}}
            if typ not in keys:fail("UNKNOWN_OP")
            exact(op,{"op","target"}|keys[typ]);id=key(op["target"])
            if id not in parts:fail("TARGET_NOT_FOUND")
            p=parts[id]
            if typ=="deform":
                if model.get("rigging") or model.get("poseFrames") or any(k in p for k in ("skinWeights","morphTargets","rigging","runtimeLOD")):fail("PROTECTED_GEOMETRY")
                center=vec(op["center"]);offset=vec(op["offset"]);radius=scalar(op["radius"],.001,20)
                if math.hypot(*offset)>radius*.5:fail("DEFORM_DISPLACEMENT")
                xyz=p["topologyMesh"]["positions"]
                for i in range(0,len(xyz),3):
                    d=math.dist(xyz[i:i+3],center)/radius
                    if d<1:
                        w=(1-d*d)**2
                        for k in range(3):xyz[i+k]=round(xyz[i+k]+offset[k]*w,5)
            elif typ=="recolor":p["color"]=color(op["color"])
            elif typ=="material":p["material"]=material(op["material"])
            elif typ=="translate":p["position"]=[round(a+b,5) for a,b in zip(p["position"],vec(op["offset"]))]
            elif typ=="resize":
                f=resize_factors(id,op["factor"])
                # Scale around current mesh's own bounding-box center.
                xyz=p["topologyMesh"]["positions"]
                center=[(min(xyz[k::3])+max(xyz[k::3]))/2 for k in range(3)]
                for i in range(len(xyz)):xyz[i]=round(center[i%3]+(xyz[i]-center[i%3])*f[i%3],5)
            else:del parts[id]
        if len(parts)>64:fail("PART_BUDGET")
    if not parts:fail("EMPTY_MODEL")
    if model:
        # Repair the actual mesh bounds after all coordinated edits. Both
        # additions and existing geometry edits can penetrate the floor.
        # Move only the offending edited component by the minimum required
        # vertical displacement (plus a precision guard), preserving shape,
        # horizontal placement, identity, and all unrelated parts.
        # Strict callers without the authoring repair policy still fail.
        pending_floor_repairs=[]
        for id,p in parts.items():
            local_min=min(p["topologyMesh"]["positions"][1::3])
            low=local_min+p["position"][1]
            if low>=STUDIO_FLOOR:continue
            before=original.get(id)
            spatially_edited=id in touched and (before is None or
                p["topologyMesh"]!=before["topologyMesh"] or p["position"]!=before["position"])
            if refinement and floor_repairs is not None and spatially_edited:
                old_y=p["position"][1]
                p["position"][1]=round(math.ceil((STUDIO_FLOOR-local_min+.00001)*100000)/100000,5)
                pending_floor_repairs.append({"id":id,"op":touched[id],
                    "upwardShift":round(p["position"][1]-old_y,5),
                    "priorStudioMinY":round(low,5),
                    "correctedStudioMinY":round(local_min+p["position"][1],5)})
            else:raise StudioFloorError(p,touched.get(id))
    if model:
        model["parts"]=list(parts.values())
        groups={}
        for p in model["parts"]:groups.setdefault(p["group"],[]).append(p["id"])
        prior_groups={g["name"]:g for g in model.get("meshGroups",[])}
        model["meshGroups"]=[{**prior_groups.get(k,{"id":"group-"+hashlib.sha256(k.encode()).hexdigest()[:16],"name":k}),"members":v} for k,v in groups.items()]
    else:model=document(label(program["name"]),list(parts.values()))
    try:stats,raw=validate(model)
    except AssertionError as exc:
        if exc.args and isinstance(exc.args[0],tuple) and exc.args[0][0]=="degenerate triangle":fail("DEGENERATE_TRIANGLE")
        if exc.args and exc.args[0]=="Mesh below studio floor":
            for p in model["parts"]:
                if min(p["topologyMesh"]["positions"][1::3])+p["position"][1]<STUDIO_FLOOR:
                    raise StudioFloorError(p,touched.get(p["id"])) from exc
            fail("BELOW_STUDIO_FLOOR")
        if len(model["parts"])>64:fail("PART_BUDGET")
        if sum(len(p["topologyMesh"]["positions"])//3 for p in model["parts"])>100000:fail("VERTEX_BUDGET")
        if len(json.dumps(model,ensure_ascii=False,separators=(",",":")).encode())>=9000000:fail("NATIVE_JSON_BUDGET")
        fail("INVALID_NATIVE_TOPOLOGY")
    if prior is not None and floor_repairs is not None:
        floor_repairs.extend(pending_floor_repairs)
    changed=sorted(k for k in original.keys()&parts.keys() if original[k]!=parts[k])
    return model,stats,raw,{"changedPartIds":changed,"addedPartIds":sorted(parts.keys()-original.keys()),"removedPartIds":sorted(original.keys()-parts.keys()),"preservedParts":len(original.keys()&parts.keys())-len(changed)}
# Bounded procedural UV paint, not generated image files or PBR claims.
# Indexed PNGs keep native chat source small; color is baked because the
# native renderer uses white material tint when a UV paint map is present.
PAINT_KEYS=("uvPaintPNG","uvPaintSourceW","uvPaintSourceH","uvPaintSourceBytes","uvPaintOffset")
def procedural_paint(part):
    if part.get("group","").startswith("Fauna "):
        from native_coat_v1 import paint
        return paint(part)
    if part.get("group")=="Animal details":return {}
    from native_character_v1 import anatomy_paint
    from native_detail_v1 import fine_paint
    finish=fine_paint(part)
    if finish is not None:return finish
    specialized=anatomy_paint(part)
    if specialized is not None:return specialized
    import struct,zlib,base64
    n=48
    rgb=tuple(int(part["color"][i:i+2],16) for i in (1,3,5))
    mat=part["material"]
    ident=part["id"].casefold()
    if mat=="emissive":return {}
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    levels=[.66,.76,.84,.91,.97,1.03,1.12,1.24]
    colors=bytes(max(0,min(255,round(v*f))) for f in levels for v in rgb)
    scan=bytearray()
    for y in range(n):
        scan.append(0)
        for x in range(n):
            u=x/n;v=y/n
            if re.search(r"grip|leather|handle|haft|wood",ident):
                # Fine directional grain plus restrained bands.
                f=.92+.08*math.sin(2*math.pi*(u*5+ .15*math.sin(v*12)))+.07*math.cos(2*math.pi*v*8)
            elif mat=="metal":
                f=.98+.10*math.sin(2*math.pi*u)+.04*math.cos(2*math.pi*v*12)+.04*math.sin(2*math.pi*(u+v)*4)
            elif mat=="silk":
                f=.94+.08*math.sin(2*math.pi*u*12)*math.cos(2*math.pi*v*12)+.05*math.sin(2*math.pi*v)
            else:
                f=.96+.06*math.cos(2*math.pi*u*4)*math.cos(2*math.pi*v*4)+.04*math.sin(2*math.pi*v)
            scan.append(min(range(len(levels)),key=lambda i:abs(levels[i]-f)))
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",n,n,8,3,0,0,0))+chunk(b"PLTE",colors)+chunk(b"IDAT",zlib.compress(bytes(scan),9))+chunk(b"IEND",b"")
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),"uvPaintSourceW":n,"uvPaintSourceH":n,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}

def finish_materials(doc,prior=None):
    """Finish new parts, or repaint only an edited *owned procedural* map.
    Preserve imported/hand-painted textures and exact no-op revisions.
    """
    old={p["id"]:p for p in prior["parts"]} if prior else {}
    for p in doc["parts"]:
        before=old.get(p["id"])
        if before is None:
            if not p.get("uvPaintPNG"):p.update(procedural_paint(p))
            continue
        if p.get("uvPaintPNG")==before.get("uvPaintPNG"):
            if p.get("color")==before.get("color") and p.get("material")==before.get("material"):continue
        elif p.get("uvPaintPNG"):continue  # Explicitly replaced paint.
        owned=procedural_paint(before)
        if before.get("uvPaintPNG") and (not owned or before["uvPaintPNG"]!=owned["uvPaintPNG"]):continue
        # Don't silently change the appearance of historical material-only assets.
        if not owned or not before.get("uvPaintPNG"):continue
        # The previous resolution selects the matching UV convention on old
        # characters. Read it before replacing the paint and its metadata.
        paint=procedural_paint(p)
        for k in PAINT_KEYS:p.pop(k,None)
        p.update(paint)
    stats,raw=validate(doc)
    return stats,raw

def context(prior):
    if prior is None:return "No existing model. Build a new asset."
    rows=[]
    for p in prior["parts"]:
        xyz=p["topologyMesh"]["positions"]
        bounds=[[min(xyz[k::3]),max(xyz[k::3])] for k in range(3)]
        mesh=p["topologyMesh"]; edges={}
        for a,b,c in zip(mesh["indices"][::3],mesh["indices"][1::3],mesh["indices"][2::3]):
            for x,y in ((a,b),(b,c),(c,a)):
                edge=tuple(sorted((x,y)));edges[edge]=edges.get(edge,0)+1
        rows.append({"vertices":len(xyz)//3,"triangles":len(mesh["indices"])//3,"boundaryEdges":sum(v==1 for v in edges.values()),"nonManifoldEdges":sum(v>2 for v in edges.values()),"id":p["id"],"name":p["name"],"group":p["group"],"color":p["color"],"material":p["material"],"position":p["position"],
                     "bounds":[[round(v,5) for v in axis] for axis in bounds],
                     "studioBounds":[[round(v+p["position"][k],5) for v in axis] for k,axis in enumerate(bounds)]})
    return json.dumps(rows,ensure_ascii=False,separators=(",",":"))
def selftest():
    plan={"name":"synthetic fixture","ops":[{"op":"box","id":"base","group":"Base","center":[0,0.2,0],"size":[1,.4,1],"color":"#aabbcc","material":"metal"},{"op":"ellipsoid","id":"orb","group":"Core","center":[0,1,0],"radii":[.2,.3,.2],"color":"#1122aa","material":"gloss"},{"op":"tube","id":"trim","group":"Trim","points":[[0,.5,0],[.3,.7,0],[.5,.9,.1]],"radius":.03,"sides":8,"color":"#aaccaa","material":"silk"}]}
    doc,stats,raw,_=apply(parse(json.dumps(plan)))
    assert stats["parts"]==3
    d,s,r,changes=apply(parse('{"ops":[{"op":"recolor","target":"orb","color":"#ff0000"}]}'),doc)
    assert changes["changedPartIds"]==["orb"] and changes["preservedParts"]==2 and doc["parts"][0]==d["parts"][0]
    assert apply({"ops":[]},d)[2]==r
    # The same multiplier contract applies during decoding and compilation.
    assert 'resize3' in next(l for l in modeling_grammar(True).splitlines() if l.startswith("edit-resize ::="))
    assert resize_factors("orb",[.2,1,5])==[.2,1.,5.]
    for factors in ([.199,1,1],[1,5.001,1],[0,1,1],[20,1,1]):
        try:apply({"ops":[["resize","orb",factors]]},doc)
        except ResizeRangeError as exc:
            assert str(exc)=="RESIZE_RANGE" and exc.repair_data=={"op":"resize","target":"orb","factor":factors,"allowedMultiplierRange":[.2,5]}
        else:raise AssertionError("Out-of-range resize accepted")
    changed,_,_,receipt=apply({"ops":[["resize","orb",[1.1,1,1]]]},doc)
    assert receipt["changedPartIds"]==["orb"] and changed["parts"][0]==doc["parts"][0]
    print("SWRLZ_NATIVE_RESIZE_RANGE_FIXTURES_OK")
    path=[[0,0,0],[0,0,0],[0,.4,0],[0,.4,0],[.2,.8,0]]
    assert len(tube_rings(path,.05,8))==3
    assert len(tube_rings([[0,0,0],[0,.4,0],[0,0,0]],.05,8))==3
    repairs=[]
    p=fitted_geometry(["fixture-tube","tube","gold","metal",[0,.6,0],[.2,1,.2]],[[[0,0,0],[0,0,0]],.05,8],repairs)
    assert repairs[0]["reason"]=="TUBE_PATH_PLAN_AXIS"
    assert abs(max(p["topologyMesh"]["positions"][1::3])-min(p["topologyMesh"]["positions"][1::3])-1)<1e-5
    try:tube_rings([[0,0,0],[0,0,0]],.05,8)
    except ValueError as exc:assert str(exc)=="TUBE_PATH_NO_DIRECTION"
    else:raise AssertionError("Unspecified tube direction silently invented")
    print("SWRLZ_NATIVE_TUBE_PATH_FIXTURES_OK")
    scoped=modeling_grammar(True,["base","orb","trim","add1-1-head"])
    compact=modeling_grammar(True,["head","neck"],slots=4)
    assert "slot-4 ::= operation-4" in compact and "slot-5" not in compact
    assert "slot-32 ::= operation-32" in scoped and "edit-remove ::=" not in scoped
    assert "existing-id" in next(l for l in scoped.splitlines() if l.startswith("replace-box ::="))
    assert "existing-id" in next(l for l in scoped.splitlines() if l.startswith("edit-resize ::="))
    assert "new-id-1 " in next(l for l in scoped.splitlines() if l.startswith("shape-box-1 ::="))
    assert "new-id-3 " in next(l for l in scoped.splitlines() if l.startswith("shape-box-3 ::="))
    assert "add2-32-" in scoped
    assert "add2-1-" in scoped and "add2-2-" in scoped
    before=copy.deepcopy(doc);fixes=[]
    near={"ops":[["box","add1-1-foot","#1122aa","matte",[0,.1,0],[.1,.2,.1]]]}
    lifted,_,_,delta=apply(near,doc,refinement=True,floor_repairs=fixes)
    assert doc==before and lifted["parts"][:3]==doc["parts"] and delta["addedPartIds"]==["add1-1-foot"]
    assert len(fixes)==1 and fixes[0]["id"]=="add1-1-foot"
    assert .04<=lifted["parts"][-1]["position"][1]<=.05
    # Four independent placements, including existing-part replacement,
    # resizing and a larger translation, must be repaired without retries.
    edits={"ops":[["translate","base",[.15,-.3,0]],
                  ["resize","orb",[1,5,1]],
                  ["replace:box","trim","#aaccaa","silk",[.5,-.2,.1],[.1,.4,.1]],
                  ["box","add1-1-foot","#1122aa","matte",[.2,-.4,.3],[.1,.2,.1]]]}
    fixes=[]
    grounded,_,_,receipt=apply(edits,doc,refinement=True,floor_repairs=fixes)
    assert {f["id"] for f in fixes}=={"base","orb","trim","add1-1-foot"}
    assert all(f["correctedStudioMinY"]>=STUDIO_FLOOR and f["upwardShift"]>0 for f in fixes)
    assert receipt["changedPartIds"]==["base","orb","trim"] and receipt["addedPartIds"]==["add1-1-foot"]
    assert grounded["parts"][0]["topologyMesh"]==doc["parts"][0]["topologyMesh"]
    assert grounded["parts"][0]["position"][0]==.15
    assert doc==before
    fixes=[]
    one,_,_,receipt=apply({"ops":[["translate","base",[0,-.2,0]]]},doc,refinement=True,floor_repairs=fixes)
    assert one["parts"][1:]==doc["parts"][1:] and receipt["preservedParts"]==2
    assert json.loads(context(one))[0]["studioBounds"][1][0]>=STUDIO_FLOOR
    try:apply({"ops":[["translate","base",[0,-.2,0]]]},doc)
    except StudioFloorError as exc:
        assert exc.repair_data["studioMinY"]<.04 and exc.repair_data["requiredUpwardShift"]>0
    else:raise AssertionError("Strict placement accepted below-floor geometry")
    # No repair of an unrelated, pre-existing invalid component.
    invalid=copy.deepcopy(doc);invalid["parts"][0]["position"][1]=-1
    fixes=[]
    try:apply({"ops":[["recolor","orb","#ff0000"]]},invalid,refinement=True,floor_repairs=fixes)
    except StudioFloorError:assert not fixes
    else:raise AssertionError("Unrelated invalid component silently moved")
    print("SWRLZ_NATIVE_FLOOR_CORRECTION_FIXTURES_OK")
    batch={"ops":[["box","add1-"+str(n)+"-detail","#1122aa","matte",[0,.5+n*.1,0],[.1,.1,.1]] for n in range(1,7)]}
    multi,_,_,delta=apply(batch,doc,refinement=True,floor_repairs=[])
    assert len(delta["addedPartIds"])==6 and multi["parts"][:len(doc["parts"])]==doc["parts"]
    print("SWRLZ_NATIVE_MULTI_OPERATION_FIXTURES_OK")
    print("SWRLZ_NATIVE_REFINEMENT_CONSTRAINT_FIXTURES_OK")
    collision={"ops":[["ellipsoid","orb","#1122aa","gloss",[0,1,0],[.2,.3,.2]]]}
    try:apply(collision,doc)
    except GeometryIdentityError as exc:
        assert str(exc)=="EXISTING_ID" and exc.repair_data["id"]=="orb"
    else:raise AssertionError("duplicate geometry accepted")
    replacement={"ops":[["replace:ellipsoid","orb","#1122aa","gloss",[0,1,0],[.3,.4,.2]]]}
    updated,_,_,delta=apply(replacement,doc)
    assert delta["changedPartIds"]==["orb"] and delta["preservedParts"]==2
    assert updated["parts"][0]==doc["parts"][0]
    for bad in ('{"ops":[{"op":"exec","code":"import os"}]}','{"ops":[],"ops":[]}','{"ops":[{"op":"remove","target":"missing"}]}'):
        try:apply(parse(bad),doc)
        except (ValueError,AssertionError):pass
        else:raise AssertionError("unsafe operation accepted")
    compact={"name":"Concave panel and coil","ops":[["plate","panel","#121212","metal",[[0,.2],[1,.2],[1,.9],[.5,.6],[0,1]],.1,0],["helix","coil","#ccaa55","metal",[0,.2,0],1,.18,2,.025]]}
    cdoc,cstats,craw,_=apply(parse(json.dumps(compact)))
    assert cstats["parts"]==2 and cstats["triangles"]>40
    revised,_,_,receipt=apply({"ops":[["recolor","coil","#ff0000"]]},cdoc)
    assert receipt["changedPartIds"]==["coil"] and revised["parts"][0]==cdoc["parts"][0]
    try:mesh_plate([[0,0],[1,1],[1,0],[0,1]],.1,0)
    except ValueError as exc:assert str(exc)=="PLATE_SELF_INTERSECTION"
    else:raise AssertionError("self intersecting outline accepted")
    # Deterministic local-only perimeter recovery, including a repeated
    # closing point. Explicit plate operations must still reject crossings.
    crossed=[[0,0],[1,1],[1,0],[0,1],[0,0]]
    touch=[[0,0],[2,0],[2,2],[1,0],[0,2]]
    repaired=normalize_local_plate(touch)
    assert sorted(repaired)==sorted(touch)
    mesh_plate(repaired,.1,0)
    try:normalize_local_plate([[0,0],[1,0],[2,0],[3,0]])
    except ValueError:pass
    else:raise AssertionError("collinear polygon accepted")
    fixed=normalize_local_plate(crossed)
    assert len(fixed)==4 and {tuple(x) for x in fixed}=={tuple(x) for x in crossed}
    concave=[[0,0],[2,0],[2,2],[1,1],[0,2]]
    assert normalize_local_plate(concave)==concave
    plan={"name":"Panel","parts":[["panel","plate","gold","metal",[0,1,0],[2,1,.1]]]}
    repaired=[]
    program=assemble_design(plan,{"params":[[crossed]]},repaired)
    pdoc,stats,_,_=apply(program,trusted_fitted=True)
    assert stats["parts"]==1 and stats["triangles"]==12 and len(repaired)==1
    assert pdoc["parts"][0]["id"]=="panel"
    try:assemble_design(plan,{"params":[[[[0,0],[1,0],[2,0]]]]})
    except LocalShapeError as exc:
        assert str(exc)=="PLATE_AREA" and exc.repair_data["id"]=="panel"
    else:raise AssertionError("zero-area outline accepted")
    print("SWRLZ_NATIVE_PLATE_RECOVERY_FIXTURES_OK")
    for is_revision in (False,True):
        grammar=modeling_grammar(is_revision)
        assert grammar.startswith("root ::=")
        assert next(line for line in grammar.splitlines() if line.startswith("shape-helix ::=")).count('"," ws')==len(BASE_SIGNATURE+GEOMETRY_SIGNATURES["helix"])
        assert ("edit-recolor ::=" in grammar)==is_revision
        assert ("replace-plate ::=" in grammar)==is_revision
    try:expand(["helix","coil","#ff0000","metal",[0,0,0],1,.2,2])
    except ValueError as exc:assert str(exc)=="COMPACT_GEOMETRY_ARITY_HELIX"
    else:raise AssertionError("invalid helix arity accepted")
    design={"name":"Garden lamp","parts":[["post","lathe","gold","metal",[0,.5,0],[.2,1,.2]],["light","ellipsoid","emerald","emissive",[0,1.2,0],[.4,.4,.4]]]}
    validate_design(design,"Make a golden post with an emerald light")
    assert "component ::=" in design_grammar()
    pg=parameter_grammar(design)
    assert "part-0 ::= " in pg and "part-1 ::= " in pg
    program=assemble_design(design,{"params":[[[.1,.1],8],[]]})
    d,_,_,_=apply(program,trusted_fitted=True)
    assert d["parts"][1]["color"]==PALETTE["emerald"]
    p=d["parts"][1]["topologyMesh"]["positions"]
    assert abs(max(p[::3])-min(p[::3])-.4)<1e-5
    try:apply(program)
    except ValueError:pass
    else:raise AssertionError("untrusted fitted geometry accepted")
    try:validate_design(design,"Make a crimson trim")
    except ValueError as exc:assert str(exc)=="DESIGN_MISSING_PALETTE_CRIMSON"
    else:raise AssertionError("missing explicit palette accepted")
    bad=[["panel_l","plate","gold","metal",[0,1,-1],[1,1,.1]],["panel_r","plate","gold","metal",[0,1,1],[1,1,.1]]]
    try:validate_spatial_design(bad,"two decorative panels")
    except ValueError as exc:assert str(exc)=="DESIGN_LEFT_RIGHT_REQUIRES_X_SEPARATION"
    else:raise AssertionError("Z-axis separation accepted as left/right")
    layout=[["handle","lathe","brown","matte",[0,1,0],[.12,2,.12]],["head_l","lathe","obsidian","metal",[0,1,-.4],[.1,.1,.2]],["head_r","lathe","obsidian","metal",[0,1,.4],[.1,.1,.2]]]
    assert resolve_spatial_design(layout,"Create 3D axe heads")
    validate_spatial_design(layout,"Create 3D axe heads")
    assert layout[1][1]=="plate" and layout[1][4][0]<0<layout[2][4][0]
    assert layout[1][5][2]<min(layout[1][5][:2])*.6
    # Real native UV maps are bounded and deterministic; geometry remains exact.
    base=copy.deepcopy(cdoc)
    g,raw=finish_materials(cdoc)
    assert all(p["uvPaintPNG"].startswith("data:image/png;base64,") for p in cdoc["parts"])
    assert all(p["topologyMesh"]==q["topologyMesh"] for p,q in zip(cdoc["parts"],base["parts"]))
    assert finish_materials(copy.deepcopy(cdoc),cdoc)[1]==raw
    repaint,_,_,_=apply({"ops":[["recolor","coil","#ff0000"]]},cdoc)
    finish_materials(repaint,cdoc)
    assert repaint["parts"][0]==cdoc["parts"][0] and repaint["parts"][1]["uvPaintPNG"]!=cdoc["parts"][1]["uvPaintPNG"]
    # Exact failure classes from OVH simple-lantern acceptance.
    collision={"name":"Repeated radial components","parts":[["cap","lathe","gold","metal",[0,.2,0],[.4,.4,.4]],["cap","lathe","gold","metal",[0,.7,0],[.4,.4,.4]],["cap-2","lathe","gold","metal",[0,1.2,0],[.4,.4,.4]]]}
    validate_design(collision,"Render a model.")
    assert [r[0] for r in collision["parts"]]==["cap","cap-3","cap-2"]
    assert "radiusprofile" in parameter_grammar(collision)
    authored=assemble_design(collision,{"params":[[[.2,.4,.2],8],[[.4,.3,.2],8],[[.2,.3,.4],8]]})
    model,_,_,_=apply(authored,trusted_fitted=True)
    assert len(model["parts"])==3
    for p in model["parts"]:
        assert p["topologyMesh"]["indices"]
    # Standalone @render local deformation: preserve source and connectivity.
    source=copy.deepcopy(doc)
    target=source["parts"][0]
    mesh=target["topologyMesh"]
    center=mesh["positions"][:3]
    changed,_,_,receipt=apply({"ops":[["deform",target["id"],center,.2,[.02,0,0]]]},source)
    assert receipt["changedPartIds"]==[target["id"]]
    assert changed["parts"][0]["topologyMesh"]["indices"]==mesh["indices"]
    assert changed["parts"][0]["topologyMesh"]["uvs"]==mesh["uvs"]
    assert changed["parts"][1:]==source["parts"][1:]
    assert source==doc
    assert "edit-deform ::=" in modeling_grammar(True)
    assert "edit-deform ::=" not in modeling_grammar(False)
    try:apply({"ops":[["deform",target["id"],center,.2,[1,0,0]]]},source)
    except ValueError as exc:assert str(exc)=="DEFORM_DISPLACEMENT"
    else:raise AssertionError("unbounded deformation accepted")
    print("SWRLZ_NATIVE_LOCAL_DEFORM_FIXTURES_OK")
    print("SWRLZ_NATIVE_AUTHORING_PROGRAM_FIXTURES_OK")
if __name__=="__main__":selftest()
