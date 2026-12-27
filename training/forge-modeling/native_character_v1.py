"""Prompt-planned, Y-up hollow character studies for the editable native packet."""
import json
import math
import native_detail_v1 as detail
import re

from native_authoring_v1 import PALETTE
from swrlz_native_geometry import part, strips, tube

SYSTEM = """Design an original full-body fantasy character. Return a JSON array in this order:
build, outfit, hair style, complexion, hair color, outfit color, trim color, jewel color,
mask, cape, equipment, stature. Choose from the grammar. Respect explicit colors and exclusions.
Invent a coordinated silhouette and contrasting accents for unspecified choices. Nyxen uses a
tapered waist, fitted duelist armor and high ponytail. Vesper uses a fitted mask, gorget and
thigh guards. Corvin uses flared layered panels and a staff. Vary the design to suit the user."""
COLORS = dict(PALETTE, violet="#8353B6", lilac="#AF9DCA", ivory="#F2E4CF", bronze="#AF7042")
FIELDS = [
    "slender athletic broad", "duelist knight mage", "ponytail long short bald",
    "umber bronze tan peach porcelain", *[" ".join(COLORS)]*4,
    "masked open", "cape none", "blade staff none", "short average tall",
]
OPTIONS = [s.split() for s in FIELDS]
SYSTEM += "\nAllowed choices by slot, in order:\n"+"\n".join(FIELDS)


def component_context(doc):
    from native_authoring_v1 import context
    summary=context(doc)
    if not doc or not {"torso-cuirass","neck-liner"} <= {p["id"] for p in doc["parts"]}:
        return summary
    rows=[[p["id"],p["color"],p["position"],p["studioBounds"]] for p in json.loads(summary)]
    return ("Hollow fitted surfaces. Keep intentional openings, neck joins and split hems. "
            "Preserve facial topology. Prefer minimal edits. Rows are id,color,position,studioBounds. "
            "Subtract position for local bounds. "+json.dumps(rows,separators=(",",":")))


def grammar():
    rules = ["root ::= " + ' "," '.join(["field"+str(i) for i in range(len(FIELDS))]) + ' "]"']
    rules[0] = rules[0].replace("::= ", '::= "[" ')
    for i,choices in enumerate(OPTIONS):
        rules.append("field%d ::= "%i+" | ".join(json.dumps(json.dumps(x)) for x in choices))
    return "\n".join(rules)


def is_character(prompt):
    s=prompt.casefold()
    if re.search(r"\b(?:head only|face only|bust|portrait|quadruped|non[- ]humanoid|character sheet|just the (?:head|face))\b",s):
        return False
    if re.search(r"\b(?:weapon|sword|armor|armour|staff|helmet|mask|axe|cape|dagger|shield)\b.{0,40}\b(?:for|of|belonging to)\b",s):
        return False
    if re.search(r"\b(?:nyx(?:en)?|vesper|corvin|character|knight|assassin|mage|warrior)(?:['’]s)? (?:sword|blade|helmet|head|face|armor|mask|weapon|staff|shield|lantern|cape|hair)\b",s):
        return False
    return bool(re.search(r"\b(?:humanoid|human|person|woman|man|elf|elven|assassin|duelist|warrior|knight|sorceress|mage|druid|wizard|necromancer|ranger|summoner|paladin|rogue|nyx(?:en)?|vesper|corvin|character)\b",s)
                and not re.search(r"\b(?:wolf|sheep|horse|dog|cat|vehicle|building|weapon only|sword only)\b",s))


def armor_pair(prompt):
    colors="|".join(COLORS)
    return re.search(r"\b("+colors+r") (?:and|with) ("+colors+r") (?:fitted )?(?:armou?r|outfit)\b",prompt.casefold())


def direct_plan(prompt):
    """Skip the planning model only for well-specified duelist builds."""
    s=prompt.casefold()
    if not re.search(r"\b(?:duelist|assassin)\b",s) or not is_character(s):return None
    if re.search(r"\b(?:vesper|corvin|knight|mage|reference|image|random|surprise|infer|choose|except|instead)\b",s):return None
    colors="|".join(COLORS)
    if not all(re.search(pattern,s) for pattern in (
        r"\b(?:slender|athletic|broad)\b",r"\b(?:"+colors+r") (?:high )?ponytail\b",
        r"\b(?:"+colors+r") (?:fitted )?armou?r\b",r"\b(?:"+colors+r") (?:trim|detailing|accents?)\b",
        r"\b(?:"+colors+r") eyes?\b",r"\b(?:unarmed|sword|blade|dagger)\b")):return None
    return plan(prompt,"slender duelist ponytail peach silver black gold cyan open none none average".split())


def plan(prompt,values):
    if not isinstance(values,list) or len(values)!=len(OPTIONS) or any(v not in opts for v,opts in zip(values,OPTIONS)):
        raise ValueError("CHARACTER_PLAN")
    v=list(values)
    s=prompt.casefold()
    if re.search(r"\bnyx(?:en)?\b",s):v[:3]=["slender","duelist","ponytail"]
    elif "vesper" in s:v[1],v[8]="knight","masked"
    elif "corvin" in s:v[1],v[10]="mage","staff"
    # Lock literal slots after inference. The model owns unspecified design choices.
    for index,choices in [(0,OPTIONS[0]),(1,OPTIONS[1]),(2,["bald","ponytail"]),(11,["tall"])]:
        for choice in choices:
            if re.search(r"\b"+choice+r"\b",s):v[index]=choice
    for index,token,yes,no in [(8,"mask(?:ed)?","masked","open"),(9,"cape|cloak|mantle","cape","none"),
                               (10,"staff|wand","staff","none"),(10,"sword|blade|dagger","blade","none")]:
        if re.search(r"\b(?:"+token+r")\b",s):
            v[index]=no if re.search(r"\b(?:without|no) (?:a |the )?(?:"+token+r")\b",s) else yes
    if re.search(r"\b(?:unmasked|open face|no mask)\b",s):v[8]="open"
    if re.search(r"\b(?:unarmed|no weapons?|without (?:a )?weapons?)\b",s):v[10]="none"
    if re.search(r"\bshort (?:hair|cut)\b",s):v[2]="short"
    if re.search(r"\blong hair\b",s) and "ponytail" not in s:v[2]="long"
    for tone in OPTIONS[3]:
        if re.search(r"\b"+tone+r"[- ](?:skin|complexion)\b",s):v[3]=tone
    for i,slot in enumerate((r"hair(?! (?:tips|ends)\b)|locks|ponytail","armor|armour|robes?|outfit|cuirass","trim|detailing|accents?|edges?","eyes?|gems?|crystals?"),4):
        qualifier={4:"(?:high )?",5:"(?:fitted )?"}.get(i,"")
        m=re.search(r"\b("+"|".join(COLORS)+r")[- ](?:colored )?"+qualifier+"(?:"+slot+r")\b",s)
        if m:v[i]=m[1]
    pair=armor_pair(s)
    if pair:v[5]=pair[1]
    return v


# Y, half-width, front depth, back depth. Densest sections around the nose,
# mouth and orbital rims. The mirrored anterior samples cluster near the bridge.
PROFILE=[
 (1.546,.014,.066,.009),(1.554,.036,.085,.027),(1.57,.056,.096,.045),
 (1.59,.073,.098,.064),(1.605,.081,.101,.078),(1.616,.085,.104,.085),
 (1.628,.089,.104,.092),(1.637,.092,.103,.096),(1.645,.094,.104,.099),
 (1.653,.096,.105,.102),(1.663,.098,.106,.105),(1.677,.10,.108,.11),
 (1.687,.101,.109,.113),(1.697,.101,.109,.115),(1.709,.10,.11,.116),
 (1.722,.099,.111,.116),(1.746,.098,.106,.109),(1.77,.09,.093,.096),
 (1.792,.073,.073,.078),(1.81,.048,.045,.054),(1.819,.02,.018,.022)]


def gauss(x,y,w,h):
    return math.exp(-((x/w)**2+(y/h)**2))


def facial_depth(x,y,w,d):
    x=abs(x)
    # Recessed orbit, malar pad, bridge, tip, alae, philtrum and chin.
    relief=(-.011*gauss(x-.043,y-1.686,.026,.014)
            +.005*gauss(x-.046,y-1.708,.031,.012)
            +.006*gauss(x-.053,y-1.661,.027,.019)
            +.016*gauss(x,y-1.673,.012,.036)
            +.015*gauss(x,y-1.653,.015,.014)
            +.012*gauss(x-.015,y-1.645,.009,.008)
            -.002*gauss(x,y-1.633,.005,.008)
            +.004*gauss(x,y-1.57,.024,.013))
    return d*math.sqrt(max(0,1-(x/w)**2))+relief


def surface(x,y):
    for (a,w,d,_),(b,W,D,_) in zip(PROFILE,PROFILE[1:]):
        if a<=y<=b:
            t=(y-a)/(b-a)
            return (1-t)*facial_depth(x,a,w,d)+t*facial_depth(x,b,W,D)
    raise ValueError("FACIAL_LANDMARK")


# Section height, jaw width, anterior and posterior Z. The chin sits
# ahead of the throat. The posterior contour rises into the occiput.
def smooth_sections(rows):
    # Binomial smoothing removes slope changes in the jaw and chin.
    dense=detail.spline(rows,5)
    for _ in range(5):
        dense=[dense[0]]+[tuple((x+2*y+z)/4 for x,y,z in zip(a,b,c))
                         for a,b,c in zip(dense,dense[1:],dense[2:])]+[dense[-1]]
    return dense


SCULPT=smooth_sections([
 (1.549,.014,.094,.066),(1.553,.028,.102,.043),
 (1.562,.043,.106,.016),(1.575,.058,.105,-.013),
 (1.59,.071,.102,-.045),(1.605,.078,.106,-.077),
 (1.616,.082,.107,-.094),(1.629,.085,.105,-.104),
 (1.637,.088,.105,-.108),(1.645,.091,.106,-.111),
 (1.654,.095,.107,-.114),(1.666,.099,.108,-.117),
 (1.683,.1,.108,-.119),(1.699,.099,.109,-.12),
 (1.718,.099,.111,-.119),(1.742,.098,.107,-.113),
 (1.767,.091,.095,-.102),(1.79,.075,.074,-.083),
 (1.808,.051,.05,-.057),(1.818,.028,.027,-.031),(1.822,.012,.011,-.013)])


def cheek_relief(x,y):
    return .0052*gauss(x-.052,y-1.653-.25*(x-.052),.03,.026)


def sculpt_z(x,y,w,front,back):
    x=abs(x)
    c=math.sqrt(max(0,1-(x/w)**2))
    # Broader anterior plane through the cheek and a narrower nasal ridge.
    z=(front+back)/2+(front-back)/2*c
    return z+c*(1-(1-min(1,c/.55))**2)*(.009*gauss(x-.064,y-1.666,.035,.069)
            -.009*gauss(x-.043,y-1.686,.025,.013)
            +.005*gauss(x-.042,y-1.704,.031,.011)
            +cheek_relief(x,y)
            +.0135*gauss(x,y-1.672,.013,.034)
            +.0105*gauss(x,y-1.652,.014,.017)
            +.005*gauss(x-.014,y-1.646,.009,.009)
            +.0015*gauss(x,y-1.636,.005,.01)
            -.003*gauss(x,y-1.594,.026,.007))


def fitted_z(x,y):
    for lo,hi in zip(SCULPT,SCULPT[1:]):
        if lo[0]<=y<=hi[0]:
            t=(y-lo[0])/(hi[0]-lo[0])
            return (1-t)*sculpt_z(x,*lo)+t*sculpt_z(x,*hi)
    raise ValueError("SCULPT_LANDMARK")


# Omit these side panels and use their exact perimeter as the final
# ear loop. Both editable parts undergo the same rounding and height scale.
EAR_LO,EAR_HI,EAR_FRONT,EAR_BACK=30,70,36,55


