#!/usr/bin/env python3
"""SE571: build reference-inspired android geometry and a non-overlapping 4K atlas."""
import base64,hashlib,io,json,math,os
from collections import Counter
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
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
  x*=1+.055*w*ga(y,2.36,.20)
 if 4.22<y<4.57 and z>0:
  w=smooth((z-.06)/.12)
  x*=1-.13*ga(y,4.32,.105)*smooth((z+.02)/.12)
  z-=.019*w*ga(y,4.32,.08)*ga(abs(x),.145,.06)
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
BU=list(zip(*[iter(m['uvs'])]*2))

def uvworld(u,v):
 for a,b,c in F:
  p,q,r=[BU[i] for i in (a,b,c)]
  d=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1])
  if abs(d)<1e-13:continue
  k=((q[1]-r[1])*(u-r[0])+(r[0]-q[0])*(v-r[1]))/d
  l=((r[1]-p[1])*(u-r[0])+(p[0]-r[0])*(v-r[1]))/d
  if min(k,l,1-k-l)>=-1e-6:return tuple(k*V[a][i]+l*V[b][i]+(1-k-l)*V[c][i] for i in range(3))
 raise ValueError(('landmark outside atlas',u,v))
eyes=[uvworld(u/4096,1-v/4096) for u,v in ((1991,334),(2100,333))]
mouth=uvworld(2046/4096,1-420/4096)
nose=uvworld(2046/4096,1-369/4096)
assert min(p[1] for p in eyes+[mouth,nose])>4.15,(eyes,mouth,nose)
# Local conforming edge split: shared physical UV seam edges split together.
# Preserve original UV coordinates and interpolate UVs for inserted vertices.
def subdivide(xlim,ylo,yhi,zlo):
 global F
 split=set()
 for f in F:
  for a,b in zip(f,f[1:]+f[:1]):
   x,y,z=mul(vadd(V[a],V[b]),.5)
   if abs(x)<xlim and ylo<y<yhi and z>zlo:split.add(tuple(sorted((V[a],V[b]))))
 mid={}
 def midpoint(a,b):
  k=tuple(sorted((a,b)))
  if k not in mid:
   mid[k]=len(V);V.append(tuple(round(v,6) for v in mul(vadd(V[a],V[b]),.5)))
   BU.append(mul(vadd(BU[a],BU[b]),.5))
  return mid[k]
 out=[]
 for f in F:
  a,b,c=f
  marks=[tuple(sorted((V[x],V[y]))) in split for x,y in ((a,b),(b,c),(c,a))]
  n=sum(marks)
  if not n:out.append(f)
  elif n==1:
   j=marks.index(True);a,b,c=f[j:]+f[:j];q=midpoint(a,b)
   out.extend(((a,q,c),(q,b,c)))
  elif n==2:
   j=(marks.index(False)+1)%3;a,b,c=f[j:]+f[:j];q=midpoint(a,b);r=midpoint(b,c)
   out.extend(((b,r,q),(a,q,c),(q,r,c)))
  else:
   q,r,t=midpoint(a,b),midpoint(b,c),midpoint(c,a)
   out.extend(((a,q,t),(q,b,r),(t,r,c),(q,r,t)))
 F=out
subdivide(.17,4.28,4.52,.13)
subdivide(.075,mouth[1]-.035,nose[1]+.018,.19)
# Detail displacement operates on the subdivided face, with a bounded normal gate.
baseface=V[:];count_before_detail=len(V)
for amplitude in (1,.8,.6,.4):
 detail=[]
 for x,y,z in baseface:
  if 4.22<y<4.59 and z>.10:
   w=smooth((z-.10)/.09);dx=x-mouth[0];dy=y-mouth[1]
   nx=x-nose[0];ny=y-nose[1]
   # Distinct upper lip, lower lip, central crease, nose bridge and alae.
   lip=.023*ga(dy,.011+.006*ga(abs(dx),.026,.013),.012)*ga(dx,0,.054)
   lip+=.025*ga(dy,-.016,.015)*ga(dx,0,.057)-.010*ga(dy,0,.006)*ga(dx,0,.065)
   nasal=.014*ga(ny,.035,.052)*ga(nx,0,.026)+.025*ga(ny,-.013,.023)*ga(nx,0,.033)
   nasal+=.014*ga(ny,-.026,.017)*ga(abs(nx),.033,.015)-.008*ga(ny,-.041,.014)*ga(abs(nx),.029,.013)
   chin=.012*ga(y,4.278,.045)*ga(x,0,.075)
   z+=amplitude*w*(lip+nasal+chin)
  detail.append((x,y,round(z,6)))
 cs=[];ar=[]
 for f in F:
  a,b=area(baseface,f),area(detail,f);l=math.sqrt(dot(a,a));k=math.sqrt(dot(b,b))
  ar.append(k/l);cs.append(dot(a,b)/(l*k))
 if min(cs)>.65 and min(ar)>.50 and max(ar)<2.8:V=detail;break
