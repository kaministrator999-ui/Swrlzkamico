#!/usr/bin/env python3
"""Held original B14 gothic material/scenery review on exact #627 R2. No deployment."""
import hashlib,sys
from pathlib import Path
a,b=map(Path,sys.argv[1:]);raw=a.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='5b0bddbbc381667912997f940dfec117812a17489b245b80ffa8268b479b5bef'
s=raw.decode()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:140],s.count(old))
 s=s.replace(old,new)
rep('const paintJobs=[],townMetrics=new Map();let disposed=false,arrivalMetricParts=0;', '''const paintJobs=[],townMetrics=new Map(),gothicJobs=[];let disposed=false,arrivalMetricParts=0;
 const gothicQuality=options.arrivalTextureQuality===true&&options.mapQuality===true;
 const gothicSize=256,gothicLightSize=512;
 const gothicBytes=(4*gothicSize*gothicSize+gothicLightSize*gothicLightSize)*10;
 let gothicReport=null;''')
rep("  if(skin){mesh.normalizeSkinWeights();mesh.frustumCulled=false;}","""  if(gothicQuality)gothicJobs.push({id:p.id,name:p.name||p.id,kind:p.material,color:p.color,painted:!!p.uvPaintPNG,mesh});
  if(skin){mesh.normalizeSkinWeights();mesh.frustumCulled=false;}""")
rep('+(townQuality?townMaskSize*townMaskSize*10:0);','+(townQuality?townMaskSize*townMaskSize*10:0)+(gothicQuality?gothicBytes:0);')
rep(" return {loaded,failed,cap,estimatedBytes,groupBudget,selectiveGroups,detailMaps:detailMaps?2:0", """ if(gothicQuality&&!disposed){gothicReport=applyGothicScenery();estimatedBytes+=gothicBytes;}
 return {loaded,failed,cap,estimatedBytes,groupBudget,selectiveGroups,detailMaps:detailMaps?2:0,gothicReport""")
