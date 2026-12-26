// A fixed elevated Lanternreach play camera. Pure framing math, no authored scene mutation.
// Keep the legacy horizontal direction (.77:1) to preserve screen-relative movement.
// Portrait view backs up only enough to preserve readable path width. XR is handled separately.
const EF_LANTERNREACH_CAMERA = Object.freeze({ fov: 42, aimHeight: .9, forward: 8.15, rise: 11.95, azimuthRatio: .77, portraitAspect: .58, maxPortraitFit: 1.65 });
function efLanternreachCameraFrame(aspect, zoom=1) {
 const cfg=EF_LANTERNREACH_CAMERA;
 const a=Number.isFinite(aspect)&&aspect>0?aspect:1;
 const z=Number.isFinite(zoom)&&zoom>0?zoom:1;
 const fit=Math.min(cfg.maxPortraitFit,Math.max(1,cfg.portraitAspect/a));
 const scale=fit*z;
 return {fov:cfg.fov,aimHeight:cfg.aimHeight,x:cfg.forward*cfg.azimuthRatio*scale,y:cfg.aimHeight+cfg.rise*scale,z:cfg.forward*scale,portraitFit:fit};
}
// Read-only framing receipt, available only while a non-XR Lanternreach Play session is active.
window.SWYRL_ENGINE_LANTERNREACH_CAMERA=Object.freeze({status:()=>{
 const s=ef194.session;
 if(!s?.lanternreach||renderer.xr?.isPresenting)return {active:false};
 const p=ef194HeroPosition(s),cfg=EF_LANTERNREACH_CAMERA;
 const projected=y=>new THREE.Vector3(p.x,p.y+y,p.z).project(perspectiveCamera).toArray();
 const root=projected(0),head=projected(1.8),center=projected(cfg.aimHeight);
 const rect=renderer.domElement.getBoundingClientRect();
 return {active:true,fov:perspectiveCamera.fov,aspect:perspectiveCamera.aspect,position:perspectiveCamera.position.toArray(),hero:p.toArray(),
  centerNDC:center,referenceBodySpan:(head[1]-root[1])/2,referenceBodyHeight:1.8,viewport:[rect.width,rect.height],
  distance:perspectiveCamera.position.distanceTo(new THREE.Vector3(p.x,p.y+cfg.aimHeight,p.z)),zoom:s.cameraDistance};
}});
