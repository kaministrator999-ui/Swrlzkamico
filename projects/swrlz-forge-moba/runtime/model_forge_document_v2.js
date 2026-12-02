/* SE_MODEL_FORGE_DOCUMENT_V2_START
 * Install inside ModelAtelier, after the native edit journal. No extra scene,
 * model root, canvas, project load, or standalone-draft switch.
 */
const seForgeDocumentV2=(()=>{
 'use strict';
 const schema='swyrl-model-atelier-v1',maxSource=16*1024*1024;
 const protectedKeys=new Set(['editJournal','se470DraftId','editedAt','editorWorkspace']);
 const forbidden=new Set(['__proto__','constructor','prototype']);
 const tokens=new WeakMap();let serial=0;
 const fail=reason=>({ok:false,reason});
 function editable(m){
  const out=structuredClone(m);
  for(const key of protectedKeys)delete out[key];
  return out;
 }
 function token(m){if(!tokens.has(m))tokens.set(m,'forge-document-'+(++serial));return tokens.get(m);}
 function snapshot(){
  const m=model();
  if(!m||!Array.isArray(m.parts)||!modelRoot||!renderer||!panel||panel.hidden)return null;
  return {token:token(m),source:JSON.stringify(editable(m)),partCount:m.parts.length,
   scratch:window.SWYRL_ENGINE_WORKSPACES?.isScratchModel?.(m)===true};
 }
 function validate(raw,m){
  if(typeof raw!=='string'||raw.length>maxSource)throw Error('Model source exceeds 16 MiB.');
  const data=JSON.parse(raw,(key,value)=>{if(forbidden.has(key))throw Error('Unsafe document field: '+key);return value});
  if(!data||typeof data!=='object'||Array.isArray(data)||data.schema!==schema||!Array.isArray(data.parts)||data.parts.length>MODEL_ATELIER_LIMIT)
   throw Error('Expected a native model document with schema '+schema+' and a bounded parts array.');
  if(typeof data.name!=='string'||data.name.length>160)throw Error('Provide a valid model name.');
  for(const key of protectedKeys)if(Object.hasOwn(data,key))throw Error('Protected workspace field: '+key);
  const ids=new Set();
  for(const p of data.parts){
   if(!checkPart(p)||ids.has(p.id))throw Error('Invalid or duplicate native mesh: '+String(p?.id??'unknown'));
   ids.add(p.id);
   if(p.kind==='topologyMesh'){
    const t=p.topologyMesh,n=t?.positions?.length/3;
    if(!Number.isInteger(n)||n<3||!Array.isArray(t.indices)||t.indices.length%3||t.indices.some(i=>!Number.isInteger(i)||i<0||i>=n))
     throw Error('Invalid indexed topology: '+p.id);
   }
  }
  if(data.rigging!==undefined&&JSON.stringify(data.rigging)!==JSON.stringify(m.rigging)&&!se220RigValidate(data.rigging))
   throw Error('Changed rigging does not pass native validation.');
  return data;
 }
 function rendered(){
  if(!modelRoot)return [];
  return modelRoot.children.filter(o=>o.isMesh&&typeof o.userData?.atelierId==='string').map(o=>o.userData.atelierId);
 }
 function replace(raw,expectedToken,expectedSource){
  const m=model(),before=snapshot();
  if(!before||before.token!==expectedToken||before.source!==expectedSource)return fail('Active model changed. Reload current source before applying.');
  if(se340ModelBridge.isBorrowed?.()||se340ModelBridge.inspect()?.gesture||
    window.SWYRL_ENGINE_MODEL_WORKSHOP?.inspect?.()?.preview?.active||
    se350ModelTools.inspect().gesture||se350ModelSurface.inspect().active||
    se390ModelCreate.inspect().pending||se410ModelAccessory.inspect().pending||
    atelierMeshDrag||atelierComponentDrag||atelierComponentGesture||atelierSculptDrag)
   return fail('Finish active modeling gestures or previews first.');
  let next;
  try{next=validate(raw,m)}catch(e){return fail(e.message)}
  const old=editable(m);
  se521Journal.before();
  function assign(value){
   for(const k of Object.keys(m))if(!protectedKeys.has(k))delete m[k];
   for(const [k,v] of Object.entries(value))m[k]=structuredClone(v);
  }
  try{
   // Keep the active document identity and account revision linkage. Replace
   // its entire authored content, then let the native renderer rebuild once.
   assign(next);
   se304ClearDocumentViewTargets();
   renderParts();refreshList();refreshInspector();cameraUpdate();
   const expected=m.parts.map(p=>p.id).sort(),actual=rendered().sort();
   if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error('Native projected mesh IDs do not match the document.');
   if(world&&camera)renderer.render(world,camera);
  }catch(e){
   assign(old);
   se304ClearDocumentViewTargets();
   renderParts();refreshList();refreshInspector();cameraUpdate();
   if(world&&camera)renderer.render(world,camera);
   return fail('Replacement rolled back: '+e.message);
  }
  // Native journal tracks parts and rigging. Preserve its lineage and mark
  // this same workspace dirty without a second render or new project.
  se521Journal.record('model','Model Forge · replace document');
  m.editedAt='local';
  if(window.SWYRL_ENGINE_WORKSPACES?.isScratchModel?.(m))window.SWYRL_ENGINE_WORKSPACES.draftEdited();
  else if(typeof markDirty==='function')markDirty();
  refreshList();
  return {ok:true,...snapshot(),renderedIds:rendered()};
 }
 return Object.freeze({snapshot,replace,inspect:()=>({partIds:model()?.parts?.map(p=>p.id)||[],renderedIds:rendered(),canvasCount:panel?.querySelectorAll('.atelier-viewport canvas').length||0})});
})();
window.SWYRL_ENGINE_MODEL_FORGE_DOCUMENT=seForgeDocumentV2;
/* SE_MODEL_FORGE_DOCUMENT_V2_END */
