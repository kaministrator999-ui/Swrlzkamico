/* SE568_SHARED_START */
// Compact typed geometry operations; model bytes never enter the chat context.
const se568GeometrySchema='swrlz-native-geometry-v1';
const se568GeometryOps=Object.freeze(['mesh.inspect','mesh.audit','mesh.extract','mesh.compare','mesh.editVertices']);
const se568GeometryCore=(()=>{
 'use strict';
 const finite=x=>typeof x==='number'&&Number.isFinite(x);
 const integer=x=>Number.isInteger(x)&&x>=0;
 function check(data){
  if(!data||!Array.isArray(data.positions)||!Array.isArray(data.uvs)||!Array.isArray(data.indices)||
   data.positions.length<9||data.positions.length%3||data.positions.length>27000||
   data.uvs.length!==data.positions.length/3*2||data.indices.length<3||data.indices.length%3||data.indices.length>48000||
   !data.positions.every(x=>finite(x)&&Math.abs(x)<=100)||!data.uvs.every(x=>finite(x)&&Math.abs(x)<=20)||
   !data.indices.every(x=>integer(x)&&x<data.positions.length/3))throw Error('INVALID_NATIVE_GEOMETRY');
  return {vertices:data.positions.length/3,triangles:data.indices.length/3};
 }
 function inspect(data,vertexIds=[]){
  const size=check(data);
  if(!Array.isArray(vertexIds)||vertexIds.length>24||new Set(vertexIds).size!==vertexIds.length||
   !vertexIds.every(i=>integer(i)&&i<size.vertices))throw Error('INVALID_GEOMETRY_VERTEX_IDS');
  const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<data.positions.length;i+=3)for(let axis=0;axis<3;axis++){
   min[axis]=Math.min(min[axis],data.positions[i+axis]);max[axis]=Math.max(max[axis],data.positions[i+axis]);
  }
  const samples=vertexIds.map(i=>({id:i,position:data.positions.slice(i*3,i*3+3),uv:data.uvs.slice(i*2,i*2+2),faceCount:0}));
  const lookup=new Map(samples.map(s=>[s.id,s]));
  for(const id of data.indices){const s=lookup.get(id);if(s)s.faceCount++;}
  return {...size,bounds:{min,max},samples};
 }
 function audit(data){
  const size=check(data),edges=new Map(),seen=new Set();let zeroAreaFaces=0;
  for(let f=0;f<size.triangles;f++){
   const ids=data.indices.slice(f*3,f*3+3);
   if(new Set(ids).size!==3)throw Error('DEGENERATE_TRIANGLE_INDICES');
   const key=[...ids].sort((a,b)=>a-b).join(':');if(seen.has(key))throw Error('DUPLICATE_TRIANGLE');seen.add(key);
   const p=ids.map(id=>data.positions.slice(id*3,id*3+3));
   const a=p[1].map((n,k)=>n-p[0][k]),b=p[2].map((n,k)=>n-p[0][k]);
   const cross=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
   if(Math.hypot(...cross)<1e-9)zeroAreaFaces++;
   for(let j=0;j<3;j++){
    const from=ids[j],to=ids[(j+1)%3],k=from<to?from+':'+to:to+':'+from;
    if(!edges.has(k))edges.set(k,[]);edges.get(k).push({from,to});
   }
  }
  let boundaryEdges=0,nonManifoldEdges=0,windingErrors=0;
  for(const xs of edges.values()){
   if(xs.length===1)boundaryEdges++;
   else if(xs.length>2)nonManifoldEdges++;
   else if(xs[0].from===xs[1].from)windingErrors++;
  }
  return {...size,boundaryEdges,nonManifoldEdges,windingErrors,zeroAreaFaces,valid:!nonManifoldEdges&&!windingErrors&&!zeroAreaFaces};
 }
 function extract(data,faceIds){
  const size=check(data);
  if(!Array.isArray(faceIds)||!faceIds.length||faceIds.length>24||new Set(faceIds).size!==faceIds.length||
   !faceIds.every(id=>integer(id)&&id<size.triangles))throw Error('INVALID_GEOMETRY_FACE_IDS');
  const positions=[],uvs=[],indices=[],sourceVertexIds=[],mapped=new Map();
  for(const face of faceIds)for(const id of data.indices.slice(face*3,face*3+3)){
   if(!mapped.has(id)){
    mapped.set(id,mapped.size);sourceVertexIds.push(id);
    positions.push(...data.positions.slice(id*3,id*3+3));uvs.push(...data.uvs.slice(id*2,id*2+2));
   }
   indices.push(mapped.get(id));
  }
  return {positions,uvs,indices,sourceVertexIds,sourceFaceIds:[...faceIds]};
 }
 function compare(a,b){
  const x=check(a),y=check(b);
  if(x.vertices!==y.vertices||x.triangles!==y.triangles||!a.indices.every((id,i)=>id===b.indices[i]))
   throw Error('GEOMETRY_CORRESPONDENCE_REQUIRED');
  let total=0,max=0,worstId=0;
  for(let v=0;v<x.vertices;v++){
   const d=Math.hypot(...[0,1,2].map(k=>a.positions[v*3+k]-b.positions[v*3+k]));
   total+=d*d;if(d>max){max=d;worstId=v;}
  }
  return {vertices:x.vertices,triangles:x.triangles,rmsDistance:Math.sqrt(total/x.vertices),maxDistance:max,worstVertexId:worstId};
 }
 function edit(data,edits){
  const size=check(data);
  if(!Array.isArray(edits)||!edits.length||edits.length>32||new Set(edits.map(e=>e?.id)).size!==edits.length)
   throw Error('INVALID_GEOMETRY_EDITS');
  const next={positions:[...data.positions],uvs:data.uvs,indices:data.indices};let changed=0;
  for(const e of edits){
   if(!e||!integer(e.id)||e.id>=size.vertices||!Array.isArray(e.position)||e.position.length!==3||
    !e.position.every(n=>finite(n)&&Math.abs(n)<=100))throw Error('INVALID_GEOMETRY_EDIT_POSITION');
   const previous=data.positions.slice(e.id*3,e.id*3+3);
   const length=Math.hypot(...e.position.map((n,k)=>n-previous[k]));
   if(length>1)throw Error('GEOMETRY_EDIT_EXCEEDS_LOCAL_LIMIT');
   if(length>1e-9){changed++;next.positions.splice(e.id*3,3,...e.position);}
  }
  const result=audit(next);if(!result.valid)throw Error('GEOMETRY_EDIT_BREAKS_TOPOLOGY');
  return {data:next,changed,stats:result};
 }
 return Object.freeze({check,inspect,audit,extract,compare,edit});
})();
/* SE568_SHARED_END */

