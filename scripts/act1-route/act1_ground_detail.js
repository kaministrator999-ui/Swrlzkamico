// Optional Act I outdoor ground detail, original procedural microtexture.
// Only exact authored large-sheet terrain IDs; preserves base pigment,
// paths, world positions, texture atlas and collision geometry.
const EF_ACT1_DETAIL_IDS=Object.freeze({
 'ashgrain-fields':['long-act-03-group-001-01','hcr02-group-003-01'],
 'millrace-outworks':['long-act-04-group-001-01','millrace-group-001-01'],
 'last-furrow':['furrow-art-001-01','furrow-art-002-01','furrow-art-003-01']
});
function efAct1GroundTile(T,seed=0x486f6c6c){
 const n=512,canvas=document.createElement('canvas');canvas.width=canvas.height=n;
 const channel=(kind)=>{
  const c=document.createElement('canvas');c.width=c.height=n;const x=c.getContext('2d');let st=(seed^kind)>>>0;
  const rng=()=>{st=(Math.imul(st,1664525)+1013904223)>>>0;return st/4294967296;};
  const hash=(a,b,k)=>{let q=Math.imul(a,374761393)^Math.imul(b,668265263)^Math.imul(k,1274126177);q=Math.imul(q^(q>>>13),1274126177);return (q>>>0)/4294967295;};
  const noise=(u,v,period,k)=>{const a=Math.floor(u),b=Math.floor(v),r=u-a,s=v-b,t=r*r*(3-2*r),z=s*s*(3-2*s),wrap=v=>((v%period)+period)%period;let c=hash(wrap(a),wrap(b),k),d=hash(wrap(a+1),wrap(b),k),e=hash(wrap(a),wrap(b+1),k),f=hash(wrap(a+1),wrap(b+1),k);return (c*(1-t)+d*t)*(1-z)+(e*(1-t)+f*t)*z};
  const im=x.createImageData(n,n);
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){let v=128+(noise(i/n*16,j/n*16,16,11+kind)-.5)*26+(noise(i/n*64,j/n*64,64,19+kind)-.5)*26+(rng()-.5)*24;const k=(j*n+i)*4;im.data[k]=im.data[k+1]=im.data[k+2]=Math.max(0,Math.min(255,v));im.data[k+3]=255;}
  x.putImageData(im,0,0);
  const wrapDraw=(px,py,fn)=>{for(let dx of [-n,0,n])for(let dy of [-n,0,n])if(px+dx>-35&&px+dx<n+35&&py+dy>-35&&py+dy<n+35)fn(px+dx,py+dy)};
  if(kind===1){
   // Irregular tiny pebbles with contact shadow and shaded chipped upper edge.
   for(let k=0;k<1250;k++){const px=rng()*n,py=rng()*n,r=1.5+Math.pow(rng(),2.2)*11,ry=r*(.6+rng()*.65),rot=rng()*Math.PI,points=5+Math.floor(rng()*3);const shape=Array.from({length:points},()=>.75+rng()*.35),v=Math.floor(118+rng()*70);wrapDraw(px,py,(a,b)=>{
    x.save();x.translate(a,b);x.rotate(rot);x.fillStyle='rgba(20,20,20,0.30)';x.beginPath();x.ellipse(.7,1,r*1.10,ry*1.12,0,0,Math.PI*2);x.fill();
    const g=x.createLinearGradient(-r,-ry,r,ry);g.addColorStop(0,'rgba(235,235,235,.76)');g.addColorStop(.45,'rgb('+v+','+v+','+v+')');g.addColorStop(1,'rgba(55,55,55,.88)');x.fillStyle=g;x.beginPath();for(let j=0;j<points;j++){const a=j/points*Math.PI*2,y=Math.sin(a)*ry*shape[j],xx=Math.cos(a)*r*shape[j];if(j===0)x.moveTo(xx,y);else x.lineTo(xx,y)}x.closePath();x.fill();x.restore();
   });}
  }else{
   // Weathered, uneven grass tufts. Clustered roots and tapered grass blades,
   // not a flat repeated needle-pattern; periodic edge wrapping.
   for(let k=0;k<310;k++){const px=rng()*n,py=rng()*n,sz=4.0+Math.pow(rng(),1.6)*18,rot=rng()*Math.PI*2,blades=3+Math.floor(rng()*6),data=Array.from({length:blades},()=>[rng()*Math.PI*2,sz*(.5+rng()*.9),.4+rng()*.85,Math.round(110+rng()*80)]);wrapDraw(px,py,(a,b)=>{
    x.save();x.translate(a,b);x.rotate(rot);x.fillStyle='rgba(30,30,30,.23)';x.beginPath();x.ellipse(0,0,sz*.47,sz*.33,0,0,Math.PI*2);x.fill();
    for(const [ang,len,w,v] of data){x.save();x.rotate(ang);x.fillStyle='rgb('+v+','+v+','+v+')';x.beginPath();x.moveTo(-w,0);x.quadraticCurveTo(-w*.3,-len*.64,w*.38,-len);x.quadraticCurveTo(w*1.2,-len*.64,w,0);x.fill();x.strokeStyle='rgba(238,238,238,.27)';x.lineWidth=.55;x.beginPath();x.moveTo(0,0);x.quadraticCurveTo(.1,-len*.55,w*.38,-len);x.stroke();x.restore();}
    x.restore();
   });}
  }
  return x.getImageData(0,0,n,n).data;
 };
 const a=channel(1),b=channel(2),ctx=canvas.getContext('2d'),im=ctx.createImageData(n,n);
 for(let i=0;i<im.data.length;i+=4){im.data[i]=a[i];im.data[i+1]=b[i];im.data[i+2]=128;im.data[i+3]=255;}
 ctx.putImageData(im,0,0);
 const map=new T.CanvasTexture(canvas);map.colorSpace=T.NoColorSpace;map.wrapS=map.wrapT=T.RepeatWrapping;map.minFilter=T.LinearMipmapLinearFilter;map.magFilter=T.LinearFilter;map.generateMipmaps=true;map.anisotropy=4;map.needsUpdate=true;return map;
}
function efAct1ApplyMetricGroundDetail(T,visual,zone){
 const ids=new Set(EF_ACT1_DETAIL_IDS[zone]||[]);if(!ids.size)return null;
 const target=visual.root.children.filter(m=>m.isMesh&&ids.has(m.userData.nativePartId)&&m.material?.map);
 // A missing exact target fails the optional visual path without touching gameplay.
 if(target.length!==ids.size)return null;
 const map=efAct1GroundTile(T),original=[];for(const mesh of target){const m=mesh.material,old=m.onBeforeCompile,oldCache=m.customProgramCacheKey;original.push({m,old,oldCache});
 m.onBeforeCompile=function(s,r){old?.call(this,s,r);s.uniforms.act1TerrainDetail={value:map};
 const vertex='#include <common>',world='#include <worldpos_vertex>';
 s.vertexShader=s.vertexShader.replace(vertex,vertex+'\nvarying vec3 act1TerrainWorld;');
 s.vertexShader=s.vertexShader.replace(world,world+'\nact1TerrainWorld=(modelMatrix*vec4(transformed,1.0)).xyz;');
 s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 act1TerrainWorld; uniform sampler2D act1TerrainDetail;');
 s.fragmentShader=s.fragmentShader.replace('#include <roughnessmap_fragment>',
  'vec2 act1UV=act1TerrainWorld.xz/2.0; vec2 act1Grain=texture2D(act1TerrainDetail,act1UV).rg; float act1Green=smoothstep(0.006,0.15,(diffuseColor.g-diffuseColor.r)/max(diffuseColor.g,0.001)); float act1Fine=mix(act1Grain.r,act1Grain.g,act1Green); float act1Fade=1.0-smoothstep(16.0,45.0,length(vViewPosition)); diffuseColor.rgb*=1.0+(act1Fine-0.50)*1.46*act1Fade;\n#include <roughnessmap_fragment>');
 };m.customProgramCacheKey=()=>String(oldCache?.call(m)||'')+'-act1-metric-ground-r02';m.needsUpdate=true;}
 return {partIds:[...ids],tiles:1,bytes:512*512*4*4/3,dispose(){for(const {m,old,oldCache} of original){m.onBeforeCompile=old;m.customProgramCacheKey=oldCache;m.needsUpdate=true;}map.dispose();}};
}
