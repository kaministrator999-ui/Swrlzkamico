"""Smooth character surfaces, directional locks and continuous UV albedo."""
from functools import lru_cache
import base64
import math
import re
import struct
import zlib
from math import sin, cos, pi, exp, sqrt
from swrlz_native_geometry import part, strips


def high_detail(prompt):
    return not re.search(r"(?<!not )(?<!no )(?<!avoid )\b(?:low[- ]?poly|low(?:er)?[- ](?:detail|quality|resolution)|optimized mesh|performance mode|mobile[- ]optimized|lightweight mesh|lod[ -]?[2-4])\b",prompt,re.I)


def fabric_colors(prompt,default,observed=None):
    """Allow a separate cloak and collar dye, including 'purple scarf and cape'."""
    from native_character_v1 import COLORS
    shades=dict(COLORS,burgundy="#782945",lavender="#B59BDC",plum="#672F68")
    nouns=r"(?:cloak|cape|mantle|scarf|cowl|collar|gorget)"
    pattern=(r"\b("+"|".join(shades)+r")[- ](?:silk |cloth |torn |flowing )?("
             +nouns+r")(?: (?:and|&) ("+nouns+r"))?\b")
    colors=[shades.get((observed or {}).get(k),default) for k in ("cape","scarf")]
    text=prompt.casefold()
    for match in re.finditer(pattern,text):
        if re.search(r"\b(?:not|no|without|avoid) (?:a |the )?$",text[:match.start()]):
            continue
        for item in match.groups()[1:]:
            if item:
                colors[int(item not in ("cloak","cape","mantle"))]=shades[match[1]]
    return tuple(colors)


def spline(rows,steps):
    """Cardinal curve with exact endpoints, preserving authored landmarks."""
    out=[]
    for i,(b,c) in enumerate(zip(rows,rows[1:])):
        a,d=rows[max(0,i-1)],rows[min(len(rows)-1,i+2)]
        for j in range(steps):
            t=j/steps
            out.append(tuple(y+(z-y)*t*t*(3-2*t)+.5*t*(1-t)*((z-x)*(1-t)-(w-y)*t)
                             for x,y,z,w in zip(a,b,c,d)))
    return out+[rows[-1]]


def join(pieces,key,name,group,color,material="silk"):
    xyz=[];uv=[];faces=[]
    for p in pieces:
        mesh=p["topologyMesh"]
        start=len(xyz)//3
        faces.extend(i+start for i in mesh["indices"])
        xyz.extend(mesh["positions"]);uv.extend(mesh["uvs"])
    return part(key,name,group,xyz,uv,faces,color,material)


def unit(v):
    r=math.hypot(*v)
    return tuple(x/r for x in v)


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def lock(points,phase,steps=6,n=12,depth=.44,axis=(1,0,0)):
    # The width axis is parallel transported to prevent flips on steep turns.
    path=spline(points,steps)
    length=[0.]
    for a,b in zip(path,path[1:]):
        length.append(length[-1]+math.dist(a[:3],b[:3]))
    rings=[]
    for j,p in enumerate(path):
        u=length[j]/length[-1]
        prev=path[max(0,j-1)];nxt=path[min(j+1,len(path)-1)]
        tangent=unit([nxt[k]-prev[k] for k in range(3)])
        normal=unit(cross(axis,tangent))
        axis=unit(cross(tangent,normal))
        twist=.38*sin(phase+u*4)+.34*u
        width=max(.0006,p[3])
        ring=[]
        for k in range(n):
            a=2*pi*k/n
            x=width*cos(a);z=width*depth*sin(a)*(1+.065*cos(4*a))
            ring.append(tuple(p[i]+axis[i]*(x*cos(twist)-z*sin(twist))
                              +normal[i]*(z*cos(twist)+x*sin(twist)) for i in range(3)))
        rings.append(ring)
    mesh=strips("t","t","t",rings,"#ffffff",cap=False)
    uv=mesh["topologyMesh"]["uvs"]
    for j,d in enumerate(length):
        for i in range(n+1):
            uv[2*(j*(n+1)+i)+1]=round(1-d/length[-1],5)
    return mesh


def hair_mesh(parts,hair,color,edge):
    # The pole is the tie point, so every longitudinal highlight runs from
    # the forehead or nape toward the gathering point above the occiput.
    n=112
    rings=[]
    for j in range(33):
        t=j/32
        ring=[]
        for i in range(n):
            a=i*2*pi/n
            limit=1.57+.1*cos(a)+.05*cos(2*a)+.024*sin(5*a)
            if hair=="ponytail":
                limit+=.32*sin(a)**4+.17*max(0,cos(a))**4
            theta=limit*(1-t)+.022*t
            phi=a+.14*t+.055*sin(pi*t)*sin(3*a)
            r=sin(theta)
            y=cos(theta)*.77-r*cos(phi)*.638
            z=-cos(theta)*.638-r*cos(phi)*.77
            ridge=(.004*cos(16*a+.35*sin(7*t))+.0017*cos(32*a))*(1-t)**.42
            tuck=max(0,-y-.53)**2 if hair=="ponytail" else 0
            temple=.026*exp(-((y+.15)/.32)**2-(z/.27)**2)
            ring.append(((.115+ridge-.09*tuck-temple)*r*sin(phi),1.684+(.153+ridge)*y,-.004+(.134+ridge)*z+.13*tuck))
        rings.append(ring)
    crown=strips("hair-crown","Gathered crown","Hair",rings,color,"silk",cap=False)
    m=crown["topologyMesh"];pole=len(m["positions"])//3
    m["positions"].extend([0,1.802,-.09]);m["uvs"].extend([.5,1])
    for i in range(pole-n-1,pole-1):m["indices"].extend([pole,i+1,i])
    parts.append(crown)
    for s,side in ((-1,"left"),(1,"right")):
        def strand(nodes,index,**kw):
            return lock([(s*x,y,z,w) for x,y,z,w in nodes],index,**kw)
        # Different parting lengths on each side. A few tiny flyaways break
        # the edge silhouette instead of painting lines across the forehead.
        fringe=[]
        for i in range(4):
            q=i/3
            start=.014 if s<0 else -.023
            fringe.append(strand([(start+.012*q,1.797,.034,.006),
                (start+.024+.021*q,1.785+.015*q,.083,.024-.009*q),
                (.056+.016*q,1.749+.023*q,.115-.02*q,.029-.014*q),
                (.088+.009*q,1.696+.03*q+(.02 if s<0 else 0),.093-.011*q,.018-.006*q),
                (.109+.021*q,1.649+.047*q+(.023 if s<0 else 0)+.012*sin(i*3.9),.046-.021*q,.0008)],s+i*.7,axis=(.8,.6,0)))
        if hair=="ponytail" and s>0:
            # A longer asymmetric forelock breaks the centre part.
            for i in range(3):
                q=i/2
                fringe.append(strand([(-.024,1.798,.045,.006),
                    (-.013+.018*q,1.799,.096,.015),
                    (.011+.02*q,1.77,.125,.023-.006*q),
                    (.037+.022*q,1.723+.014*q,.134-.012*q,.021-.005*q),
                    (.069+.015*q,1.681+.017*q,.115,.013),
                    (.093+.013*q,1.642+.03*q,.089,.007),
                    (.099+.018*q,1.604+.046*q,.062,.0007)],i+.4,axis=(.85,.5,0)))
        if hair=="ponytail" and s<0:
            # Three interleaved plaits follow the temple toward the tie.
            for i in range(3):
                plait=[]
                for j in range(26):
                    t=j/25
                    a=2*pi*(3*t+i/3)
                    plait.append((.074+.034*sin(t*pi)+.004*cos(a),
                                  1.737+.044*t+.006*sin(a),
                                  .094-.182*t,.0055))
                fringe.append(strand(plait,i,steps=2,n=8,depth=.85,axis=(0,1,0)))
        parts.append(join(fringe,"hair-fringe-"+side,"Swept fringe","Hair",color))
        locks=[]
        if hair=="ponytail":
            locks.append(strand([(.066,1.769,.066,.005),(.085,1.73,.095,.011),
                      (.09,1.676,.081,.009),(.081,1.617,.069,.006),
                      (.086,1.561,.058,.0035),(.102,1.518,.047,.0006)],2.1))
        for i in range((0 if s<0 else 2) if hair=="ponytail" else 5):
            q=i/4
            end=1.552+.066*q+.019*sin(i*2.3) if hair!="long" else 1.27+.24*q
            if hair=="short":end+=.038
            locks.append(strand([(.053,1.787,.017,.004),(.088,1.755,.058-.05*q,.017),
               (.102+.012*q,1.707,.056-.065*q,.021-.008*q),
               (.098+.02*q,1.652+.025*q,.062-.078*q,.014),
               (.093+.032*q,end+.028,.051-.086*q,.008),
               (.105+.026*q+.011*sin(i*4),end,.039-.11*q,.0008)],i,axis=(.3,0,1)))
        parts.append(join(locks,"hair-lock-"+side,"Temple layers","Hair",color))
    if hair=="ponytail":
        tail=[]
        # Sweep the whole bundle around the turn. A world-Z offset would
        # switch the inside and outside strands at the apex of the arc.
        # Each section stores centre, radial spread, tangent angle and width.
        for i in range(16):
            phase=i*2*pi/16
            q=.5+.5*sin(i*2.4)
            end=1.28+.156*q+.055*sin(phase)
            fan=.035*cos(phase*3)
            guide=[
                (0,1.788,-.083,.011,.74,.013),
                (0,1.826,-.116,.020,.8,.016),
                (.002,1.865,-.166,.038,1.12,.021),
                (.009,1.882,-.222,.049,1.64,.024),
                (.022,1.862,-.282,.054,2.21,.025),
                (.039,1.809,-.318,.066,2.80,.028),
                (.066,1.727,-.329,.075,3.16,.032),
                (.092,1.625,-.309,.081,3.46,.034),
                (.108,end+.081,-.262,.091,3.51,.024),
                (.133+fan,end+.013,-.232,.112,3.98,.010),
                (.162+fan,end,-.222+.023*sin(i),.131,4.45,.0007)]
            path=[]
            for j,(x,y,z,r,angle,w) in enumerate(guide):
                a=phase+.21*sin(.54*j)+.13*j/10
                off=r*sin(a)
                path.append((x+r*cos(a),y+off*sin(angle),z+off*cos(angle),w))
            # The flat side is tangent to the bundle, so the broad surfaces
            # overlap while their tapered tips can separate naturally.
            tail.append(lock(path,phase,steps=5,depth=.60,
                             axis=(-sin(phase),.68*cos(phase),.73*cos(phase))))
        for i in range(4):
            s=1 if i%2 else -1
            tail.append(lock([(0,1.824,-.12,.003),(.027*s,1.886,-.174,.007),
                              (.051*s,1.906,-.249,.01),(.078*s,1.843,-.325,.009),
                              (.089*s+.036,1.757,-.346,.007),
                              (.126*s+.064,1.668+.029*i,-.302,.0007)],i))
        parts.append(join(tail,"hair-ponytail","Cascading ponytail","Hair",color))
        rows=[]
        for t,r in [(-.022,.052),(-.019,.056),(-.015,.056),(-.012,.05),(.012,.05),(.015,.056),(.019,.056),(.022,.052)]:
            rows.append([(.78*r*cos(a),1.823+.73*t+.51*r*sin(a),-.113-.683*t+.55*r*sin(a))
                         for a in [k*pi/20 for k in range(40)]])
        parts.append(strips("hair-clasp","Rolled clasp","Details",rows,edge,"metal",cap=False))
    else:
        layers=[]
        for i in range(13):
            q=(i-6)/6
            end=(1.146+.14*q*q if hair=="long" else 1.564+.048*q*q)+.022*sin(i*2)
            layers.append(lock([(.033*q,1.813,-.056,.009),(.088*q,1.739,-.123+.054*q*q,.029),
              (.112*q,1.657,-.137+.071*q*q,.031),
              (.126*q,end+.048,-.151+.064*q*q,.021),
              (.151*q,end,-.176+.072*q*q,.0008)],i))
        parts.append(join(layers,"hair-fall","Layered back","Hair",color))


