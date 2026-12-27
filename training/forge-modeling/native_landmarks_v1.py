"""Bounded character fitting from the optional numeric part of a Vision reply."""
from functools import lru_cache
from statistics import mean,median

VISION_GUIDE = """
For upright full-body people optionally include "landmarks", at most 10 arrays
[image number (1-based), "front" or "side", role, left, top, right, bottom].
Use a separate square per figure: scalp y=0, soles y=1, body center x=.5,
both axes in units of that person's height. Head box from scalp to chin,
excluding hair. Other boxes are narrow bands across shoulders (deltoids),
waist (narrowest), hips (widest) or knees (both). Use lowercase role names
head, shoulders, waist, hips, knees. Exclude drapery, gear and side-view arms.
Omit obscured, cropped, posed, oblique or uncertain measurements."""

# Plausible vertical midpoint, front span and side span in units of stature.
_LIMITS = {
    "head":      ((.046,.102), (.062,.158), (.078,.190)),
    "shoulders": ((.165,.275), (.176,.405), (.060,.220)),
    "waist":     ((.305,.435), (.077,.257), (.060,.225)),
    "hips":      ((.440,.558), (.115,.294), (.076,.240)),
    "knees":     ((.611,.773), (.091,.290), (.036,.139)),
}


def validated_landmarks(value, image_count):
    """Drop invalid observations. Disagreement disqualifies that role only."""
    if not isinstance(value,list) or len(value)>10:
        return []
    groups={}
    for row in value:
        if not isinstance(row,list) or len(row)!=7:
            continue
        i,view,role,l,t,r,b=row
        if type(i) is not int or not 1<=i<=image_count or view not in ("front","side"):
            continue
        if not isinstance(role,str) or role not in _LIMITS:
            continue
        # Range check rejects non-finite floats as well as out-of-frame boxes.
        if not all(type(v) in (int,float) and 0<=v<=1 for v in row[3:]):
            continue
        (lo,hi),(a,z)=_LIMITS[role][0],_LIMITS[role][1 if view=="front" else 2]
        if not (lo<=(t+b)/2<=hi and a<=r-l<=z and abs((l+r)/2-.5)<=.05):
            continue
        if role=="head":
            if t>.015 or not .10<=b<=.20:
                continue
        elif not .002<=b-t<=.11:
            continue
        groups.setdefault(role,[]).append(row)
    accepted=[]
    for rows in groups.values():
        if not any(_conflict(a,b) for j,a in enumerate(rows) for b in rows[j+1:]):
            accepted.extend(rows)
    return accepted


def _center(row):
    return row[6] if row[2]=="head" else (row[4]+row[6])/2


def _conflict(a,b):
    if abs(_center(a)-_center(b))>.025:
        return True
    if a[1]!=b[1]:
        return False  # Orthogonal views measure independent axes.
    w,v=a[5]-a[3],b[5]-b[3]
    return a[0]==b[0] or max(w,v)>1.18*min(w,v)