else:raise RuntimeError('Face sculpt distortion gate failed')
# Welded local smoothing: preserve the UV split positions and retain face detail.
unique=list(dict.fromkeys(baseface));lookup={p:i for i,p in enumerate(unique)}
ids=[lookup[p] for p in baseface];adj=[set() for p in unique]
for f in F:
 for a,b in zip(f,f[1:]+f[:1]):
  ia,ib=ids[a],ids[b]
  if ia!=ib:adj[ia].add(ib);adj[ib].add(ia)
q=[None]*len(unique)
for i,p in zip(ids,V):q[i]=p
pre_smooth=V[:]
def pass_smooth(q,lam):
 out=[]
 for i,(x,y,z) in enumerate(unique):
  w=smooth((y-4.22)/.07)*smooth((4.59-y)/.07)*smooth((z-.10)/.07)*smooth((.21-abs(x))/.06)
  if not w or not adj[i]:out.append(q[i]);continue
  near=sorted(adj[i]);avg=tuple(sum(q[j][d] for j in near)/len(near) for d in range(3))
  out.append(vadd(q[i],mul(sub(avg,q[i]),lam*w)))
 return out
for _ in range(3):
 q=pass_smooth(q,.32);q=pass_smooth(q,-.23)
candidate=[tuple(round(v,6) for v in q[i]) for i in ids]
smooth_cos=[];smooth_ratio=[]
for f in F:
 a,b=area(pre_smooth,f),area(candidate,f);l=math.sqrt(dot(a,a));k=math.sqrt(dot(b,b))
 smooth_cos.append(dot(a,b)/(l*k));smooth_ratio.append(k/l)
