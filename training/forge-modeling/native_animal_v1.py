"""Fitted standing mammals. Y up, Z towards the nose. Only bounded data
controls enter the builder. Each surface remains independently editable."""
import math
import re
from math import sin, cos, pi, sqrt
from swrlz_native_geometry import part

# Coat, pattern, iris, withers, length, girth, skull scale, muzzle, ear, tail length and thickness.
BREEDS={
 "wolf":("#777F89","sable","#EDAA46",1.15,1,.97,1,.30,.255,1,.145),
 "fox":("#CC5927","sable","#FFB641",.98,.96,.80,.96,.28,.305,1.16,.192),
 "dog":("#AA693A","solid","#A5612C",1.04,.96,.93,1,.255,.22,.90,.097),
 "cat":("#AF8767","striped","#A7CC59",.858,.846,.766,1,.083,.255,.986,.066),
 "lynx":("#B48C61","spotted","#EBC149",1.06,.94,.94,1.04,.14,.236,.36,.11),
 "tiger":("#CE6D29","striped","#EAB847",1.14,1.17,1.17,1.19,.18,.156,1.22,.076),
 "leopard":("#CA8F45","spotted","#B6C773",1.04,1.06,.96,1.02,.15,.148,1.33,.067),
 "lion":("#C99458","solid","#E8A955",1.18,1.14,1.12,1.18,.205,.17,1.29,.047),
 "rabbit":("#AE937B","solid","#7A4A2D",.64,.68,.81,.94,.10,.51,.22,.122),
 "bear":("#63443A","solid","#C38A53",1.18,1.18,1.42,1.27,.24,.154,.19,.088),
 "deer":("#A16B45","solid","#795028",1.40,1.07,.84,.86,.32,.265,.26,.080),
 "horse":("#75402E","solid","#875338",1.47,1.31,1.23,1.12,.46,.235,1.24,.104),
 "sheep":("#DFD2BA","wool","#B18846",.94,1.02,1.20,.86,.23,.195,.29,.084),
 "goat":("#AA8366","solid","#D0AB65",1.04,.96,.85,.84,.24,.195,.235,.068),
}
HOOF={"deer","horse","goat","sheep"}
FELINE={"lynx","cat","tiger","leopard","lion"}
ALIASES={"kitten":"cat","kitty":"cat","tabby":"cat","puppy":"dog","hound":"dog","husky":"dog",
 "retriever":"dog","german shepherd":"dog","bunny":"rabbit","hare":"rabbit",
 "stag":"deer","doe":"deer","fawn":"deer","buck":"deer","lamb":"sheep","ram":"sheep","ewe":"sheep",
 "stallion":"horse","mare":"horse","pony":"horse","lioness":"lion","vixen":"fox","arctic fox":"fox",
 "snow leopard":"leopard","polar bear":"bear","grizzly":"bear","wolf pup":"wolf"}
ANIMALS={**{k:k for k in BREEDS},**ALIASES}
NOUN=re.compile(r"\b(?:"+"|".join(sorted(ANIMALS,key=len,reverse=True))+r")\b",re.I)
TRAITS={"species":tuple(BREEDS),"pattern":("solid","sable","tuxedo","striped","spotted","dapple","roan","wool"),
 "muzzle":("long","short"),"tail":("bushy","thin","short","long","raised"),
 "ears":("long","short","floppy","upright"),"build":("lean","stocky"),"legs":("short","long"),
 "pose":("planted","stride"),"horns":("antlers","horns","none")}
VISION='For four-legged animals set subject="animal" and add animal={'+", ".join(k+":"+"/".join(v) for k,v in TRAITS.items())+'}. Omit uncertain fields. Use style.palette with #RRGGBB fur and eyes, and style.samples.fur=[image number,x,y] for a midtone on the flank.'
def observation(value):
    raw=value.get("animal")
    if not isinstance(raw,dict):return {}
    return {k:raw[k] for k,values in TRAITS.items() if raw.get(k) in values}

def generic_request(prompt):
    return bool(re.fullmatch(r"(?:@render\s*)?(?:(?:make|create|render|model|build|sculpt|me|a|an|3d|realistic|detailed|cute|please|of)\s+)*(?:animal|quadruped|mammal)(?: model)?[.!?]*",prompt.strip(),re.I))