def skull_x(y,z):
    for lo,hi in zip(SCULPT,SCULPT[1:]):
        if lo[0]<=y<=hi[0]:
            u=(y-lo[0])/(hi[0]-lo[0])
            _,w,d,r=[a+(b-a)*u for a,b in zip(lo,hi)]
            x=w*math.sqrt(max(0,1-((2*z-d-r)/(d-r))**2))
            if z>(d+r)/2:
                lo_x,hi_x=x,w
                for _ in range(12):
                    mid=(lo_x+hi_x)/2
                    if sculpt_z(mid,y,w,d,r)>z:lo_x=mid
                    else:hi_x=mid
                x=(lo_x+hi_x)/2
            return x
    raise ValueError("EAR_ROOT")


def ear_boundary():
    lo,hi,a,b=EAR_LO,EAR_HI,EAR_FRONT,EAR_BACK
    loop=([(j,b) for j in range(lo,hi)]+[(hi,k) for k in range(b,a,-1)]
          +[(j,a) for j in range(hi,lo,-1)]+[(lo,k) for k in range(a,b)])
    out=[]
    for j,k in loop:
        y,w,d,rear=SCULPT[j]
        t=k/70
        angle=math.pi*(.61*t+.39*t**3)
        x=w*math.sin(angle)
        z=sculpt_z(x,y,w,d,rear) if angle<=math.pi/2 else (d+rear+(d-rear)*math.cos(angle))/2
        out.append((x,y,z))
    return out


# Run the lower face around the underside of the mandible and up the
# occiput. Use the original UV stations (and original lip/ear landmarks).
HEAD_ANGLES=tuple(math.pi*(.61*t+.39*t**3) for t in (i/70 for i in range(-70,71)))
# Half width, front and rear Y, front and rear Z in rest meters.
JAW=detail.spline([
    (.046,1.557,1.604,.056,-.078),
    (.049,1.551,1.608,.079,-.081),
    (.053,1.556,1.609,.099,-.083),
    (.061,1.573,1.609,.105,-.086),
    (.071,1.590,1.610,.102,-.089),
    (.078,1.605,1.612,.106,-.092),
    (SCULPT[30][1],SCULPT[30][0],SCULPT[30][0],*SCULPT[30][2:])],5)


def jaw_point(j,a,x,y,z):
    w,fy,by,fz,bz=JAW[j]
    c=math.cos(a)
    # Restore the fitted face under the lips, easing the cheek into the ear.
    blend=max(0,min(1,(j-9)/14))*max(0,min(1,(c-.28)/.57))
    blend=blend*blend*(3-2*blend)
    q=(1-c)*.5
    # Broad lateral blend avoids a tight crease at the jaw angle.
    point=(w*math.sin(a),fy+(by-fy)*q,fz+(bz-fz)*q)
    return tuple(v+(orig-v)*blend for v,orig in zip(point,(x,y,z)))


def throat(face,torso,skin,scale):
    """One hollow bridge. Reuse the actual post-fit edges, including their rounding."""
    xyz=[];uv=[];indices=[]
    def vertex(point,u,v):
        xyz.extend(point)
        uv.extend((u,v))
    # The shirt has fewer samples and its UV cut is at +X. Walk its last
    # ring backwards from -Z so the neck and head UV cuts meet at the nape.
    base=torso["topologyMesh"]["positions"][-49*3:]
    for k in range(49):
        i=3*((36-k)%48)
        vertex(base[i:i+3],k/48,0)
    upper=face["topologyMesh"]["positions"]
    n=len(HEAD_ANGLES)
    for row in range(1,11):
        t=1-(1-row/10)**1.55
        start=len(xyz)//3
        for k,a in enumerate(HEAD_ANGLES):
            si,co=math.sin(a),math.cos(a)
            top=upper[3*k:3*k+3]
            beyond=upper[3*(k+n):3*(k+n)+3]
            # Sternomastoid relief travels from the medial clavicle to
            # behind the jaw. Roll the throat forward under the chin.
            r=.0022*math.sin(math.pi*t)*math.exp(-((abs(a)-.55-1.42*t)/.25)**2)
            p0=(.065*si,1.51*scale,.058*co)
            p1=(.042*si,1.532*scale,.052*co-.019)
            stretch=.017/math.dist(top,beyond)
            p2=tuple(v-stretch*(b-v) for v,b in zip(top,beyond))
            point=[(1-t)**3*l+3*t*(1-t)**2*m+3*t*t*(1-t)*h+t**3*v
                   for l,m,h,v in zip(p0,p1,p2,top)]
            point[0]+=r*si
            point[2]+=r*co
            vertex(point,.5+a/math.tau,t)
            if row>1 and k:
                i=start+k
                indices.extend((i-n-1,i-n,i,i-n-1,i,i-1))
    # Merge the two increasing angle runs without T junctions.
    i=j=0
    while i<48 or j<n-1:
        if j==n-1 or (i<48 and (i+1)/48<=.5+HEAD_ANGLES[j+1]/math.tau):
            indices.extend((i,i+1,49+j))
            i+=1
        else:
            indices.extend((i,50+j,49+j))
            j+=1
    return part("neck-liner","Throat and nape","Fine Anatomy",xyz,uv,indices,skin)


def joined_neck(by):
    count=3*len(HEAD_ANGLES)
    return ("neck-liner" in by and "face" in by and
            by["neck-liner"]["topologyMesh"]["positions"][-count:]==
            by["face"]["topologyMesh"]["positions"][:count])


def head(skin,covered,hd=False):
    half=[.09,.16,.27,.42,.57,.72,.86,.95,1]
    angles=[math.asin(v) for v in half]+[2.03,2.49,2.86,math.pi]
    angles=[-v for v in angles[::-1]]+[0]+angles
    profile=PROFILE
    if hd:
        profile=SCULPT
        angles=HEAD_ANGLES
    xyz=[];uv=[];faces=[];n=len(angles)
    for j,(y,w,d,rear) in enumerate(profile):
        for k,a in enumerate(angles):
            x=w*math.sin(a)
            if hd:
                z=sculpt_z(x,y,w,d,rear) if abs(a)<=math.pi/2 else (d+rear+(d-rear)*math.cos(a))/2
            else:z=facial_depth(x,y,w,d) if abs(a)<=math.pi/2 else rear*math.cos(a)
            xyz.extend(jaw_point(j,a,x,y,z) if hd and j<EAR_LO else (x,y,z))
            uv.extend([.5+a/(2*math.pi),(y-1.545)/.278])
            if j and k:
                if hd and EAR_LO<j<=EAR_HI and EAR_FRONT<=min(abs(k-70),abs(k-71))<EAR_BACK:
                    continue
                if covered and not hd and y>1.73 and max(z,xyz[-4])<-.045:continue
                i=j*n+k
                faces.extend([i-n-1,i-n,i,i-n-1,i,i-1])
    for start,y,z,top in [(0,1.547 if hd else 1.544,.079 if hd else .036,False),((len(profile)-1)*n,1.823,0,True)]:
        if hd and not top:continue
        pole=len(xyz)//3
        xyz.extend([0,y,z]);uv.extend([.5,int(top)])
        for i in range(start,start+n-1):
            faces.extend([pole,i,i+1] if top else [pole,i+1,i])
    used=sorted(set(faces));idx={i:j for j,i in enumerate(used)}
    return part("face","Sculpted face","Anatomy",
                [xyz[i*3+k] for i in used for k in range(3)],
                [uv[i*2+k] for i in used for k in range(2)],[idx[i] for i in faces],skin)


def patch(parts,key,color,columns,rows,point,mirror=False):
    xyz=[];uv=[];faces=[]
    for j in range(rows+1):
        for i in range(columns+1):
            u,v=i/columns,j/rows
            xyz.extend(point(u,v));uv.extend([u,v])
            if i*j:
                b=j*(columns+1)+i;a=b-columns-1
                tri=[a-1,a,b,a-1,b,b-1]
                faces.extend(tri[::-1] if mirror else tri)
    parts.append(part(key,key.replace("-"," "),"Anatomy",xyz,uv,faces,color))


def features(parts,skin,iris,open_face,hd=False):
    depth=fitted_z if hd else surface
    def layer(key,color,n,m,fn,mirror=False):
        patch(parts,key,color,n*4 if hd else n,m*3 if hd else m,fn,mirror)
    if open_face:
        def lips(u,v):
            t=2*u-1;q=abs(t);x=t*.031
            if hd:
                x=t*.034
                bow=.008+.0025*gauss(q-.29,0,.21,1)
                y=1.612+.0006*math.cos(2*math.pi*q)+(.045+.955*(1-q*q))*((2*v-1)*(bow if v>.5 else .011))
                return x,y,depth(x,y)+.0009+(.003+.004*math.sin(math.pi*v)**.6+.002*abs(math.sin(v*math.tau)))*(1-q*q)
            bow=.007+.003*math.exp(-((q-.3)/.18)**2)
            y=1.613+.002*q+(.07+.93*(1-q*q))*((v-.5)*2*(bow if v>.5 else .009))
            return x,y,depth(x,y)+.0015+(.002+.003*abs(math.sin(v*math.tau)))*(1-q*q)
        lip_color={"#734332":"#873F48","#A86545":"#984651","#C58C68":"#A84D57"}.get(skin,"#AC505B")
        layer("lips",lip_color,10,4,lips)
    for sign,side in [(-1,"left"),(1,"right")]:
        def feature(u,v):
            t=2*u-1;x=sign*(.043+(.027 if hd else .025)*t)
            arch=max(0,1-t*t)**.72
            y=1.686+(.005 if hd else .003)*t+(.0006+(.009 if hd else .012)*arch)*(2*v-1)*(.72 if v<.5 else 1)
            return x,y,depth(x,y)+.0025+(.005 if hd else .009)*arch*math.sin(v*math.pi)
        layer("eye-"+side,iris,10,4,feature,sign<0)
        def lash(u,v):
            x,y,z=feature(u,1)
            if hd:
                x+=sign*.008*u**6
                y+=v*(.0005+.0035*math.sin(u*2.72))+.005*u**7
                return x,y,depth(x,y)+.0034
            return x+sign*.005*u**8,y+v*(.0006+.0027*math.sin(u*2.6))+.003*u**6,z+.001
        layer("lash-"+side,"#291829",10,1,lash,sign<0)
        def brow(u,v):
            x=sign*(.015+.061*u)
            y=1.707+.01*math.sin(2.87*u)+.003*u+(.0006+.006*(1-u**2)*(.54+.46*math.sin(u*math.pi)))*(v-.5)
            if hd:
                y+=.008*(u-.55)+(.0008-.0038*math.exp(-(u/.11)**2))*(v-.5)*(1-u)
            return x,y,depth(x,y)+.002
        layer("brow-"+side,"#392030",8,1,brow,sign<0)
        if hd:
            parts.append(detail.ear_shell(sign,side,skin,ear_boundary(),skull_x))
            continue
        def ear(u,v):
            t=2*v-1
            x=sign*(.086+.004*t+math.sin(2.12*u)*(.006+.032*math.sqrt(max(0,1-t*t))))
            y=1.661+.038*t
            z=.017-.015*u-.03*u**6+.011*math.sin(u*math.tau+1)*math.cos(t*1.4)
            return x,y,z
        layer("ear-"+side,skin,6,6,ear,sign<0)


