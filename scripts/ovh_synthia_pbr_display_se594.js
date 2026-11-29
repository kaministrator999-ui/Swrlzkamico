/* SE594_SYNTHIA_PBR_DISPLAY: optional native viewport appearance, never saved material. */
var se594State;
function se594GetState(){
 if(!se594State)se594State={enabled:false,busy:false,paint:null,resources:null,button:null,epoch:0,error:"",applied:0};
 return se594State;
}
const se594Spec=__SE594_SPEC__;
function se594Decode(s,C){const a=Uint8Array.from(atob(s),c=>c.charCodeAt(0));return new C(a.buffer)}
const se594UV=se594Decode(se594Spec.uv,Float32Array),se594Index=se594Decode(se594Spec.indices,Uint32Array);
function se594Matches(part,mesh,paint){
 if(!part||part.id!=="clean-topology-humanoid-base"||part.kind!=="topologyMesh"||typeof part.uvPaintPNG!=="string"||!part.uvPaintPNG||part.uvPaintPNG!==paint)return false;
 if((part.uvPaintOffset||[0,0]).some(x=>x!==0))return false;
 const t=part.topologyMesh,u=t?.uvs,ix=t?.indices,g=mesh?.geometry?.getAttribute("uv");
 if(!u||u.length!==se594UV.length||!ix||ix.length!==se594Index.length||!g||g.count*2!==u.length)return false;
 for(let i=0;i<u.length;i++){if(Math.fround(u[i])!==se594UV[i]||Math.fround(i%2?g.getY(i>>1):g.getX(i>>1))!==se594UV[i])return false}
 for(let i=0;i<ix.length;i++)if(ix[i]!==se594Index[i])return false;
 return true;
}
function se594Selected(){
 if(!modelRoot2)return {part:null,mesh:null};
 const part=partById2("clean-topology-humanoid-base");
 const mesh=modelRoot2?.children.find(o=>o.isMesh&&o.userData?.atelierId===part?.id);
 return {part,mesh};
}
function se594Dispose(resources){
 if(!resources)return;
 for(const t of [resources.packed,resources.normal,resources.emissive])t?.dispose();
 resources.env?.dispose();
}
function se594RefreshButton(){
 const state=se594GetState(),{part,mesh}=se594Selected();
 const input=$m("ViewportTextures");
 if(!input)return;
 let button=document.getElementById("se594SynthiaPBR");
 if(!button){
  button=document.createElement("button");button.id="se594SynthiaPBR";button.type="button";
  button.style.cssText="min-height:32px;max-width:100%;white-space:normal;";
  button.title="Preview Synthia's authored metallic, roughness, normal and emissive maps. Display only; UV editing remains intact.";
  const label=input.closest("label")||input.parentElement;
  label.insertAdjacentElement("afterend",button);
  button.addEventListener("click",()=>{void se594Toggle()});
 }
 state.button=button;button.hidden=!part||!mesh;
 if(button.hidden&&(state.enabled||state.busy)){se594Disable(false);return}
 button.disabled=state.busy;button.textContent=state.busy?"PBR loading…":state.enabled?"Synthia PBR · On":"Synthia PBR · Off";
 button.setAttribute("aria-pressed",String(state.enabled));
}
function se594Disable(rebuild=true){
 const state=se594GetState(),old=state.resources;state.epoch++;
 state.enabled=false;state.busy=false;state.paint=null;state.resources=null;
 if(rebuild)atelierViewRebuild();
 se594Dispose(old);se594RefreshButton();
}
async function se594LoadResources(renderer){
 const loader=new THREE.TextureLoader();
 const textures=await Promise.allSettled([se594Spec.packed,se594Spec.normal,se594Spec.emissive].map(url=>loader.loadAsync(url)));
 if(textures.some(x=>x.status!=="fulfilled")){
  for(const x of textures)if(x.status==="fulfilled")x.value.dispose();
  throw Error("PBR texture decode failed");
 }
 const [packed,normal,emissive]=textures.map(x=>x.value);
 const result={packed,normal,emissive,env:null,renderer};
 try{
  if(![packed,normal,emissive].every(t=>t.image?.width===2048&&t.image?.height===2048))throw Error("Unexpected PBR texture dimensions");
  emissive.colorSpace=THREE.SRGBColorSpace;
  for(const t of [packed,normal,emissive]){t.flipY=true;t.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());t.needsUpdate=true}
  const studio=new THREE.Scene();studio.background=new THREE.Color(0x59667e);
  for(const [x,y,z,color,sx,sy] of [[3,5,4,0xffffff,4,6],[-4,3,2,0xc7d8ff,3,5],[0,5,-4,0xe3ecff,4,4],[0,-3,0,0x3d465a,5,5]]){
   const o=new THREE.Mesh(new THREE.PlaneGeometry(sx,sy),new THREE.MeshBasicMaterial({color,side:THREE.DoubleSide,toneMapped:false}));
   o.position.set(x,y,z);o.lookAt(0,0,0);studio.add(o);
  }
  const pmrem=new THREE.PMREMGenerator(renderer);
  try{result.env=pmrem.fromScene(studio,.06)}finally{pmrem.dispose();for(const o of studio.children){o.geometry.dispose();o.material.dispose()}}
  return result;
 }catch(error){se594Dispose(result);throw error}
}
async function se594Toggle(){
 const state=se594GetState();if(state.busy)return false;
 if(state.enabled){se594Disable();status2("Synthia PBR preview off. Editable material unchanged.");return true}
 const {part,mesh}=se594Selected();
 if(!part||!mesh||!renderer2?.isWebGLRenderer){status2("Open Synthia in Model Studio first.",true);return false}
 if(typeof part.uvPaintPNG!=="string"||!se594Matches(part,mesh,part.uvPaintPNG)){status2("PBR preview requires Synthia's original UV layout.",true);return false}
 if(atelierViewModeFor2(part)!=="shaded"||!atelierViewFlagsFor(part).colors||!atelierViewFlagsFor(part).textures){status2("Choose Material view with colors and textures enabled first.",true);return false}
 const paint=part.uvPaintPNG,epoch=++state.epoch,r=renderer2;
 state.busy=true;state.error="";se594RefreshButton();
 let resources=null;
 try{
  if(!crypto.subtle)throw Error("Secure texture integrity check unavailable");
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(paint))),x=>x.toString(16).padStart(2,"0")).join("");
  if(digest!==se594Spec.paintHash)throw Error("Paint changed; original PBR maps cannot be aligned safely");
  resources=await se594LoadResources(r);
  const current=se594Selected();
  if(epoch!==state.epoch||r!==renderer2||!se594Matches(current.part,current.mesh,paint))throw Error("Model or renderer changed during PBR load");
  state.resources=resources;resources=null;state.paint=paint;state.enabled=true;state.applied=0;atelierViewRebuild();
  if(!se594Selected().mesh?.material?.userData?.se594PBRDisplay)throw Error("Native display did not apply PBR");
  status2("Synthia PBR preview on. Saved model and UV paint unchanged.");return true;
 }catch(error){
  se594Dispose(resources);
  if(epoch===state.epoch){state.error=String(error?.message||error);se594Disable();status2("Synthia PBR unavailable: "+state.error,true)}
  return false;
 }finally{if(epoch===state.epoch){state.busy=false;se594RefreshButton()}}
}
function se594ApplyDisplay(mesh,part){
 const state=se594GetState(),r=state.resources,base=mesh.userData.se455OriginalMaterial;
 if(!state.enabled||!r||r.renderer!==renderer2||!base?.isMeshStandardMaterial||mesh.material!==base)return;
 const flags=atelierViewFlagsFor(part);
 if(atelierViewModeFor2(part)!=="shaded"||!flags.colors||!flags.textures||!se594Matches(part,mesh,state.paint))return;
 const display=base.clone();
 display.userData={...base.userData,atelierViewportClone:true,atelierHDMaterial:false,se594PBRDisplay:true};
 display.roughness=1;display.metalness=.28;display.roughnessMap=r.packed;display.metalnessMap=r.packed;
 display.normalMap=r.normal;display.normalScale.set(.45,.45);display.emissive.set(0xffffff);display.emissiveMap=r.emissive;display.emissiveIntensity=1;
 display.envMap=r.env.texture;display.envMapIntensity=1.45;
 // Preserve authored pigment under weak environment reflection; this is a studio preview, not exported lighting.
 display.onBeforeCompile=shader=>{const anchor='#include <emissivemap_fragment>';if(!shader.fragmentShader.includes(anchor))throw Error('PBR fill shader anchor missing');shader.fragmentShader=shader.fragmentShader.replace(anchor,anchor+'\n totalEmissiveRadiance += diffuseColor.rgb * 0.42;');};
 display.customProgramCacheKey=()=> 'se594-pigment-fill-v2';display.needsUpdate=true;mesh.material=display;state.applied++;
 const prior=mesh.onBeforeRender;let uv=mesh.geometry.getAttribute("uv"),version=uv.version,topology=part.topologyMesh;
 mesh.onBeforeRender=function(...args){
  prior?.apply(this,args);
  if(mesh.material!==display||!display.userData.se594PBRDisplay)return;
  const current=mesh.geometry.getAttribute("uv");
  const changed=current!==uv||current?.version!==version||part.topologyMesh!==topology;
  const invalid=!state.enabled||state.resources!==r||part.uvPaintPNG!==state.paint||(part.uvPaintOffset||[0,0]).some(x=>x!==0)||changed&&!se594Matches(part,mesh,state.paint);
  if(invalid){
   // Do not render misregistered PBR channels even for the current frame.
   display.copy(base);display.onBeforeCompile=base.onBeforeCompile;display.customProgramCacheKey=base.customProgramCacheKey;display.userData={...base.userData,atelierViewportClone:true};display.needsUpdate=true;
   queueMicrotask(()=>{if(state.enabled&&state.resources===r)se594Disable()});
  }else if(changed){uv=current;version=current.version;topology=part.topologyMesh}
 };
}
function atelierViewModeApply2(mesh,part){const result=se594NativeViewModeApply(mesh,part);se594ApplyDisplay(mesh,part);return result}
function se594Inspect(){
 const state=se594GetState(),{mesh}=se594Selected(),base=mesh?.userData?.se455OriginalMaterial,mat=mesh?.material;
 return {enabled:state.enabled,busy:state.busy,error:state.error,applied:state.applied,button:!!document.getElementById("se594SynthiaPBR"),active:!!mat?.userData?.se594PBRDisplay,originalIntact:!!base?.map&&!base.normalMap&&!base.metalnessMap&&!base.roughnessMap&&!base.emissiveMap,displayClone:!!base&&mat!==base,mapDimensions:[mat?.metalnessMap?.image?.width||0,mat?.normalMap?.image?.width||0,mat?.emissiveMap?.image?.width||0],uvMatches:!!state.paint&&se594Matches(se594Selected().part,mesh,state.paint)};
}
async function se594PrepareStarter(){
 if(se594GetState().enabled||se594GetState().busy)se594Disable(false);
 atelierViewGlobal="shaded";atelierViewOverrides.clear();
 atelierViewColors=true;atelierViewTextures=true;atelierViewMaterialOverrides.clear();
 atelierViewRebuild();atelierViewportControlsRefresh();
 const frames=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 // The project hub must be closed before measuring the actual stage.
 document.getElementById("projectHub")?.classList.remove("show");
 await frames();
 const view=window.SWYRL_ENGINE_VIEW_READABILITY_455;
 if(!view?.choose("shaded"))return false;
 for(let i=0;i<100;i++){
  const {part,mesh}=se594Selected(),mat=mesh?.material;
  if(part&&mesh.visible&&atelierViewModeFor2(part)==="shaded"&&mat?.map?.image?.width===4096&&mat.map.image.height===4096&&mat.map.image.complete!==false){
   resize2();se430ModelCamera2.setView("front");await frames();
   resize2();if(!se561FrameReference())return false;
   await frames();if(!se561FrameReference())return false;
   view.choose("shaded");atelierViewportControlsRefresh();
   atelierHDDirty=true;renderer2.render(world,camera2);
   const b=se561ProjectedBounds(),safe=b&&se561SafeRect(b.cv);
   if(!b||!safe||b.right-b.left<64||b.bottom-b.top<64||b.left<safe.left-3||b.right>safe.right+3||b.top<safe.top-3||b.bottom>safe.bottom+3)return false;
   return true;
  }
  await new Promise(r=>setTimeout(r,80));
 }
 return false;
}
window.SWYRL_ENGINE_SYNTHIA_PBR=Object.freeze({inspect:se594Inspect,prepareStarter:se594PrepareStarter});
document.addEventListener("click",e=>{
 if(e.target?.closest?.('#se355UVEditorOpen,[data-se551="expand"]')&&(se594GetState().enabled||se594GetState().busy))se594Disable();
},true);
/* SE594_SYNTHIA_PBR_DISPLAY_END */
