#!/usr/bin/env python3
"""Bounded B14 central-road texture refinement against exact R09. No assets are written or replaced in Drive."""
import pathlib,sys,hashlib,re
p=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); s=p.read_text()
ORIGINAL='7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482'
expected=sys.argv[3] if len(sys.argv)>3 else ORIGINAL
assert re.fullmatch(r'[a-f0-9]{64}',expected) and hashlib.sha256(p.read_bytes()).hexdigest()==expected, 'unexpected source hash'
def replace(old,new):
 global s
 assert s.count(old)==1,(s.count(old),old[:100]);s=s.replace(old,new)
replace("const paintJobs=[];let disposed=false;","const paintJobs=[];let disposed=false,arrivalMetricParts=0;")
replace("  const t=p.topologyMesh,g=new THREE.BufferGeometry();",'''  const t=p.topologyMesh,g=new THREE.BufferGeometry();
  // This mapping is verified against the four authored B14 ground/apron
  // meshes, not guessed from screen coordinates. Pinned collision receipt has
  // inner curb faces ~4.83m from center through z129.87–156.40.
  if(options.arrivalTextureQuality===true&&['lanternreach-b04-ground-08','lanternreach-b04-ground-12','lanternreach-b14-cinderwood-scenery-apron-west','lanternreach-b14-cinderwood-scenery-apron-east'].includes(p.id)){
   const west=p.id.endsWith('08')||p.id.endsWith('west'),x0=west?-90:0;
   const pos=p.position||[0,0,0],rot=p.rotation||[0,0,0],scale=p.scale||[1,1,1];
   if(rot.some(v=>v!==0)||scale.some(v=>v!==1)||t.uvs.length!==2*t.positions.length/3)throw Error('B14 arrival metric mapping invalid');
   for(let i=0,j=0;i<t.positions.length;i+=3,j+=2){
    const u=(t.positions[i]+pos[0]-x0)/90,v=Math.abs(156-t.positions[i+2]-pos[2])/78;
    if(!Number.isFinite(u)||!Number.isFinite(v)||Math.abs(t.uvs[j]-u)>1e-5||Math.abs(t.uvs[j+1]-v)>1e-5)throw Error('B14 arrival metric UV mismatch '+p.id);
   }
   arrivalMetricParts++;
  }''')
replace(""" let estimatedBytes=0,selectiveGroups=0,detailMaps=null;
 const groundIds=new Set(['lanternreach-b04-ground-08','lanternreach-b04-ground-12']), atlasId='lanternreach-b02-b06-frontage-001-01';
 const enlargedIds=new Set(['lanternreach-art-047-01']);
 const groupCap=jobs=>options.mapQuality?(jobs.some(j=>groundIds.has(j.partId)||j.partId===atlasId)?1024:jobs.some(j=>enlargedIds.has(j.partId))?512:cap):cap;
 const groupBudget=[...groups.values()].reduce((sum,jobs)=>sum+groupCap(jobs)**2*10,0)+(options.mapQuality?2*256*256*10:0);""",""" let estimatedBytes=0,selectiveGroups=0,detailMaps=null,arrivalStrips=0;
 const groundIds=new Set(['lanternreach-b04-ground-08','lanternreach-b04-ground-12']), atlasId='lanternreach-b02-b06-frontage-001-01';
 const enlargedIds=new Set(['lanternreach-art-047-01']);
 // B14 has two original 2048x2048 painted ground sheets, stretched across 90x78m
 // each. Retain full source texels only within the 22.5m-wide central strip
 // of each sheet. This keeps the current 1024 fallback and geometry untouched.
 const arrivalQuality=options.arrivalTextureQuality===true&&options.mapQuality===true;
 const stripW=512,stripH=2048,detailSize=arrivalQuality?512:256;
 if(arrivalQuality&&arrivalMetricParts!==4)throw Error('B14 arrival metric ground parts missing');
 const stripSide=jobs=>arrivalQuality?(jobs.some(j=>j.partId==='lanternreach-b04-ground-08')?'west':jobs.some(j=>j.partId==='lanternreach-b04-ground-12')?'east':null):null;
 const isGroundSheet=id=>/^lanternreach-b04-ground-\\d{2}$/.test(id);
 const groupCap=jobs=>options.mapQuality?(jobs.some(j=>groundIds.has(j.partId)||j.partId===atlasId)?1024:jobs.some(j=>enlargedIds.has(j.partId))?512:cap):cap;
 const groupBudget=[...groups.values()].reduce((sum,jobs)=>sum+groupCap(jobs)**2*10+(stripSide(jobs)?stripW*stripH*10:0),0)+(options.mapQuality?2*detailSize*detailSize*10:0);""")
