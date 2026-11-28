#!/usr/bin/env python3
"""SE571: build reference-inspired android geometry and a non-overlapping 4K atlas."""
import base64,hashlib,io,json,math,os
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def vadd(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):return mul(a,1/math.sqrt(dot(a,a)))
def smooth(x):
 x=max(0,min(1,x));return x*x*(3-2*x)
def ga(x,c,w):return math.exp(-((x-c)/w)**2)
def png(im):
 b=io.BytesIO();im.save(b,format='PNG',compress_level=7);return b.getvalue()
old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
assert sha(old[S])=='a9532ab698bee5a73e084d16c3ff4a606689d63c4cd612bd2cd2d5638472591f'
scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
B=list(zip(*[iter(m['positions'])]*3));F=list(zip(*[iter(m['indices'])]*3))
assert len(B)==6418
def sculpt(p):
 x,y,z=p
 if 2.20<y<3.65 and abs(x)<.52:
  w=smooth((.52-abs(x))/.15)
  x*=1+w*(.065*ga(y,2.37,.23)-.045*ga(y,2.92,.23))
  z+=.025*w*smooth(z/.18)*ga(y,3.4,.19)*ga(abs(x),.19,.115)
 if 4.22<y<4.57 and z>0:
  w=smooth((z-.06)/.12)
  # Cupid's bow, lower lip and the narrow separation between them.
  xx=abs(x)
  z+=w*(.015*ga(y,4.351+.010*ga(xx,.035,.019),.019)*ga(xx,0,.075)
         +.016*ga(y,4.316,.022)*ga(xx,0,.068)
         -.009*ga(y,4.334,.012)*ga(xx,0,.064)
         +.012*ga(y,4.401,.033)*ga(xx,.038,.026))
 return tuple(round(a,6) for a in (x,y,z))
V=[sculpt(p) for p in B]
def area(v,f):
 a,b,c=[v[i] for i in f];return cross(sub(b,a),sub(c,a))
rat=[];cos=[]
for f in F:
 a,b=area(B,f),area(V,f);n=math.sqrt(dot(a,a));q=math.sqrt(dot(b,b));rat.append(q/n);cos.append(dot(a,b)/(n*q))
assert min(rat)>.65 and max(rat)<1.7 and min(cos)>.75,(min(rat),max(rat),min(cos))
def front(x,y):
 vals=[]
 for a,b,c in F:
  p,q,r=V[a],V[b],V[c]
  d=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1])
  if abs(d)<1e-10:continue
  u=((q[1]-r[1])*(x-r[0])+(r[0]-q[0])*(y-r[1]))/d
  v=((r[1]-p[1])*(x-r[0])+(p[0]-r[0])*(y-r[1]))/d
  if min(u,v,1-u-v)>=-1e-6:vals.append(u*p[2]+v*q[2]+(1-u-v)*r[2])
 return max(vals) if vals else .10
# Keep original anatomical charts and exact paint alignment in a 3072px region.
N=4096;body=3072;atlas=Image.new('RGB',(N,N),(22,24,35))
source=Image.open(io.BytesIO(base64.b64decode(part['uvPaintPNG'].split(',')[1]))).convert('RGB')
atlas.paste(source.resize((body,body),Image.Resampling.NEAREST),(0,0))
U=[(m['uvs'][i]*.75,m['uvs'][i+1]*.75+.25) for i in range(0,len(m['uvs']),2)]
faces=F[:];charts=[];components=[]
palette={'gold':((101,61,20),(245,200,105)), 'graphite':((23,27,41),(102,113,140)), 'violet':((59,12,100),(226,56,255)), 'cyan':((0,86,115),(125,255,255)), 'cloth':((30,13,61),(120,42,170)), 'lip':((47,18,51),(141,59,125))}
def chart(points,uv,tri,mat,name,normal):
 # Each chart has a separate padded cell; orient UVs consistently with outward triangles.
 fs=[]
 for f in tri:
  a,b,c=[points[i] for i in f];n=cross(sub(b,a),sub(c,a))
  target=normal(f)
  if dot(n,target)<0:f=(f[0],f[2],f[1])
  fs.append(f)
 def signed(f):
  a,b,c=[uv[i] for i in f];return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 signs=[signed(f) for f in fs]
 assert min(abs(a) for a in signs)>1e-9,(name,'degenerate UV')
 if max(signs)<0:uv=[(1-a,b) for a,b in uv]
 else:assert min(signs)>0,(name,'mixed UV winding')
 k=len(charts);cell=112;cols=9
 assert k<cols*36
 px=3072+(k%cols)*cell;py=(k//cols)*cell;pad=8
 lo,hi=palette[mat];d=ImageDraw.Draw(atlas)
 for j in range(cell):
  t=.55+.34*math.cos((j/(cell-1)-.32)*math.pi*1.4)
  c=tuple(int(a+(b-a)*max(0,min(1,t))) for a,b in zip(lo,hi))
  d.line((px,py+j,px+cell-1,py+j),fill=c)
 off=len(V);V.extend(tuple(round(a,6) for a in p) for p in points)
 U.extend(((px+pad+a*(cell-2*pad))/N,1-(py+pad+(1-b)*(cell-2*pad))/N) for a,b in uv)
 faces.extend(tuple(off+i for i in f) for f in fs)
 charts.append(dict(name=name,material=mat,rect=[px,py,cell,cell],vertices=len(points),triangles=len(fs)))
def ellipsoid(name,c,r,mat,axis='z',angle=0,n=12,rings=3):
 # Two disk charts sharing an exact equator in physical space.
 components.append(name)
 def world(p):
  x,y,z=p;x,y=x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)
  if axis=='x':x,z=z,-x
  return vadd(c,(x,y,z))
 for side in (1,-1):
  pts=[world((0,0,side*r[2]))];uv=[(.5,.5)];tri=[]
  for j in range(1,rings+1):
   th=j*math.pi/(2*rings);rr=math.sin(th);zz=side*r[2]*math.cos(th) if j<rings else 0
   for k in range(n):
    t=2*math.pi*k/n;pts.append(world((r[0]*rr*math.cos(t),r[1]*rr*math.sin(t),zz)))
    uv.append((.5+.48*j/rings*math.cos(t),.5+.48*j/rings*math.sin(t)))
  for k in range(n):tri.append((0,1+k,1+(k+1)%n))
  for j in range(rings-1):
   for k in range(n):
    a=1+j*n+k;b=1+j*n+(k+1)%n;tri.extend(((a,b,b+n),(a,b+n,a+n)))
  chart(pts,uv,tri,mat,name+(' front' if side==1 else ' rear'),lambda f:sub(tuple(sum(pts[i][j] for i in f)/3 for j in range(3)),c))
