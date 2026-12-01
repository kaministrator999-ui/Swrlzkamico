/* SE609_VR_SESSION_MODE: main-scene authoring and embodied play are exclusive. */
var se609VR={mode:"edit",posture:"standing",turn:"snap",turnDegrees:30,smoothDegrees:90,latched:false,calibrated:false,visible:new Map(),playButton:null,session:null};
function se609IsPlay(){return se609VR.mode==="play"}
function se609Reset(){for(const [o,v] of se609VR.visible)if(o)o.visible=v;se609VR.visible.clear();se609VR.mode="edit";se609VR.latched=false;se609VR.calibrated=false;se609VR.session=null}
function se609HideObject(o){if(!o||typeof o.visible!=="boolean")return;if(!se609VR.visible.has(o))se609VR.visible.set(o,o.visible);o.visible=false}
function se609HideEditor(){
 se609HideObject(transform?.getHelper?.());
 se609HideObject(se198.axisGroup);se609HideObject(se198.legend);se609HideObject(se195.radial);
 if(typeof selectionBox!=="undefined")se609HideObject(selectionBox);
 se609PanelsOff();
 for(const record of se181XR.controllers){se609HideObject(record.ray);se609HideObject(record.se192?.beam);se609HideObject(record.se192?.dot)}
}
function se609PanelsOff(){se192PanelsVisible(false);if(se192.panel)se609HideObject(se192.panel)}
function se609ExitOnly(record){
 const panel=se181XR.exitSurface;if(!panel?.visible||!record?.controller)return false;
 record.controller.updateWorldMatrix(true,false);
 const origin=new THREE.Vector3().setFromMatrixPosition(record.controller.matrixWorld);
 const direction=new THREE.Vector3(0,0,-1).transformDirection(record.controller.matrixWorld);
 return new THREE.Raycaster(origin,direction,.025,24).intersectObject(panel,false).length>0;
}
function se609Stick(inputs,side){const a=Array.from(inputs||[]).find(i=>i?.handedness===side)?.gamepad?.axes;if(!a||a.length<2)return {x:0,y:0};const x=Number(a[a.length-2]),y=Number(a[a.length-1]);if(!Number.isFinite(x)||!Number.isFinite(y))return {x:0,y:0};const m=Math.hypot(x,y);if(m<=.2)return {x:0,y:0};const v=Math.min(1,(m-.2)/.8)/m;return {x:x*v,y:y*v}}
function se609TurnDelta(state,x,dt){
 if(!Number.isFinite(x))return 0;
 if(state.turn==="smooth")return -x*state.smoothDegrees*Math.PI/180*Math.max(0,Math.min(.055,Number(dt)||0));
 if(Math.abs(x)<.25)state.latched=false;
 if(Math.abs(x)<.55||state.latched)return 0;
 state.latched=true;return -Math.sign(x)*state.turnDegrees*Math.PI/180;
}
// T is an offset reference pose; new coordinates are inverse(T) * old coordinates.
function se609PivotOffset(head,radians){
 const c=Math.cos(-radians),s=Math.sin(-radians);
 return {position:{x:head.x-(c*head.x+s*head.z),y:0,z:head.z-(-s*head.x+c*head.z)},orientation:{x:0,y:Math.sin(-radians/2),z:0,w:Math.cos(-radians/2)}};
}
function se609ApplyOffset(xr,ref,offset,make=(p,q)=>new XRRigidTransform(p,q)){
 if(!ref?.getOffsetReferenceSpace)return false;
 try{const next=ref.getOffsetReferenceSpace(make(offset.position,offset.orientation));xr.setReferenceSpace(next);return xr.getReferenceSpace()===next}catch(_){return false}
}
function se609Turn(frame,ref,radians,xr=renderer.xr,make){
 const m=frame?.getViewerPose?.(ref)?.transform?.matrix;if(!m||m.length!==16||!Array.from(m).every(Number.isFinite))return false;
 return se609ApplyOffset(xr,ref,se609PivotOffset({x:m[12],y:m[13],z:m[14]},radians),make);
}
function se609PostureOffset(matrix,profile){
 if(!["standing","seated","reclined"].includes(profile)||profile==="standing")return null;
 if(!matrix||matrix.length!==16||!Array.from(matrix).every(Number.isFinite))return null;
 const p=new THREE.Vector3(),q=new THREE.Quaternion(),s=new THREE.Vector3();
 new THREE.Matrix4().fromArray(matrix).decompose(p,q,s);
 let rotation=new THREE.Quaternion();
 if(profile==="reclined"){
  // Explicit reclined entry defines a comfortable neutral view. Preserve physical head tracking thereafter.
  const right=new THREE.Vector3(1,0,0).applyQuaternion(q);right.y=0;
  const yaw=right.lengthSq()>1e-6?Math.atan2(-right.z,right.x):0;
  const neutral=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),yaw);
  rotation=q.clone().multiply(neutral.invert()).normalize();
 }
 const target=new THREE.Vector3(p.x,1.65,p.z);
 const translation=p.clone().sub(target.applyQuaternion(rotation));
 return {position:{x:translation.x,y:translation.y,z:translation.z},orientation:{x:rotation.x,y:rotation.y,z:rotation.z,w:rotation.w}};
}
function se609Calibrate(frame,ref){
 if(se609VR.calibrated)return;
 const m=frame?.getViewerPose?.(ref)?.transform?.matrix;if(!m||m.length!==16||!Array.from(m).every(Number.isFinite))return;
 const offset=se609PostureOffset(m,se609VR.posture);
 se609VR.calibrated=!offset||se609ApplyOffset(renderer.xr,ref,offset);
}
function se609Twist(q,axis){
 const dot=q.x*axis.x+q.y*axis.y+q.z*axis.z;
 const t=new THREE.Quaternion(axis.x*dot,axis.y*dot,axis.z*dot,q.w);
 return t.lengthSq()>1e-10?t.normalize():new THREE.Quaternion();
}
function se609ApplyWrist(lower,hand,desired){
 const axis=hand.position.clone().normalize();if(axis.lengthSq()<.5)return;
 const local=lower.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(desired).normalize();
 const twist=se609Twist(local,axis);if(twist.w<0)twist.set(-twist.x,-twist.y,-twist.z,-twist.w);
 // Twist about the forearm's longitudinal axis preserves its wrist endpoint.
 lower.quaternion.multiply(new THREE.Quaternion().slerp(twist,.65));lower.updateWorldMatrix(true,true);
 const rest=lower.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(desired).normalize();
 const remaining=se609Twist(rest,axis),swing=rest.clone().multiply(remaining.clone().invert()).normalize();
 if(swing.w<0)swing.set(-swing.x,-swing.y,-swing.z,-swing.w);
 const angle=2*Math.acos(THREE.MathUtils.clamp(swing.w,-1,1)),limit=65*Math.PI/180;
 if(angle>limit)swing.copy(new THREE.Quaternion().slerp(swing,limit/angle));
 hand.quaternion.copy(swing.multiply(remaining)).normalize();
 hand.userData.se609Wrist={swingDegrees:angle*180/Math.PI,limited:angle>limit};
}
function se609Install(){
 const edit=document.getElementById("se181EnterVR");if(!edit||!edit.parentElement)return false;
 if(document.getElementById("se609PlayVR"))return true;
 const group=document.createElement("span");group.id="se609VRModeOptions";
 group.style.cssText="display:inline-flex;align-items:center;gap:4px;flex-wrap:wrap";
 const play=document.createElement("button");play.type="button";play.id="se609PlayVR";play.textContent="VR Play";play.title="Play a supported creation without editor tools";
 const posture=document.createElement("select");posture.id="se609VRPosture";posture.setAttribute("aria-label","VR play posture");
 for(const [v,t] of [["standing","Standing"],["seated","Seated"],["reclined","Reclined"]])posture.add(new Option(t,v));
 posture.value=se609VR.posture;posture.onchange=()=>{se609VR.posture=posture.value};
 const turn=document.createElement("select");turn.id="se609VRTurn";turn.setAttribute("aria-label","VR play turn style");
 for(const [v,t] of [["snap","Snap turn"],["smooth","Smooth turn"]])turn.add(new Option(t,v));
 turn.value=se609VR.turn;turn.onchange=()=>{se609VR.turn=turn.value};
 play.onclick=()=>{if(se181XR.session)void se181XRExit();else void se181XREnter("play")};
 group.append(document.createTextNode("VR Play settings"),posture,turn);edit.after(play);const more=document.querySelector("#se320GameMore .se320-game-extras");(more||edit.parentElement).append(group);se609VR.playButton=play;
 const style=document.createElement("style");style.id="se609VRLayout";style.textContent="html #se320GameHeader #se351GameQuickBar #se609PlayVR{min-width:0;white-space:nowrap;background:#28596b!important;color:#eaffff!important} #se351GameQuickBar #se181EnterVR{min-width:0;white-space:nowrap} #se609VRModeOptions{font-size:12px;gap:6px!important} #se609VRModeOptions select{min-width:80px;max-width:100%} @media(min-width:900px){html #se320GameHeader #se351GameQuickBar{grid-template-columns:repeat(7,minmax(75px,156px))!important}} @media(max-width:899px){html #se320GameHeader #se351GameQuickBar{grid-template-columns:repeat(3,minmax(0,1fr))!important}}";document.head.append(style);
 se609RefreshLabel();return true;
}
function se609RefreshLabel(){
 const edit=document.getElementById("se181EnterVR"),play=se609VR.playButton;
 const model=window.SWYRL_ENGINE_MODEL_VR?.read?.();if(edit&&!model?.active&&!model?.busy){edit.textContent=se181XR.session&&!se609IsPlay()?"Exit VR Edit":"VR Edit";if(se181XR.session&&se609IsPlay())edit.disabled=true;}
 if(!play)return;
 play.disabled=se181XR.busy||!!model?.active||!!model?.busy||(!!se181XR.session&&!se609IsPlay())||(!se181XR.session&&se181XR.capabilityChecked&&se181XR.supported===false);
 play.textContent=se181XR.session&&se609IsPlay()?"Exit VR Play":"VR Play";
 for(const id of ["se609VRPosture","se609VRTurn"]){const n=document.getElementById(id);if(n)n.disabled=!!se181XR.session||se181XR.busy}
}
window.SWYRL_ENGINE_VR_MODES=Object.freeze({
 inspect:()=>({mode:se609VR.mode,posture:se609VR.posture,turn:se609VR.turn,calibrated:se609VR.calibrated,active:!!se181XR.session,playSupported:se607IsProject()}),
 enterEdit:()=>se181XREnter("edit"),enterPlay:()=>se181XREnter("play")
});
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>setTimeout(se609Install,0),{once:true});else setTimeout(se609Install,0);
window.addEventListener("load",se609Install,{once:true});
/* SE609_VR_SESSION_MODE_END */
