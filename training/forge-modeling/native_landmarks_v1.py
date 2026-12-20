"""Bounded character fitting from the optional numeric part of a Vision reply."""
from functools import lru_cache
from statistics import mean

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


def selftest():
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
