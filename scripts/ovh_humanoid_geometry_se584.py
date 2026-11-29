#!/usr/bin/env python3
"""SE584: refine facial profile, helmet, pelvis, rear arms and layered armor after Chromium review."""
import hashlib,json,math,os,io,base64
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
BASE='748d2f564b394d27bed7c3d2b1e66dc77bf99e81'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def ga(x,c,w):return np.exp(-((x-c)/w)**2)
def line(x,w):return 1-smooth((abs(x)-w*.5)/(w*.8))
def color_mix(c,d,w):return c*(1-w[...,None])+np.asarray(d)*w[...,None]
def geom(p,f):
 q=p.copy();y=p[:,1]
 # Fill the intermediate cranial rings but preserve the apex. The dome
 # gains a rounded shoulder and a horizontal tangent near its highest point.
 q[:,1]+=.020*ga(y,4.710,.036)*smooth((4.756645-y)/.018)*smooth((y-4.60)/.07)
 q=np.round(q,6)
 a=p[f];b=q[f];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nn=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);nl=np.linalg.norm(n,axis=1);ll=np.linalg.norm(nn,axis=1)
 ratios=ll/nl;cos=(n*nn).sum(1)/(nl*ll)
 assert ratios.min()>.8 and ratios.max()<1.4 and cos.min()>.85
 def inc(a):return Counter(tuple(sorted((tuple(a[i]),tuple(a[j])))) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
 assert set(inc(q).values())=={2} and len(inc(q))==len(inc(p))==22953
 assert abs(q[:,1].max()-y.max())<1e-6
 return q,dict(changedVertices=int(np.any(p!=q,axis=1).sum()),minAreaRatio=float(ratios.min()),maxAreaRatio=float(ratios.max()),minNormalCosine=float(cos.min()),crownHeight=float(y.max()),closedEdges=22953)
def paint(p,uv,f,src):
 H,W=src.shape[:2];out=src.copy();occupied=np.zeros((H,W),bool);modified=np.zeros_like(occupied)
 # Cross sections of the actual anatomical legs, independent of UV orientation.
 ys=np.arange(.33,2.22,.025);cx=[];cz=[];rx=[];rz=[]
 body=p[:6763];leg=body[(body[:,0]>0)&(body[:,1]<2.23)]
 for y in ys:
  dy=abs(leg[:,1]-y);v=leg[dy<=max(.042,dy.min()+.014)]
  a,b=v[:,0].min(),v[:,0].max();c,d=v[:,2].min(),v[:,2].max()
  cx.append((a+b)/2);cz.append((c+d)/2);rx.append(max(.06,(b-a)/2));rz.append(max(.06,(d-c)/2))
 # Smooth the measured cross-section profiles, avoiding ring-to-ring jitter
 # in the projected leg panel borders.
 def soften(v):
  a=np.pad(np.asarray(v),(4,4),mode='edge')
  return np.convolve(a,np.array([1,2,3,4,5,4,3,2,1])/25,mode='valid')
 cx,cz,rx,rz=map(soften,(cx,cz,rx,rz))
 def base(shade):return np.stack([39+shade,40+shade,55+shade],2)
 gold=np.array([195,143,67]);gold_hi=np.array([238,193,109]);cyan=np.array([31,221,239]);violet=np.array([159,45,211])
 counts=Counter()
 for ids in f:
  a,b,c=uv[ids]*[W,-H]+[0,H]
  x0=max(0,int(np.floor(min(a[0],b[0],c[0]))));x1=min(W,int(np.ceil(max(a[0],b[0],c[0])))+1)
  y0=max(0,int(np.floor(min(a[1],b[1],c[1]))));y1=min(H,int(np.ceil(max(a[1],b[1],c[1])))+1)
  if x1<=x0 or y1<=y0:continue
  xx,yy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5);d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  assert abs(d)>1e-10
  u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/d;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/d
  inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
  sl=np.s_[y0:y1,x0:x1];occupied[sl]|=inside
  X,Y,Z=np.moveaxis(u[...,None]*p[ids[0]]+v[...,None]*p[ids[1]]+(1-u-v)[...,None]*p[ids[2]],2,0);A=abs(X);old=src[sl].astype(float)
  c=old.copy();weight=np.zeros_like(X);region='preserved'
  if ids.max()<6763:
   # Repaint upper body and limbs with clean, continuous anatomical lines.
   theta=np.arctan2(X/.40,Z/.23);ang=abs(theta)
   torso=smooth((Y-2.15)/.16)*smooth((4.18-Y)/.18)*smooth((.58-A)/.14)
   shade=9*np.cos(theta*2)+8*ga(Y,3.40,.29)
   tc=base(shade)
   # Central chest plates and waist rails, matching front/back but with a rear spine.
   band=np.zeros_like(X)
   for h in (2.55,2.78,3.00):
    band=np.maximum(band,line(Y-(h+.15*np.minimum(ang,math.pi-ang)),.015))
   chest=line(Y-(3.25+.34*np.minimum(ang,math.pi-ang)),.021)*smooth((Y-3.10)/.12)
   collar=line(Y-(3.96-.24*np.minimum(ang,math.pi-ang)),.017)
   rail=line(np.minimum(ang,math.pi-ang)-(.37+.15*ga(Y,3.35,.22)),.022)
   belt=line(Y-(2.31+.13*np.minimum(ang,math.pi-ang)),.022)
   rim=np.maximum.reduce([band,chest,collar,rail,belt]);tc=color_mix(tc,gold,rim)
   # Layered metal borders: a dark recess, wide gold band and fine highlight.
   inset=line(Y-(3.25+.34*np.minimum(ang,math.pi-ang))-.034,.018)*smooth((Y-3.10)/.12)
   tc=color_mix(tc,[91,62,29],inset*.85)
   tc=color_mix(tc,gold_hi,.45*rim)
   breast=ga(Y,3.43,.19)*ga(np.minimum(ang,math.pi-ang),.48,.32)
   tc=color_mix(tc,[86,82,101],breast*.80)
   px=(A-.205)/.176;py=(Y-3.43)/.202
   # Angular, bevelled armor plates in place of the two circular rings.
   ellipse=(abs(px+.14*py)**1.45+abs(py)**1.45)**(1/1.45)
   frontPlate=smooth((Z-.08)/.14)*smooth((A-.035)/.06)
   tc=color_mix(tc,[13,13,24],line(ellipse-1.10,.04)*frontPlate*.85)
   tc=color_mix(tc,gold,line(ellipse-1.0,.045)*frontPlate)
   tc=color_mix(tc,gold_hi,line(ellipse-.94,.015)*frontPlate*.85)
   coreAccent=ga(A,.133,.026)*ga(Y,3.49,.026)*frontPlate
   tc=color_mix(tc,cyan,coreAccent*.95)
   # Mask old intersecting chest V within the shaped armor panel.
   interior=smooth((.92-ellipse)/.17)*frontPlate
   faceplate=base(18+12*ga(Y,3.46,.14)+9*ga(A,.22,.12))
   faceplate=color_mix(faceplate,[13,15,28],line(ellipse-.73,.025)*.65)
   faceplate=color_mix(faceplate,cyan,coreAccent*.95)
   tc=color_mix(tc,faceplate,interior*.95)
   midline=np.minimum(ang,math.pi-ang)
   vio=ga(midline,.98,.21)*smooth((Y-3.02)/.21)*smooth((3.72-Y)/.16)
   tc=color_mix(tc,[93,23,135],vio*.58)
   tc=color_mix(tc,[240,91,250],line(midline-.99,.024)*vio*.7)
   spine=line(np.minimum(ang,math.pi-ang),.026)*smooth((Y-2.35)/.16)*smooth((3.89-Y)/.17)
   rib=line(np.minimum(ang,math.pi-ang)-(.92+.13*ga(Y,3.25,.28)),.035)*smooth((Y-2.65)/.25)*smooth((3.68-Y)/.17)
   tc=color_mix(tc,cyan,spine);tc=color_mix(tc,violet,.85*rib)
   c=color_mix(c,tc,torso);weight=np.maximum(weight,torso)
   arm=smooth((A-.47)/.18)*smooth((2.38-A)/.14)*smooth((Y-3.12)/.18)*smooth((4.12-Y)/.20)
   phi=np.arctan2(Y-3.65,Z);ar=abs(phi);ar=np.minimum(ar,math.pi-ar);ac=base(8*np.cos(phi*2)+4*np.cos(A*8))
   panel=line(ar-(.65+.16*np.cos(A*7)),.035)
   stripe=np.maximum(line(A-1.14,.013),line(A-1.84,.013));panel=np.maximum(panel,stripe)
   ac=color_mix(ac,gold,panel)
   ac=color_mix(ac,violet,line(ar-1.02,.10)*smooth((A-.70)/.17)*smooth((1.72-A)/.19))
   ac=color_mix(ac,cyan,line(ar-.35,.038)*smooth((A-1.22)/.12)*smooth((1.85-A)/.13))
   c=color_mix(c,ac,arm);weight=np.maximum(weight,arm)
   # Clean the rear leg plates and restore cyan shin lines and violet accents.
   lx=np.interp(Y,ys,cx);lz=np.interp(Y,ys,cz)
   la=np.arctan2((A-lx)/np.interp(Y,ys,rx),(Z-lz)/np.interp(Y,ys,rz));l=abs(la);lf=np.minimum(l,math.pi-l)
   lw=smooth((Y-.35)/.16)*smooth((2.23-Y)/.17)
   lc=base(6*np.cos(la)+4*np.cos(Y*5))
   side=smooth((lf-.85)/.13);lc=color_mix(lc,[23,26,39],side*.85)
   edge=.89+.15*ga(Y,.90,.23)+.16*ga(Y,1.80,.24)
   trim=line(lf-edge,.027)
   for h,sg in ((.52,1),(1.50,1),(1.97,-1)):
    trim=np.maximum(trim,line(Y-(h+sg*.10*np.minimum(lf,1.3)),.012)*smooth((1.10-lf)/.16))
   # Distinct dark inset, raised plate face and metallic perimeter.
   plate=ga(lf,.39,.44)*(.55+.28*ga(Y,1.78,.22)+.18*ga(Y,.84,.23))
   lc=color_mix(lc,[75,73,91],plate*.70)
   lc=color_mix(lc,[12,13,24],line(lf-edge+.075,.035)*.8)
   lc=color_mix(lc,gold,trim)
   lc=color_mix(lc,gold_hi,line(lf-edge-.027,.010)*.78)
   lower=smooth((Y-.48)/.12)*smooth((1.14-Y)/.16)
   upper=smooth((Y-1.49)/.16)*smooth((2.04-Y)/.18)
   lc=color_mix(lc,cyan,line(lf-(.19+.16*ga(Y,.83,.17)),.032)*lower)
   lc=color_mix(lc,violet,line(lf-(.62+.07*np.cos(Y*7)),.06)*upper)
   c=color_mix(c,lc,lw);weight=np.maximum(weight,lw)
   # Dedicated pelvis paint replaces the residual old UV pattern in the overlap.
   pw=smooth((Y-1.95)/.13)*smooth((2.48-Y)/.16)*smooth((.69-A)/.10)
   pc=base(7*np.cos(theta*2));hipline=line(Y-(2.27+.10*np.minimum(ang,math.pi-ang)),.012)
   pc=color_mix(pc,gold,hipline);pc=color_mix(pc,violet,line(np.minimum(ang,math.pi-ang)-.74,.028)*ga(Y,2.26,.12)*.65)
   c=color_mix(c,pc,pw);weight=np.maximum(weight,pw)
   # Boots and gloves no longer carry the noisy fragmented original gold paint.
   boot=smooth((.48-Y)/.10);bc=base(7*ga(Z,.25,.18)+5*np.cos(la))
   shoe=line(Y-(.10+.18*smooth((.26-Z)/.32)),.012)
   centerline=line(A-.326,.012)*smooth((Z+.06)/.12)
   bc=color_mix(bc,gold,shoe);bc=color_mix(bc,violet,centerline*.80);bc=color_mix(bc,cyan,line(A-.326,.004)*ga(Z,.28,.14))
   ankleV=line(abs(A-.326)-(.025+.10*abs(Y-.28)),.012)*smooth((Y-.16)/.07)*smooth((.44-Y)/.06)*smooth((Z-.015)/.06)
   bc=color_mix(bc,gold,ankleV)
   bootInlay=ga(A,.326,.032)*ga(Y,.26,.10)*smooth((Z-.01)/.08)
   bc=color_mix(bc,[99,29,160],bootInlay*.83)
   bc=color_mix(bc,[87,238,255],line(A-.326,.009)*bootInlay*.9)
   c=color_mix(c,bc,boot);weight=np.maximum(weight,boot)
   glove=smooth((A-2.16)/.10)*smooth((Y-3.1)/.15);gc=base(5*np.cos(phi))
   gc=color_mix(gc,gold,line(A-2.23,.014));gc=color_mix(gc,cyan,line(Z,.008)*smooth((A-2.34)/.06)*.75)
   c=color_mix(c,gc,glove);weight=np.maximum(weight,glove)
   # Integrated collar, helmet and face: use world-space contours so the
   # scalp UV seams no longer create jagged gold outlines.
   neck=smooth((Y-3.94)/.09)*smooth((4.24-Y)/.07)*smooth((.23-A)/.06)
   nc=base(8*np.cos(theta*2))
   nc=color_mix(nc,gold,line(Y-4.09,.010))
   nc=color_mix(nc,cyan,line(np.minimum(ang,math.pi-ang)-.42,.036)*smooth((Y-4.015)/.05)*smooth((4.22-Y)/.04))
   c=color_mix(c,nc,neck);weight=np.maximum(weight,neck)
   hw=smooth((Y-4.15)/.065)
   ha=abs(np.arctan2(X,Z));hc=base(8*np.cos(ha*2)+6*ga(Y,4.60,.10))
   # Two continuous crown rails and a central rear cyan conduit.
   crest=line(Y-(4.625+.065*np.cos(ha*2)),.009)
   temple=line(ha-(.91+.13*ga(Y,4.50,.11)),.026)*smooth((Y-4.24)/.06)*smooth((4.69-Y)/.07)
   hc=color_mix(hc,gold,np.maximum(crest,temple))
   hc=color_mix(hc,cyan,line(math.pi-ha,.035)*smooth((Y-4.24)/.07)*smooth((4.66-Y)/.06))
   hc=color_mix(hc,violet,line(Y-(4.66+.022*np.cos(ha*2)),.005)*.7)
   # The face remains an unpainted-plate material with mapped eye surrounds,
   # not helmet lines crossing the mouth or eye sockets.
   fs=smooth((Z-.065)/.075)*smooth((4.62-Y)/.075)*smooth((.92-ha)/.18)
   shade=8+12*ga(Y,4.48,.15)+9*ga(A,.11,.07)+5*ga(X,0,.035)*ga(Y,4.43,.075)
   chinFill=8*ga(Y,4.285,.053)*ga(A,0,.11)
   fc=np.stack([53+shade+chinFill,47+shade+chinFill,69+shade+chinFill],2)
   eye=ga(A,.076,.049)*ga(Y,4.50+.12*(A-.076),.025)
   # Lens centers measured from the actual mesh (±0.077, 4.500).
   ey=Y-(4.500+.15*(A-.077));ex=A-.077
   socket=np.clip(1-(ex/.067)**2-(ey/.028)**2,0,1)
   fc=color_mix(fc,[13,11,25],smooth(socket*4))
   liner=ga(ex,0,.061)*ga(ey,.017,.006)
   fc=color_mix(fc,[15,10,26],liner*.94)
   templeShade=ga(A,.155,.04)*ga(Y,4.44,.10)
   fc=color_mix(fc,[34,28,49],templeShade*.50)
   brow=ga(A,.082,.049)*ga(Y,4.536,.009)
   fc=color_mix(fc,[28,20,42],brow*.85)
   noseShade=ga(A,.033,.013)*ga(Y,4.426,.047)
   fc=color_mix(fc,[38,29,52],noseShade*.48)
   noseLight=ga(X,0,.021)*ga(Y,4.441,.057)
   fc=color_mix(fc,[111,96,120],noseLight*.30)
   upper=ga(X,0,.050)*ga(Y,4.355+.004*ga(A,.025,.013),.013)
   lower=ga(X,0,.047)*ga(Y,4.329,.014)
   lip=np.clip(upper+lower,0,1);sep=ga(X,0,.049)*ga(Y,4.342,.004)
   fc=color_mix(fc,[117,34,109],lip);fc=color_mix(fc,[32,10,34],sep*.95)
   fc=color_mix(fc,[198,87,171],ga(X,0,.037)*ga(Y,4.325,.006)*.45)
   cheek=line(ha-(.72+.12*ga(Y,4.37,.07)),.018)*smooth((Y-4.25)/.07)*smooth((4.48-Y)/.07)
   fc=color_mix(fc,gold,cheek*.80)
   hc=color_mix(hc,[80,77,97],ga(ha,1.2,.55)*ga(Y,4.60,.14)*.45)
   halo=line(Y-(4.625+.065*np.cos(ha*2))-.014,.006)
   hc=color_mix(hc,gold_hi,halo*.85)
   hc=color_mix(hc,fc,fs);c=color_mix(c,hc,hw);weight=np.maximum(weight,hw)
   region='body'
  elif (7645<=ids.min() and ids.max()<7685) or (8302<=ids.min() and ids.max()<8342):
   # Etched violet panel, inner gold pinstripe and longitudinal highlights.
   start=7645 if ids.min()<7685 else 8302
   if ids.max()<start+16:
    phase=(Y-1.60)/.83;az=abs(np.arctan2(Z,A-.30))
    pc=np.stack([49+31*phase+15*ga(az,0,.35),18+15*phase,87+68*phase+20*ga(az,0,.35)],2)
    motif=line(az-(.31+.16*np.cos(phase*5)),.026)*smooth((phase-.15)/.15)*smooth((.95-phase)/.12)
    pc=color_mix(pc,gold,motif*.85)
    pc=color_mix(pc,violet,line(az-.12,.06)*ga(phase,.52,.25)*.75)
    c=pc;weight=np.ones_like(X);region='side pads'
  elif any(lo<=ids.min() and ids.max()<lo+74 for lo in (7305,7962)):
   # Sweep purple accent across the dark shoulder shell.
   sc=base(10+9*ga(A,.54,.14));edge=line(Z-(.075+.025*np.cos(A*10)),.009)
   sc=color_mix(sc,gold,edge);sc=color_mix(sc,violet,ga(Z,0,.073)*ga(A,.59,.19)*.85)
   sc=color_mix(sc,gold_hi,line(abs(Z)-(.105-.14*(A-.56)),.007)*.9)
   c=sc;weight=np.ones_like(X);region='shoulder shells'
  else:
   # Paint modeled jewels as faceted luminous cores with a dark outer ring
   # and internal highlight. This is diffuse shading, not claimed emission.
   gems=[(6837,6879,0),(7037,7079,0),(7197,7231,2),(7603,7645,2),(8260,8302,2),(8738,8812,2),(8846,8880,2)]
   for lo,hi,axis in gems:
    if lo<=ids.min() and ids.max()<hi:
     pts=p[lo:hi];mid=(pts.min(0)+pts.max(0))/2;span=np.maximum((pts.max(0)-pts.min(0))/2,.001)
     if axis==0:dx=(Z-mid[2])/span[2];dy=(Y-mid[1])/span[1]
     else:dx=(X-mid[0])/span[0];dy=(Y-mid[1])/span[1]
     radius=np.sqrt(dx*dx+dy*dy)
     jewel=np.stack([78+110*(1-smooth(radius)),11+33*(1-smooth(radius)),132+95*(1-smooth(radius))],2)
     jewel=color_mix(jewel,[255,185,255],ga(dx,-.17,.28)*ga(dy,.24,.30)*.95)
     jewel=color_mix(jewel,[44,9,78],smooth((radius-.72)/.25)*.8)
     c=jewel;weight=np.ones_like(X);region='jewels';break
   rims=[(6763,6837),(6963,7037),(7163,7197),(7231,7305),(7888,7962),(7561,7603),(8218,8260),(8664,8738),(8812,8846)]
   for lo,hi in rims:
    if lo<=ids.min() and ids.max()<hi:
     pts=p[lo:hi];mid=(pts.min(0)+pts.max(0))/2;span=np.maximum((pts.max(0)-pts.min(0))/2,.001)
     yy=(Y-mid[1])/span[1]
     value=.38+.42*smooth((yy+.7)/1.7)+.20*ga(yy,.36,.15)
     c=color_mix(np.broadcast_to([78,48,20],old.shape),[248,204,122],np.clip(value,0,1))
     c=color_mix(c,[255,229,170],ga(yy,.49,.095)*.7)
     weight=np.ones_like(X);region='gold trim';break
  # Other unmodified accessories retain their existing paint.
  mask=inside&(weight>.001)
  if mask.any():
   out[sl][mask]=np.uint8(np.clip(c,0,255))[mask];modified[sl]|=mask;counts[region]+=int(mask.sum())
 # Six pixels of seam padding, only outside all occupied triangles.
 active=modified.copy();known=occupied.copy()
 for _ in range(6):
  nk=known.copy();na=active.copy()
  for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
   k=np.roll(known,(dy,dx),(0,1));a=np.roll(active,(dy,dx),(0,1));take=(~nk)&k&a
   if dy==1:take[0]=False
   if dy==-1:take[-1]=False
   if dx==1:take[:,0]=False
   if dx==-1:take[:,-1]=False
   out[take]=np.roll(out,(dy,dx),(0,1))[take];nk[take]=True;na[take]=True
  known,active=nk,na
 assert counts['body']>1000000 and counts['side pads']>1000 and counts['shoulder shells']>1000
 return out,dict(paintedPixels=dict(counts),changedPixels=int(np.any(src!=out,axis=2).sum()))
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='2adbf2af992324d5d860f3cdabe884bc71bdcd228c313e1dcf53e94d926c0809'
 assert sha(old[P])=='9e26cf920bf24620685e2155997cfe2691cf9061cd4488dd7a27b6cef0181631'
 scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
 p=np.array(m['positions']).reshape(-1,3);uv=np.array(m['uvs']).reshape(-1,2);f=np.array(m['indices']).reshape(-1,3)
 q,report=geom(p,f);data,colors=paint(q,uv,f,np.array(Image.open(io.BytesIO(old[P])).convert('RGB')))
 buf=io.BytesIO();Image.fromarray(data).save(buf,format='PNG',compress_level=7);texture=buf.getvalue()
 m['positions']=q.reshape(-1).tolist()
 part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceBytes=len(texture))
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 prior=json.loads(old[S]);after=json.loads(new);a=after['project']['modelAtelier']['parts'][0];b=prior['project']['modelAtelier']['parts'][0]
 for key in ('uvPaintPNG','uvPaintSourceBytes'):a[key]=b[key]
 a['topologyMesh']['positions']=b['topologyMesh']['positions'];assert after==prior
 assets={S:new,P:texture,G:old[G]}
 manifest=json.loads((R/'manifest.json').read_text());manifest.pop('unchangedAssets',None)
 for rel,data in assets.items():(R/'overlay'/rel).write_bytes(data)
 manifest['assets']={rel:dict(baselineGitBlobSha1=manifest['assets'][rel]['baselineGitBlobSha1'],sha256=sha(data),bytes=len(data)) for rel,data in assets.items()}
 manifest.update(candidate='se584-synthia-face-helmet-pelvis-polish',baselineCommit=BASE,candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),texturePngSha256=sha(texture))
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';s=clean.decode();assert s.count(marker)==1
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se584.js').read_text()+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(runtime.read_bytes()),bytes=runtime.stat().st_size)
 rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting full visual review']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(**report,**colors,uvUnchanged=True,indicesUnchanged=True,sceneSha256=sha(new),skinSha256=sha(texture))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));(out/'SYNTHIA-SE584.swyrl.json').write_bytes(new);(out/'SYNTHIA-SE584-UV-4096.png').write_bytes(texture)
 print('SE584_POLISH_QA',json.dumps(result))
if __name__=='__main__':main()