# Build original texture/palette system and small scenic visual embellishments after exact native texture load.
rep(' return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose,',r''' // Original Lanternreach art direction, intentionally no external game images.
 // Deterministic, repeatable surface patterns with native-map pigment retention.
 function applyGothicScenery(){
  const sat=x=>Math.max(0,Math.min(1,x)),mod=(x,m)=>((x%m)+m)%m;
  const hash=(x,y,k)=>{let a=Math.imul(x|0,374761393)^Math.imul(y|0,668265263)^Math.imul(k|0,1274126177);a=Math.imul(a^(a>>>13),1274126177);return ((a^(a>>>16))>>>0)/4294967295;};
  function noise(x,y,period,k){
   const ix=Math.floor(x),iy=Math.floor(y),fx=x-ix,fy=y-iy;
   const u=fx*fx*(3-2*fx),v=fy*fy*(3-2*fy);
   const h=(a,b)=>hash(mod(a,period),mod(b,period),k);
   return (h(ix,iy)*(1-u)+h(ix+1,iy)*u)*(1-v)+(h(ix,iy+1)*(1-u)+h(ix+1,iy+1)*u)*v;
  }
  const maps={};
  for(const [family,k] of [['stone',11],['wood',23],['roof',37],['plant',51]]){
   const c=window.document.createElement('canvas');c.width=c.height=gothicSize;const ctx=c.getContext('2d'),im=ctx.createImageData(gothicSize,gothicSize);
   for(let y=0;y<gothicSize;y++)for(let x=0;x<gothicSize;x++){
    const u=x/gothicSize,v=y/gothicSize,coarse=noise(u*8,v*8,8,k),medium=noise(u*32,v*32,32,k+1),fine=hash(x,y,k+2),weather=.48+.22*coarse+.16*medium+.14*fine;
    let grain=weather,shape=weather,moss=sat((coarse*.64+medium*.36-.62)*2.8);
    if(family==='stone'){
     const row=Math.floor(y/32),sx=mod(x+row%2*32,64),sy=mod(y,32),d=Math.min(sx,64-sx,sy,32-sy),block=hash(Math.floor((x+row%2*32)/64)%4,row,9);
     shape=(d<2?.22:d<4?.48+(d-2)*.14:.68+block*.18)*(.74+medium*.20+fine*.06);grain=.54+.25*coarse+.13*medium+.08*fine;
    }else if(family==='wood'){
     const g=noise(u*64,v*4,64,k+3),w=noise(u*4,v*4,4,k+4),line=.5+.5*Math.sin((u*61+w*.6)*Math.PI*2);
     grain=.34+.38*g+.13*line+.13*medium;const edge=Math.min(mod(x,48),48-mod(x,48));shape=(edge<2?.30:.84)*(.55+.45*grain);
     moss=sat((coarse-.70)*2.5);
    }else if(family==='roof'){
     const row=Math.floor(y/48),sx=mod(x+(row%2)*32,64),sy=mod(y,48),d=Math.min(sx,64-sx,sy,48-sy);
     shape=(d<2?.28:sy>44?.42:.63+.22*hash(Math.floor((x+row%2*32)/64)%4,row,k))*weather;
     grain=.45+.34*medium+.14*coarse;
    }else{
     const veining=.5+.5*Math.sin((u*12+v*16+medium*.45)*Math.PI*2);
     grain=.38+.36*medium+.15*veining+.11*fine;shape=grain;moss=sat((coarse-.42)*1.9);
    }
    const i=(y*gothicSize+x)*4;im.data[i]=Math.round(sat(grain)*255);im.data[i+1]=Math.round(sat(shape)*255);im.data[i+2]=Math.round(sat(moss)*255);im.data[i+3]=255;
   }
   ctx.putImageData(im,0,0);
   const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.NoColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=THREE.LinearFilter;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy()||1);maps[family]=t;textures.set('gothic-r1-'+family,t);
  }
  // Authored fixed lamp positions -> a compact, soft locality map. No new
  // unbounded realtime lights; the same scene light rig remains installed.
  const c=window.document.createElement('canvas');c.width=c.height=gothicLightSize;const ctx=c.getContext('2d');ctx.fillStyle='#000';ctx.fillRect(0,0,c.width,c.height);
  const placements=document.gameplayLayout?.artDirection?.lightPlacement;
  if(!Array.isArray(placements)||!placements.every(l=>Array.isArray(l.position)&&l.position.length===3&&l.position.every(Number.isFinite)))throw Error('B14 local lantern art metadata missing');
  ctx.setTransform(gothicLightSize/360,0,0,gothicLightSize/312,gothicLightSize/2,gothicLightSize/2);ctx.globalCompositeOperation='lighter';
  for(const lamp of placements){
   const [x,y,z]=lamp.position,r=Math.max(2.3,Math.min(7.0,3+(lamp.power||35)*.045)),teal=lamp.tone==='teal',g=ctx.createRadialGradient(x,z,0,x,z,r);
   g.addColorStop(0,teal?'rgba(0,120,0,.68)':'rgba(185,0,0,.78)');g.addColorStop(.38,teal?'rgba(0,95,0,.46)':'rgba(145,0,0,.55)');g.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=g;ctx.fillRect(x-r,z-r,r*2,r*2);
  }
  const lampMap=new THREE.CanvasTexture(c);lampMap.colorSpace=THREE.NoColorSpace;lampMap.wrapS=lampMap.wrapT=THREE.ClampToEdgeWrapping;lampMap.generateMipmaps=true;lampMap.minFilter=THREE.LinearMipmapLinearFilter;lampMap.magFilter=THREE.LinearFilter;textures.set('gothic-r1-lamps',lampMap);
  const counts={ground:0,stone:0,wood:0,roof:0,plant:0,metal:0,water:0,cloth:0,glass:0,other:0},geometry={canopyComponents:0,canopyTriangles:0,spireCount:0,spireTriangles:0,gableCount:0,gableTriangles:0,addedDrawCalls:0};
  function family(j){
   const n=j.name.toLowerCase(),k=j.kind;
   if(k==='emissive'||/lit windows|lit lantern glass|lantern glass|wardlight glass|glowing accents|banked coals/.test(n))return 'glass';
   if(/painted stone and earth|cinderwood-scenery-apron/.test(n)||j.id.includes('scenery-apron'))return 'ground';
   if(/tidal water|still water|canal water/.test(n))return 'water';
   if(/tree[s]? and shrub|grasses|brush|bank reeds|seed heads|moss|grit at parapet|leaf drift|windblown.*leaves|blossoms|herb stems/.test(n))return 'plant';
   if(/trunks and roots|posts and panelling|panelling|timber|wood|plank|barrel stave|crate board|end grain|framing|handrails|roof ridge and fascia|woodpile|wheels|shutters|lintel/.test(n))return 'wood';
   if(/roof|gable siding|ceramic tile|ridge and fascia|ridge flashing|ridge bolt|shingles/.test(n)&&!/crown stone/.test(n))return 'roof';
   if(k==='metal'||/iron|bronze|copper|forged|ferrules|banding|rim|hinge|cage|chain/.test(n))return 'metal';
   if(/stone|masonry|pav(ed|ing)|footing|wall shell|gate tower|parapet|curb|threshold|stair|step|coping|court|garden stone|local landmark/.test(n)||j.id.includes('-frontage-'))return 'stone';
   if(/fabric|woven|canvas|cloth|textile|banner|runner|folio|scroll/.test(n))return 'cloth';
   return 'other';
  }
  const style={
   ground:['stone',.52,.32,[.83,.97,1.10],.94,.48],
   stone:['stone',.56,.43,[.78,.94,1.11],.88,.49],
   wood:['wood',.59,.32,[.88,.79,.68],.91,.54],
   roof:['roof',.49,.38,[.72,.89,1.08],.88,.55],
   plant:['plant',.62,.24,[.73,.95,.70],.95,.92],
   metal:['stone',.65,.44,[.78,.90,1.00],.72,.77],
   water:['stone',.47,.33,[.65,.89,1.06],.42,.32],
   cloth:['wood',.69,.22,[.91,.83,.80],.94,1.10],
   other:['stone',.74,.25,[.87,.92,.95],.87,.81]
  };
  function surface(m,group,painted,groundMetric=false,groundStrip=false){
   const [map,factor,muted,tone,rough,texScale]=style[group],old=m.onBeforeCompile,key=m.customProgramCacheKey.bind(m)();
   m.roughness=rough;m.metalness=group==='metal'?.22:group==='water'?.06:0;
   m.onBeforeCompile=shader=>{
    old?.call(m,shader);
    shader.uniforms.b15Surface={value:maps[map]};shader.uniforms.b15Lantern={value:lampMap};shader.uniforms.b15Tone={value:new THREE.Vector3(...tone)};
    shader.uniforms.b15Factor={value:factor};shader.uniforms.b15Muted={value:muted};shader.uniforms.b15Scale={value:texScale};
    shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 b15World; varying vec3 b15Norm;').replace('#include <worldpos_vertex>','#include <worldpos_vertex>\nb15World=(modelMatrix*vec4(transformed,1.0)).xyz; b15Norm=normalize(mat3(modelMatrix)*objectNormal);');
    shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 b15World; varying vec3 b15Norm; uniform sampler2D b15Surface; uniform sampler2D b15Lantern; uniform vec3 b15Tone; uniform float b15Factor; uniform float b15Muted; uniform float b15Scale;');
    const keep=groundMetric?'b14motif':groundStrip?'b09gold':'0.0';
    const surf='vec3 b15N=abs(normalize(b15Norm));\nvec2 b15UV=b15N.y>max(b15N.x,b15N.z)?b15World.xz:(b15N.x>b15N.z?b15World.zy:b15World.xy);\nvec3 b15Tex=texture2D(b15Surface,b15UV*b15Scale).rgb;\nvec2 b15Lit=texture2D(b15Lantern,vec2(b15World.x/360.0+0.5,0.5-b15World.z/312.0)).rg;\nfloat b15L=dot(diffuseColor.rgb,vec3(0.2126,0.7152,0.0722));\nfloat b15Keep='+keep+';\nvec3 b15Original=diffuseColor.rgb;\nvec3 b15Pigment=mix(diffuseColor.rgb,vec3(b15L)*b15Tone,b15Muted)*b15Tone*b15Factor;\nfloat b15Grain='+((painted||group==='ground')?'mix(0.78,1.24,b15Tex.r)':'mix(0.48,1.23,b15Tex.g)')+';\nfloat b15Weather='+((group==='stone'||group==='ground'||group==='roof')?'b15Tex.b*0.22':'b15Tex.b*0.06')+';\nb15Pigment=mix(b15Pigment*b15Grain,b15Pigment*vec3(0.80,1.02,0.73),b15Weather);\nvec3 b15Warm=vec3(1.45,0.70,0.26)*b15Lit.r+vec3(0.24,0.78,0.86)*b15Lit.g;\ndiffuseColor.rgb=mix(b15Pigment,b15Original*0.81,b15Keep)*(vec3(1.0)+b15Warm);\n';
    shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',surf+'#include <roughnessmap_fragment>');
   };
   m.customProgramCacheKey=()=>key+'-B14-gothic-r1-'+group+'-'+(painted?'paint':'solid')+'-'+(groundMetric?'metric':groundStrip?'strip':'none');m.needsUpdate=true;
  }
  // Existing meshes remain intact. Decorative additions are merged in only
  // three extra draw calls and sit within canopy bounds or high on roof trim.
  const foliage=[],spires=[],gables=[];
  function append(target,g,x,y,z,sx,sy,sz,color=null){
   const p=g.getAttribute('position'),ix=g.index,vs=target.length?target:target;
   const count=ix?ix.count:p.count;
   for(let i=0;i<count;i++){const q=ix?ix.getX(i):i;vs.push(p.getX(q)*sx+x,p.getY(q)*sy+y,p.getZ(q)*sz+z);}
   g.dispose();
  }
  function components(mesh){
   const g=mesh.geometry,p=g.getAttribute('position'),parent=Array.from({length:p.count},(_,i)=>i),find=i=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
   const seen=new Map(),idx=g.index;
   for(let i=0;i<idx.count;i+=3){const a=find(idx.getX(i));parent[find(idx.getX(i+1))]=a;parent[find(idx.getX(i+2))]=a;}
   for(let i=0;i<p.count;i++){const k=[p.getX(i),p.getY(i),p.getZ(i)].map(v=>Math.round(v*1e5)).join(',');if(seen.has(k))parent[find(i)]=find(seen.get(k));else seen.set(k,i);}
   const result=new Map(),v=new THREE.Vector3();mesh.updateWorldMatrix(true,false);
   for(let i=0;i<p.count;i++){const q=find(i);if(!result.has(q))result.set(q,new THREE.Box3());v.fromBufferAttribute(p,i).applyMatrix4(mesh.matrixWorld);result.get(q).expandByPoint(v);}
   return [...result.values()];
  }
  for(const j of gothicJobs){
   const g=family(j),m=j.mesh.material;counts[g]++;
   if(g==='glass'){m.emissive.set(j.color||'#ffc789');m.emissiveIntensity=.75;m.roughness=.47;m.metalness=.02;m.needsUpdate=true;continue;}
   surface(m,g,j.painted,townMetrics.has(j.id),j.id.includes('scenery-apron'));
   if(j.name.endsWith('District trees and shrubs')){
    for(const box of components(j.mesh)){
     const c=box.getCenter(new THREE.Vector3()),s=box.getSize(new THREE.Vector3());if(Math.min(s.x,s.y,s.z)<.65||c.y<2.0)continue;
     geometry.canopyComponents++;for(let i=0;i<4;i++){
      const ang=(i*.25+hash(Math.round(c.x),Math.round(c.z),i+63)*.1)*Math.PI*2,
      sx=s.x*(.26+.06*hash(i,Math.round(c.x),12)),sy=s.y*.28,sz=s.z*.29,
      x=c.x+Math.cos(ang)*s.x*.21,y=c.y+s.y*(i%2?.16:-.08),z=c.z+Math.sin(ang)*s.z*.21;
      append(foliage,new THREE.IcosahedronGeometry(1,1),x,y,z,sx,sy,sz);
     }
    }
   }
   if(j.id==='lanternreach-art-047-02'||j.id==='lanternreach-art-048-02'){
    for(const box of components(j.mesh)){
     const c=box.getCenter(new THREE.Vector3()),s=box.getSize(new THREE.Vector3());if(s.x>1.65||s.z>1.65||s.y<.6||s.y>1.2)continue;
     const r=Math.min(s.x,s.z)*.35,base=box.max.y;
     append(spires,new THREE.CylinderGeometry(.58,1,.38,6,1),c.x,base+.18,c.z,r,1,r);
     append(spires,new THREE.ConeGeometry(1,1.30,6,1),c.x,base+.40+.65,c.z,r*.90,1,r*.90);
     geometry.spireCount++;
    }
   }
   if(j.name==='Gable medallion'){
    j.mesh.geometry.computeBoundingBox();const box=j.mesh.geometry.boundingBox.clone().applyMatrix4(j.mesh.matrixWorld),c=box.getCenter(new THREE.Vector3()),s=box.getSize(new THREE.Vector3()),axis=s.x<s.z?'z':'x',r=Math.max(s.x,s.z)*.72,h=s.y*.85;
    const point=(u,v)=>axis==='x'?new THREE.Vector3(c.x+u,c.y+v,c.z):new THREE.Vector3(c.x,c.y+v,c.z+u);
    const points=[point(-r,-h*.65),point(-r,h*.10),point(-r*.65,h*.86),point(0,h*1.55),point(r*.65,h*.86),point(r,h*.10),point(r,-h*.65)];
    const curve=new THREE.CatmullRomCurve3(points,false,'catmullrom',.1),g=new THREE.TubeGeometry(curve,14,.045,6,false);append(gables,g,0,0,0,1,1,1);geometry.gableCount++;
   }
  }
  function add(target,name,family,color){if(!target.length)return 0;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(target,3));g.computeVertexNormals();const m=new THREE.MeshStandardMaterial({color});surface(m,family,false);const me=new THREE.Mesh(g,m);me.name=name;me.userData.reviewDecorative=true;root.add(me);geometry.addedDrawCalls++;return target.length/9;}
  geometry.canopyTriangles=add(foliage,'Original stormwood canopy detailing','plant','#536b43');
  geometry.spireTriangles=add(spires,'Original pointed gate crown finials','stone','#59666d');
  geometry.gableTriangles=add(gables,'Original lancet medallion surrounds','metal','#6b6550');
  if(geometry.canopyTriangles+geometry.spireTriangles+geometry.gableTriangles>50000||geometry.addedDrawCalls>3)throw Error('Gothic scenery geometry budget exceeded');
  root.updateMatrixWorld(true);
  return {families:counts,textureBytes:gothicBytes,textureMaps:5,localLampFields:placements.length,geometry};
 }
 return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose,''')
rep('const townBudget=(bridgePass?170:96)*1024*1024;','const townBudget=(bridgePass?176:96)*1024*1024;')
rep('townTextures.townDetailParts!==16||townTextures.groupBudget>townBudget','townTextures.townDetailParts!==16||townTextures.gothicReport?.textureMaps!==5||townTextures.groupBudget>townBudget')
# Python raw string surf escaped backslash n twice: emit one JS escape for actual GLSL newlines.
s=s.replace('b15Norm));\\\\n','b15Norm));\\n') if False else s
b.write_text(s)
print(hashlib.sha256(b.read_bytes()).hexdigest())