def controls(prompt,obs=None):
    """Keep props, hybrids and part studies on the general path."""
    from native_animal_edit_v1 import _PALETTE
    text=prompt.lower().replace("-"," ").replace("grey","gray").replace(" legged"," legs").replace(" eared"," ears")
    ref=obs or {}
    opts=observation(ref)
    names=list(NOUN.finditer(text))
    if len({ANIMALS[m[0]] for m in names})>1:return
    if re.search(r"\b(?:humanoid|anthro\w*|werewolf|person|girl|woman|man|boy|warrior|knight|rider|biped\w*|logo|motif|mascot|shaped|medallion|toy|collar|leash|mask|skull|portrait|bust|head only|only the head|sword|shield|helmet|dagger|emblem|pelt|carpet|building|house|dragon|centaur|winged|wings|armor|armour|mounted|saddle|sitting|sleeping|lying down)\b",text):return
    if re.search(r"\b(?:head|paw|tail|ear|eye|leg|foot|muzzle)s? (?:of |only)|\b(?:two|pair of|several|three) (?:\w+ )?(?:"+NOUN.pattern+r")|(?:fox|wolf|cat|dog|horse) (?:head|paw|tail|ears?|face|eyes?|fur|claws?)\s*[.!]*$",text):return
    if names:key=names[0][0]
    elif ref.get("subject")=="animal" and opts.get("species"):key=opts["species"]
    else:return
    species=ANIMALS[key]
    if opts.get("species",species)!=species:opts={}
    base,pattern,eye,*_=BREEDS[species]
    palette=ref.get("style",{}).get("palette",{}) if ref.get("subject")=="animal" else {}
    if key in ("arctic fox","polar bear","snow leopard"):base="#E8E6E2"
    if key in ("polar bear","arctic fox"):pattern="solid"
    if key=="husky":pattern,eye="tuxedo","#8BD4F1"
    if key=="fawn":pattern="spotted"
    if key in ("doe","fawn","lamb","ewe"):opts["horns"]="none"
    if re.search(r"\b(?:tailless|(?:without|no) (?:a )?tail)\b",text):opts["tail"]="none"
    if species=="lion" and re.search(r"\b(?:without|no) (?:a )?mane\b",text):key="lioness"
    if key=="ram":opts["horns"]="horns"
    if key in ("hound","retriever"):opts["ears"]="floppy"
    base=palette.get("fur",base)
    eye=palette.get("eyes",eye)
    colors=dict(_PALETTE,ginger="#CE6227",charcoal="#43454F",golden="#CC913F",chestnut="#8F4733")
    dyes="|".join(sorted(colors,key=len,reverse=True))+r"|#[0-9a-f]{6}"
    def dye(token):return colors.get(token,token.upper())
    eyes=re.search(r"(?<!\w)("+dyes+r") (?:glowing )?eyes?\b|\beyes?(?: are| of| to| in)? ("+dyes+r")\b",text)
    if eyes:
        eye=dye(eyes[1] or eyes[2])
        text=text[:eyes.start()]+" "+text[eyes.end():]
    tone=re.search(r"(?<!\w)("+dyes+r")\s+(?:(?:striped|spotted|fluffy|arctic|snow|sleek|furred|timber|tabby|domestic) )*(?:fur\b|coat\b|"+NOUN.pattern+r")|\b(?:coat|fur)(?: is| of| in)? ("+dyes+r")\b",text)
    if tone:base=dye(tone[1] or tone[2])
    pattern=opts.get("pattern",pattern)
    for rule,val in [(r"stripe[ds]?|tabby","striped"),(r"spots?|spotted","spotted"),(r"roan","roan"),
                     (r"dappled?","dapple"),(r"tuxedo|black and white","tuxedo"),(r"solid|plain|no markings|all white|all black","solid")]:
        if re.search(r"\b(?:"+rule+r")\b",text):pattern=val
    if "black and white" in text:base=colors["black"]

    for control,pairs in {
        "tail":[("bushy|fluffy|full|thick","bushy"),("thin|slim","thin"),("short|stubby","short"),("long","long"),("raised|upright","raised")],
        "ears":[("long|big|tall|large","long"),("small|short","short"),("floppy|drooping","floppy"),("pointed|upright","upright")],
        "muzzle":[("long|pointed","long"),("short|stubby","short")],"legs":[("long|tall","long"),("short","short")]}.items():
        for word,setting in pairs:
            if re.search(r"\b(?:"+word+r") (?:(?:pointed|bushy|fluffy|long|thin) )?"+control.rstrip("s")+r"s?\b",text):opts[control]=setting;break
    if re.search(r"\b(lean|slender|slim|lithe|sleek)\b",text):opts["build"]="lean"
    elif re.search(r"\b(bulky|heavy|stocky|muscular|broad)\b",text):opts["build"]="stocky"
    if re.search(r"\b(walking|stride|striding|stepping|staggered)\b",text):opts["pose"]="stride"
    elif re.search(r"\b(standing|neutral|planted)\b",text):opts["pose"]="planted"
    if re.search(r"\b(without|no) (?:horns|antlers)\b",text):opts["horns"]="none"
    elif "antler" in text:opts["horns"]="antlers"
    elif "horn" in text:opts["horns"]="horns"
    match=re.search(r"\b(?:named|called)\s+([A-Za-z][A-Za-z0-9_]{1,29})\b",prompt,re.I)
    paw=re.search(r"(?<!\w)("+dyes+r") (?:paws|feet|socks|hooves)\b",text)
    return dict(opts,species=species,pattern=pattern,coat=base.upper(),eyes=eye.upper(),key=key,
                paw=dye(paw[1]) if paw else None,name=match[1] if match else key.title())