def _ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def fit_landmarks(parts, landmarks):
    """Apply only to a newly built HD humanoid, before native serialization.

    Measure generated body surfaces independently of accessory bounds. Each
    observed band contributes a small displacement from the generated pose.
    Unobserved stations anchor the interpolation to the authored proportions.
    """
    marks=validated_landmarks(landmarks,4)
    if not marks:
        return []
    meshes={p["id"]:p["topologyMesh"]["positions"] for p in parts}
    if not {"face","arm-right","arm-left","torso-cuirass","knee-left","knee-right","ear-left"}<=meshes.keys():
        return []
    face=meshes["face"]
    height=max(face[1::3])
    chin=min(face[1::3])/height
    torso="torso-cuirass"
    # Ascending Y stations on the builder's 1.819 m unscaled body.
    stations=[
        ("knees",.572/1.819,("knee-left","knee-right")),
        ("hips",.954/1.819,("waist-guard" if "waist-guard" in meshes else torso,)),
        ("waist",1.12/1.819,("abdomen" if "abdomen" in meshes else torso,)),
        ("shoulders",1.422/1.819,("arm-left","arm-right")),
        ("head",chin,("face",)),
    ]
    changed=[]
    knots=[(0.,0.,0.,0.)]
    for role,y,keys in stations:
        rows=[row for row in marks if row[2]==role]
        def span(view,axis):
            widths=[r-l for _,v,_,l,_,r,_ in rows if v==view]
            if not widths:
                return 0.
            use=(torso,) if role=="shoulders" and axis==2 else keys
            values=[]
            for key in use:
                mesh=meshes[key]
                values.extend(mesh[i+axis] for i in range(0,len(mesh),3)
                              if role=="head" or abs(mesh[i+1]/height-y)<.017)
            if not values or max(values)<=min(values):
                return 0.
            ratio=height*mean(widths)/(max(values)-min(values))
            return max(-.095,min(.095,.75*(ratio-1)))
        dx,dz=span("front",0),span("side",2)
        dy=0.
        if rows:
            center=mean(map(_center,rows))
            dy=max(-.012,min(.012,.75*(1-center-y)))
        knots.append((y,dx,dy,dz))
        if max(abs(dx),abs(dy),abs(dz))>1e-5:
            changed.append(role)
    if not changed:
        return []

    @lru_cache(maxsize=4096)
    def field(y):
        t=y/height
        if t>=chin:
            # One affine transform preserves the sculpt and facial attachments.
            _,dx,dy,dz=knots[-1]
            return dx,dy*(1-t)/(1-chin),dz
        for a,b in zip(knots,knots[1:]):
            if t<=b[0]:
                w=_ease((t-a[0])/(b[0]-a[0]))
                return tuple((1-w)*a[j]+w*b[j] for j in (1,2,3))

    def warp(x,y,z):
        dx,dy,dz=field(y)
        # Lateral attenuation avoids pulling wrists toward a narrower waist.
        # Builder adjusts stature only on Y. Keep palms and rigid gear fixed.
        influence=1-_ease((abs(x)-.195)/.07)*_ease((.73-y/height)/.18)
        return (x*(1+dx*influence),y+dy*height*influence,z*(1+dz*influence))

    for key,mesh in meshes.items():
        if key in ("grip","blade","crossguard","focus"):
            continue
        for i in range(0,len(mesh),3):
            x,y,z=warp(*mesh[i:i+3])
            mesh[i:i+3]=round(x,5),round(y,5),round(z,5)
    return changed


