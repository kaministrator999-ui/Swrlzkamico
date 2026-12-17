"""Prompt-planned, Y-up hollow character studies for the editable native packet."""
import json
import math
import re

from native_authoring_v1 import PALETTE, mesh_head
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
    return bool(re.search(r"\b(?:humanoid|human|woman|man|elf|elven|assassin|duelist|warrior|knight|sorceress|mage|ranger|summoner|paladin|rogue|nyx(?:en)?|vesper|corvin|character)\b",s)
                and not re.search(r"\b(?:wolf|sheep|horse|dog|cat|vehicle|building|weapon only|sword only)\b",s))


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
    if re.search(r"\blong hair\b",s):v[2]="long"
    for i,slot in enumerate(("hair|locks|ponytail","armor|armour|robes?|outfit|cuirass","trim|accents?|edges?","eyes?|gems?|crystals?"),4):
        m=re.search(r"\b("+"|".join(COLORS)+r")[- ](?:colored )?(?:"+slot+r")\b",s)
        if m:v[i]=m[1]
    return v


def build_character(prompt,values):
    build,outfit,hair,tone,hue,base,trim,gem,mask,cape,gear,height=plan(prompt,values)
    skin=dict(umber="#734332",bronze="#A86545",tan="#C58C68",peach="#E8AF94",porcelain="#F3D5C1")[tone]
    hair_color,cloth,edge,glow=[COLORS[x] for x in (hue,base,trim,gem)]
    dark="#241F32"
    width,waist={"slender":(.91,.105),"athletic":(1,.123),"broad":(1.19,.158)}[build]
    scale={"short":.91,"average":1,"tall":1.09}[height]
    armor="silk" if outfit=="mage" else "metal"
    parts=[]

    # Ascending elliptical sections (y, half-width, half-depth, x, z). Adjacent
    # garment and skin sections replace each other instead of nesting solids.
    def sweep(key,rows,color,material="matte",n=10,caps=False):
        rings=[]
        for y,w,d,x,z in rows:
            ring=[]
            for k in range(n):
                a=2*math.pi*k/n
                ring.append((x+w*math.cos(a),y,z+d*math.sin(a)))
            rings.append(ring)
        parts.append(strips(key,key.replace("-"," "),key.split("-")[0],rings,color,material,cap=caps))

    def band(key,y,w,d,color,x=0,z=0,h=.021):
        sweep(key,[(y-h,w*.95,d*.95,x,z),(y-h*.55,w,d,x,z),(y+h*.55,w,d,x,z),
                   (y+h,w*.95,d*.95,x,z)],color,"metal",12)

    def cord(key,points,r,color,material="metal"):
        parts.append(tube(key,key.replace("-"," "),"Details",points,r,color,material,6))

    # Nyxen R05: narrow the under-rib section and move depth forward at the chest.
    # The final shoulder rows converge on the visible neck liner.
    sweep("torso-cuirass",[(y,w,d,0,z) for y,w,d,z in [
        (.865,.139,.098,-.014),(.954,.182,.118,-.012),(1.025,.163,.107,-.006),
        (1.12,waist,.088,0),(1.19,waist+.014,.097,.002),(1.26,.156*width,.117,.012),
        (1.335,.174*width,.13,.018),(1.39,.185*width,.109,.006),
        (1.445,.197*width,.085,-.006),(1.486,.106,.073,0),(1.51,.065,.058,0)]],cloth,armor,16)
    band("belt-rim",1.067,(.163+waist)*.52,.108,edge,h=.03)
    sweep("neck-liner",[(1.46,.086,.07,0,0),(1.51,.063,.06,0,0),(1.595,.059,.063,0,.005)],skin)
    band("gorget-rim",1.492,.11,.091,edge,h=.032)
    # R05-style analytic facial depth. Retain the front; remove the rear scalp
    # cells entirely covered by the hair cap, with overlap at the hairline.
    xyz,uv,ix=mesh_head([0,1.68,.007],[.215,.277,.223],.64,n=24)
    if hair!="bald":
        keep=[]
        for start in range(0,len(ix),3):
            face=ix[start:start+3]
            if all(xyz[i*3+1]>1.705 and xyz[i*3+2]<-.049 for i in face):continue
            keep.extend(face)
        used=sorted(set(keep));remap={k:i for i,k in enumerate(used)}
        xyz=[xyz[k*3+j] for k in used for j in range(3)]
        uv=[uv[k*2+j] for k in used for j in range(2)]
        ix=[remap[k] for k in keep]
        # Sloped hairline with a rear fall and swept forehead.
        rings=[]
        for level in [0,.24,.5,.75,.94,.99]:
            ring=[]
            for k in range(16):
                a=k*math.pi/8
                t=(.32+.59*math.sin(a))*(1-level)+level
                r=math.sqrt(1-t*t)
                ring.append((.119*r*math.cos(a),1.685+.148*t,.001+.13*r*math.sin(a)))
            rings.append(ring)
        crown=strips("hair-crown","Swept crown","Hair",rings,hair_color,"silk",cap=False)
        mesh=crown["topologyMesh"]
        pole=len(mesh["positions"])//3
        mesh["positions"].extend([0,1.833,.001])
        mesh["uvs"].extend([.5,1])
        for i in range(pole-17,pole-1):
            mesh["indices"].extend([pole,i+1,i])
        parts.append(crown)
        if hair=="ponytail":
            sweep("hair-ponytail",[(1.27,.012,.012,.169,-.193),(1.405,.053,.045,.135,-.205),
                 (1.64,.067,.054,.061,-.193),(1.807,.065,.051,.05,-.139),(1.874,.042,.043,.027,-.091),
                 (1.89,.012,.012,.022,-.09)],hair_color,"silk",10,True)
            band("hair-clasp",1.819,.062,.053,edge,.031,-.097)
    parts.append(part("face","Contoured face","Head",xyz,uv,ix,skin))
    if mask=="open":
        cord("lips",[(-.026,1.622,.102),(0,1.619,.113),(.026,1.622,.102)],.0035,"#813F4A","matte")
    if mask=="masked":
        sweep("mask-guard",[(1.542,.027,.02,0,.064),(1.608,.079,.05,0,.067),
            (1.658,.1,.052,0,.075),(1.677,.098,.047,0,.074)],dark,"metal",12)
    for side,sign in [("left",-1),("right",1)]:
        def limb(k,rows,c,m="matte",n=8,cap=False):
            sweep(k+"-"+side,[(y,w,d,x*sign,z) for y,w,d,x,z in rows],c,m,n,cap)
        def line(k,pts,r,c,m="metal"):
            cord(k+"-"+side,[(sign*x,y,z) for x,y,z in pts],r,c,m)
        line("eye",[(.023,1.696,.109),(.041,1.699,.106),(.058,1.701,.098)],.007,glow,"emissive")
        line("brow",[(.019,1.714,.116),(.045,1.722,.108),(.068,1.718,.095)],.004,dark)
        if hair!="bald":
            end={"short":1.602,"long":1.23,"ponytail":1.5}[hair]
            limb("hair-lock",[(end,.004,.006,.138,.066),(1.625,.018,.029,.107,.04),
                (1.744,.027,.043,.09,.048),(1.799,.026,.03,.048,.055)],hair_color,"silk",7,True)
        line("chest-inlay",[(.014,1.079,.107),(waist*.74,1.19,.08),(.128*width,1.327,.111),
                           (.096,1.403,.102),(.012,1.332,.151)],.009,edge)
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
        limb("hand",[(.704,.015,.019,shoulder+.146,.079),(.761,.036,.045,shoulder+.144,.071),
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
        low={"mage":.18,"knight":.62,"duelist":.49}[outfit]
        rows=[]
        for y,w,d in [(low,.276,.159),(low+.016,.288,.17),(.836,.218,.15),(.975,.193,.127),(1.056,.16,.11)]:
            rows.append([(sign*w*math.cos(a),y+(.09*math.sin(a) if y<.7 else 0),d*math.sin(a)-.009)
                         for a in [-1.42,-1.05,-.6,0,.53,.9,1.15]])
        pts=[v for row in rows for pt in row for v in pt]
        tex=[v for j in range(5) for k in range(7) for v in (k/6,j/4)]
        ids=[]
        for j in range(4):
            for k in range(6):
                a=7*j+k
                tri=[a,a+7,a+1,a+1,a+7,a+8]
                ids.extend(tri if sign>0 else tri[::-1])
        parts.append(part("panel-"+side,"Turned split panel","Garments",pts,tex,ids,cloth,armor))
        cord("binding-"+side,[row[-1] for row in rows],.008,edge)
        if cape=="cape":
            limb("mantle",[(.374,.026,.011,.197,-.28),(.547,.147,.024,.149,-.251),
                 (.98,.134,.032,.131,-.199),(1.318,.113,.04,.11,-.141),
                 (1.45,.103,.045,.103,-.075)],cloth,"silk",8,True)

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
    for p in parts:
        a=p["topologyMesh"]["positions"]
        a[1::3]=[round(v*scale,5) for v in a[1::3]]
    name=re.search(r"\b(?:named|called)\s+([\w-]{1,36})",prompt,re.I)
    return {"name":name[1] if name else (build+" "+outfit).title(),
            "ops":[{"op":"fitted","part":p} for p in parts]}