def mix(a,b,t):
    return "#"+"".join("%02X"%round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in (1,3,5))

def curve(rows,n):
    """Interpolating cubic Hermite sweep."""
    result=[]
    for i in range(len(rows)-1):
        p,a,b,q=rows[max(0,i-1)],rows[i],rows[i+1],rows[min(len(rows)-1,i+2)]
        for j in range(n):
            t=j/n
            result.append(tuple(x+(y-x)*t*t*(3-2*t)+.5*t*(1-t)*((y-w)*(1-t)-(z-x)*t)
                                for w,x,y,z in zip(p,a,b,q)))
    return result+[rows[-1]]

def sweep(rings,flip=False):
    count=len(rings[0]);h=len(rings)-1
    pos=[];uv=[];ix=[]
    for j,row in enumerate(rings):
        for i in range(count+1):
            pos.extend(row[i%count]);uv.extend((i/count,j/h))
            if j and i:
                d=j*(count+1)+i;b=d-count-1
                ix.extend((b-1,d-1,b,b,d-1,d))
    for j in (0,h):
        k=len(pos)//3
        pos.extend(sum(r[d] for r in rings[j])/count for d in range(3));uv.extend((.5,j/h))
        for i in range(count):
            a=j*(count+1)+i;ix.extend((k,a,a+1) if not j else (k,a+1,a))
    if flip:ix[1::3],ix[2::3]=ix[2::3],ix[1::3]
    return pos,uv,ix

def join(*meshes):
    a=[];b=[];c=[]
    for x,y,z in meshes:
        offset=len(a)//3
        c.extend(offset+i for i in z);a+=x;b+=y
    return a,b,c

def angles(n):return [2*pi*i/n for i in range(n)]

def oval(x,y,z,w,h,d,angle=0,n=22):
    return sweep([[(x+w*sin(a)*cos(b)*cos(angle)+d*cos(a)*sin(angle),y+h*sin(a)*sin(b),
                    z+d*cos(a)*cos(angle)-w*sin(a)*cos(b)*sin(angle)) for b in angles(n)]
                  for a in (pi*(i+.22)/12.44 for i in range(13))])


def branch(rows,n=12,steps=4):
    """Variable taper along a curved path, parallel transport of the ring seam."""
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def unit(a):return tuple(x/math.hypot(*a) for x in a)
    path=curve(rows,steps)
    rings=[];normal=None
    for i,(x,y,z,r) in enumerate(path):
        a=path[max(i-1,0)];b=path[min(i+1,len(path)-1)]
        tx,ty,tz=t=unit([b[j]-a[j] for j in range(3)])
        if normal is None:normal=(1,0,0) if abs(tx)<.85 else (0,1,0)
        q=dot(t,normal)
        u,v,w=normal=unit([a-b*q for a,b in zip(normal,t)])
        side=(w*ty-v*tz,u*tz-w*tx,v*tx-u*ty)
        rings.append([tuple(c+max(.0015,r)*(sin(k)*a+cos(k)*b) for a,b,c in zip(normal,side,(x,y,z))) for k in angles(n)])
    return sweep(rings)

