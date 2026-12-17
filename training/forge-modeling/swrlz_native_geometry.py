"""Bounded procedural native geometry for the first §C production worker.

No model-supplied code is executed. All vertices, UVs and triangles are authored
by these deterministic routines. The native browser independently validates
and loads the resulting editable document.
"""
import json
import math
import hashlib

SCHEMA="swyrl-model-atelier-v1"
def rnd(x):return round(float(x),5)

def part(key,name,group,positions,uv,indices,color,material="matte"):
    return {"id":key,"name":name,"kind":"topologyMesh","group":group,
            "position":[0,0,0],"rotation":[0,0,0],"scale":[1,1,1],
            "color":color,"material":material,
            "topologyMesh":{"positions":[rnd(v) for v in positions],
                            "uvs":[rnd(v) for v in uv],"indices":indices}}

def strips(key,name,group,rings,color,material="matte",cap=True):
    """Closed polygonal profile swept through a sequence of authored rings."""
    n=len(rings[0])
    assert n>=3 and len(rings)>=2 and all(len(r)==n for r in rings)
    pos=[];uv=[];idx=[]
    for j,ring in enumerate(rings):
        for i in range(n+1):
            pos.extend(ring[i%n]);uv.extend((i/n,j/(len(rings)-1)))
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*(n+1)+i;b=a+1;c=a+n+1;d=c+1
            idx.extend((a,c,b,b,c,d))
    if cap:
        for row,reverse in ((rings[0],False),(rings[-1],True)):
            start=len(pos)//3
            center=tuple(sum(v[k] for v in row)/n for k in range(3))
            pos.extend(center);uv.extend((.5,.5))
            for i,v in enumerate(row):
                pos.extend(v);t=2*math.pi*i/n
                uv.extend((.5+.48*math.cos(t),.5+.48*math.sin(t)))
            for i in range(n):
                a=start+1+i;b=start+1+(i+1)%n
                idx.extend((start,b,a) if reverse else (start,a,b))
    return part(key,name,group,pos,uv,idx,color,material)

def tube(key,name,group,points,radius,color,material="silk",sides=6):
    rings=[]
    for i,(x,y,z) in enumerate(points):
        prev=points[max(0,i-1)];nxt=points[min(len(points)-1,i+1)]
        dx=nxt[0]-prev[0];dy=nxt[1]-prev[1];norm=math.hypot(dx,dy) or 1
        nx=dy/norm;ny=-dx/norm
        rings.append([(x+nx*radius*math.cos(t),y+ny*radius*math.cos(t),z+radius*math.sin(t))
                      for t in (2*math.pi*k/sides for k in range(sides))])
    return strips(key,name,group,rings,color,material)

def lathe(key,name,group,profile,color,material="silk",sides=10):
    # Ring ordering matches the Y-up native mesh winding.
    rings=[[(r*math.cos(t),y,r*math.sin(t)) for t in
            (2*math.pi*k/sides for k in range(sides))] for y,r in profile]
    return strips(key,name,group,rings,color,material)

def cube():
    p=[];uv=[];idx=[]
    # Separate vertices at each face so the UV island is explicit.
    faces=[((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)),
           ((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)),
           ((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)),
           ((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)),
           ((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)),
           ((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1))]
    for face in faces:
        a=len(p)//3
        for xyz,t in zip(face,((0,0),(1,0),(1,1),(0,1))):
            p.extend(v*.5 for v in xyz);uv.extend(t)
        idx.extend((a,a+1,a+2,a,a+2,a+3))
    return document("Native UV Cube",[part("cube","UV-mapped cube","Cube",p,uv,idx,"#698ce1")])

def blade(side):
    # Paired sweep from the celestial guard to two outward-curving tips.
    # The silver bevel and the dark ridge are separate editable surfaces,
    # sharing exactly the same ring coordinates (no hidden duplicate shell).
    profile=[(.40,.16,.055,.045),(.54,.23,.075,.06),(.82,.29,.087,.065),
             (1.15,.33,.088,.064),(1.50,.37,.079,.058),(1.83,.41,.067,.049),
             (2.13,.46,.052,.039),(2.37,.52,.033,.027),(2.55,.60,.012,.012),
             (2.64,.65,.003,.003)]
    rings=[]
    for y,x,w,t in profile:
        x*=side
        # Diamond cross-section with extra shoulder points.
        rings.append([(x-w,y,0),(x-.63*w,y,-t*.72),(x,y,-t),
                      (x+.63*w,y,-t*.72),(x+w,y,0),
                      (x+.63*w,y,t*.72),(x,y,t),(x-.63*w,y,t*.72)])
    out=[]
    prefix="left" if side<0 else "right"
    for label,faces,color,mat in (
        ("obsidian",(1,2,5,6),"#14162a","silk"),
        ("silver-edge",(0,3,4,7),"#c4d0e2","silk")):
        pos=[];uv=[];ix=[]
        for k in faces:
            base=len(pos)//3
            for j,row in enumerate(rings):
                pos.extend(row[k]);pos.extend(row[(k+1)%8])
                uv.extend((0,j/(len(rings)-1),1,j/(len(rings)-1)))
            for j in range(len(rings)-1):
                a=base+2*j;ix.extend((a,a+2,a+1,a+1,a+2,a+3))
        # Small caps close each blade, without an overlapping internal solid.
        if label=="silver-edge":
            for row,rev in ((rings[0],False),(rings[-1],True)):
                a=len(pos)//3
                pos.extend(tuple(sum(v[k] for v in row)/8 for k in range(3)));uv.extend((.5,.5))
                for i,v in enumerate(row):
                    pos.extend(v);uv.extend((.5+.45*math.cos(i*math.pi/4),.5+.45*math.sin(i*math.pi/4)))
                for i in range(8):
                    x=a+1+i;y=a+1+(i+1)%8;ix.extend((a,y,x) if rev else (a,x,y))
        out.append(part(prefix+"-"+label,prefix.title()+" "+label,"Blade",pos,uv,ix,color,mat))
    for sign in (-1,1):
        pts=[(side*x,y,sign*(t+.002)) for y,x,w,t in profile[1:-1]]
        out.append(tube(prefix+"-inlay-"+str(sign),"Gold blade inlay","Blade",pts,.008,"#c6a453",sides=4))
    return out

