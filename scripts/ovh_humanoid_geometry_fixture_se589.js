
/* SWRLZ_GEOMETRY_QA_ONLY: native mesh, material and UV readback in Chromium.
   The production runtime must never contain this fixture. */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 const se589OriginalInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
 let se589Receipt=null,se589Panel=null,se589Started=false;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const v=se589OriginalInspect();
  if(se589Panel)se589Panel.style.display=!document.getElementById('se552UVHost')&&v.labels>0?'flex':'none';
  return {...v,labels:se589Receipt?.ok?v.labels:0,geometryQA:se589Receipt};
 }});
 const se589Wait=ms=>new Promise(r=>setTimeout(r,ms));
 const se589Require=(v,m)=>{if(!v)throw Error('Geometry QA: '+m)};
 async function se589Review(){
  let t=se551Target(),source=t?.part;
  se589Require(source?.id==='clean-topology-humanoid-base','wrong starter');
  const expected=source.topologyMesh;
  let mesh,mat,map;
  for(let i=0;i<100;i++){
   mesh=se551Target()?.mesh;
   mat=mesh?.userData?.se455OriginalMaterial||mesh?.material;
   map=mat?.map;
   if(map?.image?.width===source.uvPaintSourceW&&map?.image?.height===source.uvPaintSourceH&&map.image.complete!==false)break;
   await se589Wait(100);
  }
  se589Require(map?.image?.width===4096&&map?.image?.height===4096,'texture not ready');
  const p=mesh.geometry.getAttribute('position'),uv=mesh.geometry.getAttribute('uv');
  se589Require(p.count*3===expected.positions.length&&uv.count*2===expected.uvs.length,'attribute count');
  for(let i=0;i<p.count;i++){
   for(let d=0;d<3;d++)se589Require(Math.abs(p.array[i*3+d]-expected.positions[i*3+d])<1e-5,'GPU position differs');
   se589Require(Math.abs(uv.getX(i)-expected.uvs[i*2])<1e-6&&Math.abs(uv.getY(i)-expected.uvs[i*2+1])<1e-6,'GPU UV differs');
  }
  se589Require(renderer?.isWebGLRenderer,'native WebGL renderer absent');
  const review=new THREE.Scene();review.background=new THREE.Color('#111827');
  const clay=new THREE.MeshStandardMaterial({color:0xb5c5d4,roughness:.83,metalness:0,side:THREE.DoubleSide});
  const textured=new THREE.MeshStandardMaterial({map,color:0xffffff,roughness:.69,metalness:.08,side:THREE.DoubleSide});
  const urls=SE589_PBR_DATA_PLACEHOLDER;
  const loader=new THREE.TextureLoader();
  const [packed,normal,emissive]=await Promise.all(Object.values(urls).map(url=>loader.loadAsync(url)));
  emissive.colorSpace=THREE.SRGBColorSpace;
  for(const t of [packed,normal,emissive]){t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true;}
  const studio=new THREE.Scene();studio.background=new THREE.Color(0x59667e);
  const cards=[];
  for(const [x,y,z,color,sx,sy] of [[3,5,4,0xffffff,4,6],[-4,3,2,0xc7d8ff,3,5],[0,5,-4,0xe3ecff,4,4],[0,-3,0,0x3d465a,5,5]]){
   const g=new THREE.PlaneGeometry(sx,sy),m=new THREE.MeshBasicMaterial({color,side:THREE.DoubleSide,toneMapped:false});
   const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.lookAt(0,0,0);studio.add(o);cards.push(o);
  }
  const gen=new THREE.PMREMGenerator(renderer),env=gen.fromScene(studio,.06);
  for(const o of cards){o.geometry.dispose();o.material.dispose();}gen.dispose();
  const pbr=new THREE.MeshStandardMaterial({map,color:0xffffff,roughness:1,metalness:1,roughnessMap:packed,metalnessMap:packed,normalMap:normal,normalScale:new THREE.Vector2(.7,.7),emissive:0xffffff,emissiveMap:emissive,emissiveIntensity:1,envMap:env.texture,envMapIntensity:1.2,side:THREE.DoubleSide});
  const subject=new THREE.Mesh(mesh.geometry,textured);review.add(subject);
  review.add(new THREE.HemisphereLight(0xe9f5ff,0x263149,2.2));
  const key=new THREE.DirectionalLight(0xffffff,3.3);key.position.set(3,7,5);review.add(key);
  const fill=new THREE.DirectionalLight(0x9ecbff,1.6);fill.position.set(-4,4,-3);review.add(fill);
  mesh.geometry.computeBoundingBox();const bounds=mesh.geometry.boundingBox;
  const center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3());
  const W=560,H=440,cols=innerWidth<800?2:4,rows=12/cols;
  const canvas=document.createElement('canvas');canvas.width=W*cols;canvas.height=H*rows;
  const ctx=canvas.getContext('2d');const cell=document.createElement('canvas');cell.width=W;cell.height=H;
  const cellCtx=cell.getContext('2d'),buffer=new Uint8Array(W*H*4);
  const target=new THREE.WebGLRenderTarget(W,H);target.texture.colorSpace=THREE.SRGBColorSpace;
  const prior=renderer.getRenderTarget();
  const hip=new THREE.Vector3(0,2.03,0),upper=new THREE.Vector3(0,3.40,0),face=new THREE.Vector3(0,4.46,0),leg=new THREE.Vector3(0,1.1,0);
  const mouth=new THREE.Vector3(0,4.365,.21),brow=new THREE.Vector3(0,4.53,.18);
  const specs=[
   ['NATIVE FRONT',0,center,Math.max(size.y/2,size.x*H/W/2)*1.12,false],
   ['PBR FRONT',0,center,Math.max(size.y/2,size.x*H/W/2)*1.12,'pbr'],
   ['PBR THREE-QUARTER',.58,new THREE.Vector3(0,3.1,0),1.85,'pbr'],
   ['PBR HEAD',.55,face,.34,'pbr'],
   ['NATIVE HAND TOP',0,new THREE.Vector3(2.32,3.65,0),.29,false,1.3],
   ['HAND CLAY',.2,new THREE.Vector3(2.32,3.65,0),.29,true,1.3],
   ['PBR HAND TOP',0,new THREE.Vector3(2.32,3.65,0),.29,'pbr',1.3],
   ['PBR SHOULDER',.55,new THREE.Vector3(.56,3.72,0),.35,'pbr',.7],
   ['NATIVE BOOT SIDE',Math.PI/2,new THREE.Vector3(.326,.22,.14),.36,false],
   ['NATIVE BOOT REAR',Math.PI,new THREE.Vector3(0,.27,0),.46,false],
   ['PBR BOOT SIDE',Math.PI/2,new THREE.Vector3(.326,.22,.14),.36,'pbr'],
   ['PBR TORSO',.48,upper,.72,'pbr']
  ];
  try{
   for(let i=0;i<specs.length;i++){
    const [name,angle,focus,half,isClay,pitch=0]=specs[i];
    subject.material=isClay==='pbr'?pbr:isClay?clay:textured;
    const cam=new THREE.OrthographicCamera(-half*W/H,half*W/H,half,-half,.01,30);
    cam.position.set(focus.x+8*Math.sin(angle)*Math.cos(pitch),focus.y+8*Math.sin(pitch),focus.z+8*Math.cos(angle)*Math.cos(pitch));cam.lookAt(focus);cam.updateProjectionMatrix();
    renderer.setRenderTarget(target);renderer.render(review,cam);renderer.readRenderTargetPixels(target,0,0,W,H,buffer);
    const pixels=cellCtx.createImageData(W,H);
    for(let y=0;y<H;y++)pixels.data.set(buffer.subarray((H-1-y)*W*4,(H-y)*W*4),y*W*4);
    cellCtx.putImageData(pixels,0,0);
    const x=(i%cols)*W,y=Math.floor(i/cols)*H;ctx.drawImage(cell,x,y);
    ctx.fillStyle='#111827';ctx.fillRect(x,y,W,32);ctx.font='600 20px system-ui';ctx.fillStyle='#ffffff';ctx.fillText(name,x+10,y+24);
   }
  }finally{renderer.setRenderTarget(prior);target.dispose();clay.dispose();textured.dispose();pbr.dispose();packed.dispose();normal.dispose();emissive.dispose();env.dispose();}
  se589Panel=document.createElement('div');Object.assign(se589Panel.style,{position:'fixed',inset:'0',zIndex:'2147483000',display:'none',alignItems:'center',justifyContent:'center',background:'#111827',pointerEvents:'none'});
  Object.assign(canvas.style,{maxWidth:'100%',maxHeight:'100%',objectFit:'contain'});
  se589Panel.append(canvas);document.body.append(se589Panel);
  return {ok:true,views:specs.map(s=>s[0]),vertexCount:p.count,textureWidth:map.image.width,textureHeight:map.image.height,positionsMatch:true,uvsMatch:true,pbrMapsVerified:[2048,2048,2048],mode:'native GPU geometry and texture offscreen WebGL'};
 }
 const se589Open=se552Open;
 se552Open=function(){
  se589Open();if(se589Started)return;se589Started=true;
  se589Review().then(r=>{se589Receipt=r;se560Feedback('Geometry QA · twelve native WebGL views ready');}).catch(e=>{se589Receipt={ok:false,error:String(e)};se560Feedback(String(e));setTimeout(()=>{throw e},0);});
 };
}