assert min(smooth_cos)>.80 and min(smooth_ratio)>.55 and max(smooth_ratio)<1.8
V=candidate
body_count=len(V)
print('SE574_LOCAL_FACE',json.dumps(dict(bodyVertices=body_count,faceAmplitude=amplitude,minCos=min(cs),minArea=min(ar))))
eyes=[uvworld(u/4096,1-v/4096) for u,v in ((1991,334),(2100,333))]
mouth=uvworld(2046/4096,1-420/4096);nose=uvworld(2046/4096,1-369/4096)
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
N=4096;body=3584;atlas=Image.new('RGB',(N,N),(22,24,35))
source=Image.open(io.BytesIO(base64.b64decode(part['uvPaintPNG'].split(',')[1]))).convert('RGB')
# Charcoal armor, warm metal edge trim and existing cyan/violet accents.
raw=np.asarray(source,dtype=np.float32);lum=raw.mean(2);rng=raw.max(2)-raw.min(2)
neutral=np.clip((lum-15)/160,0,1)
rgb=np.stack([19+56*neutral,21+54*neutral,32+65*neutral],2)
neon=np.clip((rng-55)/40,0,1)*np.clip((raw[:,:,2]-raw[:,:,1]-10)/35,0,1)
cyan=np.clip((raw[:,:,1]-raw[:,:,0]-40)/35,0,1)*np.clip((raw[:,:,2]-raw[:,:,0]-40)/35,0,1)
neon=np.maximum(neon,cyan)
rgb=rgb*(1-neon[...,None])+np.clip(raw*1.12,0,255)*neon[...,None]
mask=Image.fromarray(((lum>85)&(rng<65)).astype('uint8')*255)
edge=(np.asarray(mask.filter(ImageFilter.MaxFilter(5)),dtype=np.float32)-np.asarray(mask.filter(ImageFilter.MinFilter(5)),dtype=np.float32))/255
gold=np.stack([114+94*neutral,76+78*neutral,30+47*neutral],2)
strength=(edge*.85*(1-neon))[:,:,None]
rgb=rgb*(1-strength)+gold*strength
H,W=raw.shape[:2]
# Repaint front head in its actual UV chart with interpolated surface coordinates.
for f in F:
 world=np.array([V[i] for i in f]);uvp=np.array([(BU[i][0]*W,(1-BU[i][1])*H) for i in f])
 if world[:,1].min()<4.15 or world[:,2].max()<.075:continue
 x0=max(0,int(np.floor(uvp[:,0].min())));x1=min(W,int(np.ceil(uvp[:,0].max()))+1)
 y0=max(0,int(np.floor(uvp[:,1].min())));y1=min(H,int(np.ceil(uvp[:,1].max()))+1)
 if x1<=x0 or y1<=y0:continue
 a,b,c=uvp;d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
 if abs(d)<1e-10:continue
 xx,yy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
 u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/d
 v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/d
 inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
 xyz=u[...,None]*world[0]+v[...,None]*world[1]+(1-u-v)[...,None]*world[2]
 X,Y,Z=np.moveaxis(xyz,2,0);E=lambda t,c,w:np.exp(-((t-c)/w)**2)
 shade=15*E(Y,4.49,.18)+12*E(abs(X),.11,.08)-9*E(Y,4.27,.06)
 shade+=7*E(X,nose[0],.034)*E(Y,nose[1],.055)
 face=np.stack([49+shade,42+shade,63+shade],2)
 for ex,ey,ez in eyes:
  dx=X-ex;dy=Y-ey-.14*np.sign(ex)*dx
  eye=np.clip(1-((dx/.065)**2+(dy/.025)**2),0,1)
  w=np.clip(eye*8,0,1)
  face=face*(1-w[...,None])+np.array([14,12,25])*w[...,None]
  brow=E(dx,0,.061)*E(dy,.043,.013)*.60
  face=face*(1-brow[...,None])+np.array([32,17,49])*brow[...,None]
 dx=X-mouth[0];dy=Y-mouth[1]
 upper=E(dx,0,.055)*E(dy,.010+.004*E(abs(dx),.026,.013),.012)
 lower=E(dx,0,.056)*E(dy,-.014,.015)
 lip=np.clip(upper+lower,0,1)
 sep=E(dx,0,.055)*E(dy,0,.004)
 face=face*(1-lip[...,None])+np.array([139,48,126])*lip[...,None]
 face=face*(1-sep[...,None]*.8)+np.array([23,9,29])*sep[...,None]*.8
 fade=np.clip((Z-.065)/.07,0,1)*np.clip((Y-4.21)/.055,0,1)*np.clip((4.68-Y)/.08,0,1)*inside
 block=rgb[y0:y1,x0:x1];rgb[y0:y1,x0:x1]=block*(1-fade[...,None])+face*fade[...,None]
