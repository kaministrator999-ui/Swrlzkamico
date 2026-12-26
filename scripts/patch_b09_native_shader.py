from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s[s.index('function efNativeActorVisual'):s.index('const efLanternreach={')]
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b,1)
once("paintJobs.push({uri:p.uvPaintPNG,material:m,offset:p.uvPaintOffset||[0,0],limit:p.uvPaintMaxSize||8192,w:p.uvPaintSourceW,h:p.uvPaintSourceH});","paintJobs.push({uri:p.uvPaintPNG,material:m,offset:p.uvPaintOffset||[0,0],limit:p.uvPaintMaxSize||8192,w:p.uvPaintSourceW,h:p.uvPaintSourceH,partId:p.id});")
import json
mapfrag="""#include <map_fragment>
vec3 b09base=diffuseColor.rgb;
vec2 b09uv=vMapUv*vec2(45.0,39.0);
vec3 b09road=texture2D(b09Road,b09uv).rgb;
vec3 b09earth=texture2D(b09Earth,b09uv).rgb;
vec3 b09macro=textureLod(map,vMapUv,3.0).rgb;
float b09mask=smoothstep(0.184,0.245,b09macro.r)*smoothstep(0.007,0.023,b09macro.r-b09macro.g);
float b09gold=max(smoothstep(0.12,0.22,b09base.r-b09base.b)*smoothstep(0.27,0.42,b09base.r),smoothstep(0.055,0.105,b09base.r-b09base.g)*smoothstep(0.09,0.16,b09base.r-b09base.b));
float b09r=dot(b09road,vec3(0.2126,0.7152,0.0722));
float b09e=dot(b09earth,vec3(0.2126,0.7152,0.0722));
float b09mod=mix(b09e/0.143,b09r/0.251,b09mask);
vec3 b09roadColor=mix(b09macro,vec3(0.235,0.224,0.18),0.62)*clamp(b09r/0.251,0.72,1.29);
vec3 b09earthColor=b09base*mix(1.0,clamp(b09e/0.143,0.78,1.20),0.37);
diffuseColor.rgb=mix(mix(b09earthColor,b09roadColor,b09mask),b09base,b09gold);
float b09Height=mix(b09e*0.012,b09r*0.045,b09mask)*(1.0-b09gold);
"""
normalfrag="""#include <normal_fragment_maps>
vec3 b09sx=dFdx(-vViewPosition),b09sy=dFdy(-vViewPosition);
vec3 b09R1=cross(b09sy,normal),b09R2=cross(normal,b09sx);
float b09det=dot(b09sx,b09R1);
vec3 b09grad=sign(b09det)*(dFdx(b09Height)*b09R1+dFdy(b09Height)*b09R2);
normal=normalize(max(abs(b09det),1e-8)*normal-b09grad);
"""
control="""
 let estimatedBytes=0,selectiveGroups=0,detailMaps=null;
 const groundIds=new Set(['lanternreach-b04-ground-08','lanternreach-b04-ground-12']), atlasId='lanternreach-b02-b06-frontage-001-01';
 const enlargedIds=new Set(['lanternreach-art-047-01']);
 const groupCap=jobs=>options.mapQuality?(jobs.some(j=>groundIds.has(j.partId)||j.partId===atlasId)?1024:jobs.some(j=>enlargedIds.has(j.partId))?512:cap):cap;
 const groupBudget=[...groups.values()].reduce((sum,jobs)=>sum+groupCap(jobs)**2*10,0)+(options.mapQuality?2*256*256*10:0);
 if(groupBudget>budget)throw Error('Selective texture budget exceeded: '+groupBudget);
 async function detailMap(url){
  const blob=await(await fetch(url)).blob(),bitmap=await createImageBitmap(blob,{resizeWidth:256,resizeHeight:256,resizeQuality:'high',imageOrientation:'flipY'});
  const t=new THREE.Texture(bitmap);t.flipY=false;t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);t.needsUpdate=true;textures.set(url,t);estimatedBytes+=256*256*10;return t;
 }
 if(options.mapQuality){detailMaps={road:await detailMap('/road-detail.jpg'),earth:await detailMap('/earth-detail.jpg')};}
 function applyGroundDetail(material){
   material.onBeforeCompile=shader=>{
    shader.uniforms.b09Road={value:detailMaps.road};shader.uniforms.b09Earth={value:detailMaps.earth};
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_pars_fragment>','#include <map_pars_fragment>\\nuniform sampler2D b09Road; uniform sampler2D b09Earth;');
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',MAPFRAG);
    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',NORMALFRAG);
   };
   material.customProgramCacheKey=()=> 'B09-ground-detail-review-v1';
 }
 """.replace('MAPFRAG',json.dumps(mapfrag)).replace('NORMALFRAG',json.dumps(normalfrag))
once('let loaded=0,failed=0;','let loaded=0,failed=0;'+control)
once('const limit=Math.min(cap,...jobs.map(j=>j.limit)),factor=Math.min(1,limit/Math.max(w,h));','const chosenCap=groupCap(jobs);if(chosenCap>cap)selectiveGroups++;const limit=Math.min(chosenCap,...jobs.map(j=>j.limit)),factor=Math.min(1,limit/Math.max(w,h));')
once('loaded++;\n }catch(e){probe','estimatedBytes+=bitmap.width*bitmap.height*10;for(const j of jobs)if(detailMaps&&groundIds.has(j.partId))applyGroundDetail(j.material);loaded++;\n }catch(e){probe')
once('return {loaded,failed,cap};','return {loaded,failed,cap,estimatedBytes,groupBudget,selectiveGroups,detailMaps:detailMaps?2:0};')
once('town=efNativeActorVisual(THREE,map);map=null;','town=efNativeActorVisual(THREE,map,{mapQuality:window.reviewMode==="selective"});map=null;')
Path(sys.argv[2]).write_text(s)
