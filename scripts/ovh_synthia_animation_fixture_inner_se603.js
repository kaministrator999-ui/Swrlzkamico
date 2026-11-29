/* SWRLZ_SE603_ANIMATION_QA_ONLY */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const wait=ms=>new Promise(r=>setTimeout(r,ms)),req=(v,m)=>{if(!v)throw Error("SE603 animation: "+m)};
 async function run(){
  const api=window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518,rig=api?.rig(),part=api?.part("clean-topology-humanoid-base");
  req(api?.available()&&rig?.bones.length===44&&api.validate(rig),"native rig unavailable");
  const mesh=api.root.children.find(o=>o.isSkinnedMesh&&o.userData?.atelierId===part.id),p=mesh?.geometry.getAttribute("position");
  req(mesh?.skeleton===api.skeleton&&p.count===8880,"native GPU skin missing");
  const original=JSON.stringify(part.topologyMesh),skin=JSON.stringify(part.skinning),clips=JSON.stringify(rig.clips),originalPaint=part.uvPaintPNG;
  const src=part.topologyMesh,tri=src.indices,rest=Array.from({length:p.count},(_,i)=>new THREE.Vector3().fromBufferAttribute(p,i)),seams=new Map;
  for(let i=0;i<rest.length;i++){const k=rest[i].toArray().join(",");if(!seams.has(k))seams.set(k,[]);seams.get(k).push(i)}
  const duplicates=[...seams.values()].filter(g=>g.length>1);req(duplicates.length===1115,"seam count");
  const areas=(q,a,b,c)=>q[b].clone().sub(q[a]).cross(q[c].clone().sub(q[a])).length();
  const base=[];for(let i=0;i<tri.length;i+=3)base.push(areas(rest,tri[i],tri[i+1],tri[i+2]));
  const anim=document.querySelector('#se496ModeTabs [data-studio="animate"]');req(anim,"Animation Lab missing");anim.click();await wait(150);
  const select=document.getElementById("se489ClothClip"),time=api.element("Time"),play=api.element("Play"),stop=api.element("Stop");
  req(anim.getAttribute("aria-pressed")==="true"&&select?.options.length===6&&play&&stop&&time,"native animation controls missing");
  const positions=()=>{api.root.updateMatrixWorld(true);api.skeleton.update();return rest.map((v,i)=>mesh.applyBoneTransform(i,v.clone()))};
  const scrub=t=>{time.value=String(t);time.dispatchEvent(new Event("input",{bubbles:true}));return positions()};
  const choose=id=>{select.value=id;select.dispatchEvent(new Event("change",{bubbles:true}));req(rig.activeClip===id,"clip selection failed "+id)};
  const diff=(a,b)=>Math.max(...a.map((v,i)=>v.distanceTo(b[i])));
  const shots=[],metrics=[];
  async function capture(label,angle,region){
   const q=positions();let selected=q;
   if(region==="leg")selected=q.filter((_,i)=>rest[i].y<2.25&&rest[i].x<0);
   if(region==="arm")selected=q.filter((_,i)=>rest[i].x>.50&&rest[i].y>3.25);
   if(region==="hand")selected=q.filter((_,i)=>rest[i].x>2.10);
   if(region==="torso")selected=q.filter((_,i)=>rest[i].y>2.45&&rest[i].y<4.10&&Math.abs(rest[i].x)<.72);
   req(selected.length>20,"empty close-up");
   const box=new THREE.Box3().setFromPoints(selected.map(v=>mesh.localToWorld(v.clone()))),center=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3());
   const c=renderer2.domElement,aspect=c.width/c.height,cam=camera2.clone();
   const radius=Math.max(size.x,size.y,size.z)*.5,dist=Math.max(.25,radius*1.35/Math.tan((cam.fov||44)*Math.PI/360)/Math.min(1,aspect));
   cam.position.copy(center).add(new THREE.Vector3(Math.sin(angle),.10,Math.cos(angle)).normalize().multiplyScalar(dist));cam.lookAt(center);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
   // Actual native scene, material and posed GPU mesh; only the review camera is repositioned.
   renderer2.render(world,cam);const copy=document.createElement("canvas");copy.width=c.width;copy.height=c.height;const ctx=copy.getContext("2d");ctx.drawImage(c,0,0);
   const pixels=ctx.getImageData(0,0,c.width,c.height).data;let gold=0;for(let i=0;i<pixels.length;i+=4)if(pixels[i]>85&&pixels[i+1]>55&&pixels[i]>pixels[i+1]*1.12&&pixels[i+1]>pixels[i+2]*1.35)gold++;
   req(gold>=10,"blank native pose capture "+label);shots.push({label,image:copy.toDataURL("image/png")});
  }
  for(const id of ["idle","walk","run","guard","forge"]){
   choose(id);const duration=rig.duration,loop=rig.loop,first=scrub(0);let minArea=Infinity,maxArea=0,seamError=0,movement=0,minFloor=Infinity;
   for(let i=0;i<=12;i++){
    const q=scrub(duration*i/12);movement=Math.max(movement,diff(first,q));
    for(const side of ["neg","pos"])for(const [helper,driver] of [["shoulder_shell","upper_arm"],["knee_shell","shin"]]){
     const b=api.bones[helper+"_"+side],d=api.bones[driver+"_"+side];
     for(const axis of ["x","y","z"])req(Math.abs(b.rotation[axis]-d.rotation[axis]*.5)<1e-6,"armor follower mismatch");
    }
    for(const g of duplicates)for(const j of g)seamError=Math.max(seamError,q[j].distanceTo(q[g[0]]));
    for(const v of q){req(v.toArray().every(Number.isFinite),"nonfinite posed geometry");minFloor=Math.min(minFloor,v.y)}
    for(let k=0;k<tri.length;k+=3){const ratio=areas(q,tri[k],tri[k+1],tri[k+2])/base[k/3];minArea=Math.min(minArea,ratio);maxArea=Math.max(maxArea,ratio)}
   }
   req(minArea>.20&&maxArea<8&&seamError<1e-5&&movement>.005&&minFloor>=0,"deformation failed "+id+" "+minArea+"/"+maxArea+"/"+movement);
   const end=scrub(duration),loopError=loop?diff(first,end):null;req(!loop||loopError<1e-5,"loop discontinuity "+id);
   scrub(0);play.click();req(api.playing,"native Play did not start");
   let progressed=false,playMotion=0;
   for(let i=0;i<30;i++){await wait(35);const t=Number(time.value);playMotion=Math.max(playMotion,diff(first,positions()));if(t>.04&&playMotion>.005){progressed=true;break}}
   req(progressed,"actual playback did not move "+id);const paused=positions();stop.click();req(!api.playing&&diff(paused,positions())<1e-5,"native Stop failed to hold pose");
   if(!loop){scrub(duration-.15);play.click();for(let n=0;n<50&&api.playing;n++)await wait(50);req(!api.playing&&Math.abs(Number(time.value)-duration)<.02&&diff(end,positions())<1e-5,"one-shot clip did not retain final pose");}
   metrics.push({id,minArea,maxArea,seamError,movement,loopError,minFloor,playMotion,playback:true,pauseHoldsPose:true});
   scrub(duration*(id==="walk"||id==="run"?.25:.5));
   await capture(id.toUpperCase()+" · NATIVE THREE-QUARTER",.64,"all");
   if(id==="run"){await capture("RUN · SIDE KNEE + BOOT",Math.PI/2,"leg");await capture("RUN · REAR SHOULDER",2.6,"arm");}
   if(id==="forge"){await capture("FORGE · SHOULDER + ELBOW",.65,"arm");await capture("FORGE · FINGER GRIP",.9,"hand");await capture("FORGE · CHEST AND ARMOR",.6,"torso")}
  }
  choose("inspection");scrub(0);req(diff(rest,positions())<1e-5,"rest restore failed");
  document.querySelector('#se496ModeTabs [data-studio="model"]').click();
  req(JSON.stringify(part.topologyMesh)===original&&JSON.stringify(part.skinning)===skin&&part.uvPaintPNG===originalPaint&&JSON.stringify(rig.clips)===clips,"source or clip data mutated");
  return {receipt:{ok:true,bones:44,vertices:p.count,seamGroups:duplicates.length,clips:metrics,sourceUnchanged:true,armorFollowers:4,nativeControls:true,restReset:true,frames:shots.length},shots};
 }
 window.SWYRL_ENGINE_SYNTHIA_ANIMATION_QA=Object.freeze({run});
}