def tube(name,path,r,mat,closed=False,n=6):
 components.append(name);L=len(path);pts=[];uv=[];tri=[]
 for i,p in enumerate(path):
  tangent=unit(sub(path[(i+1)%L] if closed or i<L-1 else p,path[(i-1)%L] if closed or i>0 else p))
  ref=(0,0,1) if abs(tangent[2])<.85 else (0,1,0)
  a=unit(cross(tangent,ref));b=cross(tangent,a)
  for k in range(n):
   t=k*2*math.pi/n;pts.append(vadd(p,mul(vadd(mul(a,math.cos(t)),mul(b,math.sin(t))),r)))
 # Duplicate longitudinal seam and, for a closed path, terminal ring.
 q=[];u=[]
 for i in range(L+int(closed)):
  for k in range(n+1):
   q.append(pts[(i%L)*n+k%n]);u.append((i/(L-1+int(closed)),k/n))
 for i in range(L-1+int(closed)):
  for k in range(n):
   a=i*(n+1)+k;b=a+n+1;tri.extend(((a,b,b+1),(a,b+1,a+1)))
 def outward(f):
  return tuple(sum(q[i][d]-path[(i//(n+1))%L][d] for i in f)/3 for d in range(3))
 chart(q,u,tri,mat,name+' band',outward)
 if not closed:
  for end in (0,L-1):
   q=[path[end]]+pts[end*n:(end+1)*n];u=[(.5,.5)]+[(.5+.48*math.cos(2*math.pi*k/n),.5+.48*math.sin(2*math.pi*k/n)) for k in range(n)]
   tri=[(0,1+k,1+(k+1)%n) for k in range(n)]
   normal=unit(sub(path[end],path[1 if end==0 else L-2]))
   chart(q,u,tri,mat,name+' cap',lambda f:normal)
def fpath(xys,offset=.012):return [(x,y,front(x,y)+offset) for x,y in xys]
# Crown, temple ornament, and cyan eyes.
for s in (-1,1):
 ellipsoid('Temple gold housing '+str(s),(s*.239,4.49,.008),(.109,.117,.045),'gold','x')
 ellipsoid('Temple violet lens '+str(s),(s*.276,4.49,.008),(.064,.074,.026),'violet','x',n=10,rings=2)
 x=s*.105;y=4.48
 ellipsoid('Eye lens '+str(s),(x,y,front(x,y)+.006),(.060,.018,.014),'cyan',angle=s*.20,n=10,rings=2)
 tube('Crown swept trim '+str(s),fpath([(0,4.61),(s*.075,4.625),(s*.145,4.60),(s*.195,4.55)],.012),.012,'gold')
ellipsoid('Forehead jewel bezel',(0,4.60,front(0,4.60)+.012),(.052,.064,.024),'gold',angle=math.pi/4,n=8,rings=2)
ellipsoid('Forehead violet jewel',(0,4.60,front(0,4.60)+.032),(.033,.043,.019),'violet',angle=math.pi/4,n=8,rings=2)
# Armored shoulder cap, bracers, knee housing, heel and hip sash.
for s in (-1,1):
 ellipsoid('Shoulder gold cap '+str(s),(s*.56,3.80,0),(.215,.105,.174),'gold',angle=-s*.16)
 ellipsoid('Shoulder graphite shell '+str(s),(s*.56,3.855,0),(.181,.084,.151),'graphite',angle=-s*.16)
 for j,x in enumerate((1.89,2.04)):
  tube('Wrist cuff '+str(s)+' '+str(j),[(s*x,3.65+.109*math.cos(k*math.tau/12),.111*math.sin(k*math.tau/12)) for k in range(12)],.018,'gold',True)
 x=s*.32;y=1.29
 ellipsoid('Knee bezel '+str(s),(x,y,front(x,y)+.012),(.094,.113,.038),'gold',n=10,rings=2)
 ellipsoid('Knee lens '+str(s),(x,y,front(x,y)+.047),(.058,.074,.023),'violet',n=10,rings=2)
 ellipsoid('Hip drape '+str(s),(s*.375,2.13,.134),(.133,.32,.072),'cloth',angle=-s*.20)
 tube('Hip gold border '+str(s),fpath([(0,2.25),(s*.18,2.38),(s*.33,2.43),(s*.415,2.34)],.035),.018,'gold')
 tube('Boot sole trim '+str(s),[(s*.326+.126*math.cos(k*math.tau/14),.079,.156+.263*math.sin(k*math.tau/14)) for k in range(14)],.016,'gold',True)
# Collar and central chest core.
tube('Neck collar',[(.149*math.cos(k*math.tau/16),4.025,.139*math.sin(k*math.tau/16)) for k in range(16)],.019,'gold',True)
z=front(0,3.44)
ellipsoid('Chest reactor bezel',(0,3.44,z+.015),(.108,.117,.039),'gold')
ellipsoid('Chest violet core',(0,3.44,z+.047),(.073,.079,.028),'violet')
z=front(0,2.28)
ellipsoid('Pelvis jewel bezel',(0,2.28,z+.031),(.071,.075,.029),'gold',angle=math.pi/4,n=8,rings=2)
ellipsoid('Pelvis violet jewel',(0,2.28,z+.055),(.041,.048,.021),'violet',angle=math.pi/4,n=8,rings=2)
assert len(V)<=9000 and len(faces)<=16000,(len(V),len(faces))
# Physical welded edge counts: preserve closed body and closed individual ornaments.
edges=Counter(tuple(sorted((V[a],V[b]))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
assert set(edges.values())=={2},Counter(edges.values())
assert all(dot(area(V,f),area(V,f))>1e-15 for f in faces)
m.update(positions=[v for p in V for v in p],uvs=[v for p in U for v in p],indices=[i for f in faces for i in f])
texture=png(atlas);assert len(texture)<8*1024*1024
part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceW=N,uvPaintSourceH=N,uvPaintSourceBytes=len(texture),uvPaintMaxSize=0,color='#ffffff')
part['name']='SYNTHIA · articulated android sculpt'
# Native model's actual UV boundary guide (not a hand-drawn mockup).
guide=Image.new('RGB',(2048,2048),'white');d=ImageDraw.Draw(guide)
ue=Counter(tuple(sorted((U[a],U[b]))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
for (a,b),count in ue.items():
 if count==1:d.line([(a[0]*2047,(1-a[1])*2047),(b[0]*2047,(1-b[1])*2047)],fill='#0f172a',width=2)
new={S:(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode(),P:texture,G:png(guide)}
manifest=json.loads((R/'manifest.json').read_text())
for k,b in new.items():
 (R/'overlay'/k).write_bytes(b)
 # The live baseline is the original verified textured starter, NOT SE570 candidate.
 rec=manifest['assets'][k];manifest['assets'][k]={'baselineGitBlobSha1':rec['baselineGitBlobSha1'],'sha256':sha(b),'bytes':len(b)}
manifest.update(candidate='se571-synthia-armor-uv-qa-only',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']))
(R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
anchor='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
s=clean.decode();assert s.count(anchor)==1
s=s.replace(anchor,Path('scripts/ovh_humanoid_geometry_fixture_se571.js').read_text()+'\n'+anchor,1)
runtime.write_text(s);rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js']
rt['assets']['swrlz-engine-v11.552.js']={'sha256':sha(runtime.read_bytes()),'bytes':runtime.stat().st_size}
rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True
rt['browserReceipt']={'realStarterCard':False,'errors':['Character candidate awaiting visual approval']}
(T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
out=Path('geometry-evidence');out.mkdir(exist_ok=True)
report=dict(vertices=len(V),triangles=len(faces),bodyVertices=len(B),components=components,accessoryCharts=charts,textureSize=[N,N],minBodyAreaRatio=min(rat),minBodyNormalCosine=min(cos),physicalEdgeIncidence=dict(Counter(edges.values())),bodyUVTransform=[.75,.25],sceneSha256=sha(new[S]))
(out/'geometry.json').write_text(json.dumps(report,indent=2));guide.save(out/'uv-guide.png');atlas.resize((1536,1536)).save(out/'skin-preview.png')
print('SE571_CHARACTER_QA',json.dumps({k:v for k,v in report.items() if k!='accessoryCharts'}))