replace(""" const blob=await(await fetch(url)).blob(),bitmap=await createImageBitmap(blob,{resizeWidth:256,resizeHeight:256,resizeQuality:'high',imageOrientation:'flipY'});""",""" const blob=await(await fetch(url)).blob(),bitmap=await createImageBitmap(blob,{resizeWidth:detailSize,resizeHeight:detailSize,resizeQuality:'high',imageOrientation:'flipY'});""")
replace("estimatedBytes+=256*256*10;return t;","estimatedBytes+=detailSize*detailSize*10;return t;")
replace(""" function applyGroundDetail(material){
   material.onBeforeCompile=shader=>{
    shader.uniforms.b09Road={value:detailMaps.road};shader.uniforms.b09Earth={value:detailMaps.earth};""",""" function applyGroundDetail(material,strip=null){
   material.onBeforeCompile=shader=>{
    shader.uniforms.b09Road={value:detailMaps.road};shader.uniforms.b09Earth={value:detailMaps.earth};""")
replace("""    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',"#include <normal_fragment_maps>\\nvec3 b09sx=""","""    if(strip){
      shader.uniforms.b14ArrivalStrip={value:strip.texture};shader.uniforms.b14ArrivalStripStart={value:strip.start};
      shader.fragmentShader=shader.fragmentShader.replace('#include <map_pars_fragment>','#include <map_pars_fragment>\\nuniform sampler2D b14ArrivalStrip; uniform float b14ArrivalStripStart;');
      // Fourfold strip-coordinate scaling exactly recovers original horizontal
      // source density. Fade across 1.8m (0.02 global UV) outer boundary only;
      // keep the centre join exact between West/East and reflected apron UVs.
      const patch="vec2 b14uv=vec2((vMapUv.x-b14ArrivalStripStart)*4.0,vMapUv.y);\\nfloat b14weight=b14ArrivalStripStart>0.5?smoothstep(0.75,0.77,vMapUv.x):1.0-smoothstep(0.23,0.25,vMapUv.x);\\nvec3 b09base=mix(diffuseColor.rgb,texture2D(b14ArrivalStrip,b14uv).rgb,b14weight);";
      shader.fragmentShader=shader.fragmentShader.replace('vec3 b09base=diffuseColor.rgb;',patch);
      // The previous absolute red-minus-blue/red-minus-green mask misclassifies
      // neutral warm paving as gold, allowing low-res duplicate paving into the
      // detail pass. Compare channel separation relative to the red channel,
      // preserving actual red ink and saturated golden paint rather than stone.
      const ink="float b14rg=(b09base.r-b09base.g)/max(b09base.r,0.001);\\nfloat b14rb=(b09base.r-b09base.b)/max(b09base.r,0.001);\\nfloat b09gold=max(smoothstep(0.36,0.43,b14rg)*smoothstep(0.40,0.52,b14rb),smoothstep(0.28,0.35,b14rg)*smoothstep(0.58,0.70,b14rb)*smoothstep(0.23,0.40,b09base.r));";
      shader.fragmentShader=shader.fragmentShader.replace(/float b09gold=max\\([^;]+;/,ink);
      // Paving is known from the authored barrier hull, safely inside its
      // ~4.83m inner edges. Fade before curbs and before z128 (world units),
      // leaving the rest of town under the existing terrain classifier.
      const metric="float b14roadX=abs(vMapUv.x-(b14ArrivalStripStart>0.5?1.0:0.0))*90.0;\\nfloat b14roadZ=vMapUv.y*78.0;\\nfloat b14walk=(1.0-smoothstep(4.0,4.55,b14roadX))*(1.0-smoothstep(24.0,28.0,b14roadZ));\\nb09mask=max(b09mask,b14walk);";
      shader.fragmentShader=shader.fragmentShader.replace(/float b09mask=[^;]+;/,m=>m+'\\n'+metric);
      shader.fragmentShader=shader.fragmentShader.replace('vec3 b09roadColor=mix(b09macro,vec3(0.235,0.224,0.18),0.62)*clamp(b09r/0.251,0.72,1.29);','vec3 b09roadColor=mix(b09macro,vec3(0.235,0.224,0.18),0.80)*clamp(b09r/0.251,0.56,1.35);');

    }
    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',"#include <normal_fragment_maps>\\nvec3 b09sx=""")
replace("material.customProgramCacheKey=()=> 'B09-ground-detail-review-v1';","material.customProgramCacheKey=()=>strip?'B14-ground-source-strip-v3':'B09-ground-detail-review-v1';")
replace(""" let bitmap,probe;
 try{
 const blob=await (await fetch(uri)).blob();""",""" let bitmap,probe,stripBitmap;
 try{
 const blob=await (await fetch(uri)).blob();""")
