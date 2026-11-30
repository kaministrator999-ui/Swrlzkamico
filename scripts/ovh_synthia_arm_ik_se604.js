/* SE604_ARM_TRACKING_LAYER: transient world-space controller targets, separate from authored animation. */
var se604State;
function se604StateForRig(){
 const rig=se220Rig();
 if(!se604State||se604State.rig!==rig)se604State={rig,base:null,targets:null,mode:"off",errors:{}};
 return se604State;
}
function se604Eligible(){return se220Rig()?.targetPartId==="clean-topology-humanoid-base"&&!!se220Bones?.upper_arm_pos&&!!se220Bones?.upper_arm_neg&&!!se220Bones?.hand_pos&&!!se220Bones?.hand_neg}
function se604Target(t){
 if(!t||!Array.isArray(t.position)||t.position.length!==3||!t.position.every(Number.isFinite))return null;
 const q=t.quaternion;
 if(q!==undefined&&(!Array.isArray(q)||q.length!==4||!q.every(Number.isFinite)||Math.hypot(...q)<1e-6))return null;
 return {position:t.position.slice(),quaternion:q?.slice(),grip:Number.isFinite(t.grip)?THREE.MathUtils.clamp(t.grip,0,1):0};
}
function se604SolveArm(side,t){
 const upper=se220Bones["upper_arm_"+side],lower=se220Bones["forearm_"+side],hand=se220Bones["hand_"+side],sign=side==="pos"?1:-1;
 const parent=upper.parent;parent.updateWorldMatrix(true,false);
 // Solve in shoulder-parent coordinates, preserving native bone lengths even when the avatar is scaled.
 const target=parent.worldToLocal(new THREE.Vector3(...t.position)),a=upper.position.clone();
 const l1=lower.position.length(),l2=hand.position.length(),delta=target.clone().sub(a),distance=delta.length();
 if(distance<1e-7)delta.set(sign,-1,0);delta.normalize();
 const d=THREE.MathUtils.clamp(distance,Math.abs(l1-l2)+.005,l1+l2-.005);
 const along=(l1*l1-l2*l2+d*d)/(2*d),height=Math.sqrt(Math.max(0,l1*l1-along*along));
 // Elbows prefer outward, down and slightly behind the torso.
 const pole=new THREE.Vector3(sign*.65,-.8,-.45);
 pole.addScaledVector(delta,-pole.dot(delta));if(pole.lengthSq()<1e-8){pole.set(0,0,1);pole.addScaledVector(delta,-pole.dot(delta))}
 if(pole.lengthSq()<1e-8){pole.set(0,1,0);pole.addScaledVector(delta,-pole.dot(delta))}
 pole.normalize();
 const elbow=a.clone().addScaledVector(delta,along).addScaledVector(pole,height),end=a.clone().addScaledVector(delta,d);
 upper.quaternion.setFromUnitVectors(lower.position.clone().normalize(),elbow.clone().sub(a).normalize());
 lower.quaternion.setFromUnitVectors(hand.position.clone().normalize(),end.clone().sub(elbow).applyQuaternion(upper.quaternion.clone().invert()).normalize());
 upper.updateWorldMatrix(true,true);
 if(t.quaternion){
  const desired=new THREE.Quaternion(...t.quaternion).normalize();
  hand.quaternion.copy(lower.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(desired));
 }
 for(const name of ["thumb","index","middle","ring","pinky"]){
  const p=se220Bones[name+"_prox_"+side],dist=se220Bones[name+"_dist_"+side];
  if(p&&dist){p.rotation.set(0,0,-sign*.55*t.grip);dist.rotation.set(0,0,-sign*.48*t.grip)}
 }
 const shell=se220Bones["shoulder_shell_"+side];if(shell)shell.quaternion.identity().slerp(upper.quaternion,.5);
 upper.updateWorldMatrix(true,true);
 const actual=hand.getWorldPosition(new THREE.Vector3()),reachable=parent.localToWorld(end);
 return {requestedError:actual.distanceTo(new THREE.Vector3(...t.position)),reachableError:actual.distanceTo(reachable),clamped:Math.abs(d-distance)>1e-6};
}
function se604ApplyOverlay(pose){
 if(!se604Eligible())return;
 const s=se604StateForRig();s.base=pose;s.errors={};
 if(!s.targets)return;
 for(const side of ["pos","neg"])if(s.targets[side])s.errors[side]=se604SolveArm(side,s.targets[side]);
}
function se604SetTargets(targets,mode="controller"){
 if(!se604Eligible())return false;
 const s=se604StateForRig();s.targets={pos:se604Target(targets?.pos),neg:se604Target(targets?.neg)};
 s.mode=s.targets.pos||s.targets.neg?mode:"off";
 if(s.mode==="off")s.targets=null;
 se220RigPose(s.base||se220Rig().pose);atelierHDDirty=true;se604RefreshControl();return true;
}
function se604Clear(){return se604SetTargets(null,"off")}
function se604Demo(){
 if(!se604Eligible())return false;
 modelRoot2.updateWorldMatrix(true,true);
 const targets={};
 for(const side of ["pos","neg"]){
  const sign=side==="pos"?1:-1,p=se220Bones["upper_arm_"+side].parent;
  const target=se220Bones["upper_arm_"+side].position.clone().add(new THREE.Vector3(sign*.28,-.75,1.02));
  targets[side]={position:p.localToWorld(target).toArray(),grip:.6};
 }
 return se604SetTargets(targets,"preview");
}
function se604RefreshControl(){
 const studio=se220R("Studio"),body=studio?.querySelector(".atelier-rig-body");if(!body)return;
 let button=document.getElementById("se604VRArmPreview");
 if(!button){button=document.createElement("button");button.id="se604VRArmPreview";button.type="button";button.title="Preview controller-style arm IK without a headset. Does not modify animation keys.";body.append(button);button.addEventListener("click",()=>{if(se604StateForRig().mode!=="off")se604Clear();else se604Demo()})}
 const eligible=se604Eligible(),mode=eligible?se604StateForRig().mode:"off";button.hidden=!eligible;button.textContent=mode==="off"?"Preview VR arm IK":"Exit VR arm preview";button.setAttribute("aria-pressed",String(mode!=="off"));
}
// The gameplay caller supplies an explicit reference-space-to-avatar-world calibration.
// Missing grip tracking returns the affected arm to the authored animation; no stale target is retained.
function se604XRFrame(frame,referenceSpace,inputs,referenceToWorld){
 if(!se604Eligible()||!frame?.getPose||!referenceSpace||!Array.isArray(inputs)||!referenceToWorld?.isMatrix4){se604Clear();return false}
 const targets={};for(const input of inputs){
  const side=input?.handedness==="left"?"pos":input?.handedness==="right"?"neg":null;if(!side||!input.gripSpace)continue;
  try{
   const pose=frame.getPose(input.gripSpace,referenceSpace),matrix=pose?.transform?.matrix;
   if(!matrix||matrix.length!==16||!Array.from(matrix).every(Number.isFinite))continue;
   const position=new THREE.Vector3(),quaternion=new THREE.Quaternion(),scale=new THREE.Vector3();
   new THREE.Matrix4().multiplyMatrices(referenceToWorld,new THREE.Matrix4().fromArray(matrix)).decompose(position,quaternion,scale);
   targets[side]={position:position.toArray(),quaternion:quaternion.toArray(),grip:input.gamepad?.buttons?.[1]?.value??0};
  }catch(_){}
 }
 return se604SetTargets(targets,"xr");
}
window.SWYRL_ENGINE_AVATAR_ARM_IK=Object.freeze({
 setTargets:targets=>se604SetTargets(targets),clear:se604Clear,applyXRFrame:se604XRFrame,
 inspect:()=>{const s=se604StateForRig();return {available:se604Eligible(),mode:s.mode,errors:structuredClone(s.errors),targets:structuredClone(s.targets)}}
});
/* SE604_ARM_TRACKING_LAYER_END */
