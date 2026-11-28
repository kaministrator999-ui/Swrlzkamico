
/* SE565_TEXTURED_STARTER_DISPLAY: normal native material readiness and framing. */
let se565MaterialReceipt=null;
async function se565ShowStarterMaterial(){
 se565MaterialReceipt=null;
 const part=partById('clean-topology-humanoid-base');
 if(!part?.uvPaintPNG)return false;
 const source=part.uvPaintPNG;
 atelierViewColors=true;atelierViewTextures=true;atelierViewMaterialOverrides.clear();
 if(!window.SWYRL_ENGINE_VIEW_READABILITY_455?.choose?.('shaded'))return false;
 const frames=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 await frames();
 window.SWYRL_ENGINE_MODEL_ATELIER?.view?.('front');
 await frames();
 const framed=se561FrameReference();
 let mesh=null,map=null;
 for(let n=0;n<100;n++){
  mesh=modelRoot?.children.find(o=>o.isMesh&&o.userData.atelierId===part.id);
  map=mesh?.material?.map;
  if(map?.image?.width>0&&map?.image?.height>0&&map.image.complete!==false)break;
  await new Promise(r=>setTimeout(r,80));
 }
 const flags=atelierViewFlagsFor(part),mode=atelierViewModeFor(part);
 if(!map?.image?.width||!map?.image?.height||mode!=='shaded'||!flags.textures||!flags.colors)return false;
 if(part.uvPaintSourceW&&map.image.width!==part.uvPaintSourceW)return false;
 if(part.uvPaintSourceH&&map.image.height!==part.uvPaintSourceH)return false;
 if(map.image.src&&map.image.src!==source)return false;
 if(mesh.material.vertexColors||mesh.material.wireframe||!mesh.visible)return false;
 renderPreview();await frames();
 const actual=se561ProjectedBounds(),safe=actual?se561SafeRect(actual.cv):null;
 const clearance=actual&&safe?Math.min(actual.left-safe.left,safe.right-actual.right,actual.top-safe.top,safe.bottom-actual.bottom):null;
 se565MaterialReceipt={ok:true,mode,width:map.image.width,height:map.image.height,textureVisible:true,framed:!!framed,clearancePx:clearance};
 return true;
}
window.SWYRL_ENGINE_TEXTURED_STARTER_DISPLAY=Object.freeze({show:se565ShowStarterMaterial,inspect:()=>se565MaterialReceipt});
const se565NumberingInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>({...se565NumberingInspect(),starterMaterial:se565MaterialReceipt})});
/* SE565_TEXTURED_STARTER_DISPLAY_END */