def anatomy_paint(p):
    """Indexed UV paint with explicit landmarks, sRGB colors and root-to-tip flow."""
    import base64,struct,zlib
    group=p.get("group","")
    hd=group.startswith("Fine ")
    if hd:group=group[5:]
    motif=None
    if group.startswith("Costume "):
        motif=group.split()[-1]
        group="Costume"
    if group not in ("Anatomy","Costume") and not group.startswith("Strands "):return None
    key=p["id"].split("-")[0]
    def rgb(c):return tuple(int(c[i:i+2],16) for i in (1,3,5))
    def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
    def shade(a,t):return tuple(v*t for v in a)
    c=rgb(p["color"])
    ramp=[shade(c,.53+.039*i) for i in range(17)]
    ramp.extend(mix(c,(158,48,57),i/16) for i in range(10))
    def light(f):return min(16,max(0,round((f-.53)/.039)))
    w,h=32,32
    if group=="Costume":
        w,h=16,24
        # Common vertical dye field, sampled at each mesh's actual ring heights.
        mesh=p["topologyMesh"]
        ys=mesh["positions"][1::3]
        rows={}
        for v,y in zip(mesh["uvs"][1::2],ys):
            rows.setdefault(v,[]).append(y)
        knots=sorted((v,sum(values)/len(values)) for v,values in rows.items())
        def pixel(u,v):
            y=knots[0][1]
            for (a,lo),(b,hi) in zip(knots,knots[1:]):
                if a<=v<=b:
                    y=lo+(hi-lo)*(v-a)/(b-a)
                    break
            dye=.65+.32*min(1,y/1.4)+.09*math.cos(2*math.pi*(u-.25))+.085*math.exp(-((y-1.35)/.13)**2)
            if not motif:return light(dye)
            phase=math.tau*u
            # Fine grain and a mirrored border following the actual panel hem.
            if p["material"]=="metal":
                grain=.05*math.cos(phase*4)+.03*math.sin(v*153+math.cos(phase*6))
            elif p["material"]=="silk":
                grain=.036*math.sin(phase*9+v*3)+.022*math.cos(phase*32)*math.sin(v*170)
            else:grain=.035*math.sin(phase*22+2*math.sin(v*81))
            n=phase*(4 if key=="panel" else 8)
            if motif=="frost":line=abs(math.sin(n))**.45
            elif motif=="ember":line=(.5+.5*math.cos(n+.8*math.sin(2*n)))**3
            elif motif=="grove":line=abs(math.cos(n))*abs(math.sin(n*.5))
            elif motif=="tide":line=.5+.5*math.sin(n)
            elif motif=="sun":line=(.5+.5*math.cos(n))**6
            elif motif=="arcane":line=abs(math.cos(n))
            else:line=abs((u*12)%2-1)
            d=abs(v-.07-.105*line)
            stitch=.24 if d<.012 else -.11 if d<.024 else 0
            return light(dye+grain+stitch+(.16 if .025<v<.045 else 0))
    elif key=="hair":
        tip=group.split()[-1]
        end=rgb(tip) if re.fullmatch(r"#[a-fA-F0-9]{6}",tip) else mix(c,(255,230,248),.4)
        # Each lock shares a phase range. The crown stops where the locks begin.
        crown=p["id"]=="hair-crown"
        if hd:return detail.strand_png(c,end,crown).copy()
        ramp=[]
        for i in range(24):
            t=i/23
            mid=mix(shade(c,.49),c,min(1,t*2.5))
            col=mix(mid,end,max(0,(t-.4)/.6))
            for f in [.8,.94,1.04,1.16]:ramp.append(shade(col,f))
        w,h=48,40
        def pixel(u,v):
            t=(1-v)*.4 if crown else .38+.62*(1-v)
            strand=math.sin(13*math.tau*u+.5*math.sin(v*6))+.6*math.cos(7*math.tau*u)
            return 4*round(23*t)+min(3,max(0,round(1.5+strand+.45*math.cos(v*10))))
    elif key=="eye":
        ramp=[(238,224,219),(193,164,172),(33,18,39),(20,12,30),shade(c,.55),c,mix(c,(255,245,220),.42),(255,255,252)]
        w,h=64,32
        def pixel(u,v):
            x=(u-.5)*2;y=(v-.5)*2
            r=math.hypot(x*(2.34 if hd else 2.48),y*(.82 if hd else .97))
            if v>.88-.055*u or v<(.085 if hd else .055):return 2
            if (x+.14)**2+(y-.35)**2*.19<.009:return 7
            if r<.43:return 3
            if r<.85:return 4 if y>.31 else 6 if y<-.28 else 5
            if r<1:return 2
            return 1 if v>.7 or abs(x)>.8 else 0
    elif key=="face":
        w,h=144,96
        def pixel(u,v):
            x=abs(u-.5);y=1.545+v*.278
            blush=gauss(x-.093,y-1.657,.043,.015)
            if blush>.28:return 17+round(3*blush)
            f=1-.29*gauss(x-.071,y-1.691,.048,.014)-.09*gauss(x,y-1.641,.032,.006)
            f-=.33*gauss(x-.022,y-1.644,.009,.003)+.14*gauss(x,y-1.60,.044,.005)
            f+=.13*gauss(x,y-1.663,.014,.031)-.13*gauss(x-.029,y-1.661,.012,.02)
            return light(f-.17*min(1,x*2)-.14*max(0,(1.584-y)*25))
    elif key=="lips":
        def pixel(u,v):
            return light(.54 if abs(v-.5)<.05 else .82+.35*gauss(u-.5,v-.24,.31,.15)+.13*math.cos((u-.5)*5))
    elif key=="ear":
        if hd and p.get("uvPaintSourceH")!=96:
            return detail.ear_png(c).copy()
        def pixel(u,v):
            q=gauss(u-.5,v-.53,.27,.32)
            return 17+round(q*8) if q>.2 else light(.87+.24*math.sin(u*9))
    elif key=="lash":return {}
    elif key=="brow":
        w,h=32,8
        def pixel(u,v):return light(.8+.26*u+.09*math.sin(131*u+3*v))
    elif key=="abdomen":
        w,h=96,64
        def pixel(u,v):
            x=abs(u-.25)
            return light(.95+.1*gauss(x-.053,v-.5,.04,.42)-.13*gauss(x,v-.53,.014,.46)
                         -.36*gauss(x,v-.38,.012,.045)-.12*gauss(x-.13,v-.5,.041,.4)
                         -.12*abs(2*v-1)**5)
    elif hd and key=="neck":
        def pixel(u,v):
            x=abs(u-.25)
            return light(1-.18*v**3+.09*gauss(x-.055-.13*v,0,.022,1)-.07*gauss(x-.036,v-.23,.031,.3))
    elif key=="arm":
        def pixel(u,v):
            return light(.93+.12*gauss(u-.25,v-.62,.15,.22)-.17*gauss(u-.25,v-.4,.17,.048)
                         -.12*gauss(u-.75,v-.42,.11,.1)-.18*abs(2*v-1)**4)
    else:
        def pixel(u,v):return light(.98-.22*v*v+.06*math.cos(math.tau*(u-.25)))
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    if hd:
        if key=="face":
            return detail.skin_png(c,legacy=p.get("uvPaintSourceH")==256).copy()
        if motif:w,h=128,96
        elif key=="eye":w,h=192,96
        elif key in ("arm","abdomen","ear","lips"):w,h=128,96
        else:w,h=64,64
    colors=bytes(min(255,max(0,round(a))) for col in ramp for a in col)
    scan=b"".join(b"\0"+bytes(pixel((i+.5)/w,1-(j+.5)/h) for i in range(w)) for j in range(h))
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,3,0,0,0))+chunk(b"PLTE",colors)+chunk(b"IDAT",zlib.compress(scan,9))+chunk(b"IEND",b"")
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),"uvPaintSourceW":w,"uvPaintSourceH":h,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


# Each row pairs garment dye, binding, jewel, hair and hair highlight.
# Motifs are sampled in garment UVs, leaving the anatomy maps untouched.
THEMES={
 "frost":("ice icy frost frozen winter glacial snow rime stormglass",
          ["blue silver cyan ivory cyan","white teal blue silver blue","teal ivory cyan black silver"]),
 "ember":("fire flame fiery inferno ember lava volcanic molten phoenix",
          ["obsidian gold orange crimson orange","crimson bronze gold black red","brown red orange brown gold"]),
 "grove":("forest nature woodland leaf druid briar thorn earth ranger",
          ["green bronze emerald brown bronze","brown gold green black brown","emerald ivory gold ivory gold"]),
 "tide":("ocean sea water aquatic tide marine",
         ["teal silver cyan blue cyan","blue gold teal black teal","cyan ivory blue silver teal"]),
 "night":("shadow dark night gothic void stealth assassin rogue necromancer",
          ["obsidian silver violet black violet","black bronze crimson brown crimson","gray violet lilac silver lilac"]),
 "sun":("holy divine sun solar celestial radiant golden paladin",
        ["ivory gold blue brown gold","blue gold cyan ivory gold","white bronze gold silver ivory"]),
 "arcane":("arcane mystic wizard mage sorceress summoner",
           ["purple silver cyan black lilac","blue gold pink silver pink","teal bronze emerald brown teal"]),
 "steel":("knight warrior soldier guardian",
          ["gray gold blue brown bronze","ivory bronze crimson black brown","black silver teal silver ivory"])
}

def theme_for(s):
    # Specific elemental cues take precedence over role defaults.
    s=re.sub(r"\b(?:dark|golden) (?:skin|hair|eyes|complexion|brown|blue|green|red|purple)\b","",s)
    words=set(re.findall(r"[a-z]+",s))
    roles={"assassin","rogue","ranger","paladin","necromancer","knight","warrior","soldier","guardian","mage","wizard","sorceress","summoner","druid"}
    for cues in (words-roles,words):
        for key,(tags,_) in THEMES.items():
            if cues.intersection(tags.split()):return key
    return None


def varied(s,seed):
    return seed is not None and not re.search(r"\b(nyxen|nyx|vesper|corvin|reference|image)\b",s)


def design(prompt,values,seed):
    import random
    s=prompt.casefold()
    rng=random.Random(seed)
    v=plan(prompt,values)
    cut=0
    jaw=1.
    if varied(s,seed):
        if re.search(r"\b(assassin|rogue|ranger)\b",s):v[1]="duelist"
        if re.search(r"\b(paladin|warrior)\b",s):v[1]="knight"
        if re.search(r"\b(wizard|sorceress|summoner|druid|necromancer)\b",s):v[1]="mage"
        theme=theme_for(s)
        if theme:
            dye,binding,jewel,hue,_=rng.choice(THEMES[theme][1]).split()
            v[4:8]=[hue,dye,binding,jewel]
        else:
            # Preserve the planner's palette for themes outside the preset list.
            v[4]=rng.choice([v[4],"brown","black",v[6]])
        v[3]=rng.choice(OPTIONS[3])
        v[9]=rng.choice(["cape","none"])
        if not re.search(r"\b(?:weapon|unarmed|plain clothes|civilian|peaceful|empty.hand|sword|blade|staff|wand|dagger|bow|axe|shield)\b",s):
            v[10]=rng.choice(["none","staff" if v[1]=="mage" else "blade"])
        v[8]="open"
        v[0]=rng.choice(["athletic","slender","broad"])
        v[11]=rng.choice(["average","average","short","tall"])
        cut=rng.randrange(3)
        jaw=rng.uniform(.94,1.06)
        v=plan(prompt,v)
    style=re.search(r"\b(bald|ponytail|braids?|braided|bun|bob|curly|curls|wavy|waves|cropped hair|buzz cut|swept back|short|long)\b(?:(?<!short)(?<!long)|(?= (?:\w+ ){0,2}(?:hair|locks|cut)\b))",s)
    if re.search(r"\b(?:ponytail|pony tail)\b",s):kind="ponytail"
    elif re.search(r"\b(?:bald|hairless|no hair)\b",s):kind="bald"
    elif re.search(r"\b(braids?|braided|bun|bob|curly|curls|wavy|waves)\b",s):
        kind=re.search(r"\b(braids?|braided|bun|bob|curly|curls|wavy|waves)\b",s)[1]
    elif style:kind=style[1]
    elif varied(s,seed):
        styles={"duelist":["ponytail","braid","bun","short","bob"],
                "knight":["short","swept back","braid","bun","ponytail"],
                "mage":["long","braid","wavy","curly","bun"]}
        kind=rng.choice(styles[v[1]])
    else:kind=v[2]
    if kind in ("braids","braided"):kind="braid"
    if kind in ("waves","curls"):kind={"waves":"wavy","curls":"curly"}[kind]
    v[2]="ponytail" if kind in ("braid","bun","ponytail") else "long" if kind in ("long","wavy","curly","bob") else "bald" if kind=="bald" else "short"
    if re.search(r"\bshort\b(?! (?:\w+ ){0,2}(?:hair|locks|cut|sword|cape|boots|braids?|bob|ponytail|curls|waves)\b)",s):v[11]="short"
    if re.search(r"\b(normal|average|medium) height\b",s):v[11]="average"
    if re.search(r"\b(normal|average build|medium build)\b",s):v[0]="athletic"
    if re.search(r"\bbig\b(?! (?:eyes|sword|hair|shield|axe|staff|cape|boots)\b)",s):v[0]="broad"
    if re.search(r"\b(muscular|stocky|heavyset|fat|plus[ -]sized?|fuller|large build)\b",s):v[0]="broad"
    for idx,slot in [(5,r"(?:leather |silk |cloth |plate |steel |fitted )?(?:armou?r|clothes|clothing|tunic|dress|outfit|robes?)"),(4,r"(?:long |short |curly |wavy |braided |high )?(?:hair(?! tips)|bun|bob|braids?|ponytail|curls)"),(7,r"eyes?")]:
        m=re.search(r"\b("+"|".join(COLORS)+r") "+slot+r"\b",s)
        if m:v[idx]=m[1]
    return v,kind,cut,jaw