@lru_cache(maxsize=16)
def strand_png(base,tip,crown):
    # RGB, sub-filtered along each row. Highlights follow length UVs with
    # fine longitudinal striation and broad, soft specular-like bands.
    w,h=192,384
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)
    raw=bytearray()
    for j in range(h):
        t=j/(h-1)
        blend=0 if crown else t*t*(3-2*t)
        tone=[x*(1-blend)+y*blend for x,y in zip(base,tip)]
        shine=.17*exp(-((t-.32)/.155)**2)+.095*exp(-((t-.72)/.125)**2)
        raw.append(1);prev=[0,0,0]
        for i in range(w):
            u=2*pi*i/w
            phase=u+.021*sin(5*t+u*2)
            grain=.074*cos(phase*8)+.034*cos(phase*27)+.025*sin(phase*43)
            f=.77+.112*sin(pi*t)+shine+.07*cos(2*u)+grain
            for k,v in enumerate(tone):
                value=min(255,max(0,round(v*f+shine*28)))
                raw.append((value-prev[k])%256);prev[k]=value
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
    png+=chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b"")
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),
            "uvPaintSourceW":w,"uvPaintSourceH":h,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


@lru_cache(maxsize=8)
def skin_png(c,legacy=False,mark="none"):
    # Soft albedo fields in face UV space. Keep cast shadows in the renderer.
    w,h=512,256 if legacy else 384
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)
    raw=bytearray()
    for j in range(h):
        y=1.823-.278*j/(h-1)
        raw.append(1);prev=[0,0,0]
        for i in range(w):
            x=abs((i+.5)/w-.5)
            def g(cx,cy,sx,sy):
                return exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
            if legacy:
                # Match existing maps byte-for-byte for ownership checks.
                warm=.22*g(.099,1.657,.049,.014)+.115*g(.008,1.649,.026,.012)
                shadow=.62*g(.079,1.694,.051,.013)+.34*g(.09,1.681,.047,.008)
                f=1.02-.12*min(1,x*2)-.11*max(0,(1.575-y)*30)
                f+=.09*g(.005,1.674,.013,.034)-.08*g(.032,1.661,.012,.018)
                f-=.26*g(.021,1.644,.007,.0024)+.12*g(.003,1.602,.041,.004)
                tint=(203,68,76)
            else:
                # Feather a broad veil under a lifted cheek flush. Derive
                # rose tones from the complexion to preserve the skin value.
                lift=1.651+.118*(x-.094)
                warm=(.126*g(.102,lift,.067,.026)+.155*g(.099,lift,.046,.016)
                      +.042*g(0,1.653,.049,.013)+.036*g(.047,1.619,.03,.019))
                tint=(min(255,c[0]*1.09),c[1]*.56,c[2]*.75)
                shadow=.57*g(.079,1.694,.052,.013)+.26*g(.09,1.681,.048,.009)
                f=1.012-.095*min(1,2*x)-.085*max(0,(1.575-y)*30)
                f+=.048*g(0,1.674,.017,.035)-.044*g(.032,1.661,.015,.019)
                f+=.021*g(.102,lift+.012,.049,.009)+.027*g(0,1.577,.04,.012)
                f-=.24*g(.021,1.644,.007,.0024)+.09*g(0,1.6,.04,.005)
            # One cheek only. Place the mark below the lateral eyelid and
            # feather its boundary at the native resolution of the face.
            ink=0.
            if mark!="none" and i<w//2 and .063<x<.161 and 1.625<y<1.678:
                dx=x-.111-.45*(y-1.662)
                if mark=="star":
                    dy=(y-1.662)/(.014 if y>=1.662 else .024)
                    d=sqrt(abs(dx)/.029)+sqrt(abs(dy))
                    ink=.86*min(1.,max(0.,(1.13-d)*7))
                elif mark=="slash":
                    t=(y-1.634)/.042
                    ink=.80*min(1.,max(0.,(.006*sin(pi*t)-abs(dx-.007*(t-.5)))*600))
            for k,v in enumerate(c):
                value=round(v*f*(1-warm-shadow)+warm*tint[k]+shadow*(53,21,64)[k])
                if ink:value=round(value*(1-ink)+(70,32,88)[k]*ink)
                value=max(0,min(255,value))
                raw.append((value-prev[k])%256);prev[k]=value
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
    png+=chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b"")
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),
            "uvPaintSourceW":w,"uvPaintSourceH":h,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


