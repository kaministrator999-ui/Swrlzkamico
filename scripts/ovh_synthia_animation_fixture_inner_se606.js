/* SWRLZ_SE606_ANIMATION_QA_ONLY */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const wait=ms=>new Promise(r=>setTimeout(r,ms)),req=(v,m)=>{if(!v)throw Error("SE606 animation: "+m)};
 async function runNative(){
  const api=window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518,rig=api?.rig(),part=api?.part("clean-topology-humanoid-base");
  req(api?.available()&&rig?.bones.length===44&&api.validate(rig),"native rig unavailable");
  const mesh=api.root.children.find(o=>o.isSkinnedMesh&&o.userData?.atelierId===part.id),p=mesh?.geometry.getAttribute("position");
  req(mesh?.skeleton===api.skeleton&&p.count===8880,"native GPU skin missing");
  const jointIds=Object.fromEntries(rig.bones.map((b,i)=>[b.id,i])),skinIndex=mesh.geometry.getAttribute("skinIndex"),skinWeight=mesh.geometry.getAttribute("skinWeight");
  req(skinIndex.count===8880&&skinWeight.count===8880,"missing GPU skin attributes");
  for(const [side,start] of [["neg",7645],["pos",8302]])for(let i=start;i<start+40;i++){
   req(skinIndex.getX(i)===jointIds["thigh_"+side]&&Math.abs(skinWeight.getX(i)-1)<1e-6,"side armor is not rigidly thigh-bound");
  }
  const original=JSON.stringify(part.topologyMesh),skin=JSON.stringify(part.skinning),clips=JSON.stringify(rig.clips),originalPaint=part.uvPaintPNG;
  const src=part.topologyMesh,tri=src.indices,rest=Array.from({length:p.count},(_,i)=>new THREE.Vector3().fromBufferAttribute(p,i)),seams=new Map;
  for(let i=0;i<rest.length;i++){const k=rest[i].toArray().join(",");if(!seams.has(k))seams.set(k,[]);seams.get(k).push(i)}
  const duplicates=[...seams.values()].filter(g=>g.length>1);req(duplicates.length===1115,"seam count");
  const areas=(q,a,b,c)=>q[b].clone().sub(q[a]).cross(q[c].clone().sub(q[a])).length();
  const base=[];for(let i=0;i<tri.length;i+=3)base.push(areas(rest,tri[i],tri[i+1],tri[i+2]));
  const anim=document.querySelector('#se496ModeTabs [data-studio="animate"]');req(anim,"Animation Lab missing");anim.click();await wait(150);
  const select=document.getElementById("se489ClothClip"),time=api.element("Time"),play=api.element("Play"),stop=api.element("Stop");
  req(anim.getAttribute("aria-pressed")==="true"&&select?.options.length===8&&play&&stop&&time,"native animation controls missing");
  const positions=()=>{api.root.updateMatrixWorld(true);api.skeleton.update();return rest.map((v,i)=>mesh.applyBoneTransform(i,v.clone()))};
  const scrub=t=>{time.value=String(t);time.dispatchEvent(new Event("input",{bubbles:true}));return positions()};
  const choose=id=>{select.value=id;select.dispatchEvent(new Event("change",{bubbles:true}));req(rig.activeClip===id,"clip selection failed "+id)};
  const diff=(a,b)=>Math.max(...a.map((v,i)=>v.distanceTo(b[i])));
  const shots=[],metrics=[];let maxPlateRigidityError=0,maxPlateThighError=0;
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
   if(id==="walk"||id==="run"){const keys=rig.clips[id].timeline;for(const k of keys)for(const side of ["neg","pos"]){const a=k.pose["upper_arm_"+side][0],l=k.pose["thigh_"+side][0];req(a*l<=1e-8,"same-side limb swing in phase");}}
   choose(id);const duration=rig.duration,loop=rig.loop,first=scrub(0);let minArea=Infinity,maxArea=0,seamError=0,movement=0,minFloor=Infinity;
   for(let i=0;i<=4;i++){
    const q=scrub(duration*i/4);movement=Math.max(movement,diff(first,q));
    for(const side of ["neg","pos"])for(const [helper,driver] of [["shoulder_shell","upper_arm"],["knee_shell","shin"]]){
     const b=api.bones[helper+"_"+side],d=api.bones[driver+"_"+side];
     for(const axis of ["x","y","z"])req(Math.abs(b.rotation[axis]-d.rotation[axis]*.5)<1e-6,"armor follower mismatch");
    }
    for(const g of duplicates)for(const j of g)seamError=Math.max(seamError,q[j].distanceTo(q[g[0]]));
    for(const [side,start] of [["neg",7645],["pos",8302]]){
     const bone=api.bones["thigh_"+side],invBind=api.skeleton.boneInverses[jointIds["thigh_"+side]];
     for(let j=start;j<start+40;j++){
      const expected=rest[j].clone().applyMatrix4(mesh.bindMatrix).applyMatrix4(invBind).applyMatrix4(bone.matrixWorld).applyMatrix4(mesh.bindMatrixInverse);
      maxPlateThighError=Math.max(maxPlateThighError,expected.distanceTo(q[j]));
      maxPlateRigidityError=Math.max(maxPlateRigidityError,Math.abs(q[j].distanceTo(q[start])-rest[j].distanceTo(rest[start])));
     }
    }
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
   if(id==="walk")await capture("WALK · FRONT THREE-QUARTER",.64,"all");
   if(id==="run"){await capture("RUN · THIGH PLATE + KNEE",Math.PI/2,"leg");}
   if(id==="forge"){await capture("FORGE · FINGER GRIP",.9,"hand");}
  }
  // Verify actual native preview control and independent arm layer over authored locomotion.
  choose("idle");scrub(.5);
  const before=positions(),ik=window.SWYRL_ENGINE_AVATAR_ARM_IK,button=document.getElementById("se604VRArmPreview");
  req(ik?.inspect().available&&button&&!button.hidden,"native IK preview missing");
  const baseKeys=JSON.stringify(rig.clips),basePose=JSON.stringify(rig.pose);
  button.click();await wait(100);
  req(ik.inspect().mode==="preview"&&button.getAttribute("aria-pressed")==="true","native preview did not activate");
  const initial=ik.inspect(),posed=positions();
  for(const side of ["pos","neg"])req(initial.errors[side]?.reachableError<1e-5&&!initial.errors[side].clamped,"preview target not reached");
  const legIndices=rest.map((v,i)=>v.y<2.25?i:-1).filter(i=>i>=0);
  req(legIndices.every(i=>before[i].distanceTo(posed[i])<1e-5),"arm layer modified lower body");
  req(diff(before,posed)>.15,"preview did not move mesh");
  
  // Drive the same input adapter with a synthetic XR frame; real headset tracking is not asserted.
  const offset=new THREE.Matrix4().makeTranslation(.13,.09,-.15),inverse=offset.clone().invert(),ref={};
  const inputs=[{handedness:"left",gripSpace:{},gamepad:{buttons:[{}, {value:.8}]}},{handedness:"right",gripSpace:{},gamepad:{buttons:[{}, {value:.2}]}}];
  const matrices=new Map;
  for(const input of inputs){
   const side=input.handedness==="left"?"pos":"neg",t=initial.targets[side],hand=api.bones["hand_"+side],p=new THREE.Vector3(...t.position);
   p.y+=.12;const m=new THREE.Matrix4().compose(p,hand.getWorldQuaternion(new THREE.Quaternion()),new THREE.Vector3(1,1,1));
   matrices.set(input.gripSpace,inverse.clone().multiply(m).toArray());
  }
  const frame={getPose:(space,reference)=>reference===ref&&matrices.has(space)?{transform:{matrix:matrices.get(space)}}:null};
  req(ik.applyXRFrame(frame,ref,inputs,offset)&&ik.inspect().mode==="xr","XR grip adapter rejected synthetic input");
  const tracked=ik.inspect();for(const side of ["pos","neg"])req(tracked.errors[side].reachableError<1e-5,"calibrated wrist target mismatch");
  req(Math.abs(api.bones.index_prox_pos.rotation.z+.55*.8)<1e-6,"grip did not curl fingers");
  for(const [side,sign,grip] of [["pos",1,.8],["neg",-1,.2]]){const t=api.bones["thumb_prox_"+side];req(Math.abs(t.rotation.y-sign*.36*grip)<1e-6&&Math.abs(t.rotation.z-sign*.36*grip)<1e-6,"thumb did not oppose across palm");}
  await capture("XR GRIP ADAPTER · HAND CLOSE-UP",.85,"hand");
  matrices.delete(inputs[0].gripSpace);ik.applyXRFrame(frame,ref,inputs,offset);
  const lost=positions();req(ik.inspect().targets.pos===null&&rest.every((v,i)=>v.x<.5||v.y<3.25||before[i].distanceTo(lost[i])<1e-5),"lost grip failed to restore authored arm");
  matrices.clear();ik.applyXRFrame(frame,ref,inputs,offset);req(ik.inspect().mode==="off"&&diff(before,positions())<1e-5,"tracking loss failed to restore animation");
  req(JSON.stringify(rig.clips)===baseKeys&&JSON.stringify(rig.pose)===basePose,"IK mutated authored pose");
  const ikReceipt={preview:true,calibratedGripAdapter:true,lowerBodyUnchanged:true,trackingLossRestores:true,sourceUnchanged:true,maxReachableError:Math.max(...Object.values(tracked.errors).map(x=>x.reachableError)),headsetTested:false};
  req(maxPlateThighError<1e-5&&maxPlateRigidityError<1e-5,"thigh plate attachment or rigidity failed");
  const authority=window.SWYRL_ENGINE_AVATAR_AUTHORITY,camModes=[];
  req(authority?.create&&authority?.enter,"avatar authority missing");
  const pure=authority.create(mode=>{camModes.push(mode);return mode!=="spectator"});
  req(pure.enter()&&!pure.emote(rig.clips.dance)&&pure.inspect().mode==="embodied","camera refusal did not block emote");
  const btn=action=>document.querySelector('#se605Authority [data-se605="'+action+'"]');
  choose("walk");scrub(.3);
  const legBefore=positions(),poseBefore=JSON.stringify(rig.pose),cameraBefore=camera2.quaternion.clone();
  req(document.getElementById("se606RigSummary")?.textContent.startsWith("44 hierarchical bones"),"actual bone count label missing");
  req(btn("enter")&&!btn("enter").hidden,"native avatar control missing");btn("enter").click();
  req(authority.inspect().mode==="embodied"&&authority.inspect().preview,"native preview not activated");
  // No tracking: locomotion may animate legs but must not drive head, hands or shoulder swing.
  const headLocal=()=>api.bones.head.rotation.toArray().slice(0,3);
  req(headLocal().every(v=>Math.abs(v)<1e-6),"authored head rotation leaked into VR");
  const legAfter=positions();req(legIndices.every(i=>legBefore[i].distanceTo(legAfter[i])<1e-5),"VR authority altered leg motion");
  const firstArm=api.bones.upper_arm_pos.quaternion.clone();scrub(.9);
  req(api.bones.upper_arm_pos.quaternion.angleTo(firstArm)<1e-5&&headLocal().every(v=>Math.abs(v)<1e-6),"locomotion drives VR arms or head");
  btn("track").click();await wait(80);
  req(authority.inspect().trackedHead&&authority.inspect().trackedArms.length===2,"native tracking simulation failed");
  await capture("EMBODIED · PLAYER TRACKING",.64,"all");
  const keysBefore=JSON.stringify(rig.clips);
  btn("emote").click();req(authority.inspect().mode==="emote"&&authority.inspect().camera==="spectator","emote did not claim full body");
  await wait(400);
  const emoteHead=api.bones.head.quaternion.clone();
  const testHead=new THREE.Quaternion().setFromEuler(new THREE.Euler(.8,.8,0)).toArray();
  authority.track({head:testHead,arms:{}});
  req(api.bones.head.quaternion.angleTo(emoteHead)<1e-5,"tracking overrode emote");
  await capture("DANCE · FULL BODY AUTHORITY",.64,"all");
  btn("cancel").click();req(authority.inspect().mode==="embodied","cancel failed to restore tracking");
  btn("emote").click();
  for(let i=0;i<90&&authority.inspect().mode==="emote";i++)await wait(50);
  req(authority.inspect().mode==="embodied","emote did not auto-complete");
  btn("death").click();req(authority.inspect().mode==="death"&&authority.inspect().camera==="spectator"&&!authority.cancel()&&!authority.exit(),"death authority not locked");
  for(let i=0;i<90&&authority.inspect().elapsed<rig.clips.death.duration;i++)await wait(50);
  req(authority.inspect().mode==="death"&&authority.inspect().elapsed===rig.clips.death.duration,"death final pose not held");
  const corpse=positions();authority.track({head:testHead,arms:{}});req(diff(corpse,positions())<1e-5,"tracking changed death pose");
  await capture("DEATH · SHUTDOWN POSE HELD",.64,"all");
  btn("respawn").click();req(authority.inspect().mode==="embodied","respawn did not restore player authority");
  btn("exit").click();req(authority.inspect().mode==="standard"&&camera2.quaternion.angleTo(cameraBefore)<1e-5,"exit or camera preservation failed");
  req(JSON.stringify(rig.clips)===keysBefore,"authority mutated clip data");
  // Verify the actual calibrated XR adapter, separate from the editor's simulated persistent tracking.
  const requested=[];req(authority.enter(mode=>{requested.push(mode);return true}),"external avatar authority entry failed");
  const head=api.bones.head,worldQ=head.parent.getWorldQuaternion(new THREE.Quaternion()).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0,.30,0)));
  const hMatrix=new THREE.Matrix4().compose(head.getWorldPosition(new THREE.Vector3()),worldQ,new THREE.Vector3(1,1,1));
  const xrFrame={getViewerPose:()=>({transform:{matrix:offset.clone().invert().multiply(hMatrix).toArray()}}),getPose:()=>null};
  req(authority.applyXRFrame(xrFrame,ref,[],offset)&&authority.inspect().trackedHead,"headset adapter failed");
  req(head.getWorldQuaternion(new THREE.Quaternion()).angleTo(worldQ)<1e-5,"headset orientation mismatch");
  await wait(400);req(!authority.inspect().trackedHead&&headLocal().every(v=>Math.abs(v)<1e-6),"expired tracking leaked into fallback");
  req(authority.emote("dance")&&authority.cancel()&&authority.exit()&&requested.join(",")==="embodied,spectator,embodied,standard","external camera handoff order invalid");
  const authorityReceipt={nativeControls:true,authoredUpperMasked:true,lowerBodyPreserved:true,emoteOverridesTracking:true,autoComplete:true,cancelRestores:true,deathHeld:true,respawnRestores:true,cameraRefusalBlocks:true,cameraUnchanged:true,headsetAdapter:true,staleTrackingExpires:true,cameraHandoffOrder:true,headsetTested:false};
  choose("inspection");scrub(0);req(diff(rest,positions())<1e-5,"rest restore failed");
  document.querySelector('#se496ModeTabs [data-studio="model"]').click();
  req(JSON.stringify(part.topologyMesh)===original&&JSON.stringify(part.skinning)===skin&&part.uvPaintPNG===originalPaint&&JSON.stringify(rig.clips)===clips,"source or clip data mutated");
  return {receipt:{ok:true,bones:44,vertices:p.count,seamGroups:duplicates.length,clips:metrics,sourceUnchanged:true,armorFollowers:4,nativeControls:true,restReset:true,ik:ikReceipt,authority:authorityReceipt,repairs:{thighPlateVertices:80,maxPlateThighError,maxPlateRigidityError,thumbOpposition:true,boneCountLabel:44},frames:shots.length},shots};
 }
 async function run(){
  // Candidate-only cap for software WebGL. Same native scene, mesh, materials,
  // camera aspect, poses and assertions. Restore full-resolution editor before UV QA.
  const size=renderer2.getSize(new THREE.Vector2()),ratio=renderer2.getPixelRatio();
  const capped=Math.min(ratio,960/Math.max(size.x,size.y));
  renderer2.setPixelRatio(capped);
  const start=performance.now();
  try{
   const r=await runNative();
   r.receipt.capture={pixelRatio:capped,originalPixelRatio:ratio,maxDimension:960,elapsedMs:Math.round(performance.now()-start)};
   return r;
  }finally{renderer2.setPixelRatio(ratio);resize2();atelierHDDirty=true}
 }
 window.SWYRL_ENGINE_SYNTHIA_ANIMATION_QA=Object.freeze({run});
}