def restyle(parts,kind,color,hd,short=False):
    if kind in ("bun","braid"):
        strands=[]
        for j in range(3):
            path=[]
            for i in range(25):
                t=i/24
                a=j*math.tau/3+math.tau*t*(1.2 if kind=="bun" else 3)
                r=.013+.021*math.sin(math.pi*t)
                if kind=="bun":
                    path.append((r*math.cos(a),1.823+.054*t+r*math.sin(a),-.113-.079*t,.024-.012*t))
                else:
                    path.append((.065*t+r*math.sin(a),1.823-.55*t,-.113-.092*(1-(1-t)**9)+.016*math.sin(2*a),.023*(1-.93*t**5)))
            strands.append(detail.lock(path,j,steps=3 if hd else 1,n=12 if hd else 6,depth=.85))
        k=next(i for i,p in enumerate(parts) if p["id"]=="hair-ponytail")
        parts[k]=detail.join(strands,"hair-ponytail",kind.title(),"Hair",color)
    for p in parts:
        if not p["id"].startswith(("hair-fall","hair-lock","hair-fringe")):continue
        a=p["topologyMesh"]["positions"]
        for i in range(0,len(a),3):
            x,y,z=a[i:i+3]
            d=max(0,1.69-y)
            if kind=="bob" and y<1.60:a[i+1]=1.60-(1.60-y)*.26
            if kind in ("curly","wavy"):
                t=d*(72 if kind=="curly" else 28)
                r=min(.023,d*.20)
                if short:a[i+1]+=d*.65
                a[i]+=r*math.sin(t)
                a[i+2]-=r*(1-math.cos(t))
            if kind in ("swept back","buzz cut","cropped hair"):
                a[i+2]-=d*.45
                a[i+1]+=d*.49


def flank(y,a,shell):
    """Paired anatomical planes softened by the fitted garment."""
    s=math.sin(a)
    lateral=math.cos(a)**2
    ribs=.0036*gauss(y-1.282-.046*s,0,.054,1)
    lat=.0048*gauss(y-1.317,s+.52,.077,.42)
    oblique=.0031*gauss(y-1.165+.052*s,0,.056,1)
    hollow=.0046*gauss(y-1.391,s-.04,.042,.6)
    return lateral*(ribs+lat+oblique-hollow)*(.78 if shell else 1)


def fit_chest_details(by):
    """Sample the fitted front of the cuirass after build and stature changes."""
    from bisect import bisect_right
    a=by["torso-cuirass"]["topologyMesh"]["positions"]
    # Uniform 48-segment sweeps. The first half runs from +X to -X.
    rows=[(a[k+1],a[k:k+75:3][::-1],a[k+2:k+75:3][::-1]) for k in range(0,len(a),49*3)]
    heights=[r[0] for r in rows]
    def interpolate(xs,zs,x):
        i=max(1,min(len(xs)-1,bisect_right(xs,x)))
        t=min(1,max(0,(x-xs[i-1])/(xs[i]-xs[i-1])))
        return zs[i-1]*(1-t)+zs[i]*t
    def surface(x,y):
        j=max(1,min(len(rows)-1,bisect_right(heights,y)))
        local=rows[j-1:j+1]
        return interpolate(heights[j-1:j+1],[interpolate(xs,zs,x) for _,xs,zs in local],y)
    for key in ("chest-inlay-left","chest-inlay-right","heart-gem"):
        if key not in by:continue
        a=by[key]["topologyMesh"]["positions"]
        # Retain each section's relief while seating its center on the shell.
        gem=key=="heart-gem"
        centers=[]
        n=6 if gem else 12
        span=3*(n+1)
        count=len(a)//span-2
        for row in range(count+2):
            start=row*span
            if row>=count:
                z0=centers[0 if row==count else -1]
            else:
                z0=sum(a[start+2:start+3*n:3])/n
                centers.append(z0)
            for i in range(start,start+span,3):
                x,y,z=a[i:i+3]
                a[i+2]=round(surface(x,y)+(z-z0)*(.9 if gem else .58)+(.004 if gem else .002),5)
    return surface


def _sheet_hair(parts,style,color):
    """Keep the braid on the temple and let the rest of the tail fall free."""
    if style!="braided_ponytail":return
    k=next(i for i,p in enumerate(parts) if p["id"]=="hair-fringe-left")
    fringe=parts[k]
    plaits=[fringe]
    for j in range(3):
        guide=[]
        for i in range(23):
            t=i/22
            a=math.tau*(3*t+j/3)
            guide.append((-.072-.034*math.sin(math.pi*t)+.005*math.cos(a),
                          1.751+.051*t+.006*math.sin(a),.089-.172*t,
                          .003+.004*math.sin(math.pi*t)))
        plaits.append(detail.lock(guide,j,steps=1,n=7,depth=.87,axis=(0,1,0)))
    parts[k]=detail.join(plaits,fringe["id"],"Twin temple braids","Hair",color)


def _drape_hair(by,scale):
    """Separate hanging locks from both cape leaves, keeping crown and UVs fixed.

    Apply one smooth offset per height, preserving the volume and waves of
    each bundle. Test the incident vertices as well as the tips. A triangle
    that straddles the cape's upper edge needs its high corners clear too.
    """
    cape=[]
    for key in ("mantle-left","mantle-right"):
        if key in by:
            a=by[key]["topologyMesh"]["positions"]
            cape.extend(zip(a[1::3],a[2::3]))
    if not cape:return
    top=max(y for y,z in cape)
    for key in ("hair-ponytail","hair-fall"):
        if key not in by:continue
        mesh=by[key]["topologyMesh"]
        xyz=mesh["positions"]
        faces=mesh["indices"]
        affected=set()
        for i in range(0,len(faces),3):
            tri=faces[i:i+3]
            if any(xyz[3*k+1]<=top for k in tri):affected.update(tri)
        if not affected:continue
        tips=[(xyz[3*k+1],xyz[3*k+2]) for k in affected]
        # Choose the least displacement among sloping separating planes.
        # Negative Z is behind the character. A clearance of .004 avoids
        # coincident surfaces after the five-decimal coordinate round trip.
        def shift(slope):
            back=min(z-slope*(y-top)/scale for y,z in cape)
            front=max(z-slope*(y-top)/scale for y,z in tips)
            return front-back+.004
        delta=min(shift(.04*j) for j in range(17))
        if delta<=0:continue
        free=max(y for y,z in tips)
        pin=1.697*scale
        for i in range(1,len(xyz),3):
            if xyz[i]>=pin:continue
            t=min(1.,(pin-xyz[i])/max(pin-free,.001))
            xyz[i+1]=round(xyz[i+1]-delta*t*t*(3-2*t),5)


def _sheet_palette(parts,palette):
    """Keep the observed base of each plate separate from its applied edging."""
    slots={"torso":"chest","lames":"shoulder","pauldron":"shoulder","bracer":"bracer",
           "greave":"greave","knee":"greave","belt":"belt","boot":"boot","thigh":"underlayer"}
    for p in parts:
        key=p["id"].split("-")[0]
        if "trim" not in p["id"] and slots.get(key) in palette:
            p["color"]=palette[slots[key]]
        if key=="belt" and "belt" in palette:
            p["material"]="matte"