replace(""" const texture=new THREE.Texture(bitmap);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.generateMipmaps=true;texture.minFilter=THREE.LinearMipmapLinearFilter;texture.magFilter=THREE.LinearFilter;texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);texture.needsUpdate=true;textures.set(uri,texture);
 const variants=new Map();
 for(const j of jobs){const key=j.offset.join(',');let t=variants.get(key);if(!t){t=variants.size?texture.clone():texture;t.offset.set(...j.offset);t.needsUpdate=true;variants.set(key,t);if(t!==texture)textures.set(uri+'#'+key,t);}j.material.map=t;j.material.needsUpdate=true;}estimatedBytes+=bitmap.width*bitmap.height*10;for(const j of jobs)if(detailMaps&&groundIds.has(j.partId))applyGroundDetail(j.material);loaded++;
 }catch(e){probe?.close();bitmap?.close();failed++;console.warn('Lanternreach texture decode',e);}""",""" const side=stripSide(jobs),clampGround=arrivalQuality&&jobs.some(j=>isGroundSheet(j.partId));
 let strip=null;
 if(side){
  if(w!==2048||h!==2048||jobs.some(j=>j.offset.some(v=>v!==0)))throw Error('B14 arrival source strip dimensions/offset invalid');
  stripBitmap=await createImageBitmap(blob,side==='west'?w-stripW:0,0,stripW,stripH,{imageOrientation:'flipY'});
  if(disposed){bitmap.close();stripBitmap.close();break;}
  const st=new THREE.Texture(stripBitmap);st.flipY=false;st.colorSpace=THREE.SRGBColorSpace;st.wrapS=st.wrapT=THREE.ClampToEdgeWrapping;st.generateMipmaps=true;st.minFilter=THREE.LinearMipmapLinearFilter;st.magFilter=THREE.LinearFilter;st.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);st.needsUpdate=true;
  textures.set(uri+'#arrival-source-strip',st);strip={texture:st,start:side==='west'?.75:0};arrivalStrips++;estimatedBytes+=stripBitmap.width*stripBitmap.height*10;stripBitmap=null;
 }
 const texture=new THREE.Texture(bitmap);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=clampGround?THREE.ClampToEdgeWrapping:THREE.RepeatWrapping;texture.generateMipmaps=true;texture.minFilter=THREE.LinearMipmapLinearFilter;texture.magFilter=THREE.LinearFilter;texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);texture.needsUpdate=true;textures.set(uri,texture);
 const variants=new Map();
 for(const j of jobs){const key=j.offset.join(',');let t=variants.get(key);if(!t){t=variants.size?texture.clone():texture;t.offset.set(...j.offset);t.needsUpdate=true;variants.set(key,t);if(t!==texture)textures.set(uri+'#'+key,t);}j.material.map=t;j.material.needsUpdate=true;}estimatedBytes+=bitmap.width*bitmap.height*10;
 for(const j of jobs)if(detailMaps&&(groundIds.has(j.partId)||(strip&&j.partId.startsWith('lanternreach-b14-cinderwood-scenery-apron-'))))applyGroundDetail(j.material,strip);loaded++;
 }catch(e){probe?.close();bitmap?.close();stripBitmap?.close();failed++;console.warn('Lanternreach texture decode',e);}""")
replace("return {loaded,failed,cap,estimatedBytes,groupBudget,selectiveGroups,detailMaps:detailMaps?2:0};","return {loaded,failed,cap,estimatedBytes,groupBudget,selectiveGroups,detailMaps:detailMaps?2:0,...(arrivalQuality?{arrivalMetricParts,arrivalStrips,arrivalStripDimensions:[stripW,stripH],arrivalDetailSize:detailSize}:{})};")
replace("town=efNativeActorVisual(THREE,map,{mapQuality:materialPass,detailTextureUris:materialPass?map.materialRevision?.detailTextures:null});map=null;","town=efNativeActorVisual(THREE,map,{mapQuality:materialPass,arrivalTextureQuality:bridgePass,detailTextureUris:materialPass?map.materialRevision?.detailTextures:null});map=null;")
replace(""" const townTextures=await town.loadTextures(96*1024*1024);
 if(bridgePass&&(townTextures.loaded!==103||townTextures.failed||townTextures.detailMaps!==2||townTextures.groupBudget>96*1024*1024))throw Error('B14 material texture validation failed');""",""" const townBudget=(bridgePass?120:96)*1024*1024;
 const townTextures=await town.loadTextures(townBudget);
 if(bridgePass&&(townTextures.loaded!==103||townTextures.failed||townTextures.detailMaps!==2||townTextures.arrivalStrips!==2||townTextures.groupBudget>townBudget))throw Error('B14 material texture validation failed');""")
out.write_text(s)
print('source',expected,'candidate',hashlib.sha256(out.read_bytes()).hexdigest(),out)