def _runs(frame):
    """Connected foreground runs against a row-local background."""
    import re
    from collections import Counter
    w,h=frame.size
    samples=frame.resize((min(w,96),h),0)
    background=[]
    for y in range(h):
        row=[samples.getpixel((x,y))[:3] for x in range(samples.width)]
        edges=row[:6]+row[-6:]
        if max(max(s)-min(s) for s in zip(*edges))<15:row=edges
        cluster=Counter(tuple(c//24 for c in rgb) for rgb in row).most_common(1)[0][0]
        around=[p for p in row if all(abs(k*24+12-channel)<22 for k,channel in zip(cluster,p))]
        background.append(tuple(int(median(ch)) for ch in zip(*around)))
    if hasattr(frame,"rgba"):
        # Pixel buffer from the offline browser decoder, without Pillow.
        pixels=frame.rgba
        mask=bytearray(w*h)
        for y,(r,g,b) in enumerate(background):
            for j in range(y*w,(y+1)*w):
                k=j*4
                if pixels[k+3]>127 and (abs(pixels[k]-r)>=17 or abs(pixels[k+1]-g)>=17 or abs(pixels[k+2]-b)>=17):
                    mask[j]=255
    else:
        from PIL import Image, ImageChops
        bg=Image.new("RGB",(1,h))
        bg.putdata(background)
        diff=ImageChops.difference(frame,bg.resize((w,h),0))
        r,g,b=diff.split()
        mask=ImageChops.lighter(ImageChops.lighter(r,g),b).point([255*(v>=17) for v in range(256)]).tobytes()
    # Link adjacent horizontal runs. A noisy sheet must not create an
    # unbounded collection of candidate silhouettes.
    segments=[]
    parent=[]
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    prior=[]
    for y in range(h):
        current=[]
        k=0
        for run in re.finditer(b'\xff{2,}',mask[y*w:(y+1)*w]):
            l,r=run.span()
            if r-l>.55*h:continue
            i=len(segments)
            if i>=16000:return []
            parent.append(i)
            segments.append((y,l,r))
            current.append((l,r,i))
            while k<len(prior) and prior[k][1]<l:k+=1
            j=k
            while j<len(prior) and prior[j][0]<=r:
                parent[root(prior[j][2])]=i
                j+=1
        prior=current
    groups={}
    for i,segment in enumerate(segments):
        groups.setdefault(root(i),[]).append(segment)
    return groups.values()


def _drape_span(rows,center,size,w):
    """Measure only the lower front outline between relaxed hands and calves.

    Require bilateral support and a stable centered envelope. A stray sword,
    hand, neighboring portrait or stage border must not inflate the garment.
    Spans are in units of stature, independent of padding on the image.
    """
    band=rows[round(.59*size):round(.72*size)]
    widths=[]
    for row in band:
        left,right=row[0][0],row[-1][1]
        if left==0 or right==w or abs((left+right)/2-center)>.028*size:continue
        if not .255*size<=right-left<=.47*size:continue
        # Look for fabric or folded panels on each side beyond the legs.
        margin=.091*size
        if not all(sum(max(0,min(r,b)-max(l,a)) for l,r in row)>=.016*size
                   for a,b in ((left,center-margin),(center+margin,right))):continue
        widths.append((right-left)/size)
    if len(widths)<.80*len(band):return None
    widths.sort()
    ignore=int(.1*len(widths))
    if widths[-1-ignore]-widths[ignore]>.071:return None
    return median(widths)


def _measure(segments,w,h,*,hint=False):
    """Require upright posture, a narrower head and separated legs or boots."""
    top=segments[0][0]
    bottom=segments[-1][0]+1
    size=bottom-top
    if size<max(86,.27*h) or top==0:return
    rows=[[] for _ in range(size)]
    for y,l,r in segments:rows[y-top].append((l,r))
    def band(lo,hi):return rows[round(lo*size):round(hi*size)]
    def span(row):return row[-1][1]-row[0][0]
    def axis(row):return (row[-1][1]+row[0][0])/2
    # On a turnaround the adjoining portrait can touch a foot or trailing
    # cloak. Ignore the joined margin only below the torso, and only when
    # the two boots terminate inside this tile with a clear central gap.
    joined=hint and any(l==0 or r==w for _,l,r in segments)
    if joined:
        cx=median(map(axis,band(.18,.24)))
        if abs(cx-w/2)>.048*size:return
        if any(row[0][0]==0 or row[-1][1]==w for row in band(.05,.62)):return
        def boots(row):
            return any(l<=cx-.035*size and r>=cx+.035*size and abs((l+r)/2-cx)<.039*size
                       for (_,l),(r,_) in zip(row,row[1:]))
        last=max((j for j,row in enumerate(rows) if boots(row)),default=-1)
        if last<.84*size or top+last+1>=h or sum(map(boots,rows[last-round(.10*size):last]))<.036*size:return
        rows=rows[:last+1]
        size=len(rows)
        bottom=top+size
    elif bottom==h:return
    head=band(.055,.135)
    shoulders=band(.195,.257)
    arms=band(.272,.31)
    trunk=band(.348,.405)
    center=median(map(axis,shoulders))
    width=median(map(span,shoulders))/size
    upper=median(map(span,arms))/size
    skull=median(map(span,head))/size
    if not (.052<=skull<=.175 and .181<=width<=.39 and width>1.52*skull and .185<=upper<=.386):return
    if any(abs(median(map(axis,region))-center)>.031*size for region in (head,arms,trunk)):return
    if abs(width-upper)>.069:return
    # A stage horizon or floor shadow can briefly join the silhouette.
    # Stable bounds track the shoulder axis even with asymmetric drapery.
    outline=band(.03,.67) if joined else rows
    cut=round(.04*len(outline))
    left=sorted(row[0][0] for row in outline)[cut]
    right=sorted(row[-1][1] for row in outline)[-1-cut]
    radius=max(center-left,right-center)
    if left==0 or right==w or not .18*size<radius*2<.55*size:return
    lower=band(.82,.987)
    split=0
    for row in lower:
        if joined:
            split+=int(boots(row))
            continue
        if abs(axis(row)-center)>.04*size or not .098*size<=span(row)<.36*size:continue
        if any(a<=center<=b and b-a>.021*size for (_,a),(b,_) in zip(row,row[1:])):split+=1
    if split<(.16 if hint else .29)*len(lower):return
    # Use the smaller of upper arm and shoulder widths to limit bias from
    # sculpted armor. Only a visible gap on both sides supports a waist.
    widths={"shoulders":min(width,upper)}
    waist=[]
    for row in trunk:
        if len(row)<3:continue
        for i,(l,r) in enumerate(row[1:-1],1):
            if (l<center<r and abs((l+r)/2-center)<.016*size and .08*size<=r-l<=.67*width*size
                    and min(l-row[i-1][1],row[i+1][0]-r)>=.009*size):
                waist.append((r-l)/size)
    if len(waist)>=.5*len(trunk) and max(waist)-min(waist)<.046:
        widths["waist"]=median(waist)
    drape=_drape_span(rows,center,size,w)
    if drape is not None:widths["drape_width"]=drape
    return (center-radius,top,center+radius,bottom),widths


def _decode(image):
    import base64,io
    try:
        from PIL import Image
        uri=image["data"]
        if not isinstance(uri,str) or len(uri)>6*1024**2:return
        data=uri.split(",",1)[1]
        try:decoded=Image.open(io.BytesIO(base64.b64decode(data,validate=True)),formats=("PNG","JPEG"))
        except Image.DecompressionBombError:return
        with decoded as src:
            if (src.format not in ("PNG","JPEG") or max(src.size)>1600 or
                    src.height<86 or getattr(src,"is_animated",False)):return
            frame=src.convert("RGB")
            if src.mode in ("RGBA","LA") or "transparency" in src.info:
                frame.paste((127,127,127),mask=src.convert("RGBA").getchannel("A").point(lambda p:255-p))
    except (ImportError,ValueError,TypeError,KeyError,IndexError,OSError,OverflowError,AttributeError):
        return
    return frame


def _panels(frame):
    """Propose a turnaround row from alternating head and profile widths."""
    import re
    from collections import Counter
    w,h=frame.size
    if w<.9*h or w<360:return
    nx=min(700,w)
    ny=round(nx*h/w)
    tile=frame.resize((nx,ny),0)
    rows=[]
    for y in range(2,int(.51*ny),max(2,round(.008*ny))):
        raw=[tile.getpixel((x,y))[:3] for x in range(nx)]
        bg=Counter(tuple(c//32 for c in p) for p in raw).most_common(1)[0][0]
        mask=bytes(255*(max(abs(k*32+16-c) for k,c in zip(bg,p))>40) for p in raw)
        runs=[]
        for m in re.finditer(b'\xff+',mask):
            l,r=m.span()
            if runs and l-runs[-1][1]<.012*nx:runs[-1]=(runs[-1][0],r)
            else:runs.append((l,r))
        heads=[((l+r)/2,r-l) for l,r in runs if r-l>.013*nx]
        for i in range(len(heads)-3):
            x,s=zip(*heads[i:i+4])
            gaps=[b-a for a,b in zip(x,x[1:])]
            pitch=median(gaps)
            if min(gaps)<.72*max(gaps) or not .116*ny<pitch<.41*ny:continue
            if not .13*pitch<min(s) or max(s)>.58*pitch:continue
            if max(s[0::2])*1.26>=min(s[1::2]):continue
            rows.append((x[0],x[2],pitch,y))
    if len(rows)<3:return
    front,other,pitch,y=map(median,zip(*rows))
    matches=[r for r in rows if abs(r[0]-front)<.10*pitch and abs(r[1]-other)<.10*pitch and abs(r[3]-y)<.18*pitch]
    if len(matches)<3 or len(rows)-len(matches)>=3:return
    stature=2.24*pitch
    top=max(0,y-.083*stature)
    bottom=min(ny,top+stature)
    return [[max(0,(x-.21*stature)/nx),top/ny,min(1,(x+.21*stature)/nx),bottom/ny] for x in (front,other)]


def _eyes(frame,bounds):
    """Bilateral dark eyes flanking a lighter bridge, with cheeks below."""
    if not bounds:return 0
    w,h=frame.size
    l,t,r,b=bounds
    height=(b-t)*h
    cx=(l+r)*w/2
    if height<145 or min(cx,w-cx)<.06*height:return 0
    u=max(1,round(.005*height))
    def level(x,y):return sum(frame.getpixel((x,y))[:3])/3
    @lru_cache(maxsize=4096)
    def shade(x,y):return mean(level(x+i,y) for i in range(-u,u+1))
    best=0
    for i in range(-2*u,2*u+1):
        x=round(cx+i)
        for y in range(round(t*h+.059*height),round(t*h+.108*height)):
            def eye(a):
                d=shade(a,y)
                return min(shade(a,y+3*u)-d,shade(a,y-3*u)-d,shade(x,y)-d)
            for dx in range(round(height*.018),round(height*.024)+1):
                best=max(best,min(eye(x-dx),eye(x+dx)))
    return best


def _front(image,boxes):
    frame=image.get("_decoded") if isinstance(image,dict) else None
    if frame is None:frame=_decode(image)
    if frame is None or not hasattr(frame,"size") or max(frame.size)>1600 or frame.height<86:return
    w,h=frame.size
    # §E emits a two-column grid of labelled 384:332 cells. Verify matte
    # margins instead of identifying the source by aspect ratio alone.
    row_count=round(2*h/w)
    native=(row_count in (2,3) and abs(w*row_count/(2*h)-384/332)<.006 and
            all(max(abs(a-b) for a,b in zip(frame.getpixel((int(x*w),int((row+y)*h/row_count))),(20,24,39)))<8
                for x in (.15,.35,.65,.85) for row in range(row_count) for y in (.09,.97)))
    if not boxes and not native:
        panels=_panels(frame)
        if panels:
            found=[_locate(frame,[box],False) for box in panels]
            scores=[_eyes(frame,item[0]) if item else 0 for item in found]
            if max(scores)>=50 and abs(scores[0]-scores[1])>=28:
                return found[scores.index(max(scores))]
            return
    return _locate(frame,boxes,native)


def _locate(frame,boxes,native):
    w,h=frame.size
    crop=(0,0,w,h)
    if native:
        cell=h/round(2*h/w)
        crop=(round(.125*w),round(.1*cell),round(.375*w),round(.91*cell))
    elif boxes:
        if len(boxes)!=1 or not isinstance(boxes[0],(list,tuple)) or len(boxes[0])!=4:return
        l,t,r,b=boxes[0]
        if not all(type(v) in (int,float) and 0<=v<=1 for v in boxes[0]) or not (l<r and t<b):return
        pad=(b-t)*.073
        center=(l+r)*w/2
        radius=min((r-l)*w/2+pad*h,.29*(b-t)*h)
        # Allow extra space below the figure to distinguish soles from a crop.
        crop=(max(0,int(center-radius)),max(0,int((t-pad)*h)),
              min(w,round(center+radius)),min(h,round((b+.116*(b-t))*h)))
    if crop[2]-crop[0]<16 or crop[3]-crop[1]<86:return
    tile=frame.crop(crop)
    tile.thumbnail((800,800))
    found=[]
    for segments in _runs(tile):
        candidate=_measure(segments,*tile.size,hint=bool(boxes) and not native)
        if not candidate:continue
        (x1,y1,x2,y2),widths=candidate
        x,y,right,bottom=crop
        dx,dy=(right-x)/tile.width,(bottom-y)/tile.height
        bounds=((x+x1*dx)/w,(y+y1*dy)/h,(x+x2*dx)/w,(y+y2*dy)/h)
        if bounds[0]<0 or bounds[2]>1:continue
        if boxes and not native and (abs(bounds[1]-t)+abs(bounds[3]-b)>.23*(b-t) or
                      abs(sum(bounds[::2])-l-r)>.48*(r-l)):continue
        found.append((bounds,widths))
    if len(found)==1:return found[0]


def front_bounds(image,boxes=()):
    """Verified upright front rectangle, normalized to the original sheet."""
    result=_front(image,boxes)
    return result[0] if result else None


def supplement_from_silhouette(observation,images):
    """Supplement missing front spans after subject selection. Never derive depth."""
    if observation.get("subject")!="humanoid" or not 1<=len(images)<=4:return []
    if len({label.casefold() for label,_ in observation.get("sheets",[]) if label})>1:return []
    old=observation.get("landmarks",[])
    stations={"shoulders":1-1.422/1.819,"waist":1-1.12/1.819}
    for row in old:stations.pop(row[2],None)
    style=observation.get("style",{})
    draped=style.get("cape")=="long" or style.get("skirt") in ("long","split")
    need_drape=draped and "drape_width" not in observation
    if not stations and not need_drape:return []
    sheets=observation.get("sheets",[])
    drapes=[]
    added=[]
    for i,image in enumerate(images,1):
        views=[v for v in observation.get("views",[]) if v["image"]==i]
        boxes=[v["bounds"] for v in views if v["view"].lower()=="front"]
        if views and not boxes:continue
        result=_front(image,boxes)
        if not result:continue
        if need_drape:
            geometry=i<=len(sheets) and sheets[i-1][1]=="geometry"
            drapes.append((result[1].get("drape_width"),geometry))
        for role,width in result[1].items():
            if role not in stations:continue
            y=stations[role]
            added.append([i,"front",role,.5-width/2,y-.012,.5+width/2,y+.012])
    rows=validated_landmarks(added,len(images))
    # Disagreeing silhouettes on anonymous uploads could be different
    # characters. Do not silently blend them on an agreeing station.
    if len(rows)<len(added) and not any(label for label,_ in observation.get("sheets",[])):return []
    rows=rows[:10-len(old)]
    if rows:observation["landmarks"]=old+rows
    names=sorted({row[2] for row in rows})
    widths=[v for v,_ in drapes if v is not None]
    if widths and len(widths)==len(drapes) and max(widths)-min(widths)<=.04:
        observation["drape_width"]=round(median([v for v,g in drapes if g] or widths),5)
        names.append("lower drape width")
    return names


def _silhouette_tests():
    try:
        from PIL import Image, ImageDraw
    except ImportError:return
    import base64,io
    def sheet(centers,*,broad=False,masked=False,posed=False,background="#18171E",coat="#CAB090",offset=0,front=None,flare=0):
        canvas=Image.new("RGB",(630,400),background)
        pen=ImageDraw.Draw(canvas)
        for slot,x in enumerate(centers):
            hw=30 if len(centers)==4 and slot%2 else 16
            pen.ellipse((x-hw,20+offset,x+hw,65+offset),fill=coat)
            if slot==front:
                for dx in (-8,8):pen.rectangle((x+dx-3,45,x+dx+3,48),fill="#171018")
            pen.rectangle((x-7,58+offset,x+7,90+offset),fill=coat)
            d=60 if broad else 41
            pen.rectangle((x-d,80+offset,x+d,115+offset),fill=coat)
            pen.rectangle((x-21,104+offset,x+21,211+offset),fill=coat)
            for sign in (-1,1):
                arm=x+sign*(d-5)
                pen.rectangle((arm-5,110+offset,arm+5,221+offset),fill=coat)
                leg=x+sign*21+(28 if posed else 0)
                pen.rectangle((leg-9,198+offset,leg+9,362+offset),fill=coat)
            if flare:
                pen.rectangle((x-flare,203,x+flare,281),fill=coat)
            if masked:pen.rectangle((x-d,100,x+d,290),fill=coat)
        buf=io.BytesIO()
        canvas.save(buf,format="PNG")
        return {"data":"data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode()}
    normal=sheet([319])
    broad=sheet([319],broad=True,background="#EAEAEA",coat="#424242")
    occluded=sheet([319],masked=True)
    multi=sheet([160,450])
    assert front_bounds(normal) and front_bounds(broad)
    assert not front_bounds(sheet([319],posed=True))
    assert not front_bounds(sheet([319],offset=70))
    assert not front_bounds(multi)
    assert not front_bounds(multi,[[.36,.04,.59,.92]])
    bounds=front_bounds(multi,[[.18,.04,.32,.92]])
    assert bounds and .24<(bounds[0]+bounds[2])/2<.27
    assert not front_bounds({"data":"broken"})
    assert not front_bounds(normal,[[.2,.1,.20001,.10001]])
    assert not front_bounds(normal,[[.2,.1,float("nan"),.5]])
    paired={"subject":"humanoid","views":[{"image":1,"view":"front","bounds":[.18,.04,.32,.92]}]}
    assert supplement_from_silhouette(paired,[multi])==["shoulders","waist"]
    assert all(r[0]==1 and r[1]=="front" for r in paired["landmarks"])
    assert not supplement_from_silhouette(paired,[multi])
    old=[1,"front","shoulders",.37,.2,.63,.23]
    obs={"subject":"humanoid","landmarks":[old]}
    assert supplement_from_silhouette(obs,[normal])==["waist"]
    assert obs["landmarks"][0]==old and validated_landmarks(obs["landmarks"],1)==obs["landmarks"]
    assert supplement_from_silhouette({"subject":"humanoid"},[occluded])==["shoulders"]
    assert not supplement_from_silhouette({"subject":"humanoid"},[normal,broad])
    assert not supplement_from_silhouette({"subject":"other"},[normal])
    assert not supplement_from_silhouette({"subject":"humanoid","views":[{"image":1,"view":"side"}]},[normal])
    assert not supplement_from_silhouette({"subject":"humanoid","sheets":[["A","color"],["B","geometry"]]},[normal,broad])
    def clothed():return {"subject":"humanoid","style":{"skirt":"split"}}
    plate=sheet([319],flare=58,background="#EEEDEF",coat="#454545")
    one=clothed()
    assert "lower drape width" in supplement_from_silhouette(one,[plate])
    pair=dict(clothed(),sheets=[["A","color"],["A","geometry"]])
    assert "lower drape width" in supplement_from_silhouette(pair,[sheet([319],flare=55),plate])
    assert .32<pair["drape_width"]<.36 and pair["drape_width"]==one["drape_width"]
    assert not supplement_from_silhouette(pair,[plate])
    for batch in ([normal],[sheet([319],flare=58,posed=True)],[plate,normal],
                  [plate,sheet([319],flare=76)]):
        candidate=clothed()
        supplement_from_silhouette(candidate,batch)
        assert "drape_width" not in candidate
    bare={"subject":"humanoid"}
    supplement_from_silhouette(bare,[plate])
    assert "drape_width" not in bare
    centers=[90,240,390,540]
    assert not front_bounds(sheet(centers))
    for slot in (0,2):
        bounds=front_bounds(sheet(centers,front=slot))
        assert bounds and abs((bounds[0]+bounds[2])/2-centers[slot]/630)<.015


def selftest():
    _silhouette_tests()
    import native_character_v1 as character
    from native_authoring_v1 import apply

    head=[1,"front","head",.45,0,.55,.135]
    side=[2,"side","head",.425,0,.575,.135]
    waist=[1,"front","waist",.452,.37,.548,.41]
    assert validated_landmarks([head,side],1)==[head]
    assert validated_landmarks([head,side],2)==[head,side]
    assert validated_landmarks([head,head,waist],1)==[waist]
    assert not validated_landmarks([head,[2,"front","head",.43,0,.57,.13]],2)
    assert not validated_landmarks([head,[2,"side","head",.43,0,.57,.199]],2)
    assert not validated_landmarks([waist]*11,1)
    for index,value in enumerate((True,{},["head"],float("nan"),False,10**500,float("inf"))):
        bad=head.copy()
        bad[index]=value
        assert not validated_landmarks([bad],2)
    prompt="slender duelist with a sword and exposed midriff"
    choices="slender duelist ponytail peach lilac purple silver violet open cape blade average".split()
    program=character.build_character(prompt,choices)
    parts=[op["part"] for op in program["ops"]]
    by={p["id"]:p for p in parts}
    def xyz(key):
        return by[key]["topologyMesh"]["positions"]
    def points(key):
        return set(zip(xyz(key)[::3],xyz(key)[1::3],xyz(key)[2::3]))
    face=xyz("face").copy()
    fixed={key:xyz(key).copy() for key in ("blade","hand-right","grip","fingers-right")}
    assert fit_landmarks(parts,[])==[] and xyz("face")==face
    assert fit_landmarks(parts,[head,waist])==["waist","head"]
    assert xyz("face")[2::3]==face[2::3]  # Front-only data cannot set depth.
    assert max(xyz("face")[::3])<max(face[::3])
    assert max(xyz("face")[1::3])==max(face[1::3])
    assert min(xyz("face")[1::3])>min(face[1::3])
    assert fit_landmarks(parts,[side])==["head"]
    assert max(xyz("face")[2::3])>max(face[2::3])
    assert all(xyz(key)==saved for key,saved in fixed.items())
    assert character.joined_neck(by)
    assert points("face") & points("ear-left")
    assert points("neck-liner") & points("torso-cuirass")
    apply(program,trusted_fitted=True)
    print("SWRLZ_REFERENCE_LANDMARKS_OK")


if __name__=="__main__":
    selftest()
