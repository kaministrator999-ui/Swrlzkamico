from pathlib import Path
import hashlib,sys
src=Path(sys.argv[1]); out=Path(sys.argv[2])
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
s=raw.decode()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:200],s.count(a))
 s=s.replace(a,b)
replace('const paintJobs=[];let disposed=false,arrivalMetricParts=0;', '''const paintJobs=[],townMetrics=new Map();let disposed=false,arrivalMetricParts=0;''')
replace('  g.setAttribute(\'position\',new THREE.Float32BufferAttribute(t.positions,3));g.setAttribute(\'uv\',new THREE.Float32BufferAttribute(t.uvs,2));g.setIndex(t.indices);g.computeVertexNormals();\n  const m=new THREE.MeshStandardMaterial({color:p.color', '''  // B14's cropped terrain tiles have individual world-to-UV extents. Verify
  // the affine map from every authored vertex before applying shared detail.
  if(options.arrivalTextureQuality===true&&/^lanternreach-b04-ground-\\d{2}$/.test(p.id)){
   const pos=p.position||[0,0,0],rot=p.rotation||[0,0,0],scale=p.scale||[1,1,1];
   let x0=Infinity,x1=-Infinity,z0=Infinity,z1=-Infinity;
   if(rot.some(v=>v!==0)||scale.some(v=>v!==1)||t.uvs.length!==2*t.positions.length/3)throw Error('B14 district metric mapping invalid');
   for(let i=0;i<t.positions.length;i+=3){const x=t.positions[i]+pos[0],z=t.positions[i+2]+pos[2];x0=Math.min(x0,x);x1=Math.max(x1,x);z0=Math.min(z0,z);z1=Math.max(z1,z);}
   const w=x1-x0,h=z1-z0;if(!(w>0&&h>0))throw Error('B14 district extent invalid');
   for(let i=0,j=0;i<t.positions.length;i+=3,j+=2){const u=(t.positions[i]+pos[0]-x0)/w,v=(z1-t.positions[i+2]-pos[2])/h;if(!Number.isFinite(u+v)||!Number.isFinite(t.uvs[j]+t.uvs[j+1])||Math.abs(t.uvs[j]-u)>1e-5||Math.abs(t.uvs[j+1]-v)>1e-5)throw Error('B14 district UV mismatch '+p.id);}
   townMetrics.set(p.id,new THREE.Vector4(x0,z1,w,h));
  }
  g.setAttribute('position',new THREE.Float32BufferAttribute(t.positions,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(t.uvs,2));g.setIndex(t.indices);g.computeVertexNormals();
  const m=new THREE.MeshStandardMaterial({color:p.color''')
replace('let estimatedBytes=0,selectiveGroups=0,detailMaps=null,arrivalStrips=0;', 'let estimatedBytes=0,selectiveGroups=0,detailMaps=null,arrivalStrips=0,townMask=null,townDetailParts=0;')
replace(" const groupCap=jobs=>options.mapQuality?(jobs.some(j=>groundIds.has(j.partId)||j.partId===atlasId)?1024:jobs.some(j=>enlargedIds.has(j.partId))?512:cap):cap;", """ // Preserve the existing arrival source strips. Spend the additional budget
 // on the largest, most frequently seen surfaces, not small repeated props.
 const townQuality=arrivalQuality,townMaskSize=512;
 if(townQuality&&townMetrics.size!==16)throw Error('B14 district ground missing');
 const groupCap=jobs=>{
  if(!options.mapQuality)return cap;
  if(jobs.some(j=>groundIds.has(j.partId)||j.partId===atlasId))return 1024;
  if(jobs.some(j=>enlargedIds.has(j.partId)))return 512;
  if(townQuality){
   if(jobs.some(j=>j.partId==='lanternreach-art-074-01'))return 512;
   if(jobs.some(j=>isGroundSheet(j.partId)||/^lanternreach-b02-b06-frontage-/.test(j.partId)))return 384;
   if(jobs.some(j=>/^lanternreach-art-\\d+-(01|05|07)$/.test(j.partId)||j.partId==='lanternreach-art-044-02')&&Math.max(j.w||0,j.h||0)>256))return 384;
  }
  return cap;
 };""")
