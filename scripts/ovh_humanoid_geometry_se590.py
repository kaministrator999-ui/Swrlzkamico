#!/usr/bin/env python3
"""SE590: final static sculpt and surface detailing; portable PBR asset. No rigging."""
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
 q=p.copy();x,y,z=p.T;A=abs(x);hand=np.arange(len(p))<6763
 w=ga(A,2.337,.060)*hand
 q[:,2]=z*(1-.10*w);q[:,1]=3.65+(y-3.65)*(1-.10*w)
 base=p[f[(f<6763).all(1)]];reports=[]
 for lo,s in [(7727,-1),(8384,1)]:
  tri=base[(base[:,:,0]*s>0).all(1)&(base[:,:,1].max(1)<.27)].copy();tri[:,:,0]*=s
  c=np.array([.326,.17]);xyz=tri[:,:,[0,2]];edges=np.concatenate([xyz[:,[0,1]],xyz[:,[1,2]],xyz[:,[2,0]]])
  def radius(d):
   e=edges-c;a=e[:,0];b=e[:,1];va=a[:,0]*d[1]-a[:,1]*d[0];vb=b[:,0]*d[1]-b[:,1]*d[0]
   ok=(va*vb<=0)&(abs(va-vb)>1e-12);t=va[ok]/(va[ok]-vb[ok]);pts=a[ok]+t[:,None]*(b[ok]-a[ok]);return max(pts@d)
  aa,bb,cc=xyz.transpose(1,0,2);det=(bb[:,1]-cc[:,1])*(aa[:,0]-cc[:,0])+(cc[:,0]-bb[:,0])*(aa[:,1]-cc[:,1]);valid=abs(det)>1e-10;det=np.where(valid,det,1)
  def underside(x,z):
   u=((bb[:,1]-cc[:,1])*(x-cc[:,0])+(cc[:,0]-bb[:,0])*(z-cc[:,1]))/det
   v=((cc[:,1]-aa[:,1])*(x-cc[:,0])+(aa[:,0]-cc[:,0])*(z-cc[:,1]))/det
   ok=valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7);yy=u*tri[:,0,1]+v*tri[:,1,1]+(1-u-v)*tri[:,2,1]
   return yy[ok].min() if ok.any() else None
  g=q[lo:lo+70];centerTop=[];rings=[[],[],[]]
  outline=[(-.070,-.103),(.070,-.103),(.104,-.035),(.111,.11),(.119,.25),(.102,.36),(.060,.442),(0,.468),(-.060,.442),(-.102,.36),(-.119,.25),(-.111,.11),(-.104,-.035)]
  for dx,zz in outline:
   d=np.array([dx,zz-.17]);d/=np.linalg.norm(d);r=radius(d)
   for stage,scale in enumerate([.975,1.025,.94]):
    pos=c+d*r*scale;Y=[.039201,.069201,.12][stage]
    if stage==2:
     bottom=underside(*pos)
     if bottom is None:pos=c+d*r*.88;bottom=underside(*pos)
     assert bottom is not None
     Y=max(.098,min(.19,bottom+.030));centerTop.append(Y)
    rings[stage].append([s*pos[0],Y,pos[1]])
  g[0]=[s*.326,.039201,.17];g[1:14]=rings[0];g[14]=[s*.326,np.mean(centerTop),.17];g[15:28]=rings[2]
  for j,ring in enumerate(rings):g[28+14*j:42+14*j]=ring+[ring[0]]
  contacts=[]
  for k in range(13):
   v=np.array([g[14],g[15+k],g[15+(k+1)%13]])
   for a in np.linspace(0,1,11):
    for b in np.linspace(0,1-a,11):
     P=a*v[0]+b*v[1]+(1-a-b)*v[2];bottom=underside(abs(P[0]),P[2])
     if bottom is not None:contacts.append(P[1]-bottom)
  assert len(contacts)>1500 and min(contacts)>.02
  reports.append(dict(side=s,samples=len(contacts),minOverlap=float(min(contacts)),maxOverlap=float(max(contacts))))
 q=np.round(q,6)
 a=p[f];b=q[f];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nn=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);nl=np.linalg.norm(n,axis=1);ll=np.linalg.norm(nn,axis=1);ratio=ll/nl;cos=(n*nn).sum(1)/(nl*ll)
 def inc(v):return Counter(tuple(sorted((tuple(v[i]),tuple(v[j])))) for tri in f for i,j in zip(tri,np.roll(tri,-1)))
 assert set(inc(q).values())=={2} and len(inc(q))==len(inc(p))==22953
 assert ratio.min()>.75 and ratio.max()<3.5 and cos.min()>.5
 return q,dict(changedVertices=int(np.any(q!=p,1).sum()),minAreaRatio=float(ratio.min()),maxAreaRatio=float(ratio.max()),minNormalCosine=float(cos.min()),closedEdges=22953,soleContact=reports)
