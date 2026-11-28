#!/usr/bin/env python3
"""SE576: world-space mirrored leg paint, no mesh or UV modifications."""
import base64,hashlib,io,json,os
from pathlib import Path
import numpy as np
from PIL import Image
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
def repaint(mesh,image):
 p=np.array(mesh['positions']).reshape(-1,3);uv=np.array(mesh['uvs']).reshape(-1,2);f=np.array(mesh['indices']).reshape(-1,3)
 src=np.array(image.convert('RGB'));out=src.copy();H,W=src.shape[:2];assert (W,H)==(4096,4096)
 boxes=[(.21712372214230957,.019432356007195728,.27408074470408383,.43029666069090555),(.4990169668463934,.019432356007195728,.28385931101129697,.4286566261189807)]
 report=[]
 for bx,by,bw,bh in boxes:
  lo=np.array([bx*.875,by*.875+.125]);hi=lo+np.array([bw,bh])*.875
  chosen=((uv>=lo-1e-7)&(uv<=hi+1e-7)).all(1);faces=f[chosen[f].all(1)]
  assert chosen.sum()==673 and len(faces)==1260
  verts=p[chosen];side=np.sign(np.median(verts[:,0]));assert np.all(verts[:,0]*side>0)
  ys=np.arange(.35,2.25,.025);centers=[];radii=[]
  for y in ys:
   d=np.abs(verts[:,1]-y);a=verts[d<=max(.045,np.min(d)+.015)]
   xmin,xmax=np.abs(a[:,0]).min(),np.abs(a[:,0]).max();zmin,zmax=a[:,2].min(),a[:,2].max()
   centers.append([(xmin+xmax)/2,(zmin+zmax)/2]);radii.append([max(.055,(xmax-xmin)/2),max(.055,(zmax-zmin)/2)])
  centers=np.array(centers);radii=np.array(radii)
  x0=max(0,int(lo[0]*W)-10);x1=min(W,int(hi[0]*W)+11);y0=max(0,int((1-hi[1])*H)-10);y1=min(H,int((1-lo[1])*H)+11)
  block=src[y0:y1,x0:x1].copy();paint=block.copy();cover=np.zeros(block.shape[:2],bool);changed=np.zeros_like(cover)
  for ids in faces:
   a,b,c=uv[ids]*[W,-H]+[0,H];xx0=max(x0,int(np.floor(min(a[0],b[0],c[0]))));xx1=min(x1,int(np.ceil(max(a[0],b[0],c[0])))+1);yy0=max(y0,int(np.floor(min(a[1],b[1],c[1]))));yy1=min(y1,int(np.ceil(max(a[1],b[1],c[1])))+1)
   if xx1<=xx0 or yy1<=yy0:continue
   xx,yy=np.meshgrid(np.arange(xx0,xx1)+.5,np.arange(yy0,yy1)+.5);d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);assert abs(d)>1e-10
   u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/d;v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/d;inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
   X,Y,Z=np.moveaxis(u[...,None]*p[ids[0]]+v[...,None]*p[ids[1]]+(1-u-v)[...,None]*p[ids[2]],2,0)
   cx=np.interp(Y,ys,centers[:,0]);cz=np.interp(Y,ys,centers[:,1]);rx=np.interp(Y,ys,radii[:,0]);rz=np.interp(Y,ys,radii[:,1]);ang=np.arctan2((np.abs(X)-cx)/rx,(Z-cz)/rz);A=np.abs(ang)
   edge=.94+.13*np.exp(-((Y-.95)/.22)**2)+.12*np.exp(-((Y-1.82)/.23)**2)
   sidepanel=smooth((A-edge)/.10);shade=4*np.cos(ang)+3*np.cos((Y-.5)*5)
   color=np.stack([43+shade,46+shade,60+shade],2);dark=np.stack([24+shade*.4,27+shade*.4,40+shade*.4],2)
   color=color*(1-sidepanel[...,None])+dark*sidepanel[...,None]
   line=lambda d,w:1-smooth((np.abs(d)-w*.45)/(w*.8))
   rim=line(A-edge,.021);side_rim=line(A-2.36,.022)*.8
   cross=line(Y-(1.48+.10*np.minimum(A,1.5)),.008)*smooth((1.08-A)/.16)
   cross=np.maximum(cross,line(Y-(.56+.13*np.minimum(A,1.3)),.008)*smooth((1.08-A)/.16))
   cross=np.maximum(cross,line(Y-(1.98-.10*np.minimum(A,1.3)),.008)*smooth((1.08-A)/.16))
   gold=np.maximum(np.maximum(rim,side_rim),cross);color=color*(1-gold[...,None])+np.array([176,126,54])*gold[...,None]
   violet=line(A-(edge+.075),.012)*.75;color=color*(1-violet[...,None])+np.array([116,49,194])*violet[...,None]
   weight=smooth((Y-.36)/.18)*smooth((2.20-Y)/.19)*inside
   sl=np.s_[yy0-y0:yy1-y0,xx0-x0:xx1-x0];old=block[sl];dest=paint[sl];dest[inside]=np.uint8(np.clip(old*(1-weight[...,None])+color*weight[...,None],0,255))[inside]
   cover[sl]|=inside;changed[sl]|=(weight>.001)
  known=cover.copy();active=changed.copy()
  for _ in range(6):
   newknown=known.copy();newactive=active.copy()
   for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
    k=np.roll(known,(dy,dx),(0,1));a=np.roll(active,(dy,dx),(0,1));take=(~newknown)&k&a
    if dy==1:take[0,:]=False
    if dy==-1:take[-1,:]=False
    if dx==1:take[:,0]=False
    if dx==-1:take[:,-1]=False
    paint[take]=np.roll(paint,(dy,dx),(0,1))[take];newknown[take]=True;newactive[take]=True
   known,active=newknown,newactive
  out[y0:y1,x0:x1]=paint
  report.append(dict(side=int(side),vertices=int(chosen.sum()),triangles=len(faces),paintedPixels=int(changed.sum()),modifiedPixels=int(np.any(paint!=block,axis=2).sum()),bounds=[x0,y0,x1,y1]))
 assert report[0]['side']==-report[1]['side'] and min(r['paintedPixels'] for r in report)>200000
 allowed=np.zeros(src.shape[:2],bool)
 for r in report:
  x0,y0,x1,y1=r['bounds'];allowed[y0:y1,x0:x1]=True
 assert np.array_equal(src[~allowed],out[~allowed])
 return Image.fromarray(out),report
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='2354f8296275195ec58027d99a2786c2f1684dfbd20cc1b43ab1231ac407d599'
 assert sha(old[P])=='abedfcc61701ea9e4763889bf739258db8ea03caa6f5666345f00a278405489a'
 scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0]
 assert base64.b64decode(part['uvPaintPNG'].split(',')[1])==old[P]
 image,report=repaint(part['topologyMesh'],Image.open(io.BytesIO(old[P])))
 buffer=io.BytesIO();image.save(buffer,format='PNG',compress_level=7);texture=buffer.getvalue()
 part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceBytes=len(texture))
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 before=json.loads(old[S]);after=json.loads(new)
 prior=before['project']['modelAtelier']['parts'][0];updated=after['project']['modelAtelier']['parts'][0]
 for k in ('uvPaintPNG','uvPaintSourceBytes'):updated[k]=prior[k]
 assert before==after
 assets={S:new,P:texture,G:old[G]}
 manifest=json.loads((R/'manifest.json').read_text())
 for rel,data in assets.items():
  (R/'overlay'/rel).write_bytes(data);manifest['assets'][rel]={'baselineGitBlobSha1':blob(old[rel]),'sha256':sha(data),'bytes':len(data)}
 manifest.update(candidate='se576-synthia-mirrored-leg-paint',baselineCommit='9fbc31174b62468622284db929d49a70dfeab71c',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),texturePngSha256=sha(texture))
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 s=clean.decode();assert s.count(marker)==1
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se576.js').read_text()+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']={'sha256':sha(runtime.read_bytes()),'bytes':runtime.stat().st_size}
 rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True
 rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting leg texture verification']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(legs=report,geometryUnchanged=True,uvUnchanged=True,otherAtlasPixelsUnchanged=True,sceneSha256=sha(new),skinSha256=sha(texture))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));(out/'SYNTHIA-SE576-UV-4096.png').write_bytes(texture)
 print('SE576_LEG_PAINT_QA',json.dumps(result))
if __name__=='__main__':main()