# groupCap syntax fix parentheses
s=s.replace("if(jobs.some(j=>/^lanternreach-art-\\d+-(01|05|07)$/.test(j.partId)||j.partId==='lanternreach-art-044-02')&&Math.max(j.w||0,j.h||0)>256))", "if(jobs.some(j=>(/^lanternreach-art-\\d+-(01|05|07)$/.test(j.partId)||j.partId==='lanternreach-art-044-02')&&Math.max(j.w||0,j.h||0)>256))")
replace('+(options.mapQuality?2*detailSize*detailSize*10:0);','+(options.mapQuality?2*detailSize*detailSize*10:0)+(townQuality?townMaskSize*townMaskSize*10:0);')
replace(' function applyGroundDetail(material,strip=null){',''' // One shared authored route/court mask. Red marks paving, green protects
 // original district heraldry. This does not derive walkability or alter collision.
 if(townQuality){
  const layout=document.gameplayLayout;
  if(!Array.isArray(layout?.routes)||!layout?.courts||!Array.isArray(layout.artDirection?.wardPaverMotifs)||layout.bounds?.[0]!==360||layout.bounds?.[1]!==312)throw Error('B14 district layout missing');
  const canvas=window.document.createElement('canvas');canvas.width=canvas.height=townMaskSize;
  const ctx=canvas.getContext('2d');ctx.fillStyle='#000';ctx.fillRect(0,0,townMaskSize,townMaskSize);
  ctx.setTransform(townMaskSize/360,0,0,townMaskSize/312,townMaskSize/2,townMaskSize/2);
  const drawPath=points=>{if(!Array.isArray(points)||points.length<2||!points.every(p=>p.length===2&&p.every(Number.isFinite)))throw Error('B14 district path invalid');ctx.beginPath();ctx.moveTo(...points[0]);for(const p of points.slice(1))ctx.lineTo(...p);};
  ctx.strokeStyle=ctx.fillStyle='#f00';ctx.lineCap=ctx.lineJoin='round';
  for(const route of layout.routes){if(route.layer!=='ground')continue;if(!(route.width>0))throw Error('B14 district width invalid');drawPath(route.points);ctx.lineWidth=route.width*.94;ctx.stroke();}
  for(const points of Object.values(layout.courts)){drawPath(points);ctx.closePath();ctx.fill();}
  ctx.globalCompositeOperation='lighter';ctx.fillStyle='#0f0';
  for(const motif of layout.artDirection.wardPaverMotifs){if(![motif.x,motif.z,motif.radius].every(Number.isFinite)||motif.radius<=0)throw Error('B14 district motif invalid');ctx.beginPath();ctx.arc(motif.x,motif.z,motif.radius+.5,0,2*Math.PI);ctx.fill();}
  const t=new THREE.CanvasTexture(canvas);t.colorSpace=THREE.NoColorSpace;t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;townMask=t;textures.set('b14-authored-district-mask',t);estimatedBytes+=townMaskSize*townMaskSize*10;
 }
 function applyGroundDetail(material,strip=null,metric=null){''')
replace("    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',",'''    if(metric){
      shader.uniforms.b14TownMask={value:townMask};shader.uniforms.b14TownMetric={value:metric};
      shader.fragmentShader=shader.fragmentShader.replace('#include <map_pars_fragment>','#include <map_pars_fragment>\\nuniform sampler2D b14TownMask; uniform vec4 b14TownMetric;');
      const district="vec2 b14world=b14TownMetric.xy+vec2(vMapUv.x*b14TownMetric.z,-vMapUv.y*b14TownMetric.w);\\nvec2 b14maskUV=vec2(b14world.x/360.0+0.5,0.5-b14world.y/312.0);\\nvec2 b14m=texture2D(b14TownMask,b14maskUV).rg;\\nfloat b14pave=smoothstep(0.15,0.85,b14m.r);\\nfloat b14motif=smoothstep(0.1,0.8,b14m.g);\\nfloat b14r=dot(texture2D(b09Road,b14world*0.5).rgb,vec3(0.2126,0.7152,0.0722));\\nfloat b14e=dot(texture2D(b09Earth,b14world*0.5).rgb,vec3(0.2126,0.7152,0.0722));\\nvec3 b14macro=textureLod(map,vMapUv,2.5).rgb;\\nvec3 b14paveColor=b14macro*clamp(b14r/0.251,0.52,1.42);\\nvec3 b14earthColor=b09base*mix(1.0,clamp(b14e/0.143,0.70,1.30),0.45);\\nvec3 b14district=mix(mix(b14earthColor,b14paveColor,b14pave),b09base,b14motif);\\nfloat b14districtHeight=mix(b14e*0.012,b14r*0.034,b14pave)*(1.0-b14motif);\\nfloat b14districtWeight="+(strip?"smoothstep(28.0,32.0,vMapUv.y*78.0)":"1.0")+";\\ndiffuseColor.rgb=mix(diffuseColor.rgb,b14district,b14districtWeight);\\nb09Height=mix(b09Height,b14districtHeight,b14districtWeight);";
      shader.fragmentShader=shader.fragmentShader.replace(/float b09Height=[^;]+;/,m=>m+'\\n'+district);
    }
    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',''')
replace("material.customProgramCacheKey=()=>strip?'B14-ground-source-strip-v3':'B09-ground-detail-review-v1';","material.customProgramCacheKey=()=>metric?(strip?'B14-town-district-strip-v1':'B14-town-district-v1'):(strip?'B14-ground-source-strip-v3':'B09-ground-detail-review-v1');")
replace(" for(const j of jobs)if(detailMaps&&(groundIds.has(j.partId)||(strip&&j.partId.startsWith('lanternreach-b14-cinderwood-scenery-apron-'))))applyGroundDetail(j.material,strip);loaded++;"," for(const j of jobs){const metric=townQuality?townMetrics.get(j.partId):null;if(detailMaps&&(metric||groundIds.has(j.partId)||(strip&&j.partId.startsWith('lanternreach-b14-cinderwood-scenery-apron-')))){applyGroundDetail(j.material,strip,metric);if(metric)townDetailParts++;}}loaded++;")
replace('arrivalDetailSize:detailSize}:{}','arrivalDetailSize:detailSize,townDetailParts,townMaskSize}:{}')
replace('const townBudget=(bridgePass?120:96)*1024*1024;','const townBudget=(bridgePass?168:96)*1024*1024;')
replace('townTextures.arrivalStrips!==2||townTextures.groupBudget>townBudget','townTextures.arrivalStrips!==2||townTextures.townDetailParts!==16||townTextures.groupBudget>townBudget')
out.write_text(s)
print(hashlib.sha256(out.read_bytes()).hexdigest())