def _plate_components(by,style,width,scale,cloth,edge,leather_boot):
    """Recut the hollow steel shells, retaining editable attachments."""
    from math import sin,cos,pi,tau
    from native_limb_v1 import _profile, _rings
    heavy=style.get("motif")=="heraldic"
    star=style.get("motif")=="celestial"
    ornate=style.get("relief")!="none"
    def rail(path,r=.003):
        return detail.lock([(*p,r) for p in path],0,steps=1,n=6,depth=.92,axis=(0,0,1))
    def replace(key,pieces,color):
        p=by[key]
        p.update(detail.join(pieces,key,p["name"],"Armor",color,"metal"))
    # The plate narrows over the ribs. Raise a median keel, and let the outer
    # breast planes return to the unmodified neck and waist sections.
    a=by["torso-cuirass"]["topologyMesh"]["positions"]
    for k in range(2,len(a),3):
        x,y,z=abs(a[k-2])/width,a[k-1]/scale,a[k]
        if 1.10<y<1.445 and z>0:
            relief=.011*gauss(x,y-1.24,.021,.118)+.018*gauss(x-.076,y-1.333,.050,.057)
            a[k]=round(z+relief*min(1,z/.08),5)
    if "heart-gem" in by:
        a=by["heart-gem"]["topologyMesh"]["positions"]
        for k in range(0,len(a),3):
            a[k]=round(a[k]*.70,5)
            a[k+1]=round(1.319*scale+(a[k+1]-1.319*scale)*.65,5)
    for side,sign in (("left",-1),("right",1)):
        suffix="-"+side
        # Fold each lower return back toward the next smaller course.
        # Every metal edge is sampled on its actual shell.
        accent=style.get("shoulder")
        layers=2 if accent=="layered" or (accent=="asymmetric" and sign<0) else 1
        wing=(.05 if star else .022) if layers==2 else .008
        if style.get("rim")=="swept":wing=.061
        shoulder=width*.202
        lames=[];rims=[]
        for course in range(layers+1):
            cap=course==layers
            rings=[]
            for t,r in ((0,.89),(.06,1),(.15,1),(.59,.94),(.86,.80),(1,.67)):
                if cap:r={.59:.74,.86:.5,1:.16}.get(t,r)
                ring=[]
                for i in range(24):
                    angle=tau*i/24
                    out=sign*cos(angle)
                    flare=max(0,out)**5
                    lift=flare*wing*(1-t)**2
                    radius=(.092+.012*heavy-.004*course)*r
                    y=1.347+.044*(2-layers+course)+.066*t+.049*max(0,-out)*(1-t)
                    y+=lift-.018*abs(sin(angle))**8*(1-t)
                    x=sign*(shoulder+.025-.014*course+radius*out+lift*.69)
                    if cap and style.get("rim")=="high":
                        # Lift only the lateral lip, preserving the seated
                        # inner edge and the opening over the upper arm.
                        peak=max(0,out)**4*sin(pi*t)
                        y+=.078*peak
                        x+=sign*.021*peak
                    ring.append((x,y*scale,1.10*radius*sin(angle)))
                rings.append(ring)
            # Cap only the exposed crown rather than placing a disk through the arm.
            shell=strips("lamina","","Armor",rings,cloth,"metal",False)
            if cap:
                mesh=shell["topologyMesh"]
                pole=len(mesh["positions"])//3
                mesh["positions"].extend((sign*(shoulder+.025-.014*course),1.504*scale,0.))
                mesh["uvs"].extend((.5,1.))
                for i in range(pole-25,pole-1):
                    mesh["indices"].extend((pole,i+1,i))
            rims.append(rail(rings[1]+rings[1][:1],.004))
            if cap and ornate and (heavy or star):
                # A narrow embossed ridge rises from the front lip to the
                # outer crown. Keep its ends seated on the same shell.
                for k in (3,6):
                    col=k if sign>0 else 12-k
                    rims.append(rail([ring[col] for ring in rings[1:]],.003))
            if cap:replace("pauldron"+suffix,[shell],cloth)
            else:lames.append(shell)
        replace("lames"+suffix,lames,cloth)
        replace("pauldron-trim"+suffix,rims,edge)

        # Fit relief to the measured radii after limb taper, stature and build.
        def section(name):
            return list(_profile(by[name+suffix]["topologyMesh"]))
        def at(rows,y,a,offset=0):
            for low,high in zip(rows,rows[1:]):
                if y<=high[0]:break
            t=max(0,min(1,(y-low[0])/(high[0]-low[0])))
            x,z,w,d=(l+(h-l)*t for l,h in zip(low[1:],high[1:]))
            return x+sign*(w+offset)*sin(a),y,z+(d+offset)*cos(a)
        shin=section("greave")
        legs=shin+section("thigh")[1:]
        arm=section("bracer")
        # Taper the forefoot into a pointed toe and leave a broad heel.
        boot=by["boot"+suffix]
        shoe=section("boot")
        def taper(x,y,z):
            t=max(0,min(1,(z-.035)/.14))
            cx=sign*.121
            return cx+(x-cx)*(1-.32*t),y,z+.026*t*t
        sole=boot["topologyMesh"]["positions"]
        for k in range(0,len(sole),3):
            sole[k:k+3]=[round(c,5) for c in taper(*sole[k:k+3])]
        piping=[]
        for name,stations in (("bracer",arm),("greave",shin)):
            mesh=by[name+suffix]["topologyMesh"]
            shell=mesh["positions"]
            length=len(stations)-1
            # Leave the joint seams at the ends of the sections unchanged.
            for j,(start,row) in enumerate(_rings(mesh)):
                if not 0<j<length:continue
                _,_,z,_,d=stations[j]
                for n in range(start+2,start+len(row),3):
                    ridge=max(0,(shell[n]-z)/d)**7
                    shell[n]=round(shell[n]+.009*ridge*sin(pi*j/length),5)
            if not ornate:continue
            for direction in (-1,1):
                line=[]
                for j,(y,*_) in enumerate(stations[:-1]):
                    u=j/length
                    angle=.12+(.88 if heavy else .71)*sin(pi*u)**.7
                    line.append(at(stations,y,direction*angle,.003))
                piping.append(rail(line))
        # Shield-shaped poleyn with a rolled rim spanning both sides of the joint.
        def shield(u,v):
            t=2*u-1
            y=.484+.051*abs(t)+(.166-.089*abs(t))*v
            a=t*(.82+.39*sin(pi*v))
            bevel=min(1.,(1-abs(t))*6,v*8,(1-v)*8)
            h=.006+.009*bevel+.018*(1-abs(t))*sin(pi*v)
            return at(legs,y*scale,a,h)
        knee=[by["knee"+suffix]]
        patch(knee,"guard",cloth,12,8,shield,sign<0)
        replace("knee"+suffix,knee,cloth)
        for v in (0,1):
            piping.append(rail([shield(i/12,v) for i in range(13)],.004))
        for u in (0,1):
            piping.append(rail([shield(u,j/8) for j in range(9)]))
        # Apply the same toe warp to the overlapped plates on the vamp.
        plates=[boot]
        for i in range(0 if leather_boot else 3):
            def lath(u,v):
                a=(2*u-1)*1.29
                y=(.028+.032*i+.041*v+.006*abs(sin(a)))*scale
                return taper(*at(shoe,y,a,.004+.003*i+.003*sin(pi*v)))
            patch(plates,"vamp",cloth,14,4,lath,sign<0)
            piping.append(rail([lath(j/14,0) for j in range(15)]))
        if not leather_boot:
            replace("boot"+suffix,plates,style.get("palette",{}).get("greave",cloth))
        replace("piping"+suffix,piping,edge)


def _sheet_layers(parts,style,width,cloth,edge,panel,fur,scale,surface,armored):
    """Fit raised borders to the rendered shell and hip panels, after scaling."""
    from math import sin,cos,pi
    by={p["id"]:p for p in parts}
    motif=style.get("motif")
    trim=[]
    def bead(path,r=.003):
        trim.append(detail.lock([(*p,r) for p in path],0,steps=1,n=6,depth=.94,axis=(0,0,1)))
    if style.get("collar")=="fur":
        # Radiating guard hairs with buried roots and a broken lower silhouette.
        tufts=[]
        for i in range(48):
            # A second, offset row breaks up the comb-like front edge.
            under=i<32
            a=math.tau*(i/32 if under else (i-32+.27)/16)
            side=cos(a);front=sin(a)
            lift=.019*sin(13*a)+.011*cos(17*a)
            length=.025*cos(7*a)
            r=.275 if under else .228
            sweep=.018*sin(5*a)+(.011 if under else -.019)
            roll=.024 if not under else 0
            path=[(.075*side,1.49,-.009+.067*front,.018),
                  (.151*side,1.51+roll+lift*.54,-.009+.106*front,.041),
                  ((r-.048+length)*side+sweep,1.495+roll+lift,-.008+.128*front,.025),
                  ((r+length)*side+sweep*1.8,1.449+roll+lift+.018*cos(3*a),
                   .143*front+.014*sin(7*a),.002)]
            tufts.append(detail.lock([(x*width,y*scale,z,w) for x,y,z,w in path],
                                    1.7*i,steps=2,n=7,depth=.60,axis=(-front,0,side)))
        parts.append(detail.join(tufts,"gorget-fur","Layered fur mantle","Fur",fur,"matte"))
    metal=armored and style.get("armor")=="plate"
    signature=motif in ("celestial","heraldic")
    skirt=style.get("skirt","split" if motif=="celestial" else "long" if signature else None)
    tiers=style.get("tassets","tiered" if signature else "single" if metal else "none")
    if not signature and not metal and not skirt and tiers=="none":return
    star=motif=="celestial"
    # Short spear-point front for the skirmisher, long shield for the vanguard.
    def banner(u,v):
        t=2*u-1
        if skirt=="short":
            w,hem=.055+.026*v,.76+.069*abs(t)
        elif skirt=="split":
            w,hem=.039+.026*v,.565+.127*abs(t)
        else:
            # Gather the root between the two front plate returns.
            w,hem=.078-.027*max(0,(v-.70)/.30),.342+.107*abs(t)
        y=hem+(1.065-hem)*v
        z=.114+.085*(1-v)**.57-.012*t*t+.007*sin(3*pi*t)*sin(pi*v)
        return t*w,y*scale,z
    if skirt and skirt!="none":
        patch(parts,"tabard",panel,16,12,banner)
        parts[-1].update(group="Fine Costume",name="Pleated pointed tabard",material="silk")
        for u in (0,1):
            bead([banner(u,j/12) for j in range(13)])
        bead([banner(i/16,0) for i in range(17)])
    if armored and tiers!="none":
        # Sample the actual fitted cloth grid at both courses of each
        # tasset. The upper plate overlaps the lower one in height and
        # stands farther from the lining. Roll exposed edges toward the
        # backing without filling in a hidden interior.
        plates=[]
        for side,sgn in (("left",-1),("right",1)):
            a=by["panel-"+side]["topologyMesh"]["positions"]
            def seat(col,row,depth):
                i,j=min(int(col),29),min(int(row),15)
                def coord(k):
                    def mix(q):
                        p=3*(31*q+i)+k
                        return a[p]+(a[p+3]-a[p])*(col-i)
                    return mix(j)+(mix(j+1)-mix(j))*(row-j)
                x,y,z=(coord(k) for k in range(3))
                # Unit normal approximation to the elliptical hip section.
                nx,nz=abs(x),1.88*(z+.009)
                d=depth/math.hypot(nx,nz)
                return x+sgn*nx*d,y,z+nz*d
            count=2 if tiers=="tiered" else 1
            for level in range(count):
                def guard(u,v,return_depth=0):
                    col=7+23*u
                    # Point the skirt-facing edge below the side seam.
                    flank=sin(pi*u)
                    low=(8.18 if star else 7.48)+2.37*u-(2.10 if star else 1.75)*flank
                    low+=level*(3.32+.55*flank)
                    high=15.92 if level+1==count else 13.85+.71*u
                    row=low+(high-low)*v
                    bevel=min(1.,21*u,21*(1-u),8*v,8*(1-v))
                    rise=.006 if star or (count==2 and not level) else .009
                    shell=.008+(.018 if star else .024)*level+.004*bevel+rise*flank*sin(pi*v)
                    return seat(col,row,shell-return_depth)
                patch(plates,"hip",cloth,20,7,guard,sgn>0)
                # Each narrow return shares the exact curved boundary with
                # its plate. Separate UVs keep the thickness visibly crisp.
                patch(plates,"hem",cloth,20,1,
                      lambda u,v:guard(u,0,(1-v)*.006),sgn>0)
                for end in (0,1):
                    patch(plates,"side",cloth,1,7,
                          lambda u,v:guard(end,v,abs(u-end)*.005),sgn<0 if end==0 else sgn>0)
                bead([guard(i/20,0) for i in range(21)],.0036)
                bead([guard(1,j/7) for j in range(8)])
                if metal and style.get("relief")!="none":
                    bead([guard(i/20,.40-.18*sin(pi*i/20)) for i in range(21)],.0024)
        parts.append(detail.join(plates,"hip-plates","Tiered tassets" if count==2 else "Swept tassets",
                                 "Fine Costume",cloth,"metal"))
    if skirt=="none":
        # The temporary fit grid remains useful as a construction surface
        # when the reference only has rigid protection over the trousers.
        parts[:]=[p for p in parts if not p["id"].startswith(("panel-","binding-"))]
    if metal and style.get("relief")!="none" and "abdomen" not in by:
        for sign in (-1,1):
            # Follow the fitted breast rim and the taper of the waist.
            for path in ([(.006,1.245),(.070,1.261),(.122,1.293),(.151,1.360)],
                         [(.019,1.077),(.031,1.162),(.059,1.255)]):
                bead([(x*sign*width,y*scale,surface(x*sign*width,y*scale)+.002)
                      for x,y in detail.spline(path,4)],.0036)
    if metal and style.get("crest")=="radial" and style.get("relief")!="none":
        # Trace the flutes on the fitted front surface. Leave an open bezel
        # around the socket and taper the ends into the plate.
        def seat_ray(a,r,rise):
            x=width*r*cos(a)
            y=(1.319+.80*r*sin(a))*scale
            return x,y,surface(x,y)+rise
        for i in range(20):
            a=i*math.tau/20
            radius=.091 if i%2==0 else .068
            def flute(u,v):
                return seat_ray(a+(.10-.065*v)*(2*u-1),.033+(radius-.033)*v,
                                .001+.007*sin(pi*u)*(1-.83*v))
            patch(trim,"flute",edge,2,4,flute,True)
        bead([seat_ray(i*math.tau/40,.033,.005) for i in range(41)],.004)
    elif "heart-gem" in by and motif in ("celestial","heraldic"):
        # The front filigree radius follows the fitted torso rather than a
        # plane through the outermost chest point.
        def ridge(points):
            bead([(x,y*scale,surface(x,y*scale)+.004)
                  for x,y in detail.spline(points,3)],.0034)
        for sign in (-1,1):
            if metal:
                ridge([(0,1.275),(.027*sign,1.319),(0,1.354)])
            if star:
                ridge([(0,1.216),(.024*sign,1.282),(.092*sign,1.315),
                       (.026*sign,1.34),(0,1.396)])
            else:
                ridge([(0,1.214),(.042*sign,1.263),(.059*sign,1.347),
                       (.019*sign,1.341),(0,1.36)])
    # At the part cap, batch matching metal inlays into the embossed edging
    # after fitting. Keep accessories, cloth and joints independently editable.
    if len(parts)>=64:
        for key in ("chest-inlay-left","chest-inlay-right"):
            if key in by:
                trim.append(by[key])
                parts.remove(by[key])
    if trim:parts.append(detail.join(trim,"heraldry","Raised heraldry and hems","Details",edge,"metal"))