/* SE568_ATELIER_START */
const se568OrdinaryPartFields=new Set(['id','name','kind','group','position','rotation','scale','color','material','meshDensity','topologyMesh','runtimeLOD']);
function se568NativeAllowed(id,write=false){
 const m=model(),p=partById(id);
 if(!m||!panel||panel.hidden||!p||p.kind!=='topologyMesh'||!checkPart(p)||
  window.SWYRL_ENGINE_WORKSPACES?.usingScratch?.())return false;
 try{se568GeometryCore.check(p.topologyMesh);}catch{return false;}
 if(!write)return true;
 if(playing||simulating||m.rigging||m.wolfRig||m.wolfAnimations||m.sheepAnimations||
  m.poseFrames?.length||m.poseNeutral||Object.keys(p).some(k=>!se568OrdinaryPartFields.has(k))||
  se340ModelBridge.inspect().gesture||se350ModelTools.inspect().gesture||se350ModelSurface.inspect().active||
  se390ModelCreate.inspect().pending||se410ModelAccessory.inspect().pending||se430ModelWorkshop.hasGeometryPreview()||
  atelierMeshDrag||atelierComponentDrag||atelierComponentGesture||atelierSculptDrag)return false;
 return se568GeometryCore.audit(p.topologyMesh).valid;
}
function se568NativeCapability(){
 const ids=model()?.parts.filter(p=>se568NativeAllowed(p.id)).map(p=>p.id)||[];
 return {readableIds:ids,editableIds:ids.filter(id=>se568NativeAllowed(id,true))};
}
function se568NativeApply(op){
 if(!se568NativeAllowed(op.id))throw Error('GEOMETRY_SOURCE_UNAVAILABLE');
 const p=partById(op.id),data=p.topologyMesh;
 if(op.op==='mesh.inspect')return {id:op.id,...se568GeometryCore.inspect(data,op.vertexIds||[])};
 if(op.op==='mesh.audit')return {id:op.id,...se568GeometryCore.audit(data)};
 if(op.op==='mesh.extract')return {id:op.id,region:se568GeometryCore.extract(data,op.faceIds)};
 if(op.op==='mesh.compare'){
  if(!se568NativeAllowed(op.otherId))throw Error('GEOMETRY_REFERENCE_UNAVAILABLE');
  return {id:op.id,otherId:op.otherId,...se568GeometryCore.compare(data,partById(op.otherId).topologyMesh)};
 }
 if(op.op==='mesh.editVertices'){
  if(!se568NativeAllowed(op.id,true))throw Error('GEOMETRY_TARGET_PROTECTED');
  const result=se568GeometryCore.edit(data,op.edits),candidate={...p,topologyMesh:{
   positions:result.data.positions,uvs:[...data.uvs],indices:[...data.indices]}};
  delete candidate.runtimeLOD;
  if(!checkPart(candidate)||!se430MeshOps.audit(candidate.topologyMesh).ok)throw Error('GEOMETRY_CANDIDATE_INVALID');
  if(!result.changed)return {id:op.id,changed:false,verticesEdited:0};
  checkpoint();p.topologyMesh=candidate.topologyMesh;delete p.runtimeLOD;
  selection=p.id;signalEdited();
  return {id:p.id,changed:true,verticesEdited:result.changed,topology:result.stats};
 }
 throw Error('UNKNOWN_GEOMETRY_OPERATION');
}
/* SE568_ATELIER_END */

