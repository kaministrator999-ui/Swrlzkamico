/* Insert into the existing sealed editor host closure, not a new transport. */
function seNativeHandoffValidate(op,ctx){
  const state=ctx?.nativeModelHandoff;
  if(!state||state.schema!=="swrlz-native-handoff-v1"||!Number.isSafeInteger(state.documentIdentity)||state.documentIdentity<=0||
     state.empty!==true||state.clean!==true||state.busy!==false||state.preview!==false||
     ctx.workspace!=="model-atelier"||ctx.mode!=="edit"||ctx.dirty!==false||ctx.totalMeshes!==0||ctx.totalActors!==0)
    throw Error("NATIVE_MODEL_TARGET_NOT_EMPTY_CLEAN");
  if(!op||Object.keys(op).sort().join(",")!=="artifactSha256,documentIdentity,modelGzip,op,partIds"||
     op.op!=="native_model.place_empty"||op.documentIdentity!==state.documentIdentity||
     typeof op.artifactSha256!=="string"||!/^[a-f0-9]{64}$/.test(op.artifactSha256)||
     typeof op.modelGzip!=="string"||!/^[A-Za-z0-9+/]+={0,2}$/.test(op.modelGzip)||
     !Array.isArray(op.partIds)||op.partIds.length<1||op.partIds.length>64||
     op.partIds.some(id=>typeof id!=="string"||!id.length||id.length>160)||
     new Set(op.partIds).size!==op.partIds.length||
     new TextEncoder().encode(JSON.stringify(op)).length>64000)
    throw Error("NATIVE_MODEL_OPERATION_INVALID");
}
async function seNativeHandoffApply(op,before,guard,apis=window){
  seNativeHandoffValidate(op,before);
  if(!guard())throw Error("NATIVE_MODEL_CONTEXT_CHANGED");
  const native=apis.SWYRL_ENGINE_MODEL_FORGE_NATIVE,render=apis.SWYRL_ENGINE_MODEL_FORGE_RENDER;
  if(!native?.replace||!native?.snapshot||!native?.handoffState||!render?.validate||!render?.ids||
     !crypto?.subtle||typeof DecompressionStream!=="function")throw Error("NATIVE_MODEL_API_UNAVAILABLE");
  const compressed=Uint8Array.from(atob(op.modelGzip),ch=>ch.charCodeAt(0));
  const reader=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
  const chunks=[];let size=0;
  try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;
    if(size>200000)throw Error("NATIVE_MODEL_SOURCE_BUDGET");chunks.push(value)}}
  finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
  const raw=new Uint8Array(size);let offset=0;
  for(const chunk of chunks){raw.set(chunk,offset);offset+=chunk.length}
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",raw)),v=>v.toString(16).padStart(2,"0")).join("");
  if(hash!==op.artifactSha256)throw Error("NATIVE_MODEL_SOURCE_MISMATCH");
  const doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw));
  if(doc?.schema!=="swyrl-model-atelier-v1"||Object.hasOwn(doc,"model")||!Array.isArray(doc.parts)||
     JSON.stringify(doc.parts.map(p=>p?.id).sort())!==JSON.stringify(op.partIds)||!render.validate(doc))
    throw Error("NATIVE_MODEL_DOCUMENT_INVALID");
  // All asynchronous work is finished. Recheck the live lease and the exact
  // native target before the synchronous, rollback-capable Forge replacement.
  if(!guard())throw Error("NATIVE_MODEL_CONTEXT_CHANGED");
  const state=native.handoffState(),previous=native.snapshot();
  if(!state||!previous||previous.token!==op.documentIdentity||state.documentIdentity!==op.documentIdentity||
     state.empty!==true||state.clean!==true||state.busy!==false||state.preview!==false)
    throw Error("NATIVE_MODEL_CONTEXT_CHANGED");
  const result=native.replace(doc,previous.token,JSON.stringify(previous.document));
  if(!result?.ok)throw Error(result?.reason||"NATIVE_MODEL_APPLY_FAILED");
  const ids=render.ids().sort();
  if(JSON.stringify(ids)!==JSON.stringify(op.partIds))throw Error("NATIVE_MODEL_RECEIPT_IDS");
  return {changed:true,artifactSha256:hash,partIds:ids};
}