def build_character(prompt,values,seed=None,*,reference_colors=None,reference_style=None):
    choices,kind,cut,jaw=design(prompt,values,seed)
    style=reference_style or {}
    palette=style.get("palette",{})
    if style.get("frame") in OPTIONS[0]:
        choices[0]=style["frame"]
    if style.get("hair"):
        kind={"braided_ponytail":"ponytail","braided":"braid"}.get(style["hair"],style["hair"])
        choices[2]={"wavy":"long","braid":"ponytail"}.get(kind,kind)
    face=style.get("face")
    if face:jaw={"angular":.932,"soft":1.047,"oval":.982}[face]
    if style.get("motif")=="celestial":cut=1
    elif style.get("motif")=="heraldic":cut=2
    build,outfit,hair,tone,hue,base,trim,gem,mask,cape,gear,height=choices
    s=prompt.casefold()
    male=bool(re.search(r"\b(male|man|masculine)\b",s))
    full=bool(re.search(r"\b(fat|heavyset|plus[ -]sized?|fuller|chubby)\b",s))
    fabric=style.get("armor")=="cloth" or bool(re.search(r"\b(no armou?r|without armou?r|plain clothes|clothing|tunic|robes?|dress)\b",s))
    theme=theme_for(s) if varied(s,seed) else None
    if re.search(r"\b(?:plain|unadorned|minimalist|no patterns?)\b",s):theme=None
    skin=dict(umber="#734332",bronze="#A86545",tan="#C58C68",peach="#E8AF94",porcelain="#F3D5C1")[tone]
    hair_color,cloth,edge,glow=[COLORS[x] for x in (hue,base,trim,gem)]
    skin=palette.get("skin",skin)
    hair_color=palette.get("hair",hair_color)
    cloth=palette.get("armor",cloth)
    edge=palette.get("trim",edge)
    iris=palette.get("eyes",glow)
    glow=palette.get("gem",glow)
    pair=armor_pair(prompt)
    panel_color=COLORS[pair[2]] if pair else cloth
    dark=palette.get("leather","#241F32")
    width,waist={"slender":(.91,.105),"athletic":(1,.123),"broad":(1.19,.158)}[build]
    if male:width*=1.065;waist+=.009
    if full:width=max(width,1.18);waist=.191
    if "slender athletic" in s:width*=.95;waist-=.009
    scale={"short":.91,"average":1,"tall":1.09}[height]
    armor="silk" if fabric or (outfit=="mage" and not re.search(r"armou?r",s)) else "metal"
    hd=detail.high_detail(prompt)
    celestial=hd and style.get("motif")=="celestial"
    heraldic=hd and style.get("motif")=="heraldic"
    cloak,scarf=detail.fabric_colors(prompt,cloth,reference_colors) if hd else (cloth,cloth)
    cloak=palette.get("cape",cloak)
    scarf=palette.get("scarf",scarf)
    panel_color=palette.get("panel",panel_color)
    if not fabric:
        if style.get("armor")=="leather":armor="matte"
        if style.get("armor")=="plate":armor="metal"
    clothing=s if not style else re.sub(r"\b(?:leather|suede|silk|satin) (?:cape|cloak|collar|scarf|boots?|gloves?|straps?|belts?|panel|tabard|lining|drapes?)\b","",s)
    if re.search(r"\b(?:leather|suede)\b",clothing) or (outfit=="duelist" and style.get("armor")!="plate" and theme in ("night","grove") and not re.search(r"\b(?:plate|steel|metal|iron|silk)\b",s) and not fabric):
        armor="matte"
    if re.search(r"\b(?:silk|satin)\b",clothing):armor="silk"
    steel=hd and armor=="metal" and style.get("armor")=="plate"
    parts=[]

    # Ascending elliptical sections (y, half-width, half-depth, x, z). Adjacent
    # garment and skin sections replace each other instead of nesting solids.
    def sweep(key,rows,color,material="matte",n=10,caps=False):
        rings=[]
        if hd and key not in ("blade","heart-gem","focus"):
            n=48 if n>=12 else 32
            rows=detail.spline(rows,4 if len(rows)>4 else 3)
        for y,w,d,x,z in rows:
            ring=[]
            for k in range(n):
                a=2*math.pi*k/n
                r=flank(y,a,key=="torso-cuirass") if hd and key in ("torso-cuirass","abdomen") else 0
                ring.append((x+(w+r)*math.cos(a),y,z+(d+r)*math.sin(a)))
            rings.append(ring)
        parts.append(strips(key,key.replace("-"," "),key.split("-")[0],rings,color,material,cap=caps))

    def band(key,y,w,d,color,x=0,z=0,h=.021):
        sweep(key,[(y-h,w*.95,d*.95,x,z),(y-h*.55,w,d,x,z),(y+h*.55,w,d,x,z),
                   (y+h,w*.95,d*.95,x,z)],color,"metal",8)

    def cord(key,points,r,color,material="metal"):
        if hd and len(points)>2:points=detail.spline(points,4)
        parts.append(tube(key,key.replace("-"," "),"Details",points,r,color,material,12 if hd else 6))

    # Nyxen R05: narrow the under-rib section and move depth forward at the chest.
    # The final shoulder rows converge on the visible neck liner.
    body=[(y,w,d,0,z) for y,w,d,z in [
        (.865,.139,.098,-.014),(.954,.182,.118,-.012),(1.025,.163,.107,-.006),
        (1.12,waist,.088,0),(1.19,waist+.014,.097,.002),(1.26,.156*width,.117,.012),
        (1.335,.174*width,.13,.018),(1.39,.185*width,.109,.006),
        (1.445,.197*width,.085,-.006),(1.486,.106,.073,0),(1.51,.065,.058,0)]]
    exposed=style.get("waist")=="bare" or re.search(r"\b(?:midriff|crop(?:ped)? top|bare (?:waist|stomach|belly|abdomen)|exposed (?:abs|stomach|abdomen))\b",prompt,re.I)
    if re.search(r"\b(?:covered|concealed|hidden|cover(?:ed)? (?:the |her |his )?|no |without ) *(?:exposed |bare )?(?:midriff|waist|stomach|abdomen|belly)\b",prompt,re.I):
        exposed=False
    if exposed and not re.search(r"\b(?:no|covered|cover the|without) (?:bare |exposed )?midriff|full (?:plate|armor|armour)",prompt,re.I):
        sweep("waist-guard",body[:3]+[(1.068,(.163+waist)*.5,.099,0,0)],cloth,armor,12)
        sweep("abdomen",[(1.056,(.163+waist)*.5,.099,0,0),*body[3:5],(1.244,.15*width,.105,0,.006)],skin,"matte",16)
        body=[(1.226,.154*width,.11,0,.005)]+body[5:]
    sweep("torso-cuirass",body,cloth,armor,16)
    band("belt-rim",1.067,(.163+waist)*.52,.108,edge,h=.03)
    if not hd:sweep("neck-liner",[(1.46,.086,.07,0,0),(1.51,.063,.06,0,0),(1.595,.059,.063,0,.005)],skin)
    collar=style.get("collar")
    if hd and collar=="scarf":
        sweep("gorget-rim",[(1.411,.146,.119,0,.005),(1.437,.153,.131,0,0),
             (1.456,.126,.112,0,-.004),(1.473,.139,.12,0,-.006),
             (1.494,.111,.096,0,-.011),(1.511,.117,.1,0,-.013),
             (1.533,.089,.079,0,-.017)],scarf,"silk",12)
        band("gorget-binding",1.53,.094,.081,edge,0,-.017,h=.003)
    elif hd and collar!="none":
        sweep("gorget-rim",[(1.441,.121,.104,0,0),(1.46,.129,.111,0,.002),(1.473,.108,.096,0,0),
               (1.486,.114,.098,0,-.004),(1.498,.092,.082,0,-.011),(1.502,.077,.07,0,-.012)],
               cloth if collar=="gorget" else scarf,"metal" if collar=="gorget" else "silk",12)
        band("gorget-binding",1.495,.1,.089,edge,0,-.01,h=.004)
    elif not hd and collar!="none":band("gorget-rim",1.492,.11,.091,edge,h=.032)
    parts.append(head(skin,hair!="bald",hd))
    features(parts,skin,iris,mask=="open",hd)
    if hd and hair!="bald":
        detail.hair_mesh(parts,hair,hair_color,edge)
        _sheet_hair(parts,style.get("hair"),hair_color)
    elif hair!="bald":
        # Sloped hairline with a rear fall and swept forehead.
        rings=[]
        for level in [0,.24,.5,.75,.94,.99]:
            ring=[]
            for k in range(16):
                a=k*math.pi/8
                t=(.01+.51*math.sin(a)+.04*math.sin(5*a))*(1-level)+level
                r=math.sqrt(1-t*t)
                ring.append((.119*r*math.cos(a+.25*level),1.685+.151*t,-.003+.137*r*math.sin(a+.25*level)))
            rings.append(ring)
        crown=strips("hair-crown","Swept crown","Hair",rings,hair_color,"silk",cap=False)
        mesh=crown["topologyMesh"]
        pole=len(mesh["positions"])//3
        mesh["positions"].extend([0,1.836,.001])
        mesh["uvs"].extend([.5,1])
        for i in range(pole-17,pole-1):
            mesh["indices"].extend([pole,i+1,i])
        parts.append(crown)
        if hair=="ponytail":
            sweep("hair-ponytail",[(1.27,.012,.012,.169,-.193),(1.405,.053,.045,.135,-.205),
                 (1.64,.067,.054,.061,-.193),(1.807,.058,.064,.05,-.12),(1.861,.042,.049,.027,-.091),
                 (1.872,.014,.013,.022,-.09)],hair_color,"silk",10,True)
            band("hair-clasp",1.822,.064,.057,edge,.045,-.13,h=.012)
    if mask=="masked":
        sweep("mask-guard",[(1.542,.035,.031,0,.062),(1.571,.063,.047,0,.064),(1.608,.082,.055,0,.067),
            (1.654,.1,.067,0,.076),(1.672,.098,.061,0,.074)],dark,"metal",12)
    for side,sign in [("left",-1),("right",1)]:
        def limb(k,rows,c,m="matte",n=8,cap=False):
            sweep(k+"-"+side,[(y,w,d,x*sign,z) for y,w,d,x,z in rows],c,m,n,cap)
        def line(k,pts,r,c,m="metal"):
            cord(k+"-"+side,[(sign*x,y,z) for x,y,z in pts],r,c,m)
        if not hd and hair!="bald":
            end={"short":1.602,"long":1.23,"ponytail":1.5}[hair]
            # Temple contour and an overlapping tapered fringe.
            limb("hair-fringe",[(1.691,.002,.003,.083,.079),(1.749,.017,.014,.069,.09),
                (1.78,.026,.017,.03,.076),(1.801,.009,.007,.014,.045)],hair_color,"silk",6)
            if hair=="long":
                limb("hair-fall",[(1.135,.006,.012,.134,-.167),(1.32,.069,.041,.093,-.146),
                     (1.57,.065,.05,.058,-.107),(1.716,.062,.053,.05,-.08),(1.775,.036,.024,.039,-.058)],hair_color,"silk",8)
            limb("hair-lock",[(end,.004,.006,.113 if hair=="short" else .138,.066),(1.625,.013,.022,.106,.054),
                (1.732,.018,.023,.094,.049),(1.77,.022,.026,.063,.056),(1.801,.01,.009,.033,.036)],hair_color,"silk",7,True)
        paths=[[(.014,1.236,.117),(waist*.74,1.256,.104),(.128*width,1.327,.111),
                           (.096,1.403,.102),(.012,1.332,.151)],
               [(.015,1.315,.165),(.107*width,1.363,.125),(.155*width,1.417,.074)],
               [(.012,1.255,.14),(.073*width,1.32,.15),(.112*width,1.39,.103),(.081,1.447,.08)]]
        if not (style.get("relief")=="none" and hd):
            line("chest-inlay",paths[cut],.005 if steel else .009,edge)
        # Exposed upper arm ends inside the cuff; no hidden arm inside the bracer.
        shoulder=.202*width
        limb("arm",[(1.032,.042,.044,shoulder+.1,.008),(1.134,.046,.049,shoulder+.079,-.015),
             (1.193,.043,.048,shoulder+.071,-.02),(1.307,.059,.064,shoulder+.034,-.01),
             (1.422,.071,.078,shoulder,0),(1.459,.043,.045,shoulder-.024,0)],skin)
        limb("pauldron",[(1.35,.081,.093,shoulder+.026,0),(1.403,.094,.104,shoulder+.017,0),
            (1.475,.081,.081,shoulder,0),(1.503,.021,.022,shoulder-.025,0)],cloth,armor,9,True)
        band("pauldron-trim-"+side,1.366,.091,.102,edge,(shoulder+.026)*sign,h=.014)
        limb("bracer",[(.811,.035,.033,shoulder+.138,.058),(.893,.049,.048,shoulder+.124,.042),
            (1.006,.057,.055,shoulder+.106,.014),(1.069,.053,.051,shoulder+.093,0)],cloth,armor)
        band("cuff-"+side,1.052,.058,.055,edge,(shoulder+.095)*sign,h=.015)
        limb("hand",[(.743 if hd else .704,.021,.039,shoulder+.146,.073),(.761,.036,.045,shoulder+.144,.071),
            (.835,.031,.031,shoulder+.136,.056)],dark,"matte",7,True)
        limb("thigh",[(.56,.058,.068,.112,.016),
              (.735,.08,.087,.105,0),(.883,.093,.097,.089,-.012),(.948,.076,.089,.082,-.009)],dark)
        limb("greave",[(.104,.045,.051,.121,-.01),(.21,.047,.057,.121,-.017),
             (.37,.069,.074,.12,-.028),(.475,.062,.067,.114,-.006),
             (.562,.067,.081,.112,.015),(.599,.058,.071,.111,.016)],cloth,armor)
        band("knee-"+side,.572,.069,.082,edge,.112*sign,.016,.016)
        limb("boot",[(0,.06,.122,.121,.046),(.04,.061,.123,.121,.046),
            (.083,.059,.106,.121,.037),(.145,.048,.061,.121,-.008)],dark,"matte",9,True)
        # Wraparound thigh guard / open robe panel. Turn the hem back toward
        # the body, leaving the occluded lining unbuilt. Never bridge the slit.
        low={"mage":.18,"knight":.62,"duelist":.49}[outfit]+(0,.07,-.06)[cut]
        if heraldic:low=.285
        if celestial:low=.385
        skirt=style.get("skirt") if hd else None
        if skirt:low={"split":.385,"short":.667,"long":.285,"none":.51}[skirt]
        if fabric and re.search(r"\b(?:robe|robes|dress)\b",s):low=.17
        # Both edges of the turned hem follow the same profile. Alternate long
        # points with raised notches and cut the front back to expose the knee.
        angles=[-1.42,-1.05,-.6,0,.53,.9,1.15]
        split=(skirt=="split" if skirt else celestial) and low>.17
        offsets=[.095,-.035,.107,.235,.025,.18,.31] if split else [
            (.09,-.07,.035)[cut]*math.sin(a) for a in angles]
        if skirt=="short":offsets=[.04,.015,.043,.018,0,.053,.089]
        rows=[]
        for y,w,d in [(low,.276,.159),(low+.016,.288,.17),(.836,.218,.15),(.975,.193,.127),(1.056,.16,.11)]:
            if split and y<.71:w+=.024
            if skirt=="short" and y<.71:w-=.032
            arc=[a-.39*max(0,a/1.15) for a in angles] if steel and y<.71 else angles
            rows.append([(sign*w*math.cos(a),y+(dy if y<.71 else 0),d*math.sin(a)-.009)
                         for a,dy in zip(arc,offsets)])
        if hd:
            rows=[detail.spline(row,5) for row in rows]
            rows=list(zip(*(detail.spline(column,4) for column in zip(*rows))))
            if steel or skirt in ("split","long","short"):
                # Seat the cloth at the waist, then deepen the flutes below
                # the hip. Rows 0 and 1 turn back at the same hem.
                def pleat(col,j,x,y,z):
                    t=col/30
                    r=(1-max(j-1,0)/15)**1.4
                    fold=.009*r*math.sin(7*math.pi*t+.32*r)*math.sin(math.pi*t)
                    return (x+sign*fold*math.cos(2.57*t-1.42),y,z+fold*math.sin(2.57*t-1.42))
                rows=[[pleat(k,j,*pt) for k,pt in enumerate(row)] for j,row in enumerate(rows)]
        pts=[v for row in rows for pt in row for v in pt]
        nr,nc=len(rows),len(rows[0])
        tex=[v for j in range(nr) for k in range(nc) for v in (k/(nc-1),j/(nr-1))]
        ids=[]
        for j in range(nr-1):
            for k in range(nc-1):
                a=nc*j+k
                tri=[a,a+nc,a+1,a+1,a+nc,a+nc+1]
                ids.extend(tri if sign>0 else tri[::-1])
        parts.append(part("panel-"+side,"Turned split panel","Garments",pts,tex,ids,panel_color,
                          "silk" if skirt or style.get("motif") in ("celestial","heraldic") else armor))
        cord("binding-"+side,[row[-1] for row in rows],.008,edge)
        if cape=="cape":
            hem=[(.374,.026,.011,.197,-.28),(.547,.147,.024,.149,-.251)]
            if celestial:hem=[(.478,.012,.008,.313,-.325),(.676,.117,.022,.205,-.281)]
            if heraldic:hem=[(.33,.153,.018,.154,-.28),(.547,.149,.024,.15,-.251)]
            limb("mantle",[*hem,
                 (.98,.134,.032,.131,-.199),(1.318,.113,.04,.11,-.141),
                 (1.45,.103,.045,.103,-.075)],cloak,"silk",8,True)

    if (style.get("relief")!="none" or "gem" in palette) and not re.search(r"\b(?:no|without) (?:a |any )?(?:gem|gems|jewelry|accessories)\b",s):
        sweep("heart-gem",[(1.258,.005,.004,0,.142),(1.319,.038,.019,0,.154),
         (1.366,.007,.006,0,.142)],glow,"emissive",6,True)
    if gear!="none":
        x=shoulder+.145
        cord("grip",[(x,.18 if gear=="staff" else .635,.103),(x,1.74 if gear=="staff" else .935,.103)],.017,edge)
        if gear=="staff":
            sweep("focus",[(1.695,.013,.014,x,.103),(1.815,.064,.064,x,.103),(1.953,.006,.006,x,.103)],glow,"emissive",6,True)
        else:
            cord("crossguard",[(x-.091,.902,.103),(x+.091,.902,.103)],.014,edge)
            sweep("blade",[(.899,.028,.011,x,.103),(1.39,.034,.009,x,.103),(1.61,.002,.002,x,.103)],edge,"metal",4,True)
    if hd:
        from native_limb_v1 import refine_limbs
        detail.finish_silhouette(parts,width,edge,cloth,gear)
        refine_limbs(parts,width,build)
        for p in parts:
            if p["id"].startswith("fingers-"):p["color"]=dark
    restyle(parts,kind,hair_color,hd,bool(re.search(r"\bshort (?:\w+ ){0,2}(?:hair|curls|waves)\b",s)))
    if fabric:
        parts[:]=[p for p in parts if not p["id"].startswith(("lames-","piping-","pauldron-trim-","heart-gem","chest-inlay"))]
    for p in parts:
        key=p["id"]
        a=p["topologyMesh"]["positions"]
        for i in range(0,len(a),3):
            x,y,z=a[i:i+3]
            if key.startswith(("pauldron","lames-")) or (key.startswith("piping-") and y>1.30):
                # Reshape the whole cap and its matching edge around the shoulder.
                side=1 if x>0 else -1
                flare=.83 if fabric else (1.,1.18,.94)[cut]
                accent=style.get("shoulder")
                if not fabric:
                    if celestial:flare*=.86
                    if heraldic:flare*=1.24
                if accent=="asymmetric":flare*=1.2 if side<0 else .87
                if accent=="layered":flare*=1.085
                if accent=="fitted":flare=.91
                if accent in ("layered","asymmetric") and (accent=="layered" or side<0):
                    tip=max(0,(abs(x)-shoulder)/.12)
                    y+=.043*tip**2*math.exp(-((y-1.44)/.056)**2)
                x=side*(shoulder+(abs(x)-shoulder)*flare)
                y=1.36+(y-1.36)*(.85 if fabric else (1.,.93,1.19)[cut])
                z*=.91 if fabric else (1.,1.1,1.)[cut]
            if key in ("grip","crossguard","blade","focus"):z-=.023
            elif key.startswith(("face","ear-","brow-","lash-","eye-","lips","mask-","hair-")):
                if face:
                    # Move the sockets, eyelids and brows together. Keep the
                    # ring coordinates shared between skull and ears intact.
                    q={"angular":1.,"soft":-.58,"oval":.24}[face]
                    y+=q*.0045*max(-1,min(1,(abs(x)-.032)/.036))*gauss(y-1.689,z-.106,.028,.045)
                    z+=q*(.003*gauss(abs(x)-.055,y-1.656,.031,.017)
                           -.002*gauss(abs(x)-.046,y-1.611,.029,.029))*min(1,max(0,z/.072))
                x*=.95*(1+(jaw-1+(.055 if male else 0))*math.exp(-((y-1.595)/.055)**2))
                y=1.56+(y-1.55)*.95
                z*=.95
            elif key=="neck-liner":y+=.01*min(1,max(0,(y-1.51)*15))
            elif key=="gorget-rim" and collar=="scarf":
                y+=.008*math.sin(3*math.atan2(x,z)+51*y)*min(1,(1.533-y)**2/.00085)
            elif key.startswith("mantle-") and style.get("cape") in ("short","long"):
                t=max(0,1.45-y)
                y+=t*(.51 if style["cape"]=="short" else -.16)
                z-=.014*math.cos(41*x)*min(1,t*3)
            elif abs(x)<.25*width and not key.startswith(("arm-","bracer","pauldron","lames","piping","hand","finger","cuff")):
                if full:
                    belly=math.exp(-((y-1.10)/.19)**2)
                    z*=1+.55*belly
                    x*=1+.14*math.exp(-((y-.86)/.18)**2)
                if male:z*=1-.14*math.exp(-((y-1.34)/.085)**2)
            if build=="broad" and key.startswith(("arm-","bracer-","cuff-","thigh-","greave-","knee-")):
                z*=1.18
            a[i:i+3]=round(x,5),round(y,5),round(z,5)
    tip=re.search(r"\b("+"|".join(COLORS)+r")[- ](?:hair )?(?:ends|tips)\b",prompt.casefold())
    gradient=re.search(r"\b("+"|".join(COLORS)+r")(?: roots?)?[- ]+(?:to|into)[- ]+("+"|".join(COLORS)+r")(?: hair| tips| ombre| gradient)",prompt.casefold())
    roots=re.search(r"\b("+"|".join(COLORS)+r") roots?\b",prompt.casefold())
    end=COLORS[tip[1]] if tip else COLORS[gradient[2]] if gradient else "light"
    if re.search(r"\b(?:solid|monochrome|single color|no gradient)\b",s) and end=="light":
        end=hair_color
    if theme and end=="light":
        import random
        highlight=random.Random(seed).choice(THEMES[theme][1]).split()[4]
        # Keep explicitly requested solid hair colors in their own hue family.
        if not re.search(r"\b(?:"+"|".join(COLORS)+r") (?:\w+ ){0,2}(?:hair|braids?|ponytail|bob|bun|curls)\b",s):
            end=COLORS[highlight]
        else:end=hair_color
    for p in parts:
        if p["id"].split("-")[0] in ("torso","greave","pauldron","panel","waist","mantle","bracer") and "trim" not in p["id"]:
            p["group"]="Costume"
        if p["id"] in ("arm-left","arm-right","neck-liner","abdomen"):p["group"]="Anatomy"
        if p["id"].startswith("hair-") and p["id"]!="hair-clasp":
            p["group"]="Strands "+end
            if roots or gradient:p["color"]=COLORS[(roots or gradient)[1]]
        if hd:
            if p["id"]=="gorget-rim":p["group"]="Costume"
            if p["group"] in ("Anatomy","Costume") or p["group"].startswith("Strands "):
                p["group"]="Fine "+p["group"]
            if theme and p["group"]=="Fine Costume":p["group"]+=" "+theme
            mesh=p["topologyMesh"]
            mesh["positions"][1::3]=[round(v*scale,5) for v in mesh["positions"][1::3]]
            continue
        if theme and p["group"]=="Costume":p["group"]+=" "+theme
        m=p["topologyMesh"]
        digits=4 if p["group"]=="Anatomy" else 3
        m["positions"]=[round(v*(scale if k%3==1 else 1),digits) or 0 for k,v in enumerate(m["positions"])]
        m["uvs"]=[round(x,3) if x not in (0,1) else int(x) for x in m["uvs"]]
    if hd:
        by={p["id"]:p for p in parts}
        if steel:
            leather_boot=bool(re.search(r"\b(?:leather|suede|unarmou?red) boots?\b",s))
            _plate_components(by,style,width,scale,cloth,edge,leather_boot)
        _drape_hair(by,scale)
        surface=fit_chest_details(by)
        parts.append(throat(by["face"],by["torso-cuirass"],skin,scale))
        if style:
            _sheet_layers(parts,style,width,cloth,edge,palette.get("panel",cloak),
                          palette.get("fur","#CABDAA"),scale,surface,armor=="metal")
    if style.get("armor")=="leather":
        for p in parts:
            if p["id"].startswith("lames-"):p["material"]="matte"
    if palette:_sheet_palette(parts,palette)
    if hd and style:
        _standing_pose(parts,style.get("stance"),scale)
        detail.reference_finishes(parts,style,edge)
    # Keep paired textures and mirrored vertex runs within one deflate window.
    parts.sort(key=lambda p:re.sub(r"-(left|right)$","",p["id"]))
    name=re.search(r"\b(?:named|called)\s+([\w-]{1,36})",prompt,re.I)
    return {"name":name[1] if name else (build+" "+outfit).title(),
            "ops":[{"op":"fitted","part":p} for p in parts]}