/* SE568_HOST_START */
function se568AdvertiseGeometry(ctx){
 if(ctx?.workspace!=='model-atelier'||ctx.mode!=='edit'||!Array.isArray(ctx.meshes))return ctx;
 const native=ModelAtelier.chatGeometryCapabilities?.();
 if(!native)return ctx;
 const sampled=new Set(ctx.meshes.map(row=>row.id));
 ctx.meshGeometryTools={schema:se568GeometrySchema,operations:[...se568GeometryOps],
  readableIds:native.readableIds.filter(id=>sampled.has(id)),editableIds:native.editableIds.filter(id=>sampled.has(id)),
  limits:{sampleVertices:24,extractFaces:24,editVertices:32,maxVertexDisplacement:1}};
 return ctx;
}
function se568ValidateGeometry(op,ctx){
 if(!op||typeof op!=='object'||Array.isArray(op)||!se568GeometryOps.includes(op.op)||
  ctx.workspace!=='model-atelier'||ctx.mode!=='edit'||ctx.meshGeometryTools?.schema!==se568GeometrySchema||
  typeof op.id!=='string'||!ctx.meshGeometryTools.readableIds.includes(op.id))throw Error('GEOMETRY_OPERATION_UNAVAILABLE');
 const allowed={
  'mesh.inspect':['op','id','vertexIds'], 'mesh.audit':['op','id'],
  'mesh.extract':['op','id','faceIds'], 'mesh.compare':['op','id','otherId'],
  'mesh.editVertices':['op','id','edits']
 }[op.op];
 if(Object.keys(op).some(k=>!allowed.includes(k)))throw Error('INVALID_GEOMETRY_FIELDS');
 const ids=ctx.meshGeometryTools.readableIds;
 if(op.op==='mesh.compare'&&(typeof op.otherId!=='string'||!ids.includes(op.otherId)))throw Error('GEOMETRY_REFERENCE_UNAVAILABLE');
 if(op.op==='mesh.editVertices'&&!ctx.meshGeometryTools.editableIds.includes(op.id))throw Error('GEOMETRY_TARGET_PROTECTED');
 if(op.op==='mesh.inspect'&&Object.hasOwn(op,'vertexIds')&&(!Array.isArray(op.vertexIds)||op.vertexIds.length>24||!op.vertexIds.every(Number.isInteger)))throw Error('INVALID_GEOMETRY_VERTEX_IDS');
 if(op.op==='mesh.extract'&&(!Array.isArray(op.faceIds)||!op.faceIds.length||op.faceIds.length>24||!op.faceIds.every(Number.isInteger)))throw Error('INVALID_GEOMETRY_FACE_IDS');
 if(op.op==='mesh.editVertices'&&(!Array.isArray(op.edits)||!op.edits.length||op.edits.length>32||
  !op.edits.every(e=>e&&Object.keys(e).sort().join(',')==='id,position'&&Number.isInteger(e.id)&&Array.isArray(e.position)&&e.position.length===3&&e.position.every(x=>typeof x==='number'&&Number.isFinite(x)))))throw Error('INVALID_GEOMETRY_EDITS');
}
/* SE568_HOST_END */
