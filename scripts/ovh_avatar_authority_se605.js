/* SE605_AVATAR_AUTHORITY: reusable state machine, independent of model and camera implementation. */
function se605CreateAuthority(requestCamera){
 if(typeof requestCamera!=="function")throw Error("Explicit camera handoff required");
 let mode="standard",clip=null,elapsed=0,tracking=null,lastTracking=-Infinity,clock=0;
 function camera(next){try{return requestCamera(next)===true}catch(_){return false}}
 function transition(next,nextClip=null){
  const view=next==="emote"||next==="death"?"spectator":next==="embodied"?"embodied":"standard";
  if(!camera(view))return false;
  mode=next;clip=nextClip;elapsed=0;
  if(next==="standard"||next==="embodied"){tracking=null;lastTracking=-Infinity}
  return true;
 }
 return Object.freeze({
  enter:()=>mode==="standard"&&transition("embodied"),
  exit:()=>mode!=="death"&&transition("standard"),
  dispose:()=>transition("standard"),
  emote:c=>mode==="embodied"&&c&&Number.isFinite(c.duration)&&c.duration>0&&transition("emote",c),
  death:c=>mode!=="standard"&&mode!=="death"&&c&&Number.isFinite(c.duration)&&c.duration>0&&transition("death",c),
  cancel:()=>mode==="emote"&&transition("embodied"),
  respawn:()=>mode==="death"&&transition("embodied"),
  track:(sample,now)=>{if(mode==="standard"||!Number.isFinite(now)||now<lastTracking)return false;tracking=sample;lastTracking=now;return true},
  tick:(dt,now)=>{if(Number.isFinite(now))clock=now;if(clip){elapsed=Math.min(clip.duration,elapsed+Math.max(0,Math.min(.1,Number(dt)||0)));if(mode==="emote"&&elapsed>=clip.duration)transition("embodied")}},
  inspect:()=>({mode,clip,elapsed,tracking:clock-lastTracking<=.25&&clock>=lastTracking?tracking:null,camera:mode==="emote"||mode==="death"?"spectator":mode==="embodied"?"embodied":"standard"})
 });
}
var se605Session;
function se605Quaternion(q){return Array.isArray(q)&&q.length===4&&q.every(Number.isFinite)&&Math.hypot(...q)>1e-6?q.slice():null}
function se605Active(){return !!se605Session&&se605Session.rig===se220Rig()&&se605Session.authority.inspect().mode!=="standard"}
function se605Start(requestCamera,preview=false){
 if(!se604Eligible()||!se220Bones?.head||se605Active())return false;
 const authority=se605CreateAuthority(requestCamera);if(!authority.enter())return false;
 se604State=null;se605Session={rig:se220Rig(),authority,base:se220Rig().pose,preview,last:performance.now()/1000};
 se220RigPose(se605Session.base);se605RefreshControl();return true;
}
function se605ResolvePose(pose){
 if(!se605Active())return pose;
 const s=se605Session,v=s.authority.inspect();s.base=pose;
 if(v.mode==="emote"||v.mode==="death")return se220RigInterpolate({...v.clip,bones:s.rig.bones,pose:{}},v.elapsed);
 // No baked head, shoulder, elbow, wrist or finger motion in embodied mode.
 const r={...pose};for(const b of s.rig.bones){
  if(/^(head|neck|clavicle_(pos|neg)|upper_arm_(pos|neg)|forearm_(pos|neg)|hand_(pos|neg)|shoulder_shell_(pos|neg)|(?:thumb|index|middle|ring|pinky)_(?:prox|dist)_(?:pos|neg))$/.test(b.id))r[b.id]=[0,0,0];
 }
 // Safe, authored-independent fallback on missing tracking. Do not put arms back in a T-pose.
 for(const [side,sign] of [["pos",1],["neg",-1]]){r["upper_arm_"+side]=[0,0,-sign*1.42];r["forearm_"+side]=[0,-sign*.12,0]}
 return r;
}
function se605ApplyAuthority(){
 if(!se605Active())return false;
 const v=se605Session.authority.inspect();if(v.mode!=="embodied")return true;
 const sample=v.tracking;
 if(sample?.head){
  const head=se220Bones.head;head.parent.updateWorldMatrix(true,false);
  head.quaternion.copy(head.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(new THREE.Quaternion(...sample.head).normalize()));
  head.updateWorldMatrix(true,true);
 }
 for(const side of ["pos","neg"])if(sample?.arms?.[side])se604SolveArm(side,sample.arms[side]);
 return true;
}
function se605Track(sample,now=performance.now()/1000){
 if(!se605Active())return false;
 const valid={head:se605Quaternion(sample?.head),arms:{pos:se604Target(sample?.arms?.pos),neg:se604Target(sample?.arms?.neg)}};
 const s=se605Session,ok=s.authority.track(valid,now);
 if(ok){s.authority.tick(0,now);se220RigPose(s.base);atelierHDDirty=true}
 return ok;
}
function se605XRFrame(frame,referenceSpace,inputs,referenceToWorld,headBasis=[0,0,0,1]){
 if(!se605Active()||!frame||!referenceSpace||!referenceToWorld?.isMatrix4||!Array.isArray(inputs))return false;
 const sample={head:null,arms:{}};
 function convert(m){
  if(!m||m.length!==16||!Array.from(m).every(Number.isFinite))return null;
  const p=new THREE.Vector3(),q=new THREE.Quaternion(),scale=new THREE.Vector3();
  new THREE.Matrix4().multiplyMatrices(referenceToWorld,new THREE.Matrix4().fromArray(m)).decompose(p,q,scale);
  return {position:p.toArray(),quaternion:q.toArray()};
 }
 try{const h=convert(frame.getViewerPose?.(referenceSpace)?.transform?.matrix),basis=se605Quaternion(headBasis);
  if(h&&basis)sample.head=new THREE.Quaternion(...h.quaternion).multiply(new THREE.Quaternion(...basis).normalize()).toArray()}catch(_){}
 for(const input of inputs){
  const side=input?.handedness==="left"?"pos":input?.handedness==="right"?"neg":null;
  if(!side||!input.gripSpace)continue;
  try{const a=convert(frame.getPose?.(input.gripSpace,referenceSpace)?.transform?.matrix);if(a)sample.arms[side]={...a,grip:input.gamepad?.buttons?.[1]?.value??0}}catch(_){}
 }
 return se605Track(sample);
}
function se605Action(action,id){
 if(!se605Active())return false;
 const s=se605Session,a=s.authority,c=s.rig.clips?.[id];
 const result=action==="emote"?a.emote(c):action==="death"?a.death(c):action==="cancel"?a.cancel():action==="respawn"?a.respawn():action==="exit"?a.exit():false;
 if(result){se220RigPose(s.base);atelierHDDirty=true;se605RefreshControl()}
 return result;
}
function se605Close(){if(se605Session){se605Session.authority.dispose();se605Session=null}}
function se605Tick(){
 if(!se605Active())return;
 const s=se605Session,now=performance.now()/1000,old=s.authority.inspect().mode;
 if(s.preview&&s.demo&&old==="embodied")s.authority.track(s.demo,now);
 s.authority.tick(now-s.last,now);s.last=now;
 se220RigPose(s.base);atelierHDDirty=true;
 if(old!==s.authority.inspect().mode)se605RefreshControl();
}
function se605DemoTrack(){
 if(!se605Active()||!se605Session.preview||se605Session.authority.inspect().mode!=="embodied")return false;
 modelRoot2.updateWorldMatrix(true,true);
 const arms={};for(const [side,sign] of [["pos",1],["neg",-1]]){
  const b=se220Bones["upper_arm_"+side],p=b.parent;
  arms[side]={position:p.localToWorld(b.position.clone().add(new THREE.Vector3(sign*.28,-.75,1.02))).toArray(),grip:.45};
 }
 const head=se220Bones.head,orientation=head.parent.getWorldQuaternion(new THREE.Quaternion()).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(0,.28,0)));
 const sample={head:orientation.toArray(),arms};se605Session.demo=sample;return se605Track(sample);
}
function se605RefreshControl(){
 const body=se220R("Studio")?.querySelector(".atelier-rig-body");if(!body)return;
 let panel=document.getElementById("se605Authority");
 if(!panel){
  panel=document.createElement("div");panel.id="se605Authority";panel.style.cssText="display:grid;gap:5px;margin-top:8px;";
  panel.innerHTML='<strong>VR avatar authority · editor simulation</strong><small data-se605-status></small><button type="button" data-se605="enter">Enter tracked avatar preview</button><button type="button" data-se605="track">Simulate headset + grips</button><button type="button" data-se605="emote">Play dance emote</button><button type="button" data-se605="cancel">Cancel emote</button><button type="button" data-se605="death">Play death sequence</button><button type="button" data-se605="respawn">Respawn</button><button type="button" data-se605="exit">Exit VR avatar preview</button>';
  body.append(panel);
  panel.addEventListener("click",e=>{
   const action=e.target?.dataset?.se605;if(!action)return;
   // Editor already uses an external orbit camera. This simulates camera authority,
   // not a real headset camera transition. Gameplay must supply its own handoff.
   if(action==="enter")se605Start(()=>true,true);
   else if(action==="track")se605DemoTrack();
   else se605Action(action,action==="emote"?"dance":action==="death"?"death":undefined);
   se605RefreshControl();
  });
 }
 panel.hidden=!se604Eligible();panel.style.display=panel.hidden?"none":"grid";
 const mode=se605Active()?se605Session.authority.inspect().mode:"standard";
 panel.querySelector("[data-se605-status]").textContent=mode==="standard"?"Standard animation":mode==="embodied"?"Player controls head and arms · locomotion controls legs":"Spectator · "+mode+" owns full body";
 const enabled={enter:mode==="standard",track:mode==="embodied",emote:mode==="embodied",cancel:mode==="emote",death:mode==="embodied"||mode==="emote",respawn:mode==="death",exit:mode==="embodied"||mode==="emote"};
 for(const b of panel.querySelectorAll("[data-se605]"))b.hidden=!enabled[b.dataset.se605];
 const arm=document.getElementById("se604VRArmPreview");if(arm)arm.hidden=!se604Eligible()||mode!=="standard";
}
window.SWYRL_ENGINE_AVATAR_AUTHORITY=Object.freeze({
 create:se605CreateAuthority,enter:requestCamera=>se605Start(requestCamera,false),track:se605Track,applyXRFrame:se605XRFrame,
 emote:id=>se605Action("emote",id),cancel:()=>se605Action("cancel"),death:id=>se605Action("death",id),respawn:()=>se605Action("respawn"),exit:()=>se605Action("exit"),
 inspect:()=>{if(!se605Active())return {mode:"standard",camera:"standard",preview:false};const {mode,elapsed,camera,tracking}=se605Session.authority.inspect();return {mode,elapsed,camera,trackedHead:!!tracking?.head,trackedArms:Object.keys(tracking?.arms||{}).filter(k=>tracking.arms[k]),preview:se605Session.preview}}
});
/* SE605_AVATAR_AUTHORITY_END */
