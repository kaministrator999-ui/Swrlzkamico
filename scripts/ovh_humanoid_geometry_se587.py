#!/usr/bin/env python3
"""SE587: refine actual lip geometry and texture after SE586 visual review."""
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
def refine(p,f):
 q=p.copy();x,y,z=p.T;A=abs(x);c=4.36570083989993
 w=(np.arange(len(p))<6763)*smooth((z-.14)/.06)*ga(A,0,.049)*smooth((.10-A)/.02)*smooth((y-4.31)/.015)*smooth((4.42-y)/.015)
 q[:,2]+=w*(-.0055*ga(y,c+.018,.010)-.007*ga(y,c-.018,.012)+.0028*ga(y,c,.006))
 q=np.round(q,6)
 a=p[f];b=q[f];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nn=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
 nl=np.linalg.norm(n,axis=1);ll=np.linalg.norm(nn,axis=1)
 ratio=ll/nl;cos=(n*nn).sum(1)/(nl*ll)
 assert ratio.min()>.75 and ratio.max()<1.2 and cos.min()>.88
 def inc(v):return Counter(tuple(sorted((tuple(v[i]),tuple(v[j])))) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
 assert set(inc(q).values())=={2} and len(inc(q))==len(inc(p))==22953
 changed=np.any(p!=q,axis=1)
 assert not np.any(changed & ((A>=.10)|(y<=4.31)|(y>=4.42)|(np.arange(len(p))>=6763)))
 return q,dict(changedVertices=int(changed.sum()),maxDisplacement=float(np.max(abs(q-p))),minAreaRatio=float(ratio.min()),minNormalCosine=float(cos.min()),closedEdges=22953)
def paint(p,uv,f,src):
 H,W=src.shape[:2];out=src.copy()
 body=f[(f<6763).all(1)]
 tris=p[body];tris=tris[(tris[:,:,1].max(1)>4.24)&(tris[:,:,2].max(1)>.05)]
 a,b,c=tris.transpose(1,0,2)
 d=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
 valid=abs(d)>1e-10;d=np.where(valid,d,1)
 def front(x,y):
  u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/d
  v=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/d
  ok=valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
  return np.max((u*a[:,2]+v*b[:,2]+(1-u-v)*c[:,2])[ok],initial=-1)
 def uvworld(px,py):
  x=px/4096*.875;y=(1-py/4096)*.875+.125
  aa,bb,cc=uv[body].transpose(1,0,2)
  det=(bb[:,1]-cc[:,1])*(aa[:,0]-cc[:,0])+(cc[:,0]-bb[:,0])*(aa[:,1]-cc[:,1])
  ok=abs(det)>1e-12;det=np.where(ok,det,1)
  u=((bb[:,1]-cc[:,1])*(x-cc[:,0])+(cc[:,0]-bb[:,0])*(y-cc[:,1]))/det
  v=((cc[:,1]-aa[:,1])*(x-cc[:,0])+(aa[:,0]-cc[:,0])*(y-cc[:,1]))/det
  k=np.flatnonzero(ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7));assert len(k)>0
  i=k[0];return u[i]*p[body[i,0]]+v[i]*p[body[i,1]]+(1-u[i]-v[i])*p[body[i,2]]
 mouth=uvworld(2046,420);eyes=[uvworld(1991,334),uvworld(2100,333)]
 assert 4.35<mouth[1]<4.38 and all(4.48<e[1]<4.52 for e in eyes)
 # Use the actual depth minimum at the sculpted central mouth crease.
 ys=np.arange(mouth[1]-.008,mouth[1]+.009,.001)
 center=float(ys[np.argmin([front(0,y) for y in ys])])
 assert abs(center-mouth[1])<.009
 # The local extrema at the mouth center are the two lip ridges.
 upperY=np.arange(center+.009,center+.027,.001)
 lowerY=np.arange(center-.028,center-.009,.001)
 depths=np.array([front(0,y) for y in upperY]);peaks=np.flatnonzero((depths[1:-1]>=depths[:-2])&(depths[1:-1]>=depths[2:]))+1
 assert len(peaks)>0,'upper lip local crest not found'
 upper=float(upperY[peaks[np.argmax(depths[peaks])]])
 lower=float(lowerY[np.argmax([front(0,y) for y in lowerY])])
 assert lower<center<upper
 # Sample the brow ridge above each physical eye lens, not a fixed atlas row.
 bx=np.array([.028,.047,.070,.094,.116,.137]);by=[]
 for x in bx:
  yr=np.arange(4.538,4.578,.001)
  zs=np.array([(front(x,y)+front(-x,y))*.5 for y in yr])
  assert np.min(zs)>0
  by.append(float(yr[zs.argmax()]))
 by=np.array(by);by-=np.array([.009,.003,0,0,.004,.012])
 print('SE587_FACE_LANDMARKS',json.dumps(dict(mouth=mouth.tolist(),crease=center,upperRidge=upper,lowerRidge=lower,browX=bx.tolist(),browY=by.tolist(),eyes=[e.tolist() for e in eyes])))
 count=0;lipPixels=0;browPixels=0
 for ids in body:
  tri=p[ids]
  if tri[:,1].max()<4.285 or tri[:,1].min()>4.625 or tri[:,2].max()<.11:continue
  if tri[:,0].min()>.17 or tri[:,0].max()<-.17:continue
  aa,bb,cc=uv[ids]*[W,-H]+[0,H]
  x0=max(0,int(np.floor(min(aa[0],bb[0],cc[0]))));x1=min(W,int(np.ceil(max(aa[0],bb[0],cc[0])))+1)
  y0=max(0,int(np.floor(min(aa[1],bb[1],cc[1]))));y1=min(H,int(np.ceil(max(aa[1],bb[1],cc[1])))+1)
  if x1<=x0 or y1<=y0:continue
  xx,yy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
  det=(bb[1]-cc[1])*(aa[0]-cc[0])+(cc[0]-bb[0])*(aa[1]-cc[1]);assert abs(det)>1e-10
  u=((bb[1]-cc[1])*(xx-cc[0])+(cc[0]-bb[0])*(yy-cc[1]))/det
  v=((cc[1]-aa[1])*(xx-cc[0])+(aa[0]-cc[0])*(yy-cc[1]))/det
  inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
  X,Y,Z=np.moveaxis(u[...,None]*tri[0]+v[...,None]*tri[1]+(1-u-v)[...,None]*tri[2],2,0)
  A=abs(X);ha=abs(np.arctan2(X,Z))
  frontMask=smooth((Z-.11)/.055)*smooth((.86-ha)/.12)
  # Reconstruct the existing neutral face plate to erase the misplaced old paint.
  shade=8+12*ga(Y,4.48,.15)+9*ga(A,.11,.07)+5*ga(X,0,.035)*ga(Y,4.43,.075)
  chin=8*ga(Y,4.285,.053)*ga(A,0,.11)
  fc=np.stack([53+shade+chin,47+shade+chin,69+shade+chin],2)
  fc=color_mix(fc,[38,29,52],ga(A,.033,.013)*ga(Y,4.426,.047)*.48)
  fc=color_mix(fc,[111,96,120],ga(X,0,.021)*ga(Y,4.441,.057)*.30)
  fc=color_mix(fc,[34,28,49],ga(A,.155,.04)*ga(Y,4.44,.10)*.50)
  # Restore the existing eye socket and eyeliner while clearing misplaced brows.
  ex=A-.077;ey=Y-(4.500+.15*ex)
  socket=np.clip(1-(ex/.067)**2-(ey/.028)**2,0,1)
  fc=color_mix(fc,[13,11,25],smooth(socket*4))
  fc=color_mix(fc,[15,10,26],ga(ex,0,.061)*ga(ey,.017,.006)*.94)
  # Lip outline follows the measured crease and upper/lower physical ridges.
  t=A/.056;extent=np.clip(1-t*t,0,1)**.72
  seam=center-.002*smooth(t)
  top=seam+(upper-center-.002)*extent*(.78+.22*ga(A,.021,.012))
  bottom=seam-(center-lower-.001)*extent
  lip=smooth((top-Y)/.003)*smooth((Y-bottom)/.003)*smooth((1-t)/.13)
  split=ga(Y,seam,.0019)*smooth((1-t)/.24)
  fc=color_mix(fc,[104,34,96],lip*.97)
  fc=color_mix(fc,[150,66,129],ga(Y,seam-(center-lower)*.58,.004)*lip*.55)
  fc=color_mix(fc,[32,12,34],split*.82)
  # Tapered, arched eyebrows trace the actual brow ridge and clear the lenses.
  bt=np.clip((A-bx[0])/(bx[-1]-bx[0]),0,1)
  browY=np.polyval(np.polyfit((bx-bx[0])/(bx[-1]-bx[0]),by,3),bt)
  thickness=.0025+.004*np.sin(math.pi*bt)**.8
  browMask=smooth((A-bx[0])/.009)*smooth((bx[-1]-A)/.013)
  brow=smooth((thickness+.002-abs(Y-browY))/.004)*browMask
  fc=color_mix(fc,[27,18,38],brow*.97)
  fc=color_mix(fc,[92,52,109],ga(Y,browY+thickness*.62,.0018)*brow*.45)
  # Only repaint face feature neighborhoods, preserve all other atlas pixels.
  mw=smooth((.118-A)/.032)*smooth((Y-4.287)/.023)*smooth((4.417-Y)/.022)
  bw=smooth((A-.014)/.013)*smooth((.163-A)/.022)*smooth((Y-4.515)/.013)*smooth((4.593-Y)/.014)
  weight=mw*frontMask*inside
  sl=np.s_[y0:y1,x0:x1];mask=weight>.001
  if mask.any():
   out[sl][mask]=np.uint8(np.clip(color_mix(src[sl].astype(float),fc,weight),0,255))[mask]
   count+=int(mask.sum());lipPixels+=int((mask&(lip>.5)).sum());browPixels+=int((mask&(brow>.5)).sum())
 assert count>1000 and lipPixels>100 and browPixels==0,(count,lipPixels,browPixels)
 return out,dict(paintedPixels=count,lipPixels=lipPixels,browPixels=browPixels,changedPixels=int(np.any(src!=out,axis=2).sum()),mouthCrease=center,upperLipRidge=upper,lowerLipRidge=lower,browRidge=by.tolist())
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='8426086f02f93a3e56e0bc44a79fe84f298a6c1ef645b67f035f5de54b27b2f3'
 assert sha(old[P])=='57829fa94995d33c4e0873a6f98c1f445a6958e870f08d880a55ea2f217cb95b'
 scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
 p=np.array(m['positions']).reshape(-1,3);uv=np.array(m['uvs']).reshape(-1,2);f=np.array(m['indices']).reshape(-1,3)
 q,report=refine(p,f);data,colors=paint(p,uv,f,np.array(Image.open(io.BytesIO(old[P])).convert('RGB')))
 m['positions']=q.reshape(-1).tolist()
 buf=io.BytesIO();Image.fromarray(data).save(buf,format='PNG',compress_level=7);texture=buf.getvalue()
 part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceBytes=len(texture))
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 prior=json.loads(old[S]);after=json.loads(new);a=after['project']['modelAtelier']['parts'][0];b=prior['project']['modelAtelier']['parts'][0]
 for key in ('uvPaintPNG','uvPaintSourceBytes'):a[key]=b[key]
 a['topologyMesh']['positions']=b['topologyMesh']['positions'];assert after==prior
 assets={S:new,P:texture,G:old[G]}
 manifest=json.loads((R/'manifest.json').read_text());manifest.pop('unchangedAssets',None)
 for rel,data in assets.items():(R/'overlay'/rel).write_bytes(data)
 manifest['assets']={rel:dict(baselineGitBlobSha1=manifest['assets'][rel]['baselineGitBlobSha1'],sha256=sha(data),bytes=len(data)) for rel,data in assets.items()}
 manifest.update(candidate='se587-synthia-lip-sculpt-finish',baselineCommit=BASE,candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),texturePngSha256=sha(texture))
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';s=clean.decode();assert s.count(marker)==1
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se587.js').read_text()+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(runtime.read_bytes()),bytes=runtime.stat().st_size)
 rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting full visual review']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(**report,**colors,uvUnchanged=True,indicesUnchanged=True,sceneSha256=sha(new),skinSha256=sha(texture))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));(out/'SYNTHIA-SE587.swyrl.json').write_bytes(new);(out/'SYNTHIA-SE587-UV-4096.png').write_bytes(texture)
 print('SE587_POLISH_QA',json.dumps(result))
if __name__=='__main__':main()
