#!/usr/bin/env python3
"""SE600: round localized chest contour after server screenshot inspection; portable PBR asset. No rigging."""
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
from ovh_synthia_surface_se600 import paint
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
 metal=np.clip(.26+.65*gold-.18*face-.18*cyan-.22*gem-.11*violet,.04,.94)
 rough=np.clip(.55-.28*gold+.12*face-.30*gem-.19*cyan+.04*violet,.16,.80)
 # glTF packed channels: R=unused (white), G=roughness, B=metallic.
 packed=np.uint8(np.clip(np.stack([np.ones_like(rough),rough,metal],2)*255,0,255))
 emit=np.clip(raw*(np.maximum(cyan*.92,gem*.65))[...,None]*1.10,0,1)
 # A low-amplitude tangent-space normal relief derives from trim masks;
 # it is a designed micro-relief, not a high-poly normal bake.
 height=np.clip(.40*gold+.18*violet-.24*cyan,0,1)*(1-face)
 # Encode local ceramic gasket relief from high-pass luminance, not broad baked light.
 lum=.2126*Rr+.7152*Gg+.0722*Bb
 low=np.asarray(Image.fromarray(np.uint8(np.clip(lum,0,1)*255)).filter(ImageFilter.GaussianBlur(5)),dtype=np.float32)/255
 height=np.clip(height+np.clip((lum-low)*.55,-.065,.065)*(1-face)*(1-gem),0,1)
 height=np.asarray(Image.fromarray(np.uint8(height*255)).filter(ImageFilter.GaussianBlur(1.15)),dtype=np.float32)/255
 gy,gx=np.gradient(height);normal=np.stack([-gx*2.0,-gy*2.0,np.ones_like(gx)],2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
 maps={'basecolor':Image.fromarray(image),'metallic-roughness':Image.fromarray(packed),'normal':Image.fromarray(np.uint8((normal*.5+.5)*255)),'emissive':Image.fromarray(np.uint8(emit*255))}
 pngs=[]
 for k,img in maps.items():
  path=out/('SYNTHIA-SE600-'+k+'.png');img.save(path,compress_level=7);pngs.append(path.read_bytes())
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
 gltf=dict(asset=dict(version='2.0',generator='SWRLZ SE600 static PBR'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='SYNTHIA')],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='SYNTHIA PBR',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1,roughnessFactor=1),normalTexture=dict(index=2,scale=.7),emissiveTexture=dict(index=3),emissiveFactor=[1,1,1],doubleSided=True)],textures=[dict(source=i) for i in range(4)],images=images,bufferViews=views,accessors=[dict(bufferView=pos,componentType=5126,count=len(p),type='VEC3',min=p.min(0).tolist(),max=p.max(0).tolist()),dict(bufferView=nor,componentType=5126,count=len(p),type='VEC3'),dict(bufferView=tex,componentType=5126,count=len(p),type='VEC2'),dict(bufferView=ind,componentType=5123,count=f.size,type='SCALAR')],buffers=[dict(byteLength=len(data))])
 j=json.dumps(gltf,separators=(',',':')).encode();j+=b' '*((-len(j))%4);data+=b'\0'*((-len(data))%4)
 glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(data),b'BIN\0')+data
 (out/'SYNTHIA-SE600-PBR.glb').write_bytes(glb)
 # Validate complete binary container, every texture and accessor reference.
 magic,version,total=struct.unpack_from('<4sII',glb);assert magic==b'glTF' and version==2 and total==len(glb)
 jl,jt=struct.unpack_from('<I4s',glb,12);parsed=json.loads(glb[20:20+jl]);assert jt==b'JSON' and parsed['materials'][0]['normalTexture']['index']==2
 assert all(v['byteOffset']+v['byteLength']<=parsed['buffers'][0]['byteLength'] for v in parsed['bufferViews'])
 assert int(f.max())<len(p)
 return dict(pbrGLBBytes=len(glb),pbrMaps={k:list(img.size) for k,img in maps.items()},emissivePixels=int((emit.max(2)>.1).sum()),metallicMean=float(metal.mean()),normalMap='authored trim and local ceramic gasket micro-relief; not high-poly baked')