painted=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
atlas.paste(painted.resize((body,body),Image.Resampling.LANCZOS),(0,0))
U=[(u*.875,v*.875+.125) for u,v in BU]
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
 k=len(charts);cell=112;cols=4
 assert k<cols*36
 px=3584+(k%cols)*cell;py=(k//cols)*cell;pad=8
 lo,hi=palette[mat];d=ImageDraw.Draw(atlas)
 for j in range(cell):
  t=.55+.34*math.cos((j/(cell-1)-.32)*math.pi*1.4)
  c=tuple(int(a+(b-a)*max(0,min(1,t))) for a,b in zip(lo,hi))
  d.line((px,py+j,px+cell-1,py+j),fill=c)
 off=len(V);V.extend(tuple(round(a,6) for a in p) for p in points)
 U.extend(((px+pad+a*(cell-2*pad))/N,1-(py+pad+(1-b)*(cell-2*pad))/N) for a,b in uv)
 faces.extend(tuple(off+i for i in f) for f in fs)
 charts.append(dict(name=name,material=mat,rect=[px,py,cell,cell],vertices=len(points),triangles=len(fs)))
def ellipsoid(name,c,r,mat,axis='z',angle=0,n=12,rings=3,tilt=(0,0)):
 # Two disk charts sharing an exact equator in physical space.
 components.append(name)
 def world(p):
  x,y,z=p;x,y=x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)
  if axis=='x':x,z=z,-x
  z+=tilt[0]*x+tilt[1]*y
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
  if closed:
   ext=[max(p[d] for p in path)-min(p[d] for p in path) for d in range(3)]
   ref=tuple(float(d==ext.index(min(ext))) for d in range(3))
  else:ref=(0,0,1)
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
def drape(s):
 # Sculpted convex cloth panel. Gold edge is the actual bevel, not a floating tube.
 name='Tapered hip sash '+str(s);components.append(name)
 xy=[(.30,2.43),(.46,2.38),(.55,2.13),(.51,1.83),(.38,1.60),(.31,1.86),(.27,2.15)]
 xmid=sum(x for x,y in xy)/len(xy);ymid=sum(y for x,y in xy)/len(xy)
 xy=[(s*x,y) for x,y in xy];center=(s*xmid,ymid)
 def zf(x,y):return .16+.03*ga(y,2.15,.30)-.06*(abs(x)-.32)/.23
 rings=[]
 for scale,delta in ((.91,.013),(1,0),(.91,-.025)):
  rings.append([(center[0]+scale*(x-center[0]),center[1]+scale*(y-center[1]),zf(x,y)+delta) for x,y in xy])
 for ring,sg in ((rings[0],1),(rings[-1],-1)):
  c=(center[0],center[1],sum(p[2] for p in ring)/len(ring)+.010*sg)
  pts=[c]+ring;uv=[((p[0]-center[0])/.37+.5,(p[1]-ymid)/.94+.5) for p in pts]
  tri=[(0,1+k,1+(k+1)%len(ring)) for k in range(len(ring))]
  chart(pts,uv,tri,'cloth',name+' cloth face',lambda f:(0,0,sg))
 n=len(xy);pts=[];uv=[];tri=[]
 for i,ring in enumerate(rings):
  for k in range(n+1):
   pts.append(ring[k%n]);uv.append((k/n,i/2))
 for i in range(2):
  for k in range(n):
   a=i*(n+1)+k;b=a+n+1;tri.extend(((a,b,b+1),(a,b+1,a+1)))
 def outward(f):
  p=tuple(sum(pts[i][d] for i in f)/3 for d in range(3))
  return (p[0]-center[0],p[1]-center[1],.2 if min(f)<n+1 else -.2)
 chart(pts,uv,tri,'gold',name+' bevel',outward)
def boot(s):
 # Actual closed boot base following the SE570 foot's measured envelope.
 name='Fitted armored boot sole '+str(s);components.append(name)
 outline=[(-.070,-.103),(.070,-.103),(.104,-.035),(.111,.11),(.119,.25),(.102,.36),(.060,.442),(0,.468),(-.060,.442),(-.102,.36),(-.119,.25),(-.111,.11),(-.104,-.035)]
 c=s*.326;floor=.039201
 def top(z):return .096+.063*smooth((.10-z)/.22)+.018*smooth((z-.36)/.108)
 # Beveled top, dark underside and gold side wall.
 rings=[]
 for scale,stage in ((.90,0),(1,1),(.92,2)):
  ring=[]
  for dx,z in outline:
   xx=c+s*dx*scale;zz=.17+(z-.17)*scale
   y=floor if stage==0 else floor+.030 if stage==1 else top(z)
   ring.append((xx,y,zz))
  rings.append(ring)
 n=len(outline)
 for ring,sg in ((rings[0],-1),(rings[-1],1)):
  center=(c,sum(p[1] for p in ring)/n,.17)
  pts=[center]+ring;uv=[((p[0]-c)/.27+.5,(p[2]-.17)/.65+.5) for p in pts]
  tri=[(0,1+k,1+(k+1)%n) for k in range(n)]
  chart(pts,uv,tri,'graphite',name+' tread' if sg<0 else name+' upper',lambda f:(0,sg,0))
 pts=[];uv=[];tri=[]
 for i,ring in enumerate(rings):
  for k in range(n+1):pts.append(ring[k%n]);uv.append((k/n,i/2))
 for i in range(2):
  for k in range(n):
   a=i*(n+1)+k;b=a+n+1;tri.extend(((a,b,b+1),(a,b+1,a+1)))
 def outward(f):
  p=tuple(sum(pts[i][d] for i in f)/3 for d in range(3))
  return (p[0]-c,0,p[2]-.17)
 chart(pts,uv,tri,'gold',name+' bevel',outward)