def _ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def _standing_pose(parts,stance,scale):
    """A bounded rest stance, keeping both sole planes and limb seams intact."""
    if stance not in ("planted","staggered"):return
    for p in parts:
        if not p["id"].startswith(("thigh-","greave-","boot-","knee-","piping-")):continue
        sign=-1 if p["id"].endswith("-left") else 1
        a=p["topologyMesh"]["positions"]
        for k in range(0,len(a),3):
            t=_ease((.867-a[k+1]/scale)/.70)
            if not t:continue
            a[k]=round(a[k]+sign*t*(.046 if stance=="planted" else .018),5)
            if stance=="staggered":a[k+2]=round(a[k+2]+sign*.059*t,5)


def _garment_warp(by,top,spread=0.,depth=0.,length=0.,scope="drape"):
    """Use the same motion for outer cloth, turned edges and their relief.

    Pin belt and shoulder seams. Preserve the lower centerline when
    spreading a skirt. The banner hem and its batched trim move as one.
    """
    changed=False
    for key,p in by.items():
        cape=key.startswith("mantle-")
        if scope=="cape" and not cape:continue
        if scope=="tabard":
            if key not in ("tabard","heraldry"):continue
        elif not cape and not key.startswith(("panel-","binding-")) and key not in ("hip-plates","heraldry"):
            continue
        a=p["topologyMesh"]["positions"]
        for k in range(0,len(a),3):
            x,y,z=a[k:k+3];h=y/top
            if h>.6:continue
            if scope=="tabard":
                fall=_ease((.542-h)/.235)*(1-_ease((abs(x)/top-.043)/.009))
            else:
                fall=_ease((.469-h)/.175)
                x+=spread*math.copysign(fall*_ease((abs(x)/top-.047)/.09),x)
                if cape:z-=depth*_ease((.596-h)/.335)
            y-=length*fall
            row=[round(v,5) for v in (x,y,z)]
            if row!=a[k:k+3]:
                changed=True
                a[k:k+3]=row
    return changed