def main():
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='a9e0ed645fcb3192cc45f3058a004ba2a42f69f975ac1aed7134a4a7dec5b00f'
 assert sha(old[P])=='6401026646b598bf89e7b125673279fda072672ecbb74d1fa51c4acb5271e61f'
 scene=json.loads(old[S]);part=scene['project']['modelAtelier']['parts'][0];m=part['topologyMesh']
 p=np.array(m['positions']).reshape(-1,3);uv=np.array(m['uvs']).reshape(-1,2);f=np.array(m['indices']).reshape(-1,3)
 q=p.copy();report=dict(changedVertices=0,rigidArmorUnchanged=True);data,colors=paint(q,uv,f,np.array(Image.open(io.BytesIO(old[P])).convert('RGB')))
 m['positions']=q.reshape(-1).tolist()
 buf=io.BytesIO();Image.fromarray(data).save(buf,format='PNG',compress_level=7);texture=buf.getvalue()
 part.update(uvPaintPNG='data:image/png;base64,'+base64.b64encode(texture).decode(),uvPaintSourceBytes=len(texture))
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode()
 prior=json.loads(old[S]);after=json.loads(new);a=after['project']['modelAtelier']['parts'][0];b=prior['project']['modelAtelier']['parts'][0]
 for key in ('uvPaintPNG','uvPaintSourceBytes'):a[key]=b[key]
 assert a['topologyMesh']==b['topologyMesh'] and after==prior
 assert 50000<colors['changedPixels']<150000
 assets={S:new,P:texture,G:old[G]}
 manifest=json.loads((R/'manifest.json').read_text());manifest['assets'].update(manifest.pop('unchangedAssets',{}))
 for rel,asset_bytes in assets.items():(R/'overlay'/rel).write_bytes(asset_bytes)
 manifest['assets']={rel:dict(baselineGitBlobSha1=blob(old[rel]),sha256=sha(data),bytes=len(data)) for rel,data in assets.items()}
 manifest.update(candidate='se600-synthia-face-polish',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']),texturePngSha256=sha(texture))
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 pbr_report=pbr_export(q,uv,f,data,out)
 pbr_urls={k:'data:image/png;base64,'+base64.b64encode((out/('SYNTHIA-SE600-'+k+'.png')).read_bytes()).decode() for k in ('metallic-roughness','normal','emissive')}
 rt=json.loads((T/'manifest.json').read_text());runtime=T/'overlay/swrlz-engine-v11.552.js';clean=runtime.read_bytes()
 assert not rt['qaOnly'] and rt['browserReceipt']['realStarterCard'] and sha(clean)==rt['assets']['swrlz-engine-v11.552.js']['sha256']=='e3181a69ede4ca667b1357d1ee4ac6e3ab778e076ba568fa432d126b6e2e9a8f'
 # The native preview must bind to the new exact paint and new PBR channels.
 import re
 s=clean.decode();pattern=r'const se594Spec=(\{[^\n]*\});'
 matches=list(re.finditer(pattern,s));assert len(matches)==1
 match=matches[0];spec=json.loads(match.group(1))
 assert spec['paintHash']==sha(b['uvPaintPNG'].encode())
 spec['paintHash']=sha(part['uvPaintPNG'].encode())
 for key,name in [('packed','metallic-roughness'),('normal','normal'),('emissive','emissive')]:spec[key]=pbr_urls[name]
 s=s[:match.start(1)]+json.dumps(spec,separators=(',',':'))+s[match.end(1):]
 clean=s.encode();(out/'clean-runtime.js').write_bytes(clean)
 rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(clean),bytes=len(clean))
 marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze(';assert s.count(marker)==1
 native_anchor='function atelierViewRebuild(){';assert s.count(native_anchor)==1
 s=s.replace(native_anchor,Path('scripts/ovh_synthia_pbr_display_fixture_se594.js').read_text()+'\n'+native_anchor,1)
 runtime.write_text(s.replace(marker,Path('scripts/ovh_humanoid_geometry_fixture_se600.js').read_text().replace('SE590_PBR_DATA_PLACEHOLDER',json.dumps(pbr_urls,separators=(',',':')))+'\n'+marker,1))
 rt['cleanGeometryRuntime']=rt['assets']['swrlz-engine-v11.552.js'];rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(runtime.read_bytes()),bytes=runtime.stat().st_size)
 rt['requiredStarterAssets']=manifest['assets'];rt['qaOnly']=True;rt['sourceCommit']=os.environ['GITHUB_SHA'];rt['browserRun']=int(os.environ['GITHUB_RUN_ID']);rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting full visual review']}
 (T/'manifest.json').write_text(json.dumps(rt,indent=2)+'\n')
 out=Path('geometry-evidence');out.mkdir(exist_ok=True)
 result=dict(**report,**colors,**pbr_report,uvUnchanged=True,indicesUnchanged=True,sceneSha256=sha(new),skinSha256=sha(texture))
 (out/'geometry.json').write_text(json.dumps(result,indent=2));(out/'SYNTHIA-SE600.swyrl.json').write_bytes(new);(out/'SYNTHIA-SE600-UV-4096.png').write_bytes(texture)
 print('SE600_POLISH_QA',json.dumps(result))
if __name__=='__main__':main()