# The stored dimensions also identify older, reproducible versions of a map.
# These unpatterned HD surfaces use UV landmarks alone so resizing or bending
# the mesh cannot invalidate a later check for ownership of its paint.
SKIN_SIZE=128
COSTUME_SIZE=96


def fine_paint(p):
    key=p["id"].split("-")[0]
    group=p.get("group")
    if isinstance(group,str) and group.startswith("Fine Reference "):
        return _reference_paint(p,group[15:])
    if group=="Fine Anatomy" and key in ("neck","arm"):
        finish="skin"
    elif group=="Fine Costume" and key in (
            "torso","waist","panel","mantle","gorget","pauldron","bracer","greave"):
        finish=p["material"]
        if finish not in ("metal","silk","matte"):
            return None
    else:
        return None
    size=SKIN_SIZE if finish=="skin" else COSTUME_SIZE
    if p.get("uvPaintSourceH",size)!=size:
        return None
    rgb=bytes.fromhex(p["color"][1:])
    # Upper half of the palette carries a little warmth in a crease or
    # a lighter exposed fiber / worn edge. Preserve the requested base hue.
    accent={"skin":(1,-7,-5),"metal":(21,22,24),"silk":(8,7,9),"matte":(10,7,6)}[finish]
    levels=128 if finish=="skin" else 32
    colors=bytes(max(0,min(255,round(c*(.68+.64*(i%levels)/levels)+a*(i//levels))))
                 for i in range(2*levels) for c,a in zip(rgb,accent))
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    header=struct.pack(">IIBBBBB",size,size,8,3,0,0,0)
    png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"PLTE",colors)
         +chunk(b"IDAT",_surface_indices(key,finish,size,levels))+chunk(b"IEND",b""))
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),
            "uvPaintSourceW":size,"uvPaintSourceH":size,
            "uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


@lru_cache(maxsize=32)
def _surface_indices(key,finish,size,levels):
    """One compact periodic field per shape and finish, shared across colors and sides."""
    def bell(x,w):
        return exp(-(x/w)**2)
    n=size
    repeat={"pauldron":2,"torso":3,"bracer":1,"greave":1,"waist":3}.get(key,2)
    raw=bytearray()
    for j in range(n):
        v=1-j/(n-1)
        raw.append(0)
        for i in range(n):
            u=i/(n-1)
            a=math.tau*u
            accent=False
            if key=="neck":
                # Same angular cut as the face. Match skin_png at the
                # mandible's rest UV (y=1.549) around the whole perimeter.
                x=abs(u-.5)
                f=1.012-.19*x-.085*(1.575-1.549)*30
                tendon=bell(math.tau*x-.55-1.42*v,.30)
                f+=sin(pi*v)*(.035+.034*tendon)-.066*(1-v)**5
            elif key=="arm":
                # Angle and flexion stations correspond to the arm sweep.
                # Keep the impression of the fold small and warm.
                front=max(0,sin(a))
                back=max(0,-sin(a))
                bend=bell(v-.4,.064)
                fold=bell(v-.4,.019)*front**3
                f=.957+.049*front**2*bell(v-.62,.16)+.02*back**2*bell(v-.65,.16)
                f-=.056*bend+.06*fold+.046*back**3*bell(v-.36,.07)+.088*(2*v-1)**6
                accent=fold>.26 or bend*back>.68
            else:
                # Ring U wraps except for the open panel, where the two
                # longitudinal borders are actual hems. V follows the sweeps.
                edge=min(v,1-v,u,1-u) if key=="panel" else min(v,1-v)
                f=.92+.048*sin(a)-.06*(1-v)**3
                if finish=="metal":
                    flow=v+.036*cos(repeat*a)+.018*cos(2*repeat*a)
                    f+=.055*cos(4*a)+.07*bell(flow-.72,.083)+.018*cos(173*flow)
                    f+=.19*bell(edge,.025)-.074*bell(edge-.048,.012)
                    accent=edge<.012
                elif finish=="silk":
                    # The cowl wraps across the neck. A cape hangs lengthwise.
                    fold=13*v+.5*sin(2*a) if key=="gorget" else 6*a+sin(4*v+.3*cos(a))
                    f+=.074*cos(fold)+.024*cos(33*a)*cos(183*v)
                    f+=.09*bell(edge,.016)-.083*bell(edge-.03,.013)
                    accent=edge<.009
                else:
                    grain=sin(19*a+2*sin(91*v))*cos(107*v+3*cos(11*a))
                    f+=.032*grain+.033*cos(repeat*a)-.084*bell(edge-.044,.012)
                    accent=edge<.013
            raw.append(min(levels-1,max(0,round((f-.68)*levels/.64)))+levels*accent)
    return zlib.compress(raw,6)


def finish_silhouette(parts,width,edge,cloth,gear):
    # Keep the hollow surfaces separate at the glove and armor joints.
    for sign,side in [(-1,"left"),(1,"right")]:
        x=.202*width
        digits=[];metal=[];layers=[]
        for i in range(4):
            z=.044+i*.019
            curl=.033 if gear!="none" and sign==1 else .008
            y=.68+(.014,.003,0,.006)[i]
            digits.append(lock([(sign*(x+.147),.761,z,.011),
                                (sign*(x+.151),.729,z+.006,.01),
                                (sign*(x+.149-curl*.3),y+.015,z+.008,.009),
                                (sign*(x+.145-curl),y,z+.011,.007),
                                (sign*(x+.144-curl),y-.005,z+.011,.001)],0,3,10,.91))
        digits.append(lock([(sign*(x+.127),.794,.079,.014),(sign*(x+.121),.771,.111,.013),
                            (sign*(x+.124),.744,.123,.011),(sign*(x+.128),.738,.123,.002)],0,4,10,.92))
        parts.append(join(digits,"fingers-"+side,"Articulated glove tips","Hand","#241F32","matte"))
        def seam(points,r=.004):
            metal.append(lock([(sign*a,b,c,r) for a,b,c in points],.25,4,9,.95,axis=(0,0,1)))
        for j in range(2):
            # Curved, overlapping open pauldrons with rolled lower rims.
            rings=[]
            for k in range(8):
                t=k/7
                ring=[]
                for i in range(32):
                    a=2*pi*i/32
                    r=(.102-.009*j)*(1-.18*t*t)
                    ring.append((sign*(x+.016-.009*j+r*cos(a)),
                                 1.39+j*.044+.057*t-.028*cos(a)*(1-t)+.006*sin(3*a),
                                 r*1.14*sin(a)))
                rings.append(ring if sign==1 else ring[::-1])
            layers.append(strips("plate","plate","plate",rings,cloth,"metal",False))
            metal.append(lock([(*p,.0036) for p in rings[0]+rings[0][:1]],0,1,8,.94,axis=(0,1,0)))
        parts.append(join(layers,"lames-"+side,"Layered shoulder guard","Armor",cloth,"metal"))
        seam([(x+.136,.829,.095),(x+.17,.9,.082),(x+.154,1,.048),(x+.097,1.075,.052)])
        seam([(x+.136,.829,.095),(x+.092,.914,.075),(x+.059,1,.047),(x+.097,1.075,.052)])
        seam([(.07,.572,.081),(.111,.495,.086),(.165,.572,.081),(.111,.64,.093),(.07,.572,.081)],.005)
        seam([(.111,.495,.086),(.117,.358,.047),(.121,.215,.044),(.121,.118,.079)],.003)
        seam([(.061,.025,.041),(.083,.025,.14),(.121,.025,.168),(.16,.025,.14),(.18,.025,.041)])
        parts.append(join(metal,"piping-"+side,"Filigree and edging","Details",edge,"metal"))


def auricle(b,t):
    """Local coordinates run from tragus to rear rim and lobe to apex."""
    r=math.hypot(b,t)
    def g(u,v,w,h):
        return exp(-((b-u)/w)**2-((t-v)/h)**2)
    rim=exp(-((r-.835)/.119)**2)*(.38+.62*min(1,max(0,(t+.81)*2.4)))
    bowl=g(-.14,-.09,.37,.34)
    canal=g(-.27,-.115,.18,.145)
    # The antihelix curves around the bowl and forks above it.
    fold=g(.345-.95*(t+.02)**2,-.065,.136,.47)
    fork=g(.29-.94*(t-.16),.32,.129,.212)+g(.30,.36,.12,.187)
    tragus=g(-.545,-.15,.154,.181)+.65*g(-.055,-.487,.22,.12)
    lobe=g(-.07,-.72,.51,.29)
    lip=g(-.46+.87*(t-.25),.238,.31,.089)
    bumps=.009*rim+.0055*fold+.004*fork+.0075*tragus+.005*lobe+.004*lip
    height=bumps-.003*bowl-.0015*canal-.003*r**9
    shade=.96+.095*rim+.063*fold+.047*fork+.05*tragus+.05*lobe-.14*bowl-.29*canal
    return height,shade,.068+.16*bowl+.074*lobe


def ear_shell(sign,side,skin,boundary,skull_x):
    # Match every boundary vertex with a radial sample. Roll the rear
    # cartilage inward while the front fans smoothly into the temple.
    n=len(boundary)
    xyz=[];uv=[];indices=[]
    def vertex(x,y,z,u,v):
        xyz.extend((sign*x,y,z))
        uv.extend((.5+u,.5+v))
    def point(b,t):
        h=auricle(b,t)[0]
        return (.106+.005*t+.009*b*(1+.2*t)+h+.005*exp(-3*(b*b+t*t)),
                1.662+.034*t,-.003-.009*t-.020*b*(1+.18*t)+.61*h)
    vertex(*point(0,0),0,0)
    for j in range(1,40):
        for i,(X,Y,Z) in enumerate(boundary):
            a=math.atan2((Y-1.662)/.034,(-Z-.003-.265*(Y-1.662))/.020)
            b,t=cos(a),sin(a)
            if j<=28:
                r=j/28
                x,y,z=point(r*b,r*t)
                radius=.44*r
            else:
                x,y,z=point(b,t)
                u=(j-28)/11
                dist=math.hypot(Y-y,Z-z)
                blend=min(1,u*dist/.014)
                f=blend*blend*(3-2*blend)
                y+=(Y-y)*u
                z+=(Z-z)*u
                x+=(skull_x(y,z)-x)*f
                if j==39:x,y,z=X,Y,Z
                radius=.44+.055*blend
            vertex(x,y,z,radius*b,radius*t)
            u=1+(j-1)*n+i;v=1+(j-1)*n+(i+1)%n
            indices.extend([0,u,v] if j==1 else [u-n,u,v,v,v-n,u-n])
    if sign<0:indices.reverse()
    return part("ear-"+side,"Fitted ear "+side,"Anatomy",xyz,uv,indices,skin)


@lru_cache(maxsize=8)
def ear_png(c):
    w,h=160,224
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)
    raw=bytearray()
    for j in range(h):
        raw.append(1);prev=[0,0,0]
        for i in range(w):
            b=((i+.5)/w-.5)/.44;t=(.5-(j+.5)/h)/.44
            _,f,warm=auricle(b,t)
            blend=min(1,max(0,(math.hypot(b,t)-1)*10))
            f+=(.952-f)*blend
            warm*=1-blend
            for k,v in enumerate(c):
                value=min(255,round(v*f*(1+warm*(.09,-.46,-.36)[k])))
                raw.append((value-prev[k])%256);prev[k]=value
    png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
    png+=chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b"")
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),
            "uvPaintSourceW":w,"uvPaintSourceH":h,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