def fit_drape_width(parts,width):
    """Fit a trusted front span only. Never infer sagittal depth from it."""
    if type(width) not in (int,float) or not .17<width<.55:return False
    by={p["id"]:p for p in parts}
    if "face" not in by:return False
    top=max(by.get("hair-crown",by["face"])["topologyMesh"]["positions"][1::3])
    if not 1.4<top<2.4:return False
    xs=[]
    for key,p in by.items():
        if key.startswith(("panel-","mantle-")):
            a=p["topologyMesh"]["positions"]
            xs.extend(a[k] for k in range(0,len(a),3) if .28<=a[k+1]/top<=.41)
    if not xs or min(xs)>=0 or max(xs)<=0:return False
    delta=width*top-(max(xs)-min(xs))
    if abs(delta)<.006*top:return False
    return _garment_warp(by,top,max(-.008*top,min(.036*top,.42*delta)))


def _reviewed_garment(by,text,strength):
    # A directed correction. Mixed or negative requests stay with the planner.
    if "face" not in by or re.search(r"\b(?:avoid|never|without|not|no|don't|leave|preserve|maintain|unchanged|neck|face|head|boots?|shoulders?|armou?r|arms?|waist|torso|bracers?|greaves?|knees?|legs?)\b",text):
        return False
    cloak=bool(re.search(r"\b(?:cloak|cape|mantle)\b",text))
    skirt=bool(re.search(r"\b(?:skirt|side panels?|side cloth|drape|drapes)\b",text))
    banner=bool(re.search(r"\b(?:tabard|front banner)\b",text))
    if sum((cloak,skirt,banner))!=1:return False
    if cloak and not {"mantle-left","mantle-right"}<=by.keys():return False
    if skirt and not {"panel-left","panel-right"}<=by.keys():return False
    if banner and "tabard" not in by:return False
    top=max(by.get("hair-crown",by["face"])["topologyMesh"]["positions"][1::3])
    if not 1.4<top<2.4:return False
    flare=bool(re.search(r"\b(?:widen\w*|wider|too (?:tight|narrow)|more (?:flare|width)|spread out)\b",text))
    pinch=bool(re.search(r"\b(?:narrower|too (?:wide|flared)|less flare)\b",text))
    air=cloak and bool(re.search(r"\b(?:too flat|more depth|more clearance|further back|farther back)\b",text))
    drop=bool(re.search(r"\b(?:lengthen\w*|longer|too short)\b",text))
    lift=bool(re.search(r"\b(?:shorten\w*|shorter|too long|drags on the ground)\b",text))
    if sum((flare,pinch,air,drop,lift))!=1:return False
    if (banner and not (drop or lift)) or (skirt and (drop or lift)):return False
    key="tabard" if banner else "mantle-left"
    step=min(.041,.017*top*strength)
    if drop and min(by[key]["topologyMesh"]["positions"][1::3])<step+.035:return False
    return _garment_warp(by,top,step*(flare-.6*pinch),step*air,step*(drop-lift),
                         "tabard" if banner else "cape" if cloak else "drape")


def fit_revision(doc,review,*,garment_only=False):
    """Move connected groups together, without replacing UVs or creating parts."""
    import copy
    new=copy.deepcopy(doc)
    by={p["id"]:p for p in new["parts"]}
    text=review["feedback"].casefold()
    attempt=review.get("attempt",1)
    strength=(1,.62,1.25)[((attempt-1)//4)%3]
    def bounds(key,axis):
        a=by[key]["topologyMesh"]["positions"][axis::3]
        return min(a),max(a)
    if _reviewed_garment(by,text,strength):return new
    if garment_only:return
    if re.search(r"\b(?:head|neck|skull)\b",text):
        lo,hi=bounds("face",1)
        factor=1
        if re.search(r"large|big|oversiz|reduce|shrink|smaller",text) and (hi-lo)/hi>.137:
            factor=max(.137*hi/(hi-lo),1-.053*strength)
        gap=lo-bounds("gorget-rim",1)[1] if "gorget-rim" in by else .06
        lift=min(.014*strength,max(0,.066*hi/1.82-gap)) if "neck" in text else 0
        if not lift and factor==1:return
        sewn=joined_neck(by)
        for key,p in by.items():
            a=p["topologyMesh"]["positions"]
            if key=="neck-liner":
                if sewn:
                    # Pin the collar and use exactly the facial transform at the jaw.
                    base=min(a[1::3])
                    for i in range(0,len(a),3):
                        x,y,z=a[i:i+3]
                        t=min(1,max(0,(y-base)/(lo-base)))
                        t=t*t*(3-2*t)
                        f=1+t*(factor-1)
                        a[i:i+3]=round(x*f,5),round(lo+(y-lo)*f+lift*t,5),round(z*f,5)
                else:
                    for i in range(1,len(a),3):a[i]=round(a[i]+lift*min(1,max(0,(a[i]-lo+.05)/.06)),5)
            if key.startswith(("face","eye-","lash-","ear-","hair-","brow-","mask-","lips")):
                for i in range(0,len(a),3):
                    x,y,z=a[i:i+3]
                    a[i:i+3]=round(x*factor,5),round(lo+(y-lo)*factor+lift,5),round(z*factor,5)
    elif re.search(r"sword|blade|grip|staff",text) and {"grip","hand-right"}<=by.keys():
        dx,dz=[(sum(bounds("hand-right",k))-sum(bounds("grip",k)))*.5 for k in (0,2)]
        if not .005<math.hypot(dx,dz)<.12:return
        for key in ("blade","grip","crossguard","focus"):
            if key in by:
                a=by[key]["topologyMesh"]["positions"]
                for i in range(0,len(a),3):
                    a[i]=round(a[i]+dx,5)
                    a[i+2]=round(a[i+2]+dz,5)
    elif re.search(r"pauldron|shoulder",text):
        for side in ("left","right"):
            key="pauldron-"+side
            if key not in by:return
            offset=sum(bounds("arm-"+side,0))*.5-sum(bounds(key,0))*.5
            offset-=.03 if side=="right" else -.03
            if abs(offset)>.04:return
            for name in ("pauldron","pauldron-trim","lames"):
                if name+"-"+side in by:
                    a=by[name+"-"+side]["topologyMesh"]["positions"]
                    a[::3]=[round(x+offset*.7*strength,5) for x in a[::3]]
    else:return
    return new


def check_fit(old,new):
    if joined_neck(old) and not joined_neck({p["id"]:p for p in new["parts"]}):
        raise ValueError("FITTED_JAW_DETACHED")
    if set(old)!={p["id"] for p in new["parts"]}:raise ValueError("UNREQUESTED_PART")
    for p in new["parts"]:
        prev=old[p["id"]]
        a,b=prev["topologyMesh"],p["topologyMesh"]
        if len(a["positions"])!=len(b["positions"]) or a["indices"]!=b["indices"] or a["uvs"]!=b["uvs"]:raise ValueError("FITTED_TOPOLOGY_CHANGED")
        if p["position"]!=prev["position"]:raise ValueError("FITTED_GROUP_DETACHED")
        if any(abs(x-y)>.055 for x,y in zip(a["positions"],b["positions"])):raise ValueError("FITTED_DISPLACEMENT")
