/* SE607_GAME_AVATAR: native Game Engine avatar, independent of Model Atelier state. */
const SE607_GAME_ID="synthia-vr-lab",SE607_SCENE_PATH="scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json";
function se607Core(){const c=window.SWYRL_ENGINE_AVATAR_AUTHORITY;if(!c?.create||!c.solveArm||!c.maskPose)throw Error("Native avatar authority is unavailable");return c}
function se607ReadFrame(frame,reference,worldMatrix,inputs,gripBasis){
 const result={head:null,arms:{}};
 function convert(m){
  if(!m||m.length!==16||!Array.from(m).every(Number.isFinite))return null;
  const p=new THREE.Vector3(),q=new THREE.Quaternion(),scale=new THREE.Vector3();
  new THREE.Matrix4().multiplyMatrices(worldMatrix,new THREE.Matrix4().fromArray(m)).decompose(p,q,scale);
  return {position:p,quaternion:q};
 }
 try{result.head=convert(frame?.getViewerPose?.(reference)?.transform?.matrix)}catch(_){}
 for(const input of inputs||[]){
  const side=input?.handedness==="left"?"pos":input?.handedness==="right"?"neg":null;if(!side||!input.gripSpace)continue;
  try{
   const target=convert(frame.getPose(input.gripSpace,reference)?.transform?.matrix);
   if(target)result.arms[side]={position:target.position.toArray(),quaternion:target.quaternion.multiply(gripBasis[side]).toArray(),grip:THREE.MathUtils.clamp(Number(input.gamepad?.buttons?.[1]?.value)||0,0,1)};
  }catch(_){}
 }
 return result;
}
function se607CameraHandoff(xr,worldMatrix,forward,headVisibility,makeTransform=position=>new XRRigidTransform(position)){
 let previous=null,external=null,view="standard";
 function request(next){
  if(!["standard","embodied","spectator"].includes(next))return false;
  if(next===view)return true;
  const ref=xr.getReferenceSpace?.();if(!ref)return false;
  try{
   if(next==="spectator"){
    if(previous||!ref.getOffsetReferenceSpace)return false;
    const dir=forward().clone();dir.y=0;if(dir.lengthSq()<1e-8)return false;dir.normalize();
    const delta=dir.multiplyScalar(-2.35).add(new THREE.Vector3(0,.22,0));
    const inv=worldMatrix().clone().invert(),origin=new THREE.Vector3().applyMatrix4(inv);
    const local=delta.applyMatrix4(inv).sub(origin);
    const shifted=ref.getOffsetReferenceSpace(makeTransform({x:-local.x,y:-local.y,z:-local.z}));
    xr.setReferenceSpace(shifted);if(xr.getReferenceSpace()!==shifted){xr.setReferenceSpace(ref);return false}
    previous=ref;external=shifted;
   }else if(previous){
    // Only restore a reference space owned by this handoff; do not overwrite another XR subsystem.
    if(ref!==external)return false;
    xr.setReferenceSpace(previous);if(xr.getReferenceSpace()!==previous)return false;
    previous=external=null;
   }
   view=next;headVisibility(next!=="embodied");return true;
  }catch(_){return false}
 }
 return Object.freeze({request,inspect:()=>({view,offsetActive:!!previous}),dispose:()=>request("standard")});
}
async function se607BuildAvatar(doc){
 const a=doc?.project?.modelAtelier,rig=a?.rigging,part=a?.parts?.find(p=>p.id===rig?.targetPartId),t=part?.topologyMesh,skin=part?.skinning;
 if(!rig||rig.algorithm!=="linear-blend-4"||!Array.isArray(rig.bones)||!t||skin?.schema!=="swyrl-explicit-skin-v1")throw Error("Native weighted avatar required");
 const count=t.positions.length/3;if(!Number.isInteger(count)||count<100||t.uvs.length!==count*2||skin.indices.length!==count*4||skin.weights.length!==count*4)throw Error("Invalid avatar buffers");
 if(!part.uvPaintPNG?.startsWith("data:image/png;base64,")||part.position.some(v=>v!==0)||part.rotation.some(v=>v!==0)||part.scale.some(v=>v!==1))throw Error("Avatar source must have neutral bind transform and embedded paint");
 const ids=new Set(),bones={};
 for(const b of rig.bones){if(ids.has(b.id)||b.parent&&!ids.has(b.parent)||!Array.isArray(b.rest)||b.rest.length!==3||!b.rest.every(Number.isFinite))throw Error("Invalid bone hierarchy");ids.add(b.id)}
 for(const key of ["head","upper_arm_pos","upper_arm_neg","forearm_pos","forearm_neg","hand_pos","hand_neg","thigh_pos","thigh_neg"])if(!ids.has(key))throw Error("Missing humanoid joint "+key);
 for(const id of ["idle","walk","run","dance","death"])if(!rig.clips?.[id]?.timeline?.length)throw Error("Missing clip "+id);
 const geometry=se279PartGeometry(part),pos=geometry.getAttribute("position");
 if(pos.count!==count)throw Error("Native geometry count changed");
 // Weld normals across coincident UV seam copies without modifying source positions or UVs.
 const sums=new Map(),keys=Array.from({length:count},(_,i)=>[pos.getX(i),pos.getY(i),pos.getZ(i)].join(","));
 const v0=new THREE.Vector3(),v1=new THREE.Vector3(),v2=new THREE.Vector3();
 for(let k=0;k<t.indices.length;k+=3){const q=t.indices.slice(k,k+3);if(q.some(i=>!Number.isInteger(i)||i<0||i>=count))throw Error("Invalid avatar face");v0.fromBufferAttribute(pos,q[0]);v1.fromBufferAttribute(pos,q[1]).sub(v0);v2.fromBufferAttribute(pos,q[2]).sub(v0);v1.cross(v2);for(const i of q){if(!sums.has(keys[i]))sums.set(keys[i],new THREE.Vector3());sums.get(keys[i]).add(v1)}}
 const normals=geometry.getAttribute("normal");for(let i=0;i<count;i++){const n=sums.get(keys[i]).clone().normalize();normals.setXYZ(i,n.x,n.y,n.z)}
 normals.needsUpdate=true;
 for(let i=0;i<count;i++){let total=0;for(let j=0;j<4;j++){const b=skin.indices[i*4+j],w=skin.weights[i*4+j];if(!Number.isInteger(b)||b<0||b>=rig.bones.length||!Number.isFinite(w)||w<0)throw Error("Invalid explicit weights");total+=w}if(Math.abs(total-1)>1e-5)throw Error("Non-normalized explicit weights")}
 geometry.setAttribute("skinIndex",new THREE.Uint16BufferAttribute(skin.indices,4));geometry.setAttribute("skinWeight",new THREE.Float32BufferAttribute(skin.weights,4));
 // Separate material groups only; keep original vertex/triangle/UV buffers intact.
 geometry.clearGroups();let groupStart=0,last=-1;
 for(let i=0;i<t.indices.length;i+=3){const material=t.indices.slice(i,i+3).every(j=>t.positions[j*3+1]>4.10)?1:0;if(material!==last){if(i>groupStart)geometry.addGroup(groupStart,i-groupStart,last);groupStart=i;last=material}}
 geometry.addGroup(groupStart,t.indices.length-groupStart,last);
 let texture;
 try{texture=await new THREE.TextureLoader().loadAsync(part.uvPaintPNG)}catch(e){geometry.dispose();throw e}
 texture.colorSpace=THREE.SRGBColorSpace;texture.anisotropy=4;
 const body=new THREE.MeshStandardMaterial({color:0xffffff,map:texture,roughness:.72,metalness:.05,side:THREE.FrontSide}),headMat=body.clone(),root=new THREE.Group();root.name="Synthia · native gameplay avatar";
 for(const spec of rig.bones){const b=new THREE.Bone(),parent=spec.parent?rig.bones.find(x=>x.id===spec.parent):null;const origin=parent?.rest||[0,0,0];b.name=spec.id;b.position.set(...spec.rest.map((v,i)=>v-origin[i]));bones[spec.id]=b;(parent?bones[parent.id]:root).add(b)}
 // Populate bind-pose world matrices before Skeleton computes inverse binds.
 root.updateMatrixWorld(true);
 const skeleton=new THREE.Skeleton(rig.bones.map(x=>bones[x.id])),mesh=new THREE.SkinnedMesh(geometry,[body,headMat]);
 root.add(mesh);root.updateMatrixWorld(true);mesh.bind(skeleton);mesh.normalizeSkinWeights();mesh.frustumCulled=false;
 // Identity/rest must reproduce every authored vertex before any scale or pose.
 // This catches incorrect inverse binds even when individual joint tests pass.
 skeleton.update();
 const restVertex=new THREE.Vector3(),boundVertex=new THREE.Vector3();
 let maxRestError=0;
 for(let i=0;i<count;i++){
  restVertex.fromBufferAttribute(pos,i);
  boundVertex.copy(restVertex);mesh.applyBoneTransform(i,boundVertex);
  maxRestError=Math.max(maxRestError,restVertex.distanceTo(boundVertex));
 }
 if(!Number.isFinite(maxRestError)||maxRestError>1e-5){
  skeleton.dispose();geometry.dispose();body.dispose();headMat.dispose();texture.dispose();
  throw Error("Avatar inverse bind rest error "+maxRestError);
 }
 const headBasis=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),Math.PI);
 const gripBasis={pos:new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),Math.PI/2),neg:new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),-Math.PI/2)};
 const eyeLocal=new THREE.Vector3(0,4.49,.16);root.scale.setScalar(1.65/eyeLocal.y);root.updateMatrixWorld(true);
 let authority=null,calibrated=false,walkTime=0,lastClip="idle",lastHead=null,headVisible=true;
 const setHeadVisible=visible=>{headVisible=visible;headMat.visible=visible};
 function pose(values,tracking=null,masked=false){
  const p=masked?se607Core().maskPose(rig,values):values;
  for(const spec of rig.bones){let v=p?.[spec.id]||[0,0,0];const m=/^(shoulder_shell|knee_shell)_(pos|neg)$/.exec(spec.id);if(m){const source=(m[1]==="shoulder_shell"?"upper_arm_":"shin_")+m[2];v=v.map((x,i)=>x+(p?.[source]?.[i]||0)*.5)}bones[spec.id].rotation.set(...v)}
  root.updateMatrixWorld(true);
  if(tracking?.head){const h=bones.head;h.quaternion.copy(h.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(new THREE.Quaternion(...tracking.head)));h.updateWorldMatrix(true,true)}
  for(const side of ["pos","neg"])if(tracking?.arms?.[side])se607Core().solveArm(bones,side,tracking.arms[side]);
  root.updateMatrixWorld(true);skeleton.update();
 }
 function clipPose(c,time){return se220RigInterpolate({...c,bones:rig.bones,pose:{}},time)}
 function locomotion(dt,speed){
  const id=speed>2.0?"run":speed>.10?"walk":"idle",c=rig.clips[id];
  if(id!==lastClip){walkTime=0;lastClip=id}
  walkTime=(walkTime+dt)%c.duration;return clipPose(c,walkTime);
 }
 function enter(camera){if(authority)return false;authority=se607Core().create(camera);if(!authority.enter()){authority=null;return false}calibrated=false;return true}
 function sample(raw,now){
  if(!authority)return false;
  const mode=authority.inspect().mode;const h=raw?.head;
  if(h&&mode==="embodied"){
   if(!calibrated){
    // Local-floor avatar height calibration; preserve the user's actual gaze.
    root.scale.setScalar(THREE.MathUtils.clamp(h.position.y/eyeLocal.y,.26,.48));
    const f=new THREE.Vector3(0,0,-1).applyQuaternion(h.quaternion);f.y=0;
    if(f.lengthSq()>1e-8)root.rotation.y=Math.atan2(f.x,f.z);
    calibrated=true;
   }
   const offset=eyeLocal.clone().multiplyScalar(root.scale.x).applyQuaternion(root.quaternion);
   root.position.copy(h.position).sub(offset);root.position.y=Math.max(0,root.position.y);
   lastHead=h.quaternion.clone();root.updateMatrixWorld(true);
  }
  return authority.track({head:h?h.quaternion.clone().multiply(headBasis).toArray():null,arms:raw?.arms||{}},now);
 }
 function tick(dt,now,speed=0){
  if(!authority){pose(locomotion(dt,speed));return}
  authority.tick(dt,now);const s=authority.inspect();
  if(s.mode==="emote"||s.mode==="death")pose(clipPose(s.clip,s.elapsed));
  else if(s.mode==="embodied")pose(locomotion(dt,speed),s.tracking,true);
  else pose(locomotion(dt,speed));
 }
 function action(id){if(!authority)return false;return id==="dance"?authority.emote(rig.clips.dance):id==="cancel"?authority.cancel():id==="death"?authority.death(rig.clips.death):id==="respawn"?authority.respawn():false}
 function exit(){if(authority){authority.dispose();authority=null}calibrated=false;setHeadVisible(true)}
 function dispose(){exit();root.removeFromParent();skeleton.dispose();geometry.dispose();body.dispose();headMat.dispose();texture.dispose()}
 return Object.freeze({root,mesh,bones,skeleton,rig,enter,sample,tick,action,exit,dispose,setHeadVisible,gripBasis,inspect:()=>({mode:authority?.inspect().mode||"standard",camera:authority?.inspect().camera||"standard",calibrated,headVisible,trackedHead:!!authority?.inspect().tracking?.head,trackedArms:Object.keys(authority?.inspect().tracking?.arms||{}),locomotion:lastClip,bones:rig.bones.length,vertices:count,maxRestError}),forward:()=>lastHead?new THREE.Vector3(0,0,-1).applyQuaternion(lastHead):new THREE.Vector3(0,0,1).applyQuaternion(root.quaternion)});
}
var se607Game;
function se607State(){return se607Game||(se607Game={avatar:null,loading:null,generation:0,session:null,camera:null,held:new Set,error:""})}
function se607IsProject(){return currentProject?.kind==="synthia-vr-lab"}
async function se607LoadDocument(){const r=await fetch(SE607_SCENE_PATH,{cache:"no-cache",credentials:"same-origin"});if(!r.ok)throw Error("Synthia asset HTTP "+r.status);return r.json()}
function se607LeaveSession(){const s=se607State();s.camera?.dispose();s.avatar?.exit();s.session=null;s.camera=null;s.held.clear()}
function se607Cleanup(){const s=se607State();s.generation++;se607LeaveSession();s.avatar?.dispose();s.avatar=null;s.loading=null;s.error=""}
async function se607Create(){
 // Fetch and validate before replacing an existing project.
 const avatar=await se607BuildAvatar(await se607LoadDocument());
 try{if(window.SWYRL_ENGINE_WORKSPACES?.active()==="modeler"&&!window.SWYRL_ENGINE_WORKSPACES.change("game"))throw Error("Game workspace unavailable");clearAll();applyProjectMeta({name:"Synthia · VR Embodiment Lab",template:SE607_GAME_ID,kind:SE607_GAME_ID,environment:"starter",avatar:{schema:"swyrl-native-avatar-v1",source:SE607_SCENE_PATH}});setProjectBackground("#111827");rebuildTerrain();makeGroundActor();finishTemplate("hero");const s=se607State();s.avatar=avatar;scene.add(avatar.root);if(!renderer.xr.isPresenting){orbit.target.set(0,.9,0);camera.position.set(2.3,1.65,3.2);orbit.update()}initializeHistory("Created Synthia VR embodiment lab");markSaved();document.getElementById("projectHub")?.classList.remove("show");toast("Synthia ready. Enter VR: A dance, B cancel, X shutdown, Y respawn.");return true}catch(e){avatar.dispose();throw e}
}
function se607Ensure(){
 const s=se607State();if(s.avatar||s.loading||s.error||!se607IsProject())return;
 const generation=s.generation;
 s.loading=se607LoadDocument().then(se607BuildAvatar).then(avatar=>{if(!se607IsProject()||generation!==s.generation){avatar.dispose();return}if(s.avatar){avatar.dispose();return}s.avatar=avatar;scene.add(avatar.root)}).catch(e=>{if(generation===s.generation)s.error=String(e?.message||e)}).finally(()=>{if(generation===s.generation)s.loading=null});
}
function se607WorldMatrix(){const parent=perspectiveCamera.parent;if(parent){parent.updateWorldMatrix(true,false);return parent.matrixWorld.clone()}return new THREE.Matrix4()}
function se607Buttons(s,inputs){
 for(const input of inputs){
  const side=input.handedness;if(side!=="left"&&side!=="right")continue;
  for(const index of [4,5]){const key=side+":"+index,pressed=!!input.gamepad?.buttons?.[index]?.pressed,held=s.held.has(key);if(pressed&&!held){s.held.add(key);s.avatar.action(side==="right"?(index===4?"dance":"cancel"):(index===4?"death":"respawn"))}else if(!pressed)s.held.delete(key)}
 }
}
function se607XRFrame(frame,dt){
 if(!se607IsProject()||!se181XR.session||!renderer.xr.isPresenting)return false;
 se607Ensure();const s=se607State(),avatar=s.avatar;if(!avatar||!frame)return true;
 const ref=renderer.xr.getReferenceSpace();if(!ref)return true;
 if(s.session!==se181XR.session){
  se607LeaveSession();s.camera=se607CameraHandoff(renderer.xr,se607WorldMatrix,avatar.forward,avatar.setHeadVisible);
  if(!avatar.enter(s.camera.request)){s.error="XR camera authority unavailable";return true}
  s.session=se181XR.session;
 }
 const inputs=Array.from(s.session.inputSources||[]),now=performance.now()/1000;
 let sample=se607ReadFrame(frame,ref,se607WorldMatrix(),inputs,avatar.gripBasis),speed=0;
 if(avatar.inspect().mode==="embodied"&&sample.head){
  const input=se192Stick(se192InputRecord("left"));const magnitude=Math.min(1,Math.hypot(input.x,input.y));
  if(magnitude>.05){
   const f=new THREE.Vector3(0,0,-1).applyQuaternion(sample.head.quaternion);f.y=0;if(f.lengthSq()>1e-8){f.normalize();const right=new THREE.Vector3().crossVectors(f,new THREE.Vector3(0,1,0));speed=magnitude*2.6;const move=f.multiplyScalar(-input.y).addScaledVector(right,input.x).multiplyScalar(2.6*dt);se192MoveBy(move.x,0,move.z);sample=se607ReadFrame(frame,renderer.xr.getReferenceSpace(),se607WorldMatrix(),inputs,avatar.gripBasis)}
  }
 }
 avatar.sample(sample,now);se607Buttons(s,inputs);avatar.tick(dt,now,speed);
 // Keep native XR exit ray available; do not run editor grab/locomotion handlers in this gameplay lab.
 se192PanelsVisible(false);return true;
}
function se607DesktopFrame(dt){
 if(!se607IsProject()){if(se607Game?.avatar||se607Game?.loading)se607Cleanup();return}
 se607Ensure();const s=se607State();if(s.session)se607LeaveSession();s.avatar?.tick(dt,performance.now()/1000,0)
}
function se607InstallCard(){
 const list=document.getElementById("se236StarterGames")||document.querySelector("#se170-pane-starter .project-grid"),original=document.querySelector('button[data-project-template="blank-vr-hands"]');
 if(!list||!original||list.querySelector('[data-project-template="'+SE607_GAME_ID+'"]'))return false;
 const button=original.cloneNode(false);button.type="button";button.dataset.projectTemplate=SE607_GAME_ID;button.removeAttribute("id");button.innerHTML='<span class="template-tag">Starter game · VR</span><strong>Synthia · Embodiment Lab</strong><span>Full-body avatar, headset/controller tracking, dance and shutdown camera transitions.</span>';
 button.onclick=()=>void se183OpenStarter(SE607_GAME_ID);list.append(button);se128StarterValues.add(SE607_GAME_ID);return true
}
const se607PriorTemplate=createProjectFromTemplate;createProjectFromTemplate=function(id,force=false){
 if(id!==SE607_GAME_ID)return se607PriorTemplate(id,force);
 if(dirty&&!force&&!confirm("Create Synthia VR Embodiment Lab and discard unsaved changes?"))return false;
 return se607Create()
};
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>setTimeout(se607InstallCard,0),{once:true});else setTimeout(se607InstallCard,0);
window.SWYRL_ENGINE_SYNTHIA_GAME=Object.freeze({open:se607Create,buildAvatar:se607BuildAvatar,readFrame:se607ReadFrame,cameraHandoff:se607CameraHandoff,installCard:se607InstallCard,inspect:()=>{const s=se607State();return {active:se607IsProject(),loading:!!s.loading,error:s.error,avatar:s.avatar?.inspect()||null,headsetSession:!!s.session,camera:s.camera?.inspect()||null}}});
/* SE607_GAME_AVATAR_END */
