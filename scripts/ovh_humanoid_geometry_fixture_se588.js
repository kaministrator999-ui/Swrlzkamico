
/* SWRLZ_GEOMETRY_QA_ONLY: native mesh, material and UV readback in Chromium.
   The production runtime must never contain this fixture. */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 const se588OriginalInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
 let se588Receipt=null,se588Panel=null,se588Started=false;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const v=se588OriginalInspect();
  if(se588Panel)se588Panel.style.display=!document.getElementById('se552UVHost')&&v.labels>0?'flex':'none';
  return {...v,labels:se588Receipt?.ok?v.labels:0,geometryQA:se588Receipt};
 }});
 const se588Wait=ms=>new Promise(r=>setTimeout(r,ms));
 const se588Require=(v,m)=>{if(!v)throw Error('Geometry QA: '+m)};
 async function se588Review(){
  let t=se551Target(),source=t?.part;
  se588Require(source?.id==='clean-topology-humanoid-base','wrong starter');
  const expected=source.topologyMesh;
  let mesh,mat,map;
  for(let i=0;i<100;i++){
   mesh=se551Target()?.mesh;
   mat=mesh?.userData?.se455OriginalMaterial||mesh?.material;
   map=mat?.map;
   if(map?.image?.width===source.uvPaintSourceW&&map?.image?.height===source.uvPaintSourceH&&map.image.complete!==false)break;
   await se588Wait(100);
  }
  se588Require(map?.image?.width===4096&&map?.image?.height===4096,'texture not ready');
  const p=mesh.geometry.getAttribute('position'),uv=mesh.geometry.getAttribute('uv');
  se588Require(p.count*3===expected.positions.length&&uv.count*2===expected.uvs.length,'attribute count');
  for(let i=0;i<p.count;i++){
   for(let d=0;d<3;d++)se588Require(Math.abs(p.array[i*3+d]-expected.positions[i*3+d])<1e-5,'GPU position differs');
   se588Require(Math.abs(uv.getX(i)-expected.uvs[i*2])<1e-6&&Math.abs(uv.getY(i)-expected.uvs[i*2+1])<1e-6,'GPU UV differs');
  }
  se588Require(renderer?.isWebGLRenderer,'native WebGL renderer absent');
  const review=new THREE.Scene();review.background=new THREE.Color('#111827');
  const clay=new THREE.MeshStandardMaterial({color:0xb5c5d4,roughness:.83,metalness:0,side:THREE.DoubleSide});
  const textured=new THREE.MeshStandardMaterial({map,color:0xffffff,roughness:.69,metalness:.08,side:THREE.DoubleSide});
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
   ['FULL FRONT',0,center,Math.max(size.y/2,size.x*H/W/2)*1.12,false],
   ['FULL REAR',Math.PI,center,Math.max(size.y/2,size.x*H/W/2)*1.12,false],
   ['FACE · THREE-QUARTER',.55,face,.34,false],
   ['FACE · CLAY',.55,face,.34,true],
   ['SHOULDER FRONT',0,new THREE.Vector3(.56,3.72,0),.35,false],
   ['SHOULDER TOP',.55,new THREE.Vector3(.56,3.72,0),.35,false,.7],
   ['HAND TOP',0,new THREE.Vector3(2.32,3.65,0),.29,false,1.3],
   ['HAND CLAY',.2,new THREE.Vector3(2.32,3.65,0),.29,true,1.3],
   ['BOOT SIDE',Math.PI/2,new THREE.Vector3(.326,.22,.14),.36,false],
   ['BOOT REAR',Math.PI,new THREE.Vector3(0,.27,0),.46,false],
   ['KNEE REAR',Math.PI,new THREE.Vector3(0,1.29,0),.49,false],
   ['TORSO & ARMOR',.48,upper,.72,false]
  ];
  try{
   for(let i=0;i<specs.length;i++){
    const [name,angle,focus,half,isClay,pitch=0]=specs[i];
    subject.material=isClay?clay:textured;
    const cam=new THREE.OrthographicCamera(-half*W/H,half*W/H,half,-half,.01,30);
    cam.position.set(focus.x+8*Math.sin(angle)*Math.cos(pitch),focus.y+8*Math.sin(pitch),focus.z+8*Math.cos(angle)*Math.cos(pitch));cam.lookAt(focus);cam.updateProjectionMatrix();
    renderer.setRenderTarget(target);renderer.render(review,cam);renderer.readRenderTargetPixels(target,0,0,W,H,buffer);
    const pixels=cellCtx.createImageData(W,H);
    for(let y=0;y<H;y++)pixels.data.set(buffer.subarray((H-1-y)*W*4,(H-y)*W*4),y*W*4);
    cellCtx.putImageData(pixels,0,0);
    const x=(i%cols)*W,y=Math.floor(i/cols)*H;ctx.drawImage(cell,x,y);
    ctx.fillStyle='#111827';ctx.fillRect(x,y,W,32);ctx.font='600 20px system-ui';ctx.fillStyle='#ffffff';ctx.fillText(name,x+10,y+24);
   }
  }finally{renderer.setRenderTarget(prior);target.dispose();clay.dispose();textured.dispose();}
  se588Panel=document.createElement('div');Object.assign(se588Panel.style,{position:'fixed',inset:'0',zIndex:'2147483000',display:'none',alignItems:'center',justifyContent:'center',background:'#111827',pointerEvents:'none'});
  Object.assign(canvas.style,{maxWidth:'100%',maxHeight:'100%',objectFit:'contain'});
  se588Panel.append(canvas);document.body.append(se588Panel);
  return {ok:true,views:specs.map(s=>s[0]),vertexCount:p.count,textureWidth:map.image.width,textureHeight:map.image.height,positionsMatch:true,uvsMatch:true,mode:'native GPU geometry and texture offscreen WebGL'};
 }
 const se588Open=se552Open;
 se552Open=function(){
  se588Open();if(se588Started)return;se588Started=true;
  se588Review().then(r=>{se588Receipt=r;se560Feedback('Geometry QA · twelve native WebGL views ready');}).catch(e=>{se588Receipt={ok:false,error:String(e)};se560Feedback(String(e));setTimeout(()=>{throw e},0);});
 };
}