def fpath(xys,offset=.012):return [(x,y,front(x,y)+offset) for x,y in xys]
# Crown, temple ornament, and cyan eyes.
for s in (-1,1):
 ellipsoid('Temple gold housing '+str(s),(s*.239,4.49,.008),(.109,.117,.045),'gold','x')
 ellipsoid('Temple violet lens '+str(s),(s*.276,4.49,.008),(.064,.074,.026),'violet','x',n=10,rings=2)
 x,y,_=min(eyes,key=lambda p:abs(p[0]-s*.1))
 z=front(x,y);tilt=((front(x+.015,y)-front(x-.015,y))/.03,(front(x,y+.015)-front(x,y-.015))/.03)
 ellipsoid('Eye lens '+str(s),(x,y,z+.002),(.054,.014,.010),'cyan',angle=s*.14,n=10,rings=2,tilt=tilt)
 tube('Crown swept trim '+str(s),fpath([(0,4.61),(s*.075,4.625),(s*.145,4.60),(s*.195,4.55)],.012),.012,'gold')
ellipsoid('Forehead jewel bezel',(0,4.60,front(0,4.60)+.012),(.052,.064,.024),'gold',angle=math.pi/4,n=8,rings=2)
ellipsoid('Forehead violet jewel',(0,4.60,front(0,4.60)+.032),(.033,.043,.019),'violet',angle=math.pi/4,n=8,rings=2)
# Armored shoulder cap, bracers, knee housing, heel and hip sash.
for s in (-1,1):
 ellipsoid('Shoulder gold cap '+str(s),(s*.56,3.80,0),(.245,.117,.183),'gold',angle=-s*.16)
 ellipsoid('Shoulder graphite shell '+str(s),(s*.56,3.855,0),(.210,.090,.158),'graphite',angle=-s*.16)
 for j,x in enumerate((1.89,2.04)):
  tube('Wrist cuff '+str(s)+' '+str(j),[(s*x,3.65+.109*math.cos(k*math.tau/12),.111*math.sin(k*math.tau/12)) for k in range(12)],.018,'gold',True)
 x=s*.32;y=1.29
 ellipsoid('Knee bezel '+str(s),(x,y,front(x,y)+.012),(.094,.113,.038),'gold',n=10,rings=2)
 ellipsoid('Knee lens '+str(s),(x,y,front(x,y)+.047),(.058,.074,.023),'violet',n=10,rings=2)
 drape(s)
 tube('Hip gold border '+str(s),fpath([(0,2.25),(s*.18,2.38),(s*.33,2.43),(s*.415,2.34)],.035),.018,'gold')
 boot(s)
 tube('Boot ankle trim '+str(s),[(s*.326+.092*math.cos(k*math.tau/12),.39,.099*math.sin(k*math.tau/12)) for k in range(12)],.012,'gold',True)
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
manifest.update(candidate='se574-synthia-smoothed-face-fitted-boots-qa-only',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']))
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
report=dict(vertices=len(V),triangles=len(faces),bodyVertices=body_count,facialSubdivisionVertices=body_count-len(B),faceDetailAmplitude=amplitude,faceSmoothingMinCos=min(smooth_cos),faceSmoothingMinArea=min(smooth_ratio),components=components,accessoryCharts=charts,textureSize=[N,N],minBodyAreaRatio=min(rat),minBodyNormalCosine=min(cos),physicalEdgeIncidence=dict(Counter(edges.values())),bodyUVTransform=[.875,.125],mappedEyes=eyes,mappedMouth=mouth,mappedNose=nose,sceneSha256=sha(new[S]))
(out/'geometry.json').write_text(json.dumps(report,indent=2));guide.save(out/'uv-guide.png');atlas.resize((1536,1536)).save(out/'skin-preview.png')
(out/'SYNTHIA-SE574.swyrl.json').write_bytes(new[S]);(out/'SYNTHIA-SE574-UV-4096.png').write_bytes(texture)
print('SE574_CHARACTER_QA',json.dumps({k:v for k,v in report.items() if k!='accessoryCharts'}))
