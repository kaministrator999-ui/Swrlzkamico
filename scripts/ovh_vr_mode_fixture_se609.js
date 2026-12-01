/* SE609_QA_ONLY: synthetic reference-space/controller integration; never packaged in production. */
function se609Fixture(avatar){
 const req=(v,m)=>{if(!v)throw Error("SE609 VR QA: "+m)};
 const near=(a,b,t=1e-5)=>Math.abs(a-b)<t;
 const unit=new THREE.Vector3(1,1,1);
 const mat=(p,q=new THREE.Quaternion())=>new THREE.Matrix4().compose(p,q,unit);
 class Transform{constructor(p={},q={}){this.position={x:p.x||0,y:p.y||0,z:p.z||0};this.orientation={x:q.x||0,y:q.y||0,z:q.z||0,w:q.w??1}}}
 class Ref{
  constructor(m=new THREE.Matrix4()){this.m=m}
  getOffsetReferenceSpace(t){const p=t.position,q=t.orientation;return new Ref(this.m.clone().multiply(mat(new THREE.Vector3(p.x,p.y,p.z),new THREE.Quaternion(q.x,q.y,q.z,q.w))))}
 }
 const left={handedness:"left",gripSpace:{},gamepad:{axes:[0,0,0,0],buttons:[{pressed:false},{value:.5}]}};
 const right={handedness:"right",gripSpace:{},gamepad:{axes:[0,0,0,0],buttons:[{pressed:false},{value:.6}]}};
 const inputs=[left,right],head=mat(new THREE.Vector3(.31,1.65,-.27),new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),Math.PI));
 const poses=new Map([[left.gripSpace,mat(new THREE.Vector3(.92,1.32,-.06),new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),-Math.PI/2))],[right.gripSpace,mat(new THREE.Vector3(-.30,1.32,-.06),new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),Math.PI/2))]]);
 const toPose=(m,r)=>({transform:{matrix:r.m.clone().invert().multiply(m).toArray()}});
 const frame={getViewerPose:r=>toPose(head,r),getPose:(sp,r)=>poses.has(sp)?toPose(poses.get(sp),r):null};
 let ref=new Ref(),oldRef=renderer.xr.getReferenceSpace,oldSet=renderer.xr.setReferenceSpace,oldPresent=renderer.xr.isPresenting,oldSession=se181XR.session;
 const priorTransform=window.XRRigidTransform,hadOwn=Object.hasOwn(window,"XRRigidTransform");
 const oldPosture=se609VR.posture,oldTurn=se609VR.turn,oldController=se181XR.controllers;
 const marker={visible:true},ray=new THREE.Group();ray.visible=true;
 const controller=new THREE.Group();controller.position.set(0,1.4,0);
 const trace=[];
 function mark(name,actual){trace.push({name,actual})}
 try{
  renderer.xr.getReferenceSpace=()=>ref;renderer.xr.setReferenceSpace=v=>{ref=v};
  renderer.xr.isPresenting=true;se181XR.session={inputSources:inputs};
  window.XRRigidTransform=Transform;
  se181XR.controllers=[{index:0,controller,ray,input:left,se192:{beam:marker,dot:{visible:true}}}];
  se609VR.mode="edit";se609VR.posture="standing";se609VR.turn="snap";
  req(se607XRFrame(frame,.016)===false,"edit entered game avatar path");
  const before=se181XR.selectedCount;
  se609VR.mode="play";req(se607XRFrame(frame,.016),"play not routed to native avatar");
  req(avatar.inspect().calibrated&&avatar.inspect().mode==="embodied","play did not calibrate");
  req(ray.visible===false&&marker.visible===false,"editor rays remain visible in play");
  req(!transform.getHelper().visible,"transform gizmo remains visible in play");
  se192Select(se181XR.controllers[0]);req(se181XR.selectedCount===before,"play trigger selected editor actor");
  const firstYaw=avatar.root.rotation.y,firstHead=frame.getViewerPose(ref).transform.matrix.slice(12,15);
  right.gamepad.axes[2]=1;se607XRFrame(frame,.016);
  req(near(avatar.root.rotation.y-firstYaw,-Math.PI/6),"snap did not turn avatar root");
  req(frame.getViewerPose(ref).transform.matrix.slice(12,15).every((v,i)=>near(v,firstHead[i])),"snap shifted tracked head pivot");
  mark("right-stick snap radians",avatar.root.rotation.y-firstYaw);
  const snapYaw=avatar.root.rotation.y;se607XRFrame(frame,.016);
  req(near(avatar.root.rotation.y,snapYaw),"held stick repeated snap");
  right.gamepad.axes[2]=0;se607XRFrame(frame,.016);right.gamepad.axes[2]=-1;se607XRFrame(frame,.016);
  req(near(avatar.root.rotation.y,firstYaw),"left stick turn did not restore yaw");
  se609VR.turn="smooth";right.gamepad.axes[2]=1;se607XRFrame(frame,.05);
  req(near(avatar.root.rotation.y-firstYaw,-4.5*Math.PI/180),"smooth turn has wrong dt/yaw");
  mark("smooth radians",avatar.root.rotation.y-firstYaw);
  right.gamepad.axes[2]=0;left.gamepad.axes[3]=-1;
  const h0=new THREE.Vector3().fromArray(frame.getViewerPose(ref).transform.matrix,12);
  se607XRFrame(frame,.05);
  const h1=new THREE.Vector3().fromArray(frame.getViewerPose(ref).transform.matrix,12);
  req(near(h0.distanceTo(h1),.13,1e-4),"left-stick movement not coherent after turning");
  mark("translation meters",h0.distanceTo(h1));
  const wrist=avatar.bones.hand_neg.userData.se609Wrist;
  req(wrist&&Number.isFinite(wrist.swingDegrees),"wrist limit diagnostics missing");
  const reach=avatar.inspect().reach;
  req(Object.values(reach).length===2&&Object.values(reach).every(v=>Number.isFinite(v.reachableError)&&v.reachableError<.001),"IK wrist endpoint moved by twist");
  mark("max reachable error",Math.max(...Object.values(reach).map(v=>v.reachableError)));
  const seat=mat(new THREE.Vector3(.2,1.05,.4));
  const seated=se609PostureOffset(seat.toArray(),"seated"),rs=new Ref().getOffsetReferenceSpace(new Transform(seated.position,seated.orientation));
  req(near(rs.m.clone().invert().multiply(seat).elements[13],1.65),"seated height incorrect");
  const recl=mat(new THREE.Vector3(.2,.8,.4),new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1,0,0),Math.PI*.48));
  const off=se609PostureOffset(recl.toArray(),"reclined"),rr=new Ref().getOffsetReferenceSpace(new Transform(off.position,off.orientation));
  const m=rr.m.clone().invert().multiply(recl),p=new THREE.Vector3(),q=new THREE.Quaternion(),s=new THREE.Vector3();m.decompose(p,q,s);
  req(near(p.y,1.65)&&Math.abs(new THREE.Vector3(0,0,-1).applyQuaternion(q).y)<1e-5,"reclined neutral pose not level");
  mark("posture eye height",p.y);
  se607LeaveSession();se609Reset();
  req(ray.visible&&marker.visible&&se609VR.mode==="edit","editor visibility not restored");
  return {ok:true,editPlayExclusive:true,selectionBlocked:true,rayHidden:true,snap:true,smooth:true,pivot:true,move:true,wrist:true,posture:true,trace,physicalHeadsetVerified:false};
 }finally{
  se607LeaveSession();se609Reset();se609VR.posture=oldPosture;se609VR.turn=oldTurn;
  renderer.xr.getReferenceSpace=oldRef;renderer.xr.setReferenceSpace=oldSet;renderer.xr.isPresenting=oldPresent;se181XR.session=oldSession;se181XR.controllers=oldController;
  if(hadOwn)window.XRRigidTransform=priorTransform;else delete window.XRRigidTransform;
 }
}
/* SE609_QA_ONLY_END */