# A reference recipe survives export as a native group, just as "Fine Strands"
# carries the hair gradient. Every paint operation depends on the group, part id,
# color and material only. Retouching the mesh cannot break UV paint ownership.
_PLATE_KEYS={"pauldron","lames","greave","bracer","torso","waist","hip","mask"}
_FABRIC_KEYS={"panel","mantle","tabard"}
_HIDE_KEYS={"boot","thigh","hand","fingers"}


_MOTIFS=("celestial","heraldic","geometric","floral","plain")
_FINISHES=("polished","brushed","weathered","matte")
_RELIEF=("none","fine","bold")
# A short, self-contained version tag keeps both dyes and the measured
# gradient in the editor's 64-character group, including the prefix.
_LAYER_FINISH={"P":"polished","B":"brushed","W":"weathered","M":"matte"}
_LAYER_RELIEF={"n":"none","f":"fine","b":"bold"}
_LAYER_PLATES={"torso","waist","cap","bracer","greave","hip","knee"}



def _cut(ident,material):
    """UV cuts of the generated mesh. Never infer these from the part's tint."""
    key=ident.split("-")[0]
    if ident.startswith("pauldron-trim-") or ident in ("gorget-binding","hair-clasp"):
        return "trim"
    if ident=="gorget-rim":return "collar"
    if key=="boot" and material=="metal":return "boot"
    if key in ("cuff","belt"):return "band"
    if key in ("piping","chest","binding","heraldry"):return "trim"
    if key in _HIDE_KEYS:return "hide"
    if key in ("hip","knee"):return key
    if key in ("pauldron","lames"):return "cap"
    if key in _PLATE_KEYS|_FABRIC_KEYS:return key
    return None