def sword():
    p=blade(-1)+blade(1)
    # Open celestial cage, deliberately not filled with an opaque disk.
    for sign in (-1,1):
        pts=[(sign*.24*math.sin(i*math.pi/8),.08+.29*math.cos(i*math.pi/8),0) for i in range(9)]
        p.append(tube("guard-ring-"+str(sign),"Celestial guard arc","Guard",pts,.036,"#c7a050"))
        pts=[(sign*x,y,0) for x,y in ((.07,-.14),(.20,-.08),(.34,.02),(.48,.19),(.55,.29),(.49,.37))]
        p.append(tube("guard-wing-"+str(sign),"Swept quillon","Guard",pts,.036,"#bcc8de"))
    p.append(lathe("crystal","Violet faceted crystal","Crystal",[( -.105,.002),(-.065,.073),(.15,.084),(.245,.002)],"#9746e8","silk",6))
    p.append(lathe("grip","Dark leather grip","Handle",[(-.91,.069),(-.81,.083),(-.28,.08),(-.19,.064)],"#24202b","matte"))
    for i,y in enumerate((-.82,-.70,-.58,-.46,-.34,-.22)):
        p.append(lathe("wrap-"+str(i),"Grip binding","Handle",[(y-.018,.08),(y,.091),(y+.018,.08)],"#51404a","matte",8))
    for i,y in enumerate((-.90,-.17)):
        p.append(lathe("collar-"+str(i),"Gold collar","Handle",[(y-.035,.071),(y,.105),(y+.035,.071)],"#c7a050"))
    p.append(lathe("pommel","Celestial pommel","Pommel",[(-1.13,.013),(-1.07,.106),(-.99,.119),(-.92,.058)],"#c7a050","silk",8))
    p.append(lathe("pommel-gem","Pommel inset","Pommel",[(-1.18,.002),(-1.13,.05),(-1.10,.027)],"#a055e8","silk",6))
    return document("Eclipse Sovereign — procedural first pass",p)

def document(name,parts):
    # Native studio has a ground plane at Y=0. Keep every generated surface
    # above it, retaining local topology and relative component placement.
    low=min(p["topologyMesh"]["positions"][i] for p in parts for i in range(1,len(p["topologyMesh"]["positions"]),3))
    lift=rnd(max(0,-low)+.045)
    for p in parts:p["position"][1]=lift
    groups={}
    for p in parts:groups.setdefault(p["group"],[]).append(p["id"])
    return {"schema":SCHEMA,"name":name,"parts":parts,
            "meshGroups":[{"id":"group-"+k.lower(),"name":k,"members":v} for k,v in groups.items()],
            "references":[],"poseFrames":[],"poseNeutral":{},"editedAt":"native-production-v1"}

def validate(doc):
    assert doc["schema"]==SCHEMA and "model" not in doc
    ids=set();vertices=triangles=0
    for p in doc["parts"]:
        assert p["id"] not in ids;ids.add(p["id"])
        m=p["topologyMesh"];v=m["positions"];u=m["uvs"];i=m["indices"]
        assert len(v)%3==0 and len(u)==len(v)//3*2 and len(i)%3==0
        assert all(math.isfinite(x) for x in v+u)
        assert min(v[1::3])+p["position"][1]>=.04, "Mesh below studio floor"
        assert all(type(x) is int and 0<=x<len(v)//3 for x in i)
        for a,b,c in zip(i[::3],i[1::3],i[2::3]):
            pa,pb,pc=[v[x*3:x*3+3] for x in (a,b,c)]
            d=[pb[k]-pa[k] for k in range(3)];e=[pc[k]-pa[k] for k in range(3)]
            area2=sum(x*x for x in (d[1]*e[2]-d[2]*e[1],d[2]*e[0]-d[0]*e[2],d[0]*e[1]-d[1]*e[0]))
            assert area2>1e-18,("degenerate triangle",p["id"])
        vertices+=len(v)//3;triangles+=len(i)//3
    assert ids and len(ids)<=64 and vertices<=100000
    assert {x for g in doc["meshGroups"] for x in g["members"]}==ids
    raw=json.dumps(doc,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    assert len(raw)<9000000
    return {"parts":len(ids),"vertices":vertices,"triangles":triangles,"sha256":hashlib.sha256(raw).hexdigest()},raw

def build(kind):
    if kind not in ("cube","sword"):raise ValueError("Unsupported native production family")
    doc=cube() if kind=="cube" else sword()
    stats,raw=validate(doc)
    return doc,stats,raw

if __name__=="__main__":
    for k in ("cube","sword"):
        doc,stats,raw=build(k)
        assert build(k)[2]==raw
        print("SWRLZ_NATIVE_GEOMETRY_FIXTURE",k,json.dumps(stats),"bytes",len(raw))
