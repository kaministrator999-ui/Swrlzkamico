from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1]);out=Path(sys.argv[2]);s=src.read_text()
assert hashlib.sha256(src.read_bytes()).hexdigest()=='fcd422ce45df6b9489390d79a40db4ca7c21a1466a9b47a34b6534d175de6495'
def repl(a,b):
 global s
 assert s.count(a)==1,(a[:180],s.count(a))
 s=s.replace(a,b)
repl('townMask=null,townDetailParts=0;', 'townMask=null,townDetailParts=0,townMotifCrops=0;')
repl(' const groupBudget=[...groups.values()]', ''' // Preserve full authored emblem texels just near a ward seal, instead of
 // loading every 1024 sheet at full size. Arrival tiles already retain their
 // original 2048 strips through both central emblems.
 const motifCrop=jobs=>{
  if(!townQuality||stripSide(jobs))return null;
  const j=jobs.find(j=>townMetrics.has(j.partId));if(!j)return null;
  const {x,y,z,w}=townMetrics.get(j.partId),bounds=document.gameplayLayout?.artDirection?.wardPaverMotifs;
  if(!Array.isArray(bounds)||!(j.w>0&&j.h>0))throw Error('B14 motif source metric missing');
  const intersect=bounds.filter(m=>x<m.x+m.radius+1&&x+z>m.x-m.radius-1&&y-w<m.z+m.radius+1&&y>m.z-m.radius-1);
  if(!intersect.length)return null;if(intersect.length!==1)throw Error('B14 motif source crop ambiguous');
  const m=intersect[0],r=m.radius+1;
  const sx=Math.max(0,Math.floor((m.x-r-x)/z*j.w)),ex=Math.min(j.w,Math.ceil((m.x+r-x)/z*j.w));
  const sy=Math.max(0,Math.floor((m.z-r-(y-w))/w*j.h)),ey=Math.min(j.h,Math.ceil((m.z+r-(y-w))/w*j.h));
  if(!(ex>sx&&ey>sy&&(ex-sx)<=256&&(ey-sy)<=256))throw Error('B14 motif source crop invalid');
  return {sx,sy,width:ex-sx,height:ey-sy,uv:new THREE.Vector4(sx/j.w,1-ey/j.h,(ex-sx)/j.w,(ey-sy)/j.h)};
 };
 const motifCrops=new Map([...groups.values()].map(jobs=>[jobs,motifCrop(jobs)]));
 const groupBudget=[...groups.values()]''')
repl('+(stripSide(jobs)?stripW*stripH*10:0),0)', '+(stripSide(jobs)?stripW*stripH*10:0)+(motifCrops.get(jobs)?motifCrops.get(jobs).width*motifCrops.get(jobs).height*10:0),0)')
repl(' function applyGroundDetail(material,strip=null,metric=null){',' function applyGroundDetail(material,strip=null,metric=null,motif=null){')
repl('      shader.uniforms.b14TownMask={value:townMask};shader.uniforms.b14TownMetric={value:metric};','''      shader.uniforms.b14TownMask={value:townMask};shader.uniforms.b14TownMetric={value:metric};
      if(motif){shader.uniforms.b14Motif={value:motif.texture};shader.uniforms.b14MotifUV={value:motif.uv};shader.fragmentShader=shader.fragmentShader.replace('#include <map_pars_fragment>','#include <map_pars_fragment>\\nuniform sampler2D b14Motif; uniform vec4 b14MotifUV;');}''')
repl('      shader.fragmentShader=shader.fragmentShader.replace(/float b09Height=[^;]+;/,m=>m+\'\\n\'+district);','''      const motifDistrict=motif?district.replace('vec3 b14district=mix(mix(b14earthColor,b14paveColor,b14pave),b09base,b14motif);','vec2 b14motifUV=(vMapUv-b14MotifUV.xy)/b14MotifUV.zw;\\nvec3 b14motifSource=texture2D(b14Motif,clamp(b14motifUV,0.0,1.0)).rgb;\\nvec3 b14district=mix(mix(b14earthColor,b14paveColor,b14pave),b14motifSource,b14motif);'):district;
      shader.fragmentShader=shader.fragmentShader.replace(/float b09Height=[^;]+;/,m=>m+'\\n'+motifDistrict);''')
repl("strip?'B14-town-district-strip-v1':'B14-town-district-v1'","strip?'B14-town-district-strip-v1':motif?'B14-town-district-motif-v1':'B14-town-district-v1'")
repl(' let bitmap,probe,stripBitmap;',' let bitmap,probe,stripBitmap,motifBitmap;')
repl(' const texture=new THREE.Texture(bitmap);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=clampGround?', ''' let motif=null;const crop=motifCrops.get(jobs);
 if(crop){motifBitmap=await createImageBitmap(blob,crop.sx,crop.sy,crop.width,crop.height,{imageOrientation:'flipY'});if(disposed){bitmap.close();motifBitmap.close();break;}const mt=new THREE.Texture(motifBitmap);mt.flipY=false;mt.colorSpace=THREE.SRGBColorSpace;mt.wrapS=mt.wrapT=THREE.ClampToEdgeWrapping;mt.generateMipmaps=true;mt.minFilter=THREE.LinearMipmapLinearFilter;mt.magFilter=THREE.LinearFilter;mt.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);mt.needsUpdate=true;textures.set(uri+'#ward-motif-source',mt);motif={texture:mt,uv:crop.uv};estimatedBytes+=motifBitmap.width*motifBitmap.height*10;townMotifCrops++;motifBitmap=null;}
 const texture=new THREE.Texture(bitmap);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=clampGround?''')
repl('applyGroundDetail(j.material,strip,metric);','applyGroundDetail(j.material,strip,metric,motif);')
repl('stripBitmap?.close();failed++;','stripBitmap?.close();motifBitmap?.close();failed++;')
repl('townDetailParts,townMaskSize}:{}','townDetailParts,townMaskSize,townMotifCrops}:{}')
repl('const townBudget=(bridgePass?168:96)*1024*1024;', 'const townBudget=(bridgePass?170:96)*1024*1024;')
out.write_text(s);print(hashlib.sha256(out.read_bytes()).hexdigest())