def _tonal_code(part,kind,tones):
    """Encode bounded relative shadow / light colors, never a baked-in dye."""
    if not isinstance(tones,dict):return ""
    key=part["id"].split("-")[0]
    if kind=="trim":key="trim"
    fallback={"band":"trim","trim":"trim","collar":"scarf","mantle":"cape",
              "tabard":"panel","panel":"panel","hide":"leather"}.get(kind,"armor")
    role={"torso":"chest","cap":"shoulder","knee":"greave","mantle":"cape",
          "collar":"scarf","tabard":"panel"}.get(kind,key)
    if key=="thigh":role="underlayer"
    if key=="belt" and part["material"]!="metal":fallback="leather"
    pair=tones.get(role,tones.get(fallback))
    if not isinstance(pair,(tuple,list)) or len(pair)!=2:return ""
    if not all(isinstance(c,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in pair):return ""
    base=bytes.fromhex(part["color"][1:])
    low,high=(bytes.fromhex(tone[1:]) for tone in pair)
    # A chosen dye can lie outside both observed shades. Recenter those
    # channels so highlights and shadows don't both brighten the new dye.
    center=[b if min(lo,hi)<=b<=max(lo,hi) else (lo+hi)*.5
            for b,lo,hi in zip(base,low,high)]
    # Six nibbles. Clip outliers from glints, occlusion or an adjacent region.
    return " "+"".join(format(min(15,max(0,8+round(15*(x-b)/(b+24)))),"x")
                       for tone in (low,high) for x,b in zip(tone,center))


def _sleeve_uv(mesh):
    """Space the turns of the wrap by arm travel, including the elbow bend."""
    from native_limb_v1 import _rings
    distance=0.
    stations=[]
    for start,row in _rings(mesh):
        # Drop the duplicate U seam when measuring the center of each ring.
        count=len(row)//3
        center=tuple(sum(row[k:-3:3])/(count-1) for k in range(3))
        if stations:distance+=math.dist(center,previous)
        stations.append((start//3,count,distance))
        previous=center
    if not distance:return
    for first,count,d in stations:
        mesh["uvs"][2*first+1:2*(first+count):2]=[round(d/distance,6)]*count


@lru_cache(maxsize=24)
def _sleeve_map(rgb,mail,left):
    """Tiled linked rings or a spiral textile edge, on the fitted arm itself."""
    w,h=145,216
    # The same sampled dye can sit in a recess or along a worn ring lip.
    palette=[tuple(c*(.24+i*.022)+max(0,i-31)*(.96 if mail else .25) for c in rgb)
             for i in range(64)]
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        v=1-(j+.5)/h
        for i in range(w):
            # The left limb has the same angular UV cut but faces the other way.
            column=(w-1)//2-i if left else i
            u=(column%(w-1))/(w-1)
            if mail:
                # Alternating rows interlock. Resolve the nearer link over the
                # return arc before shading the rolled edge of each ring.
                y=v*25
                shade=3
                for level in (int(y),int(y)+1):
                    dy=(y-level)/.70
                    dx=((u*12+.5*(level%2))%1-.5)/.465
                    rim=math.hypot(dx,dy)
                    if .55<rim<1.15:
                        crest=1-abs((rim-.85)/.30)
                        shade=11+crest*(31+14*dy-5*dx)
                shade+=2*sin(math.tau*(u*3+v*2))
            else:
                angle=math.tau*u
                turn=(10*v+u+.085*cos(3*angle))%1
                overlap=exp(-((turn-.10)/.08)**2)
                stitch=.105<turn<.155 and (u*33)%1<.61
                fibers=cos(49*angle)*cos(v*304)
                shade=34+3*sin(math.tau*turn)+2*fibers-17*overlap+11*stitch
                shade+=7*exp(-((turn-.89)/.07)**2)
            raw.append(max(0,min(63,round(shade))))
    return _indexed_texture(w,h,palette,raw)


def reference_finishes(parts,style,edge):
    """Assign new surfaces only when the character builder has reference data."""
    if not style:return
    motif=style.get("motif","plain")
    if motif not in _MOTIFS:motif="plain"
    finish=style.get("finish")
    if finish not in _FINISHES:finish="brushed"
    relief=style.get("relief")
    if relief not in _RELIEF:relief="fine"
    mark=style.get("eye_mark","none")
    if not isinstance(edge,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",edge):return
    accent=edge.upper()
    for p in parts:
        ident=p["id"];key=ident.split("-")[0]
        if ident in ("arm-left","arm-right") and style.get("armor")=="plate" and style.get("sleeves") in ("mail","wrapped"):
            # Sleeves share the existing articulated surface, leaving no
            # duplicate skin shell to protrude at the bracer or upper cuff.
            mail=style["sleeves"]=="mail"
            recipe="Sleeve "+style["sleeves"]
            p["material"]="metal" if mail else "matte"
            dye=style.get("palette",{}).get("underlayer")
            p["color"]=dye if isinstance(dye,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",dye) else ("#555662" if mail else "#382D36")
            _sleeve_uv(p["topologyMesh"])
        elif ident=="face" and mark in ("slash","star"):
            recipe="Skin "+mark
        elif key=="eye":
            recipe="Iris"
            p["material"]="silk"  # Moderate response at the shallow corneal arc.
        elif key=="hair" and p["group"].startswith("Fine Strands "):
            recipe="Locks "+p["group"].split()[-1]
        elif ident=="gorget-fur":
            recipe="Tufts"
            p["material"]="matte"
        elif ident=="heart-gem":
            recipe="Jewel"
        elif (kind:=_cut(ident,p["material"])):
            # Persist the exact recipe to reproduce paint after a scoped edit.
            # Keep original heraldic recipes byte-stable for scoped dye edits.
            pattern="heraldic2" if (kind in _FABRIC_KEYS and motif=="heraldic"
                                    and relief!="none") else motif
            palette=style.get("palette")
            slot="inset" if kind in _LAYER_PLATES and p["material"]=="metal" else (
                "underlayer" if kind in _FABRIC_KEYS else None)
            secondary=palette.get(slot) if slot and isinstance(palette,dict) else None
            # Keep the version in the finish token. Existing maps and other
            # slots keep their original UVs, dimensions and ownership recipe.
            chest=ident=="torso-cuirass" and p["material"]=="metal"
            version=("2C" if any(t["id"]=="abdomen" for t in parts) else "2") if chest else ""
            if isinstance(secondary,str) and re.fullmatch(r"#[a-fA-F0-9]{6}",secondary):
                code=finish[0].upper()+relief[0]+version
                recipe=f"Layer {pattern} {code} {accent} {secondary.upper()}"
            else:
                recipe=f"Surface {pattern} {finish}{version} {relief} {accent}"
            recipe+=_tonal_code(p,kind,style.get("tones"))
        else:
            continue
        p["group"]="Fine Reference "+recipe


def _reference_paint(p,recipe):
    ident=p["id"];color=p["color"]
    # Imported files may have edited group names. Only reconstruct recognized
    # recipes so the existing custom-paint comparison remains authoritative.
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}",color):return None
    rgb=tuple(bytes.fromhex(color[1:]))
    if ident in ("arm-left","arm-right") and recipe in ("Sleeve mail","Sleeve wrapped"):
        return _sleeve_map(rgb,recipe=="Sleeve mail",ident=="arm-left").copy()
    if ident=="face" and recipe in ("Skin star","Skin slash"):
        return skin_png(rgb,mark=recipe.split()[-1]).copy()
    if ident in ("eye-left","eye-right") and recipe=="Iris":
        return _iris(rgb,ident=="eye-left").copy()
    if ident.startswith("hair-") and re.fullmatch(r"Locks (?:light|#[a-fA-F0-9]{6})",recipe):
        end=recipe[6:]
        tip=tuple(bytes.fromhex(end[1:])) if end!="light" else tuple(.70*c+.30*t for c,t in zip(rgb,(255,230,248)))
        return _fibers(rgb,tip,"crown" if ident=="hair-crown" else "strand").copy()
    if recipe=="Fur" and ident=="gorget-fur":
        return _fibers(rgb,tuple(.61*c+.39*244 for c in rgb),"fur").copy()
    if recipe=="Tufts" and ident=="gorget-fur":
        return _tufts(rgb).copy()
    if recipe=="Jewel" and ident=="heart-gem":
        return _jewel(rgb).copy()
    if recipe.startswith(("Surface ","Layer ")):
        fields=recipe.split()
        kind=_cut(ident,p["material"])
        if len(fields) not in (5,6) or not kind:return None
        inset=()
        chest=fields[2].endswith(("2","2C"))
        if chest:
            if ident!="torso-cuirass":return None
            if fields[2].endswith("C"):
                kind="crop"
                fields[2]=fields[2][:-2]
            else:fields[2]=fields[2][:-1]
        if fields[0]=="Layer":
            _,motif,code,tone,secondary=fields[:5]
            if kind not in _LAYER_PLATES|_FABRIC_KEYS and kind!="crop":return None
            if not chest and kind=="torso" and code.endswith("C"):
                kind,code="crop",code[:-1]
            if len(code)!=2:return None
            finish=_LAYER_FINISH.get(code[0])
            relief=_LAYER_RELIEF.get(code[1])
            if not re.fullmatch(r"#[a-fA-F0-9]{6}",secondary):return None
            inset=tuple(bytes.fromhex(secondary[1:]))
        else:
            _,motif,finish,relief,tone=fields[:5]
        gradient=fields[5] if len(fields)==6 else ""
        if motif not in _MOTIFS and not (motif=="heraldic2" and kind in _FABRIC_KEYS):return None
        if finish not in _FINISHES or relief not in _RELIEF:return None
        if not re.fullmatch(r"#[a-fA-F0-9]{6}",tone):return None
        if gradient and not re.fullmatch(r"[a-f0-9]{6}",gradient):return None
        edge=tuple(bytes.fromhex(tone[1:]))
        return _surface_map(kind,rgb,edge,motif,finish,relief,p["material"],gradient,inset,chest).copy()
    # Historical maps retain their exact recipe for paint ownership checks.
    key=ident.split("-")[0]
    if recipe=="Leather" and key in _HIDE_KEYS:
        return _brocade("hide",rgb,rgb,"plain",p["material"]).copy()
    if re.fullmatch(r"Costume (?:celestial|heraldic|plain) #[a-fA-F0-9]{6}",recipe):
        _,motif,tone=recipe.split()
        # Sleeves and greaves share a longitudinal cut. Distinct open cloth
        # and closed drapery maps avoid sewing a border across the cape.
        kind={"hip":"hip","waist":"torso","pauldron":"cap","lames":"cap",
              "panel":"panel","tabard":"tabard","mantle":"mantle",
              "torso":"torso","gorget":"collar"}.get(key,"limb")
        return _brocade(kind,rgb,tuple(bytes.fromhex(tone[1:])),motif,p["material"]).copy()
    return None


def _indexed_texture(w,h,ramp,rows):
    def chunk(tag,b):
        return struct.pack(">I",len(b))+tag+b+struct.pack(">I",zlib.crc32(tag+b)&0xffffffff)
    colors=bytes(max(0,min(255,round(v))) for tone in ramp for v in tone)
    header=struct.pack(">IIBBBBB",w,h,8,3,0,0,0)
    png=(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"PLTE",colors)
         +chunk(b"IDAT",zlib.compress(rows,6))+chunk(b"IEND",b""))
    return {"uvPaintPNG":"data:image/png;base64,"+base64.b64encode(png).decode(),
            "uvPaintSourceW":w,"uvPaintSourceH":h,"uvPaintSourceBytes":len(png),"uvPaintOffset":[0,0]}


@lru_cache(maxsize=16)
def _iris(rgb,left):
    # Eye strips run inner -> outer on each side. Unmirror the two pin lights
    # so both eyes reflect the same direction. Iris spokes are polar in UV.
    w,h=144,64
    ramp=[(239,224,218),(212,190,191),(184,154,167),(44,25,49),(23,13,29),(255,253,250)]
    ramp.extend(tuple(c*(.36+i*.031)+.045*i*i for c in rgb) for i in range(32))
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        y=1-2*(j+.5)/h
        for i in range(w):
            u=(i+.5)/w
            x=(u-.5)*4.94*(-1 if left else 1)
            r=math.hypot(x,.84*y)
            if y>.79-.11*u or y<-.88:idx=3
            elif (x+.27)**2+(.84*y-.29)**2<.014 or (x-.40)**2+(.84*y+.30)**2<.0032:idx=5
            elif r<.355:idx=4
            elif r<.855:
                a=math.atan2(.84*y,x)
                f=15-8*y+3.2*sin(37*a+r*3)+2.3*cos(24*a-r)+4*sin(7*r)
                idx=6+min(31,max(0,round(f)))
            elif r<.982:idx=3
            else:idx=2 if y>.51 else 1 if y>.28 or abs(x)>2 else 0
            raw.append(idx)
    return _indexed_texture(w,h,ramp,raw)


@lru_cache(maxsize=16)
def _fibers(base,tip,kind):
    # A quantized tip gradient leaves more of the inline packet for geometry.
    # Same strand direction as lock(). The crown has its own flow toward the tie.
    fur=kind=="fur";crown=kind=="crown"
    w,h=(128,128) if fur else (192,384)
    ramp=[]
    for i in range(8):
        for j in range(32):
            f=.49+.028*j
            ramp.append(tuple((c+(t-c)*i/7)*f+max(0,j-20)*1.3 for c,t in zip(base,tip)))
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        t=j/(h-1)
        dye=0 if crown else 32*round(7*t*t*(3-2*t))
        shine=.04 if fur else .16*exp(-((t-.31)/.125)**2)+.09*exp(-((t-.75)/.13)**2)
        base_tone=.77+.094*sin(pi*t)+shine
        for i in range(w):
            a=math.tau*i/(w-1)
            theta=a+.022*sin(t*6+2*a)
            if fur:
                grain=.12*cos(10*theta)+.084*sin(theta*46+8*t)+.065*cos(28*a+2*sin(7*t+3*a))
            else:
                grain=.086*cos(theta*(16 if crown else 8))+.044*sin(28*theta)+.023*cos(47*theta)+.061*cos(2*a)
            raw.append(dye+min(31,max(0,round((base_tone+grain-.49)/.028))))
    return _indexed_texture(w,h,ramp,raw)


def _crest(x,y,motif):
    """Mirrored radial stars and trefoil heraldry in local garment space."""
    x=abs(x)
    if motif=="celestial":
        r=math.hypot(x,y)
        diamond=x+.72*abs(y)
        return (abs(diamond-.62)<.065 or sqrt(x)+sqrt(abs(y)*.78)<.86 or
                (abs(r-.49)<.046 and x>.14) or abs(x-.66)+abs(y-.42)<.10)
    if motif=="heraldic":
        # Center lance, rolled outer petals, bar and lower chevron.
        return ((abs(y-.29)+x*2.5<.46 and x>.06) or
                (abs(math.hypot(x-.34,y-.08)-.23)<.064 and y>-.09) or
                (abs(y+.16)<.06 and x<.4) or abs(y+.73-1.08*x)<.067 or
                x+.52*abs(y+.40)<.10)
    return False


@lru_cache(maxsize=64)
def _brocade(kind,base,edge,motif,finish):
    # Open wrap panels, frontal plackets and tubular capes have different cuts.
    # Palette entries 0..31 are ground color and 32..63 are the observed trim.
    hide=kind=="hide"
    width,height={"tabard":(96,192),"panel":(192,160),"mantle":(192,256),
                  "torso":(192,192),"hide":(64,72)}.get(kind,(128,96))
    ramp=[tuple(c*(.53+.026*i) for c in tone) for tone in (base,edge) for i in range(32)]
    metal=finish=="metal";cloth=finish=="silk"
    open_uv=kind in ("tabard","panel","hip")
    ornate=motif!="plain" and not hide
    raw=bytearray()
    for j in range(height):
        raw.append(0)
        v=1-j/(height-1)
        for i in range(width):
            u=i/(width-1)
            a=math.tau*u
            border=min(v,1-v)
            if open_uv:border=min(border,u,1-u)
            # d follows the local bilateral center of the front and rear strips.
            d=abs(u-.5) if open_uv else abs((u%.5)-.25)*2
            f=.90+.055*sin(a)-.07*(1-v)**3
            if metal:
                field=v+.045*cos(a*2)+.022*cos(a*6)
                f+=.064*cos(4*a)+.066*exp(-((field-.66)/.083)**2)+.021*cos(197*field)
                f+=.22*exp(-(border/.025)**2)-.12*exp(-((border-.053)/.014)**2)
            elif cloth:
                fold=21*v+.52*sin(2*a) if kind=="collar" else 6*a+.6*sin(4*v+.2*cos(a))
                f+=.097*cos(fold)+.023*cos(33*a)*cos(151*v)+.064*v
                f-=.086*exp(-((border-.046)/.016)**2)
            else:
                grain=sin(19*a+2*sin(91*v))*cos(107*v+3*cos(11*a))
                f+=.051*grain+.049*cos(3*a)-.106*exp(-((border-.069)/.021)**2)
            paint=False
            if hide:
                if .041<border<.064 and (u*20)%1<.59:f+=.23
            elif ornate:
                if kind in _FABRIC_KEYS:
                    # Place the cartouche away from the turned hem on hip wraps.
                    y0=.34 if kind!="panel" else .48
                    if kind=="tabard":
                        # Invert banner()'s angled hem and compensate for the
                        # tall, narrow cut so the compass keeps its proportions.
                        x=d/.40
                        span=.651 if motif=="celestial" else .723
                        y=((v-y0)*span+.214*d*(1-v))/(.082 if motif=="celestial" else .105)
                    else:
                        x=d/.22
                        y=(v-y0)/.17
                    seam=v-y0+.19-.16*d
                    paint=(border<.015 or .031<border<.045 or
                           (x<.85 and abs(y)<1.06 and _crest(x,y,motif)) or
                           abs(seam)<.008 or (d<.009 and y>1.03 and v<.88))
                    if (.060<border<.074 and int(49*v+15*u)%2==1):paint=True
                elif kind=="torso":
                    line=v-.34-.67*d
                    paint=(abs(line)<.012 or abs(line-.047)<.005 or
                           (d<.105 and abs(v-.535)<.12 and _crest(d/.13,(v-.535)/.13,motif)))
                    if .012<abs(line)<.027:f-=.15
                elif kind in ("limb","cap","hip"):
                    phase=a*(2 if kind=="limb" else 4)
                    scallop=(1-cos(phase))*.5
                    arch=1-abs(cos(phase*.5)) if motif=="celestial" else scallop
                    y=v-.15-.26*arch
                    paint=abs(y)<.013 or border<.017 or (kind=="hip" and .036<border<.058)
                    if motif=="celestial" and abs(y-.117)+.52*(1-scallop)<.047:paint=True
                    if .013<abs(y)<.033:f-=.19
                elif kind=="collar":paint=.046<border<.071 and (u*31)%1<.81
            if paint:
                f=1.03+.094*sin(3*a)+.108*cos(91*v+6*a)
            raw.append((32 if paint else 0)+min(31,max(0,round((f-.53)/.026))))
    return _indexed_texture(width,height,ramp,raw)


@lru_cache(maxsize=16)
def _tufts(rgb):
    """Fiber bundles follow each sweep from shaded roots to brighter tips."""
    w,h=128,160
    colors=[tuple(c*(.46+.016*i)+.55*max(0,i-25) for c in rgb) for i in range(64)]
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        t=j/(h-1)
        for i in range(w):
            a=math.tau*i/(w-1)
            curl=a+.024*cos(6*t+2*a)+.033*sin(9*t-4*a)
            grain=.12*sin(13*curl+2*t)+.073*cos(31*curl)+.061*sin(47*curl-5*t)
            f=1.14-.38*t+.058*cos(5*a+4*t)+grain
            raw.append(min(63,max(0,round((f-.46)/.016))))
    return _indexed_texture(w,h,colors,raw)


@lru_cache(maxsize=16)
def _jewel(rgb):
    """Align triangular color facets to the six longitudinal gem faces."""
    w,h=96,96
    ramp=[tuple(c*(.23+.029*i)+max(0,i-28)*2.8 for c in rgb) for i in range(64)]
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        v=j/(h-1)
        for i in range(w):
            s=6*i/(w-1)%6
            t=s%1
            mid=abs(v-.5)
            q=min(t,1-t)
            ridge=min(mid,q,abs(q-mid))
            band=17*(v<.5)+12*(q<mid)+7*sin(2*pi*int(s)/6)
            raw.append(max(0,min(63,round(9+band+16*mid+21*exp(-(ridge/.035)**2)))))
    return _indexed_texture(w,h,ramp,raw)


def _insignia(x,y,motif):
    """Distance to inlay centerlines in local motif space, x mirrored."""
    if motif=="celestial":
        # Eight-point compass with an interrupted orbit.
        spoke=min(x,abs(y),max(abs(x-abs(y)),math.hypot(x,y)-.37))
        return min(abs(x+.66*abs(y)-.60),
                   abs(math.hypot(x,y)-.46) if x>.13 else 1,
                   max(spoke,math.hypot(x,y)-.67),abs(x-.62)+abs(y-.41))
    if motif=="heraldic":
        # Heraldic lily with hooked petals above an inverted chevron.
        return min(abs(.26*x+abs(y-.29)*.12-.049) if abs(y-.29)<.4 else 1,
                   abs(math.hypot(x-.31,y-.10)-.22) if y>-.08 else 1,
                   abs(y+.18) if x<.38 else 1,abs(y+.72-.97*x),
                   x if -.54<y<.68 else 1)
    if motif=="geometric":
        return min(abs(x+.74*abs(y)-.42),abs(x+.76*abs(y)-.68),
                   abs(abs(y)-x) if x<.24 else 1)
    if motif=="floral":
        curve=.24*(1+sin(y*5))
        # Small almond leaves along a paired vine.
        leaf=abs(abs(x-.39-.23*y)-.13*cos(7*y)) if abs(y)<.22 else 1
        return min(abs(x-curve),leaf,abs(math.hypot(x-.28,y-.48)-.14))
    return 1.


def _heraldic_stitch(kind,v,d,border):
    """Open lily and shield in garment space. Leave dark silk between petals."""
    x=d/.40
    if kind=="tabard":
        # Project the pointed lower edge back to level, as in banner().
        y=((v-.34)*.723+.214*d*(1-v))/.105
    elif kind=="mantle":
        # Elliptical cape leaf. Keep a complete crest on either face.
        x=sin(pi*d)/.87
        y=(v-.36)/.128
    else:
        y=(v-.47)/.18
    line=min(abs(border-.021),abs(border-.055)*1.7)
    if x<.87 and abs(y)<1:
        # Pointed spear, two arched petals, tie, and lower escutcheon.
        spear=abs(x-.165*(1-abs((y-.31)/.47))) if -.16<y<.78 else 1.
        petal=abs(math.hypot(x-.408,y-.011)-.218) if y>.006 else 1.
        curl=abs(x-.19-.57*y) if -.16<y<=.006 else 1.
        if -.13<y<=.006:curl=min(curl,abs(x-.626-.95*y))
        tie=abs(y+.159) if x<.36 else 1.
        shield=abs(y+.93-.88*x) if x<.81 else 1.
        root=abs(x+.51*abs(y+.39)-.122) if -.64<y<-.15 else 1.
        line=min(line,.214*min(spear,petal,curl,tie,shield,root))
    if y>.78 and v<.91:
        finial=abs(v-.802)*1.34
        line=min(line,abs(d+finial-.043) if finial<.043 else d*1.32)
    if v<.23:line=min(line,abs(v-.101-.22*d))
    return line


def _inlay(kind,u,v,d,border,motif):
    """Normalized distances to an embroidery or etching pattern."""
    if kind in _FABRIC_KEYS:
        if motif=="heraldic2":return _heraldic_stitch(kind,v,d,border)
        t=.35 if kind!="panel" else .51
        if kind=="tabard":
            # Undo the varying lower edge of banner() so the embroidered
            # medallion doesn't fold into a chevron on the pointed hem.
            span,slope,scale=(.5,.254,.075) if motif=="celestial" else (.723,.214,.105)
            x=d/.40
            y=((v-t)*span+slope*d*(1-v))/scale
        else:
            x=d/.225
            y=(v-t)/.17
        center=.14*_insignia(x,y,motif) if x<.86 and abs(y)<.87 else 1.
        # Trace the pointed opened hems. Avoid a line along a closed cape seam.
        return min(center,abs(border-.038),border*.86,
                   abs(v-t+.18-.16*d),d if y>.82 and v<.87 else 1,
                   abs(border-.068) if int(49*v+15*u)%2 else 1)
    if kind in ("torso","waist"):
        line=v-.36-.69*d
        # Reserve the high center for the actual stone. The lower badge
        # follows the medial keel between the ribs and the belt.
        badge=.103*_insignia(d/.101,(v-.218)/.132,motif) if d<.08 and .104<v<.333 else 1.
        return min(badge,abs(line),abs(line-.047)*1.5,
                   abs(d-.096-.043*cos(7*v)) if v<.42 else 1,
                   abs(border-.024))
    if kind=="collar":
        return abs(border-.069) if (u*32)%1<.80 else 1
    # Different scallops for each arm and leg plate. The large crest stays
    # on broad cloth where a viewer can read it without repeating tiny icons.
    if kind in ("hip","knee"):
        if kind=="knee":d=abs(u-.5)  # center the shield rather than its strap
        rise=d*.58 if motif in ("geometric","celestial") else d*d*1.16
        return min(border,abs(border-.063),abs(v-.23-rise))
    if kind=="boot":
        return min(abs(v-.30-.09*cos(math.tau*2*u)),abs(border-.058))
    wave=abs(cos(math.tau*u))
    if motif=="geometric":wave=1-abs(d*2-1)
    elif motif=="celestial":wave=wave**.59
    elif motif=="floral":wave=.8*wave+.2*abs(cos(3*math.tau*u))
    rise=.34 if kind=="bracer" else .22 if kind=="cap" else .51
    contour=abs(v-.12-rise*(1-wave))
    return min(contour,abs(contour-.048)*1.58,border*.71)


def _layer_field(kind,u,v,d,border,motif):
    """Signed UV distance to the inset. Positive is backing or turned hem."""
    if kind=="mantle":
        # Each cape leaf is a thin closed ellipse. Warp its angular UV to
        # projected width so binding is visible on both faces, never mid-back.
        return .056-min(1-sin(pi*d),v*2)
    if kind=="tabard":return .107-min(.5-d,3*border)
    if kind=="panel":return .074-min(u,1-u,.32*border+max(0,v-.25))
    if kind=="hip":
        return .075-border+.065*sin(pi*u)*(1-v)
    if kind=="knee":
        # Open shield spans U=0..1. Center the pointed enamel on its crown.
        return abs(u-.5)-.29-.116*sin(pi*v)
    if kind=="waist":return d-.13-.084*v
    if kind in ("torso","crop"):
        # V follows authored rings (not linear world height). The mid-rib
        # rail sits at V=.5 and the breast fullness peaks at V=.6.
        flare=.126 if motif=="celestial" else .093 if motif=="heraldic" else .105
        plate=.144+.030*cos(14*v)+flare*exp(-((v-.617)/.11)**2)
        # Narrow vertical join just below the raised central stone.
        return max(d-plate,.017-d-1.2*abs(v-.429),v-.712-.21*d)
    if kind=="cap":
        return .188+.129*cos(2*pi*d)**2-v
    if kind=="bracer":
        return d-.156-.130*sin(pi*v)**2
    # Outer greave shadow flanks the narrow keel and flares below the poleyn.
    return d-.189-.073*sin(pi*v)-.044*cos(4*pi*v)


def _chest_mask(d,ring,border,motif,du,dv,inset):
    """Etched returns in texels, accounting for the torso sweep and crop.

    Distance to a contour F=0 is F / |grad F| in the immediate pixel
    footprint. Horizontal d advances twice as quickly as U on either face.
    Normalize before joining the curves so a near-vertical line remains
    as fine as the horizontal rails over the ribs.
    """
    if inset:
        flare=.126 if motif=="celestial" else .093 if motif=="heraldic" else .105
        bulge=flare*exp(-((ring-.617)/.11)**2)
        plate=.144+.030*cos(14*ring)+bulge
        slope=-.42*sin(14*ring)-2*(ring-.617)*bulge/.11**2
        edge=(d-plate)/math.hypot(du,slope*dv)
        neck=(ring-.712-.21*d)/math.hypot(.21*du,dv)
        join=(.017-d-1.2*abs(ring-.429))/math.hypot(du,1.2*dv)
        field=max(edge,neck,join)
        rail=abs(ring-.457-.28*d)
        # Keep the engraved line below the gemstone. Fade the fine paired
        # lines at the inlay edge instead of striping the entire backing.
        line=min(abs(field),abs(border-.035)/dv)
        if field<0:
            line=min(line,max(4+field,min(rail,abs(rail-.053)*1.45)/math.hypot(.28*du,dv)))
        return field,line
    rail=abs(ring-.36-.69*d)
    line=min(rail,abs(rail-.047)*1.5)/math.hypot(.69*du,dv)
    if ring<.42:
        line=min(line,abs(d-.096-.043*cos(7*ring))/math.hypot(du,.301*sin(7*ring)*dv))
    if d<.08 and .104<ring<.333:
        line=min(line,.103*_insignia(d/.101,(ring-.218)/.132,motif)/max(du,dv))
    return 0.,min(line,abs(border-.024)/dv)


@lru_cache(maxsize=72)
def _surface_map(kind,base,edge,motif,finish,relief,material,gradient="",inset=(),chest=False):
    """Indexed sRGB albedo for the engine's per-mesh material presets."""
    w,h={"torso":(208,208),"crop":(208,128),"panel":(192,176),"tabard":(144,256),
         "mantle":(192,256),"greave":(144,176),"bracer":(128,128),
         "hip":(144,112),"knee":(112,96),"cap":(144,96),"hide":(72,80),
         "band":(128,48),"trim":(40,72)}.get(kind,(128,96))
    if chest:
        w,h=(513,181) if kind=="crop" else (513,301)
        du,dv=2/(w-1),(.60 if kind=="crop" else 1)/(h-1)
        half_width=1.08 if relief=="bold" else .76
        # Reserve full-strength gold for the actual raised crest and rails.
        edge=tuple(b+.55*(e-b) for b,e in zip(base,edge))
    cut=kind in ("tabard","panel","hip")
    ornate=relief!="none" and motif!="plain" and kind not in ("hide","trim","band")
    thickness=.016 if relief=="bold" else .0095
    if motif=="heraldic2":thickness=.008 if relief=="bold" else .005
    # Five coverage levels soften fine colored inlays. Tone pairs control the
    # shadow and highlight slopes of the surface without baking in its dye.
    tones=[(int(x,16)-8)/15 for x in gradient]
    ramp=[]
    for k in range(5):
        for i in range(32):
            f=.45+.032*i
            tone=[]
            for axis,(b,e) in enumerate(zip(base,edge)):
                ground=b*f
                if tones:
                    sample=b+(b+24)*tones[axis+(3 if f>1 else 0)]*min(1,abs(f-1)/.27)
                    ground=.52*ground+.48*sample
                tone.append(ground+(e*f-ground)*k/4+max(0,i-20)*.82)
            ramp.append(tone)
    if inset:
        # Entries 160..255 cover three transition levels towards the
        # contrast dye. The existing 0..159 palette stays byte-compatible.
        for k in range(1,4):
            for i in range(32):
                f=.45+.032*i
                ramp.append([b+(c*f-b)*k/3 for b,c in zip(ramp[i],inset)])
    metal=material=="metal"
    textile=material=="silk"
    wear={"polished":.015,"brushed":.047,"weathered":.116,"matte":.022}[finish]
    raw=bytearray()
    for j in range(h):
        raw.append(0)
        v=1-j/(h-1)
        for i in range(w):
            u=i/(w-1)
            if not cut and i==w-1:u=0.  # duplicate the first column on closed strips
            a=math.tau*u
            # The front and rear of a closed strip are at U=.25 and .75.
            d=abs(u-.5) if cut else abs(u%.5-.25)*2
            border=min(u,1-u,v,1-v) if cut else min(v,1-v)
            if metal:
                # Curved brushing, fine nicks near exposed edges, oxidized recesses.
                flow=v+.039*cos(2*a)+.014*cos(6*a)
                patina=cos(29*flow+3*sin(8*a))*cos(13*a+6*v)
                scratch=abs(sin(29*a+11*v+1.7*sin(11*a)))
                f=1.04+.076*cos(4*a)-.056*cos(2*a)+wear*(.52*cos(237*flow)+patina)
                if scratch<.10 and patina>0:f+=wear*2
                if finish=="weathered":f-=.078+.096*abs(sin(17*flow))
                if finish=="matte":f=.96+.5*(f-1)
                f+=.224*exp(-(border/.035)**2)-.165*exp(-((border-.055)/.019)**2)
                if kind=="band":
                    f-=.28*exp(-((border-.23)/.066)**2)
                    if abs(v-.5)+abs((u*16)%1-.5)<.19:f+=.29
            elif textile:
                fold=21*v+.67*sin(2*a) if kind=="collar" else 5*a+.78*sin(4*v+cos(a))
                weave=cos(a*31+1.1*sin(7*v))*cos(v*199)
                f=.94+.106*cos(fold)+.029*weave+.072*v-.076*exp(-((border-.053)/.018)**2)
                if ornate:f+=.067*(abs((u*11)%1-.5)+abs((v*9)%1-.5)<.15)
            else:
                grain=sin(17*a+2*sin(84*v))*cos(93*v+3*cos(13*a))
                f=.91+.066*grain+.058*cos(3*a)-.22*exp(-((border-.073)/.027)**2)
                if .053<border<.089 and (u*22)%1<.61:f+=.42
                if border<.028:f+=.085
            coverage=0
            if chest:
                ring=.4+.6*v if kind=="crop" else v
                field,line=_chest_mask(d,ring,.6*border if kind=="crop" else border,motif,du,dv,inset)
                if inset:
                    f-=.13*exp(-((field-2.8)/2.2)**2)
                    f+=.09*exp(-((field+2.6)/1.9)**2)
                if ornate:
                    t=min(1.,max(0.,.5+(half_width-line)/1.65))
                    coverage=round(4*t*t*(3-2*t))
                    f+=.06*t
            elif inset:
                # Cropped cuirasses span the final 6/10 torso intervals.
                ring=.4+.6*v if kind=="crop" else v
                field=_layer_field(kind,u,ring,d,border,motif)
                # Ambient shadow on the backing, soft rollover on the plate.
                f-=.19*exp(-((field-.014)/.014)**2)
                f+=.12*exp(-((field+.016)/.012)**2)
            if ornate and not chest:
                line=_inlay(kind,u,v,d,border,motif)
                if inset:
                    # Binding, pinstripes and stitches track cut lines instead
                    # of crossing a color boundary at an unrelated angle.
                    if kind in ("torso","crop","waist"):
                        rail=abs(ring-.457-.28*d)
                        line=min(abs(field),rail,abs(rail-.053)*1.85,abs(border-.035))
                    elif kind in _FABRIC_KEYS:
                        # The open lily has its own paired silk bindings.
                        if motif!="heraldic2":
                            line=min(line,abs(field)*1.4)
                            if 0<field<.034 and int(86*v+62*u)%3==0:
                                line=min(line,abs(field-.021)*2.2)
                    else:line=min(line,abs(field)*1.3)
                q=(thickness-line)*min(w,h)
                coverage=min(4,max(0,round(2+4*q)))
                if coverage:f=1.04+.128*sin(3*a)+.074*cos(103*v+6*a)+.106*min(1,q)
                elif q>-2:f-=.25*(1+q*.5)
            if inset and not coverage:
                blend=min(3,max(0,round(1.5+field*(2 if chest else min(w,h)*2))))
                if blend:coverage=4+blend
            raw.append(32*coverage+min(31,max(0,round((f-.45)/.032))))
    return _indexed_texture(w,h,ramp,raw)