def paint(p,uv,f,src):
 # Repaint only the existing sole bevel charts: continuous thin metal
 # stripe, dark upper and lower edges instead of a solid gold wedge.
 H,W=src.shape[:2];out=src.copy();occupied=np.zeros((H,W),bool);edited=np.zeros_like(occupied)
 for ids in f:
  aa,bb,cc=uv[ids]*[W,-H]+[0,H]
  x0=max(0,int(np.floor(min(aa[0],bb[0],cc[0]))));x1=min(W,int(np.ceil(max(aa[0],bb[0],cc[0])))+1)
  y0=max(0,int(np.floor(min(aa[1],bb[1],cc[1]))));y1=min(H,int(np.ceil(max(aa[1],bb[1],cc[1])))+1)
  if x1<=x0 or y1<=y0:continue
  xx,yy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
  det=(bb[1]-cc[1])*(aa[0]-cc[0])+(cc[0]-bb[0])*(aa[1]-cc[1]);assert abs(det)>1e-10
  u=((bb[1]-cc[1])*(xx-cc[0])+(cc[0]-bb[0])*(yy-cc[1]))/det
  v=((cc[1]-aa[1])*(xx-cc[0])+(aa[0]-cc[0])*(yy-cc[1]))/det
  inside=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
  sl=np.s_[y0:y1,x0:x1];occupied[sl]|=inside
  if not any(lo+28<=ids.min() and ids.max()<lo+70 for lo in (7727,8384)):continue
  tri=p[ids];X,Y,Z=np.moveaxis(u[...,None]*tri[0]+v[...,None]*tri[1]+(1-u-v)[...,None]*tri[2],2,0)
  shade=8*ga(Y,.091,.03)
  c=np.stack([28+shade,30+shade,44+shade],2)
  gold=smooth((Y-.050)/.006)*smooth((.078-Y)/.008)
  c=color_mix(c,[182,132,65],gold);c=color_mix(c,[238,198,115],ga(Y,.068,.004)*gold*.85)
  out[sl][inside]=np.uint8(np.clip(c,0,255))[inside];edited[sl]|=inside
 known=occupied.copy();active=edited.copy()
 for _ in range(6):
  nk=known.copy();na=active.copy()
  for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
   take=(~nk)&np.roll(known,(dy,dx),(0,1))&np.roll(active,(dy,dx),(0,1))
   if dy==1:take[0,:]=False
   if dy==-1:take[-1,:]=False
   if dx==1:take[:,0]=False
   if dx==-1:take[:,-1]=False
   out[take]=np.roll(out,(dy,dx),(0,1))[take];nk[take]=True;na[take]=True
  known,active=nk,na
 assert edited.sum()>1000
 return out,dict(solePaintedPixels=int(edited.sum()),changedPixels=int(np.any(src!=out,axis=2).sum()))
