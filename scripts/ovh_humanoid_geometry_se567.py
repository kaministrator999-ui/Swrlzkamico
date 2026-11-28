#!/usr/bin/env python3
"""SE567 isolated welded-junction refinement. Preserve exact anatomical UVs and paint."""
import hashlib,json,math,os,subprocess,base64,io
from pathlib import Path
from collections import Counter
from PIL import Image,ImageDraw
ROOT=Path('.deploy/engine-uv/payload')
RT=Path('.deploy/engine-runtime/payload')
SCENE='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
BASE='5997b2563930e02a51bd6464d33732403de23c72'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def window(x,lo,up,down,hi):
    return smooth((x-lo)/(up-lo))*smooth((hi-x)/(hi-down))
def cross(a,b,c):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def norm(a):return math.sqrt(sum(x*x for x in a))
def main():
    path=ROOT/'overlay'/SCENE
    original=path.read_bytes()
    assert sha(original)=='4dbaad20dd0b69018a454d0c25dd6f14a10a34389e28503a0fb170b583a1876e','Unexpected starting scene'
    scene=json.loads(original);part=scene['project']['modelAtelier']['parts'][0];mesh=part['topologyMesh']
    old=list(zip(*[iter(mesh['positions'])]*3));uv=mesh['uvs'][:];ix=mesh['indices'][:]
    tris=list(zip(*[iter(ix)]*3));paint=part['uvPaintPNG']
    assert len(old)*2==len(uv) and min(y for x,y,z in old)<.2 and max(y for x,y,z in old)>4.2
    floor=min(y for x,y,z in old)
    edges={tuple(sorted((a,b))) for f in tris for a,b in zip(f,f[1:]+f[:1])}
    def section(pts,y):
        zs=[]
        for a,b in edges:
            p,q=pts[a],pts[b]
            if min(p[1],q[1])<=y<max(p[1],q[1]):
                t=(y-p[1])/(q[1]-p[1]);zs.append(p[2]+t*(q[2]-p[2]))
        assert zs,('missing section',y)
        return [-min(zs),max(zs)]
    levels=[round(1.85+i*.025,3) for i in range(29)]
    original_depth={y:section(old,y) for y in levels}
    # Blend front and rear hip depth across the inset socket region. Target is
    # a continuous, measured bridge, never a hard ring or a detached shell.
    low,high=2.0,2.45
    a,b=section(old,low),section(old,high)
    def deform(p,amp):
        x,y,z=p
        if 1.92<y<2.53:
            # Support the upper thigh and lower pelvis on both sagittal faces.
            t=max(0,min(1,(y-low)/(high-low)))
            target=[a[i]*(1-t)+b[i]*t for i in range(2)]
            q=min(levels,key=lambda k:abs(k-y));depth=original_depth[q][int(z>=0)]
            gap=max(0,target[int(z>=0)]-depth)
            gain=min(.075,gap+.020)
            depth_weight=smooth(abs(z)/.15)
            z+=math.copysign(amp*gain*window(y,1.92,2.12,2.28,2.53)*depth_weight,z)
        if y<.43:
            # A posterior calcaneus pad, independent of the anterior toe bend.
            # Taper into Achilles above, and retain existing ground clearance.
            heel=window(y,floor-.05,.12,.20,.43)*smooth((.075-z)/.16)
            z-=amp*.075*heel
            y-=amp*min(.045,max(0,y-floor)*.42)*heel
        return (round(x,6),round(y,6),round(z,6))
    def edge_audit(pts):
        # UV splits share physical points. Compare the complete welded edge
        # incidence histogram, not merely the indexed vertex counts.
        counts=Counter(tuple(sorted((pts[a],pts[b]))) for f in tris for a,b in zip(f,f[1:]+f[:1]))
        return Counter(counts.values()),len(set(pts))
    # The exact physical vertices are welded before smoothing. Symmetric
    # orbit averaging removes triangle-diagonal bias from the hip seam.
    unique=list(dict.fromkeys(old));lookup={p:i for i,p in enumerate(unique)}
    ids=[lookup[p] for p in old];adj=[set() for p in unique]
    for edge_a,edge_b in edges:
        ia,ib=ids[edge_a],ids[edge_b]
        if ia!=ib:adj[ia].add(ib);adj[ib].add(ia)
    def smooth_hip(points):
        verts=[None]*len(unique)
        for i,p in zip(ids,points):verts[i]=p
        for _ in range(6):
            updated=[]
            for i,p in enumerate(verts):
                x,y,z=unique[i];w=window(y,1.87,2.06,2.36,2.58)
                if not w:updated.append(p);continue
                near=sorted(adj[i]);assert near
                avg=[sum(verts[j][d] for j in near)/len(near) for d in range(3)]
                updated.append(tuple(p[d]+(avg[d]-p[d])*w*k for d,k in enumerate((.12,.45,.56))))
            symmetric=[]
            for i,(x,y,z) in enumerate(unique):
                if not 1.87<y<2.58:symmetric.append(updated[i]);continue
                samples=[(updated[lookup[(x*sx,y,z*sz)]],sx,sz) for sx in (-1,1) for sz in (-1,1)]
                symmetric.append(tuple(sum(p[d]*(sx if d==0 else sz if d==2 else 1) for p,sx,sz in samples)/4 for d in range(3)))
            verts=symmetric
        return [tuple(round(v,6) for v in verts[i]) for i in ids]
    base_audit=edge_audit(old)
    normals=[cross(old[a],old[b],old[c]) for a,b,c in tris]
    assert min(map(norm,normals))>0
    for amplitude in (1,.8,.6,.4):
        new=smooth_hip([deform(p,amplitude) for p in old])
        if edge_audit(new)!=base_audit:continue
        ratios=[];cosines=[]
        for (a,b,c),n in zip(tris,normals):
            m=cross(new[a],new[b],new[c]);l=norm(m);k=norm(n)
            ratios.append(l/k);cosines.append(sum(x*y for x,y in zip(m,n))/(l*k) if l else -1)
        if min(ratios)>.65 and min(cosines)>.70 and max(ratios)<2.2:break
    else:raise RuntimeError('No safe deformation candidate')
    def heel_min(pts):return min(z for x,y,z in pts if y<.26)
    before=section(old,2.15);after=section(new,2.15)
    assert all(v>u for u,v in zip(before,after)),(before,after)
    assert heel_min(new)<heel_min(old)-.015
    assert min(y for x,y,z in new)>=floor-1e-6
    mesh['positions']=[v for p in new for v in p]
    assert mesh['uvs']==uv and mesh['indices']==ix and part['uvPaintPNG']==paint
    assert all(a==b for a,b in zip(old,new) if a[1]>=2.58 or .43<=a[1]<=1.87)
    # Only the position array changes; starter IDs, UVs, material and texture
    # stay compatible with existing skins.
    data=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    path.write_bytes(data)
    m=json.loads((ROOT/'manifest.json').read_text())
    m['assets'][SCENE]={'baselineGitBlobSha1':blob(original),'sha256':sha(data),'bytes':len(data)}
    m.update(candidate='se567-welded-hip-heel-geometry-qa-only',baselineCommit=BASE,candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),artifactId=None)
    (ROOT/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    # The already-verified runtime is used for candidate QA only. Production
    # stays unchanged, and the newer failed display candidate remains in Git.
    rt=json.loads((RT/'manifest.json').read_text())
    runtime=RT/'overlay/swrlz-engine-v11.552.js'
    clean=runtime.read_bytes()
    assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
    marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
    text=clean.decode('utf8');assert text.count(marker)==1
    fixture=Path('scripts/ovh_humanoid_geometry_fixture_se567.js').read_text()
    runtime.write_text(text.replace(marker,fixture+'\n'+marker,1))
    rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js']
    rt['assets']['swrlz-engine-v11.552.js']={'sha256':sha(runtime.read_bytes()),'bytes':runtime.stat().st_size}
    rt['requiredStarterAssets']=m['assets'];rt['qaOnly']=True
    rt['browserReceipt']={'realStarterCard':False,'errors':['Geometry candidate: visual review required; do not promote']}
    (RT/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
    out=Path('geometry-evidence');out.mkdir(exist_ok=True)
    report=dict(candidateSha256=sha(data),amplitude=amplitude,vertices=len(old),triangles=len(tris),changedVertices=sum(a!=b for a,b in zip(old,new)),weldedEdgeIncidence=dict(base_audit[0]),weldedVertices=base_audit[1],minAreaRatio=min(ratios),maxAreaRatio=max(ratios),minNormalCosine=min(cosines),uvsUnchanged=True,indicesUnchanged=True,paintUnchanged=True,heelRearBefore=heel_min(old),heelRearAfter=heel_min(new),floor=floor,hipDepthBefore=before,hipDepthAfter=after,depthProfile=[dict(y=y,before=original_depth[y],after=section(new,y)) for y in levels])
    (out/'geometry.json').write_text(json.dumps(report,indent=2))
    print('SE567_GEOMETRY_QA',json.dumps(report))
    # Diagnostic orthographic contact sheet (software raster preview, not a
    # substitute for the native OVH Chromium evidence).
    tex=Image.open(io.BytesIO(base64.b64decode(paint.split(',')[1]))).convert('RGB')
    w,h=tex.size; sheet=Image.new('RGB',(1500,1400),(18,23,35));d=ImageDraw.Draw(sheet)
    colors=[]
    for f in tris:
        u=sum(uv[2*i] for i in f)/3;v=sum(uv[2*i+1] for i in f)/3
        colors.append(tex.getpixel((min(w-1,max(0,int(u*w))),min(h-1,max(0,int((1-v)*h))))))
    for row,pts in enumerate((old,new)):
        for col,(name,ang) in enumerate((('FRONT',0),('SIDE',math.pi/2),('BACK',math.pi))):
            ca,sa=math.cos(ang),math.sin(ang)
            rot=[(x*ca-z*sa,y,x*sa+z*ca) for x,y,z in pts]
            for k in sorted(range(len(tris)),key=lambda k:sum(rot[i][2] for i in tris[k])):
                f=tris[k];n=cross(*(rot[i] for i in f))
                if n[2]<=0:continue
                light=.55+.45*n[2]/max(1e-9,norm(n))
                poly=[(col*500+250+rot[i][0]*112,row*700+665-rot[i][1]*130) for i in f]
                d.polygon(poly,fill=tuple(int(v*light) for v in colors[k]))
            d.text((col*500+18,row*700+15),('BASELINE' if row==0 else 'CANDIDATE')+' / '+name,fill='white')
    sheet.save(out/'geometry-contact-sheet.png')
if __name__=='__main__':main()
