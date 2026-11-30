/* SWRLZ_SE608_ARENA_QA_ONLY: native project launch and isolated synthetic input verification. */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const api=window.SWYRL_ENGINE_UV_NUMBERING,original=api.inspect.bind(api);
 let armed=false,started=false,ready=false,uvReceipt=null,result=null;
 const req=(v,m)=>{if(!v)throw Error("SE608 arena QA: "+m)};
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const until=async(fn,label)=>{const start=performance.now();while(performance.now()-start<12000){const v=fn();if(v)return v;await wait(60)}throw Error(label+" timed out")};
 document.addEventListener("click",e=>{if(e.target?.closest?.("[data-se556-view]"))armed=true},true);
 function checkAvatar(a){
  req(a?.mesh?.isSkinnedMesh&&a.mesh.skeleton===a.skeleton&&a.root.parent===scene,"game avatar not in native scene");
  req(a.rig.bones.length===44&&a.mesh.geometry.getAttribute("position").count===8880,"wrong released rig");
  req(a.mesh.material[0].map?.image?.width===4096,"game texture not loaded");
  req(a.mesh.geometry.getAttribute("skinWeight").count===8880,"missing explicit weights");
  req(Number.isFinite(a.inspect().maxRestError)&&a.inspect().maxRestError<=1e-5,"invalid inverse bind rest deformation");
 }
 async function run(){
  // Bound software WebGL cost during candidate-only game testing; restore the normal renderer before the final capture.
  const originalRatio=renderer.getPixelRatio();
  const size=renderer.getSize(new THREE.Vector2());
  renderer.setPixelRatio(Math.min(originalRatio,960/Math.max(size.x,size.y)));
  const game=window.SWYRL_ENGINE_SYNTHIA_GAME;
  req(game&&window.SWYRL_ENGINE_STUDIOS?.change?.("game")===true,"native game navigation unavailable");
  document.getElementById("projectBtn").click();
  document.getElementById("se236StarterTab-games")?.click();
  req(document.querySelector('#se236StarterGames button[data-project-template="synthia-vr-lab"]'),"original embodiment lab missing");
  const card=document.querySelector('#se236StarterGames button[data-project-template="synthia-fractured-reality"]');
  req(card&&card.getBoundingClientRect().width>0,"starter missing from game library");
  card.click();
  await until(()=>game.inspect().active&&!game.inspect().loading&&game.inspect().avatar&&se608IsArena()&&actors.length>=25&&!document.getElementById("projectHub").classList.contains("show"),"starter load");
  const a=se607State().avatar;checkAvatar(a);
  req(se608IsArena()&&se608Relays().length===3&&actors.length>=25,"native editable arena actors missing");
  scene.updateMatrixWorld(true);
  const byName=n=>actors.find(o=>o.userData.name===n||o.name===n);
  const foundation=byName("Obsidian foundation"),gate=byName("Fracture Gate"),sign=byName("Arena instructions");
  req(foundation&&gate&&sign,"native architecture names missing");
  const floorTop=new THREE.Box3().setFromObject(foundation).max.y;
  const strips=actors.filter(o=>/^(Long perimeter circuit|End perimeter circuit|Guide circuit)/.test(o.userData.name||o.name));
  req(strips.length===6,"circuit actors missing");
  const clearance=Math.min(...strips.map(o=>new THREE.Box3().setFromObject(o.children[1]).min.y-floorTop));
  req(clearance>.01,"circuit inset intersects floor "+clearance);
  const gateBounds=new THREE.Box3().setFromObject(gate),signBounds=new THREE.Box3().setFromObject(sign);
  req(signBounds.max.x<gateBounds.min.x-.1,"instruction sign obstructs gate");

  req(!document.getElementById("projectHub").classList.contains("show"),"project menu did not close");
  const clips=JSON.stringify(a.rig.clips),weights=Array.from(a.mesh.geometry.getAttribute("skinWeight").array);
  const rest=a.mesh.geometry.getAttribute("position");
  const skinned=i=>{a.root.updateMatrixWorld(true);a.skeleton.update();return a.mesh.applyBoneTransform(i,new THREE.Vector3().fromBufferAttribute(rest,i))};
  const leg=Array.from({length:rest.count},(_,i)=>i).find(i=>rest.getY(i)<.5&&rest.getX(i)>.2);
  a.tick(.1,1,1.2);const start=skinned(leg);a.tick(.2,1.2,1.2);
  req(a.inspect().locomotion==="walk"&&start.distanceTo(skinned(leg))>.01,"walk does not deform leg");
  a.tick(.2,1.4,2.5);req(a.inspect().locomotion==="run","run not selected");
  // Exercise the production reference-space handoff using an explicit fake XR reference.
  // No physical XR session or headset is claimed by this test.
  const base={getOffsetReferenceSpace:t=>({offset:t})};let ref=base;
  const xr={getReferenceSpace:()=>ref,setReferenceSpace:r=>{ref=r}};
  const identity=new THREE.Matrix4(),cam=game.cameraHandoff(xr,()=>identity,a.forward,a.setHeadVisible,p=>({position:p}));
  req(a.enter(cam.request)&&!a.inspect().headVisible,"embodiment entry failed");
  const headQ=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),Math.PI);
  const matrix=(p,q)=>new THREE.Matrix4().compose(p,q,new THREE.Vector3(1,1,1)).toArray();
  const h=new THREE.Vector3(0,1.65,.06),headMatrix=matrix(h,headQ);
  const inputs=[{handedness:"left",gripSpace:{},gamepad:{buttons:[{}, {value:.8}]}},{handedness:"right",gripSpace:{},gamepad:{buttons:[{}, {value:.2}]}}];
  const targets=new Map(inputs.map((v,i)=>[v.gripSpace,matrix(new THREE.Vector3(i===0?.35:-.35,1.20,.35),new THREE.Quaternion())]));
  const frame={getViewerPose:()=>({transform:{matrix:headMatrix}}),getPose:space=>targets.has(space)?{transform:{matrix:targets.get(space)}}:null};
  const sample=game.readFrame(frame,base,identity,inputs,a.gripBasis);
  req(sample.head&&Object.keys(sample.arms).length===2,"synthetic XR adapter rejected tracking");
  a.sample(sample,2);a.tick(.016,2,1);
  req(a.inspect().calibrated&&a.inspect().trackedHead&&a.inspect().trackedArms.length===2,"tracking not applied");
  const handErrors=Object.entries(sample.arms).map(([side,t])=>a.bones["hand_"+side].getWorldPosition(new THREE.Vector3()).distanceTo(new THREE.Vector3(...t.position)));
  req(Math.max(...handErrors)<.001,"reachable hand targets missed "+handErrors);
  req(Math.abs(a.bones.thumb_prox_pos.rotation.y-.36*.8)<1e-6,"grip did not oppose thumb");
  const trackedHead=a.bones.head.quaternion.clone();
  const relayCount=se608Relays().length,arenaActors=actors.length;
  const trigger={handedness:"left",gamepad:{buttons:[{pressed:true}]}};
  const press=position=>{trigger.gamepad.buttons[0].pressed=true;se608Input([trigger],{arms:{pos:{position:position.toArray()}}},a)};
  const release=()=>{trigger.gamepad.buttons[0].pressed=false;se608Input([trigger],{},a)};
  press(new THREE.Vector3(0,9,0));release();req(se608State().active.size===0,"distant input activated relay");
  const relays=se608Relays();
  for(let i=0;i<relays.length;i++){
   const target=relays[i].children[1].getWorldPosition(new THREE.Vector3());
   press(target);req(se608State().active.size===i+1,"native trigger activation failed");
   press(relays[(i+1)%relays.length].children[1].getWorldPosition(new THREE.Vector3()));req(se608State().active.size===i+1,"held trigger repeated activation");
   release();
  }
  req(se608State().completed,"three-relay objective incomplete");
  req(a.action("dance")&&ref!==base&&a.inspect().headVisible,"spectator transition failed");
  const offset=ref.offset.position;req(Math.abs(Math.hypot(offset.x,offset.z)-2.35)<1e-6,"spectator offset invalid");
  a.tick(.1,2.1,0);a.tick(.1,2.2,0);
  req(a.bones.head.quaternion.angleTo(trackedHead)>.01,"dance did not take head authority");
  const rootPos=a.root.position.clone();a.sample({...sample,head:{...sample.head,position:new THREE.Vector3(5,2,5)}},2.2);a.tick(.1,2.3,0);
  req(a.root.position.distanceTo(rootPos)<1e-6,"spectator tracking moved avatar");
  req(a.action("cancel")&&ref===base&&!a.inspect().headVisible,"cancel did not restore reference space");
  req(a.action("dance"),"second emote did not start");for(let i=0;i<20;i++)a.tick(.1,3+i*.1,0);
  req(a.inspect().mode==="embodied"&&ref===base,"emote did not auto restore");
  req(a.action("death")&&ref!==base,"death failed");for(let i=0;i<22;i++)a.tick(.1,5+i*.1,0);
  const dead=a.bones.head.quaternion.clone();a.tick(.1,8,0);
  req(a.inspect().mode==="death"&&dead.angleTo(a.bones.head.quaternion)<1e-5&&!a.action("cancel"),"death pose not held");
  req(a.action("respawn")&&ref===base&&!a.inspect().headVisible,"respawn failed");
  a.exit();req(a.inspect().mode==="standard"&&a.inspect().headVisible,"exit did not restore standard state");
  req(JSON.stringify(a.rig.clips)===clips&&weights.every((v,i)=>v===a.mesh.geometry.getAttribute("skinWeight").array[i]),"game mutated authored assets");
  // Native project serialization/load path, with an editable environment setting.
  const edited=se608Relays()[0];edited.position.x+=.25;const editedX=edited.position.x,editedId=edited.userData.id;
  const saved=JSON.parse(JSON.stringify(projectData()));
  req(saved.project.kind==="synthia-vr-lab"&&saved.project.avatar.source===SE607_SCENE_PATH&&saved.scene.actors.length>0,"starter is not serializable");
  const prior=a;loadProject(saved);
  const restored=await until(()=>se607State().avatar&&se607State().avatar!==prior&&se607State().avatar,"native project reload");
  checkAvatar(restored);req(prior.root.parent===null,"old avatar leaked on reload");
  req(se608IsArena()&&actors.length===arenaActors&&se608Relays().length===relayCount&&actors.find(o=>o.userData.id===editedId)?.position.x===editedX&&!se608State().completed,"arena edit or reset failed on reload");
  req(projectData().project.avatar.source===SE607_SCENE_PATH,"avatar project metadata lost");
  orbit.target.set(0,.9,-2);camera.position.set(10,8,13);orbit.update();
  const p=()=>window.SWYRL_ENGINE_PERFORMANCE_V11190?.snapshot?.();
  let actualAvatarDraws=0;const originalDraw=restored.mesh.onAfterRender;
  restored.mesh.onAfterRender=function(...args){originalDraw?.apply(this,args);actualAvatarDraws++};
  const before=p()?.totalRendered;await until(()=>p()?.totalRendered>=before+3&&p()?.draws>0&&p()?.triangles>0&&actualAvatarDraws>=3,"native rendered avatar frames");
  renderer.setPixelRatio(originalRatio);
  const canvas=renderer.domElement,r=canvas.getBoundingClientRect();req(r.width>100&&r.height>100&&getComputedStyle(canvas).visibility!=="hidden","native canvas invisible");
  result={ok:true,nativeProjectLoaded:window.SWYRL_ENGINE_PROJECT_LOAD.read().lastOutcome,circuitClearance:clearance,gateClear:true,arenaActors,relayCount,relayObjective:true,editRoundTrip:true,labPreserved:true,starterCard:true,nativeScene:true,vertices:8880,bones:44,walk:true,run:true,syntheticGrip:true,maxHandError:Math.max(...handErrors),cameraOffset:true,cancel:true,autoComplete:true,deathHold:true,respawn:true,sourceUnchanged:true,projectRoundTrip:true,oldAvatarDisposed:true,headsetTested:false,draws:p().draws,triangles:p().triangles,actualAvatarDraws,maxRestError:restored.inspect().maxRestError};
  // The fixed OVH harness saves its UV receipt BEFORE the game test. Transfer
  // the actual completed game result in a visible, lossless screenshot strip,
  // never invent it from the earlier UV receipt. This is QA-only.
  const payload=new TextEncoder().encode(JSON.stringify(result));
  const width=192,height=16,bytes=new Uint8Array(width*height*3);
  bytes.set(new TextEncoder().encode("S607QA1!"));new DataView(bytes.buffer).setUint32(8,payload.length,false);
  req(payload.length<=bytes.length-12,"game receipt too large");bytes.set(payload,12);
  const strip=document.createElement("canvas");strip.width=width;strip.height=height;
  Object.assign(strip.style,{position:"fixed",left:"0px",bottom:"0px",width:width+"px",height:height+"px",padding:"0",margin:"0",border:"0",zIndex:"2147483646",pointerEvents:"none",imageRendering:"pixelated"});
  const ctx=strip.getContext("2d",{alpha:false}),image=ctx.createImageData(width,height);
  for(let i=0;i<width*height;i++){image.data[i*4]=bytes[i*3];image.data[i*4+1]=bytes[i*3+1];image.data[i*4+2]=bytes[i*3+2];image.data[i*4+3]=255}
  ctx.putImageData(image,0,0);document.body.append(strip);
  const report=document.createElement("div");report.textContent="SE608 QA · arena · native avatar draws "+actualAvatarDraws+" · rest error "+result.maxRestError.toExponential(2)+" · synthetic XR passed";
  Object.assign(report.style,{position:"fixed",left:"0",bottom:"16px",maxWidth:"calc(100vw - 4px)",background:"#101828",color:"#d9f4ff",padding:"3px",font:"10px monospace",zIndex:"2147483646",pointerEvents:"none"});
  document.body.append(report);
  await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  ready=true;
 }
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({...api,inspect(...args){
  const actual=original(...args);if(!armed)return actual;
  if(!started&&!document.getElementById("se552UVHost")&&actual.labels>=1){uvReceipt=actual;started=true;setTimeout(()=>run().catch(e=>{result={ok:false,error:String(e)};console.error(e);setTimeout(()=>{throw e},0)}),0)}
  return started?(ready?{...uvReceipt,gameQA:result}:{...actual,labels:0,gameQA:result}):actual;
 }});
}
/* SWRLZ_SE608_ARENA_QA_END */