def pbr_export(p,uv,f,image,out):
 # Authored PBR maps use the exact original atlas; distinguish face and lips
 # from the violet jewel charts by physical component ID.
 import struct
 from PIL import ImageDraw,ImageFilter
 N=2048
 base=Image.fromarray(image).resize((N,N),Image.Resampling.LANCZOS)
 raw=np.asarray(base,dtype=np.float32)/255;Rr,Gg,Bb=np.moveaxis(raw,2,0)
 hue_gold=smooth((Rr-Bb-.07)/.18)*smooth((Gg-Bb-.015)/.12)
 hue_cyan=smooth((Gg-Rr-.14)/.28)*smooth((Bb-Rr-.14)/.28)
 hue_violet=smooth((Bb-Gg-.10)/.26)*smooth((Rr-Gg-.035)/.18)
 def raster(select):
  im=Image.new('L',(N,N),0);d=ImageDraw.Draw(im)
  for tri in f[select]:d.polygon([tuple(v) for v in (uv[tri]*[N,-N]+[0,N])],fill=255)
  return np.asarray(im.filter(ImageFilter.MaxFilter(5)),dtype=np.float32)/255
 face=raster((f<6763).all(1)&(p[f,1].min(1)>4.15)&(p[f,2].max(1)>.075))
 gem=np.zeros(len(f),bool)
 for lo,hi in ((6837,6879),(7037,7079),(7197,7231),(7603,7645),(8260,8302),(8738,8812),(8846,8880)):
  gem|=(f>=lo).all(1)&(f<hi).all(1)
 gem=raster(gem)
 lens=raster(((f>=6879)&(f<6921)).all(1)|((f>=7079)&(f<7121)).all(1))
 gold=hue_gold*(1-face*.75);cyan=np.maximum(hue_cyan,lens);violet=hue_violet*(1-face)
 metal=np.clip(.58+.36*gold-.46*face-.45*cyan-.50*gem-.22*violet,.04,.96)
 rough=np.clip(.44-.20*gold+.22*face-.18*gem-.12*cyan+.08*violet,.18,.80)
 # glTF packed channels: R=unused (white), G=roughness, B=metallic.
 packed=np.uint8(np.clip(np.stack([np.ones_like(rough),rough,metal],2)*255,0,255))
 emit=np.clip(raw*(np.maximum(cyan*.92,gem*.65))[...,None]*1.10,0,1)
 # A low-amplitude tangent-space normal relief derives from trim masks;
 # it is a designed micro-relief, not a high-poly normal bake.
 height=np.clip(.40*gold+.18*violet-.24*cyan,0,1)*(1-face)
 height=np.asarray(Image.fromarray(np.uint8(height*255)).filter(ImageFilter.GaussianBlur(1.15)),dtype=np.float32)/255
 gy,gx=np.gradient(height);normal=np.stack([-gx*2.0,-gy*2.0,np.ones_like(gx)],2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
 maps={'basecolor':Image.fromarray(image),'metallic-roughness':Image.fromarray(packed),'normal':Image.fromarray(np.uint8((normal*.5+.5)*255)),'emissive':Image.fromarray(np.uint8(emit*255))}
 pngs=[]
 for k,img in maps.items():
  path=out/('SYNTHIA-SE590-'+k+'.png');img.save(path,compress_level=7);pngs.append(path.read_bytes())
 # Export a single static indexed glTF primitive with real material maps.
 # Weld normals at physically coincident vertices without welding UV seams.
 unique,inv=np.unique(p,axis=0,return_inverse=True)
 cross=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
 normals=np.zeros_like(unique)
 for j in range(3):np.add.at(normals,inv[f[:,j]],cross)
 normals=normals[inv];normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
 assert np.isfinite(normals).all() and np.min(np.linalg.norm(normals,axis=1))>.99
 data=bytearray();views=[]
 def add(b,target=None):
  while len(data)%4:data.append(0)
  o=len(data);data.extend(b);d=dict(buffer=0,byteOffset=o,byteLength=len(b))
  if target:d['target']=target
  views.append(d);return len(views)-1
 pos=add(p.astype('<f4').tobytes(),34962);nor=add(normals.astype('<f4').tobytes(),34962)
 tex=add((uv*[1,-1]+[0,1]).astype('<f4').tobytes(),34962);ind=add(f.astype('<u2').tobytes(),34963)
 images=[dict(bufferView=add(b),mimeType='image/png',name=k) for k,b in zip(maps,pngs)]
 gltf=dict(asset=dict(version='2.0',generator='SWRLZ SE590 static PBR'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='SYNTHIA')],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='SYNTHIA PBR',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1,roughnessFactor=1),normalTexture=dict(index=2,scale=.7),emissiveTexture=dict(index=3),emissiveFactor=[1,1,1],doubleSided=True)],textures=[dict(source=i) for i in range(4)],images=images,bufferViews=views,accessors=[dict(bufferView=pos,componentType=5126,count=len(p),type='VEC3',min=p.min(0).tolist(),max=p.max(0).tolist()),dict(bufferView=nor,componentType=5126,count=len(p),type='VEC3'),dict(bufferView=tex,componentType=5126,count=len(p),type='VEC2'),dict(bufferView=ind,componentType=5123,count=f.size,type='SCALAR')],buffers=[dict(byteLength=len(data))])
 j=json.dumps(gltf,separators=(',',':')).encode();j+=b' '*((-len(j))%4);data+=b'\0'*((-len(data))%4)
 glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data
 (out/'SYNTHIA-SE590-PBR.glb').write_bytes(glb)
 # Validate complete binary container, every texture and accessor reference.
 magic,version,total=struct.unpack_from('<4sII',glb);assert magic==b'glTF' and version==2 and total==len(glb)
 jl,jt=struct.unpack_from('<I4s',glb,12);parsed=json.loads(glb[20:20+jl]);assert jt==b'JSON' and parsed['materials'][0]['normalTexture']['index']==2
 assert all(v['byteOffset']+v['byteLength']<=parsed['buffers'][0]['byteLength'] for v in parsed['bufferViews'])
 assert int(f.max())<len(p)
 return dict(pbrGLBBytes=len(glb),pbrMaps={k:list(img.size) for k,img in maps.items()},emissivePixels=int((emit.max(2)>.1).sum()),metallicMean=float(metal.mean()),normalMap='authored trim micro-relief; not high-poly baked')
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='da81ab4e8d236a27ce65fd9e7b8e5f26674778e9a56af68ff3d278f22f7ae05d'
 assert sha(old[P])=='52e6f266f203c0f886f5727f7df2e1734bad6ee47e2a4983407f226cf4c4cca5'
 scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
 p=np.array(m['positions']).reshape(-1,3);uv=np.array(m['uvs']).reshape(-1,2);f=np.array(m['indices']).reshape(-1,3)
 q,report=refine(p,f);data,colors=paint(q,uv,f,np.array(Image.open(io.BytesIO(old[P])).convert('RGB')))
 m['positions']=q.reshape(-1).tolist()
 buf=io.BytesIO();Image.fromarray(data).save(buf,format='PNG',compress_level=7);texture=buf.getvalue()
 part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceBytes=len(texture))
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 prior=json.loads(old[S]);after=json.loads(new);a=after['project']['modelAtelier']['parts'][0];b=prior['project']['modelAtelier']['parts'][0]
 for key in ('uvPaintPNG','uvPaintSourceBytes'):a[key]=b[key]
 a['topologyMesh']['positions']=b['topologyMesh']['positions'];assert after==prior
 assets={S:new,P:texture,G:old[G]}
 manifest=json.loads((R/'manifest.json').read_text());manifest['assets'].update(manifest.pop('unchangedAssets',{}))
 for rel,asset_bytes in assets.items():(R/'overlay'/rel).write_bytes(asset_bytes)
 manifest['assets']={rel:dict(baselineGitBlobSha1=manifest['assets'][rel]['baselineGitBlobSha1'],sha256=sha(data),bytes=len(data)) for rel,data in assets.items()}
 manifest.update(candidate='se590-synthia-surface-fitted-sole',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),texturePngSha256=sha(texture))
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 pbr_report=pbr_export(q,uv,f,data,out)
 pbr_urls={k:'data:image/png;base64,'+base64.b64encode((out/('SYNTHIA-SE590-'+k+'.png')).read_bytes()).decode() for k in ('metallic-roughness','normal','emissive')}
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';s=clean.decode();assert s.count(marker)==1
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se590.js').read_text().replace('SE590_PBR_DATA_PLACEHOLDER',json.dumps(pbr_urls,separators=(',',':')))+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(runtime.read_bytes()),bytes=runtime.stat().st_size)
 rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting full visual review']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(**report,**colors,**pbr_report,uvUnchanged=True,indicesUnchanged=True,sceneSha256=sha(new),skinSha256=sha(texture))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));(out/'SYNTHIA-SE590.swyrl.json').write_bytes(new);(out/'SYNTHIA-SE590-UV-4096.png').write_bytes(texture)
 print('SE590_POLISH_QA',json.dumps(result))
if __name__=='__main__':main()