def build(spec):
    sp=spec["species"];key=spec["key"];pattern=spec["pattern"];base=spec["coat"]
    _,_,_,height,length,girth,skull,snout,ear,tail,brush=BREEDS[sp]
    girth*={"lean":.86,"stocky":1.14}.get(spec.get("build"),1)
    height*={"short":.86,"long":1.16}.get(spec.get("legs"),1)
    ear*={"short":.65,"long":1.34}.get(spec.get("ears"),1)
    snout*={"short":.74,"long":1.25}.get(spec.get("muzzle"),1)
    tail*={"short":.6,"long":1.20}.get(spec.get("tail"),1)
    brush*={"thin":.6,"bushy":1.30}.get(spec.get("tail"),1)
    hoof=sp in HOOF;cat=sp in FELINE
    dark=mix(base,"#21171D",.68)
    pale=mix(base,"#FFF1D8",.72 if pattern!="solid" else .18)
    black="#211B24";ops=[]
    def add(name,role,mesh,color=base,material="matte"):
        group=f"Fauna {sp} {pattern} {role}" if role else "Animal details"
        ops.append({"op":"fitted","part":part(name,name.replace("-"," ").title(),group,*mesh,color,material)})
    # A changing spinal line, brisket, floating ribs and tucked flank. The
    # muscles above each far leg extend through the barrel rather than hanging
    # under a horizontal capsule.
    tuck=.02 if sp in ("bear","sheep","rabbit") else .105
    def barrel(z,up,down,w):
        row=[]
        for a in angles(48):
            f=(1-cos(a))*.5
            x=w*sin(a)*(1-.12*cos(a))
            y=up-f*(up+down)
            if sp=="sheep":
                x*=1+.036*cos(a*17+3*z)*sin(z*43)
                y+=.011*cos(a*20)*sin(z*46)
            row.append((girth*x,height+y*girth,z*length))
        return row
    add("body","body",sweep([barrel(*r) for r in curve([
        (-.89,-.20,.25,.045),(-.854,-.105,.374,.157),(-.75,-.046,.485,.25),
        (-.58,-.016,.572,.289),(-.39,-.036,.615-tuck*.6,.271),
        (-.22,-.058,.62-tuck,.224),(.005,-.051,.634-tuck*.55,.236),
        (.24,-.035,.65,.28),(.46,.002,.678,.291),(.59,.016,.661,.275),
        (.71,-.012,.61,.229),(.817,-.09,.52,.158),(.853,-.21,.372,.062)],4)]))
    # Fold flexor and extensor volumes into the shaft. Front knees track
    # the carpus, rear legs bend forward through the stifle and back at hock.
    for rear in (False,True):
        root="hind" if rear else "fore"
        for sign,side in ((-1,"left"),(1,"right")):
            step=(.18 if spec.get("pose")=="stride" else .023)*sign*(-1 if rear else 1)
            z0=(-.577 if rear else .537)*length
            width=(.74 if hoof else 1)*(.91 if sp=="fox" else 1)*girth**.55
            foot=(.79 if sp=="rabbit" else 1)*width
            x0=sign*.185*girth
            zfoot=z0+step+(-.088 if rear else .048)
            yfoot=.112*foot
            rows=([(0,.023,.062,.073),(.09,.008,.055,.056),(.24,-.087,.049,.061),
                   (.32,-.134,.061,.078),(.39,-.098,.067,.094),(.47,-.011,.093,.131),
                   (.57,.075,.118,.174),(.69,.034,.133,.206),(.805,-.019,.128,.195),
                   (.911,-.046,.074,.122),(.964,-.042,.018,.038)]
                  if rear else
                  [(0,.04,.069,.071),(.105,.021,.054,.067),(.224,.024,.049,.055),
                   (.305,.043,.058,.067),(.40,.015,.062,.078),(.50,-.014,.082,.095),
                   (.593,-.051,.096,.127),(.70,.012,.11,.151),(.828,.027,.116,.173),
                   (.934,-.022,.065,.119),(.973,-.062,.016,.038)])
            rings=[]
            for t,z,w,d in curve(rows,4):
                y=yfoot*.61+t*(height-yfoot*.61)
                back=step*(1-t)**1.5
                xc=x0*(1.08-.42*t**4)
                zc=z0+back+z*length-(.088 if rear else 0)*(1-t)**3
                rings.append([(xc+w*width*sin(a),y,zc+d*width*cos(a)) for a in angles(24)])
            add(root+"leg-"+side,root+"leg",sweep(rings,True))
            xfoot=x0*1.08
            if hoof:
                pieces=[]
                for dx in ((0,) if sp=="horse" else (-.052,.052)):
                    pieces.append(sweep([[(xfoot+foot*(dx+(.114 if dx==0 else .055)*w*sin(a)),h*foot,
                                    zfoot+foot*(z+.145*w*cos(a))) for a in angles(20)]
                                 for h,w,z in [(0,.89,.046),(.013,1,.046),(.069,.89,.028),(.118,.70,.002),(.148,.46,-.006)]],True))
                add(root+"paw-"+side,"",join(*pieces),spec.get("paw") or dark,"silk")
            else:
                paw=oval(xfoot,.084*foot,zfoot+.025*foot,.092*foot,.084*foot,.115*foot)
                toes=[oval(xfoot+i*.044*foot,.058*foot,zfoot+foot*(.135-.018*abs(i)),.031*foot,
                           (.057-.004*abs(i))*foot,.067*foot,i*.12,14) for i in (-1.5,-.5,.5,1.5)]
                add(root+"paw-"+side,"sock" if spec.get("paw") else "paw",join(paw,*toes),spec.get("paw") or base)


    # Lower tail carriage for hounds, trailing plume for foxes and an
    # upright counterbalance for house cats. Use height-relative drop so
    # shorter legs can't put a brush through the studio floor.
    z=-.794*length
    sy=height-.163*girth
    up=spec.get("tail")=="raised" or sp in ("cat","rabbit","goat")
    if up:
        path=[(0,0,0,.66),(.02,.05,.22,1),(.045,.30,.37,.97),(.065,.62,.39,.86),
              (.09,.855,.34,.72),(.13,.92,.24,.43),(.14,.90,.205,.10)]
    else:
        drop=min(1,max(.24,(sy-.15)/tail))
        path=[(0,0,0,.56),(.035,-.045,.157,.72),(.067,-.23,.33,.92),(.12,-.48,.53,1),
              (.20,-.63,.796,.84),(.26,-.635,.963,.51),(.289,-.57,1.1,.052)]
        if sp=="horse":path=[(0,0,0,.84),(0,-.12,.162,1.12),(.026,-.45,.23,1.17),(.06,-.74,.26,.93),(.12,-.915,.33,.03)]
        if sp=="lion":path[-2]=(.25,-.66,.99,1.92)
        path=[(x,y*drop,d,r) for x,y,d,r in path]
    if spec.get("tail")!="none":
        add("tail","tail",branch([(x*tail,sy+y*tail,z-d*tail,r*brush) for x,y,d,r in path],28,7),dark if sp=="horse" else base)
    rise={"horse":.49,"deer":.50,"goat":.29,"sheep":.20,"bear":.11,"rabbit":.22}.get(sp,.252)
    hy=height+rise;hz=.67*length+(.385 if sp in ("horse","deer") else .251)
    # Oblique neck, bridging the shoulder blades to the occipital ridge.
    back=.486*length
    mane=sp=="lion" and key!="lioness"
    ruff=[]
    for t,r,depth in curve([(0,.197,.20),(.17,.220,.242),(.34,.222,.275),(.54,.202,.250),
                         (.71,.172,.206),(.89,.167,.186),(1,.126,.126)],5):
        y=height-.37*girth+t*(rise+.355*girth)
        zc=back+t*(hz-back)-.008*sin(pi*t)
        shape=(1.18+.36*sin(pi*t) if mane else 1)*(.90 if sp=="deer" else 1)
        ruff.append([(r*shape*sqrt(girth)*sin(a),y-.060*cos(a)*sin(pi*t),
                    zc+depth*shape*cos(a)*sqrt(girth) + .047*t*(1+cos(a))) for a in angles(36)])
    add("ruff","ruff",sweep(ruff,True),dark if mane else base)
    if mane or sp=="horse":
        locks=[]
        if mane:
            for i,a in enumerate(angles(28)):
                w,h=sin(a),cos(a)
                locks.append(branch([(.19*w,hy+.17*h,hz-.10,.081),
                  (.312*w,hy+.27*h-.015,hz-.022,.099),(.365*w,hy+.30*h-.085,hz-.082,.073),
                  (.402*w,hy+.36*h-.16-.052*(i%3),hz-.14,.004)],14))
        else:
            for i in range(14):
                t=i/14;y=hy+.14-.644*t;cz=hz-.186-.493*t
                locks.append(branch([(0,y-.12,cz+.076,.098),(.062,y,cz,.072),
                                     (.21,y-.17,cz-.025,.045),(.192,y-.303,cz-.082,.004)]))
        add("mane","mane",join(*locks),mix(dark,base,.31))
    # Continuous cranial and muzzle sections. The stop in front of the eyes
    # and the width of the cheek arches change independently of muzzle length.
    face_w=skull*(.87 if hoof else 1.06 if cat else 1)
    pitch=.32 if sp=="horse" else .155 if hoof else .045
    rows=[(-.261,-.013,.045,.050),(-.211,.003,.139,.156),(-.125,.019,.202,.204),
          (-.023,.022,.228,.226),(.063,.011,.219,.21),(.117,.0,.201,.19),
          (.155,-.018,.176,.163),(.177,-.042,.146,.124),(.18+snout*.19,-.063,.127,.103),
          (.18+snout*.55,-.068,.113,.094),(.18+snout*.85,-.063,.098,.083),
          (.18+snout,-.06,.066,.055)]
    def face_point(z,y,w,h,a):
        f=max(0,(z-.096)/(.084+snout))
        j=1+.11*max(0,-cos(a))*(1 if z<.176 else .2)
        return (face_w*w*sin(a)*j,hy+skull*(y+h*cos(a))-pitch*f,hz+z*skull)
    add("face","face",sweep([[face_point(*row,a) for a in angles(48)] for row in curve(rows,5)]))
    tip=hz+skull*(.18+snout)
    ny=hy-.042*skull-pitch
    nose_color=("#96565D" if sp in ("rabbit","cat") else "#241E29")
    add("nose","",oval(0,ny,tip,(.052 if cat else .069)*face_w,(.034 if cat else .044)*skull,.039*skull),nose_color,"silk")
    add("mouth","",join(*[branch([(0,ny-.006,tip+.022,.009),(0,ny-.057,tip+.010,.008),
                     (s*.06*face_w,ny-.069,tip-.013,.009),
                     (s*.097*face_w,ny-.066+pitch*.22,tip-.255*snout*skull,.004)],10) for s in (-1,1)]),black)
    if cat or sp in ("wolf","fox","dog","rabbit"):
        add("chin","",join(*[oval(s*.069*face_w,ny-.038*skull+.2*pitch,tip-.057*skull,
                .069*face_w,.055*skull,.079*skull) for s in (-1,1)]),pale)


    for s,side in ((-1,"left"),(1,"right")):
        # Sweep an almond socket on the skull. All four layers share the
        # same surface parameterization. A slight convex rise gives a wet
        # cornea while keeping the outer canthus flush with the cheek.
        profile=curve(rows,20)
        lateral=hoof or sp=="rabbit"
        wide=1.12 if sp in ("cat","rabbit") else .93 if hoof else 1
        def cornea(u,v,layer):
            u*=wide
            v*=wide
            theta=(1.26 if lateral else .955)+.256*u-.158*v
            idx=20*((5.24 if lateral else 5.98)-.994*u-.48*v)
            k=int(idx)
            section=[x+(y-x)*(idx-k) for x,y in zip(profile[k],profile[k+1])]
            x,y,z=face_point(*section,s*theta)
            rise=(.003+.014*max(0,1-.81*u*u-.93*v*v)+layer)*skull
            return (x+s*rise*sin(theta),y+.31*rise,z+rise*cos(theta))
        def lens(ident,w,h,layer,color,material,dx=0,dy=0):
            verts=list(cornea(dx,dy,layer));uv=[.5,.5];indices=[]
            count=28
            for j in range(1,8):
                f=j/7
                for i,b in enumerate(angles(count)):
                    u,v=f*cos(b),f*sin(b)
                    if ident=="eye":v*=1-.47*u*u
                    verts.extend(cornea(u*w+dx,v*h+dy,layer))
                    uv.extend((.5+.49*u,.5+.49*v))
                    a=1+(j-1)*count+i
                    c=1+(j-1)*count+(i+1)%count
                    if j==1:indices.extend((0,a,c))
                    else:indices.extend((a-count,a,c,a-count,c,c-count))
            if s<0:indices[1::3],indices[2::3]=indices[2::3],indices[1::3]
            add(ident+"-"+side,"",(verts,uv,indices),color,material)
        lens("eye",1.06,.805,0,black,"silk")
        lens("iris",.621,.617,.0019,spec["eyes"],"silk",-.142,-.155)
        lens("pupil",.19 if sp=="cat" else .37,.492,.0036,"#110F18","gloss",-.212,-.156)
        lens("glint",.105,.125,.0054,"#FFFBEF","emissive",-.208-.14*s,.118)
        if cat or sp in ("rabbit","fox"):
            lines=[]
            for i in (-1,0,1):
                lines.append(branch([(s*.106*face_w,ny-.03+i*.012,tip-.044,.0028),
                             (s*.207*face_w,ny-.015+i*.026,tip-.028,.0022),
                             (s*.33*face_w,ny-.04+i*.052,tip-.091,.0015)],7))
            add("whiskers-"+side,"",join(*lines),mix(base,"#F9EDD5",.65))
        floppy=spec.get("ears")=="floppy" or (sp in ("goat","sheep") and spec.get("ears")!="upright")
        rounded=sp in ("tiger","bear","leopard","lion","rabbit") or floppy
        def pinna(inner):
            rings=[]
            for j in range(24):
                t=j/23;f=.15+.69*t if inner else t
                taper=sin(pi*(.15+.85*f))**.49 if rounded else (1-f)**.81*(1+.63*f)
                w=.010+.093*taper
                if sp=="rabbit":w*=.77
                if sp=="cat":w*=1.12
                d=.039*(.20+.80*taper)
                xc=s*(.124*face_w+(.11 if not floppy else .215)*sin(f*1.38))
                yc=hy+.132*skull+ear*(f if not floppy else .23*sin(f*pi)-.52*f)
                zc=hz-.043-.056*f+.022*sin(pi*f)
                if inner:
                    w*=.67*sin(.045+3.05*t)**.43
                    zc+=.89*d;d*=.23
                rings.append([(xc+w*sin(k),yc+(.035*s*sin(k) if floppy else 0),
                               zc+d*cos(k)-.24*w*sin(k)*s) for k in angles(22)])
            return sweep(rings,not floppy)
        add("ear-"+side,"ear",pinna(False))
        add("ear-inner-"+side,"",pinna(True),mix(dark,"#ECA4A2",.46),"matte")

        horn=spec.get("horns",{"deer":"antlers","goat":"horns"}.get(sp))
        if horn in ("antlers","horns"):
            def tine(*nodes):
                return branch([(s*x,hy+y,hz+z,r) for x,y,z,r in nodes],14)
            if horn=="antlers":
                pieces=[tine((.083,.15,.068,.054),(.115,.32,.069,.042),(.268,.475,.02,.033),
                        (.402,.578,-.08,.026),(.425,.768,-.17,.003)),
                    tine((.13,.34,.069,.029),(.194,.405,.17,.019),(.189,.532,.23,.003)),
                    tine((.268,.475,.02,.025),(.25,.57,.076,.018),(.231,.717,.089,.003)),
                    tine((.38,.558,-.057,.023),(.448,.636,.066,.019),(.446,.695,.149,.003))]
            elif key=="ram":
                pieces=[tine((.082,.14,.075,.075),(.207,.272,.053,.093),(.341,.175,-.09,.078),
                             (.376,.001,-.075,.068),(.337,-.046,.043,.041),(.32,.059,.118,.006))]
            else:
                pieces=[tine((.074,.14,.063,.054),(.093,.316,.036,.049),(.15,.483,-.062,.022),
                             (.185,.551,-.207,.004))]
            add("antler-"+side,"",join(*pieces),"#987451")
    return {"name":spec["name"],"ops":ops}
