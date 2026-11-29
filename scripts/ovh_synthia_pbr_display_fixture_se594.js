/* SWRLZ_SE594_PBR_QA_ONLY: remove before any production release. */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const se594Wait=ms=>new Promise(r=>setTimeout(r,ms));
 const se594Require=(v,m)=>{if(!v)throw Error("SE594 native PBR: "+m)};
 async function se594Until(fn,message){for(let i=0;i<100;i++){if(fn())return;await se594Wait(80)}throw Error(message)}
 function se594Shot(){
  se594Require(renderer2?.isWebGLRenderer&&camera2&&world,"native renderer not available");
  renderer2.render(world,camera2);
  const c=renderer2.domElement;
  se594Require(c.width>100&&c.height>100,"native render dimensions");
  const copy=document.createElement("canvas");copy.width=c.width;copy.height=c.height;const ctx=copy.getContext("2d",{willReadFrequently:true});ctx.drawImage(c,0,0);
  const d=ctx.getImageData(0,0,copy.width,copy.height).data;
  let gold=0;for(let i=0;i<d.length;i+=4){const r=d[i],g=d[i+1],b=d[i+2];if(r>85&&g>55&&r>g*1.12&&g>b*1.35)gold++}
  return {image:copy.toDataURL("image/png"),gold};
 }
 async function se594RunQA(){
  await se594Until(()=>{const {mesh}=se594Selected();return mesh?.material?.map?.image?.width===4096||mesh?.userData?.se455OriginalMaterial?.map?.image?.width===4096},"Native starter texture missing");
  const view=window.SWYRL_ENGINE_MODEL_VIEW;
  const startup=se594Selected();
  se594Require(view?.inspect?.().mode==="shaded"&&startup.mesh?.material?.map?.image?.width===4096&&startup.mesh.material.map.image.height===4096&&atelierViewFlagsFor(startup.part).colors&&atelierViewFlagsFor(startup.part).textures,"starter did not open in textured Material view");
  await se594Wait(150);
  const {part}=se594Selected(),before=JSON.stringify(part.topologyMesh),paint=part.uvPaintPNG;
  se594RefreshButton();let button=document.getElementById("se594SynthiaPBR");
  se594Require(button&&!button.hidden&&!button.disabled,"native PBR control unavailable");
  const baseBefore=se594Inspect();se594Require(!baseBefore.active&&baseBefore.originalIntact,"original editable material unavailable");
  const badge=document.getElementById('se455ViewButton');se594Require(badge?.textContent.includes('Material'),'Material badge stale');
  const bounds=se561ProjectedBounds(),safe=bounds&&se561SafeRect(bounds.cv);
  se594Require(bounds&&safe&&bounds.right-bounds.left>=64&&bounds.bottom-bounds.top>=64&&bounds.left>=safe.left-3&&bounds.right<=safe.right+3&&bounds.top>=safe.top-3&&bounds.bottom<=safe.bottom+3,'starter outside usable viewport');
  const matte=se594Shot();se594Require(matte.gold>=80,'starter has no visible gold pigment');
  button.click();
  await se594Until(()=>!se594Inspect().busy,"PBR load timeout");
  const on=se594Inspect();
  se594Require(on.enabled&&on.active&&on.displayClone&&on.originalIntact&&on.uvMatches&&on.mapDimensions.every(x=>x===2048),"native display clone did not load: "+JSON.stringify(on));
  const pbr=se594Shot();
  se594Require(matte.image!==pbr.image,"native renderer output unchanged");
  se594Require(pbr.gold>=matte.gold*.50,'PBR lost authored gold pigment: '+pbr.gold+'/'+matte.gold);
  se594Require(view.setMode("clay"),"cannot switch to clay");
  await se594Wait(100);se594Require(!se594Inspect().active&&se594Inspect().originalIntact,"PBR leaked into clay");
  se594Require(view.setMode("shaded"),"cannot restore material view");
  await se594Until(()=>se594Inspect().active,"PBR not restored after native view rebuild");
  const tex=$m("ViewportTextures");
  se594Require(tex?.checked,"native texture toggle missing");
  tex.click();await se594Wait(120);
  se594Require(!se594Inspect().active&&se594Inspect().originalIntact,"PBR leaked into textures-off display");
  if(!tex.checked)tex.click();
  await se594Until(()=>se594Inspect().active,"PBR not restored after textures enabled");
  const cur=se594Selected(),altered={...cur.part,topologyMesh:{...cur.part.topologyMesh,uvs:cur.part.topologyMesh.uvs.slice()}};
  altered.topologyMesh.uvs[0]+=.001;
  se594Require(!se594Matches(altered,cur.mesh,paint),"changed UVs incorrectly accepted");
  se594Require(!se594Matches({...cur.part,uvPaintPNG:paint+"a"},cur.mesh,paint),"changed paint incorrectly accepted");
  button=document.getElementById("se594SynthiaPBR");button.click();
  await se594Until(()=>!se594Inspect().enabled&&!se594Inspect().active,"preview failed to disable");
  const after=se594Selected(),off=se594Inspect();
  se594Require(off.originalIntact&&after.part.uvPaintPNG===paint&&JSON.stringify(after.part.topologyMesh)===before,"editable source mutated");
  return {receipt:{ok:true,startupMaterial:true,startupFramed:true,materialBadge:true,matteGoldPixels:matte.gold,pbrGoldPixels:pbr.gold,originalIntact:true,displayClone:true,mapDimensions:on.mapDimensions,uvMatches:true,clayRespected:true,texturesOffRespected:true,viewRebuildRestored:true,changedUVRejected:true,changedPaintRejected:true,sourceUnchanged:true,nativeRenderChanged:true,controlId:"se594SynthiaPBR"},matte:matte.image,pbr:pbr.image};
 }
 window.SWYRL_ENGINE_SYNTHIA_PBR_QA=Object.freeze({run:se594RunQA});
}
