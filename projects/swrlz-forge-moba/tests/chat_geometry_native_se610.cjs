const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(require('path').join(__dirname,'../runtime/chat_geometry_tools_se610.js'),'utf8');
const common=src.split('/* SE610_SHARED_START */')[1].split('/* SE610_SHARED_END */')[0];
const atelier=src.split('/* SE610_ATELIER_START */')[1].split('/* SE610_ATELIER_END */')[0];
const data={positions:[0,0,0,1,0,0,1,1,0,0,1,0],uvs:[0,0,1,0,1,1,0,1],indices:[0,1,2,0,2,3]};
const m={parts:[{id:'head',name:'Face',kind:'topologyMesh',topologyMesh:JSON.parse(JSON.stringify(data)),position:[0,0,0],rotation:[0,0,0],scale:[1,1,1],color:'#eeeeee',material:'matte'}]};
let undo=0,edits=0,busy=false;
const g=vm.createContext({
 window:{SWYRL_ENGINE_WORKSPACES:{usingScratch:()=>false}},panel:{hidden:false},playing:false,simulating:false,
 atelierMeshDrag:null,atelierComponentDrag:null,atelierComponentGesture:null,atelierSculptDrag:null,
 se340ModelBridge:{inspect:()=>({gesture:busy})},se350ModelTools:{inspect:()=>({gesture:false})},se350ModelSurface:{inspect:()=>({active:false})},
 se390ModelCreate:{inspect:()=>({pending:false})},se410ModelAccessory:{inspect:()=>({pending:false})},se430ModelWorkshop:{hasGeometryPreview:()=>false},
 se430MeshOps:{audit:()=>({ok:true})},model:()=>m,partById:id=>m.parts.find(p=>p.id===id),checkPart:()=>true,
 checkpoint:()=>{undo++},signalEdited:()=>{edits++},selection:null
});
vm.runInContext(common+atelier+'\n globalThis.allowed=se610NativeAllowed;globalThis.action=se610NativeApply;globalThis.cap=se610NativeCapability;',g);
assert.equal(g.cap().editableIds.length,1);
assert.equal(g.action({op:'mesh.inspect',id:'head',vertexIds:[0]}).samples[0].faceCount,2);
assert.equal(g.action({op:'mesh.audit',id:'head'}).triangles,2);
assert.equal(g.action({op:'mesh.extract',id:'head',faceIds:[0]}).region.positions.length,9);
assert.equal(g.action({op:'mesh.compare',id:'head',otherId:'head'}).rmsDistance,0);
assert.equal(g.action({op:'mesh.editVertices',id:'head',edits:[{id:2,position:[1,1,.1]}]}).changed,true);
assert.equal(undo,1);assert.equal(edits,1);assert.equal(m.parts[0].topologyMesh.positions[8],.1);
assert.deepEqual(Array.from(m.parts[0].topologyMesh.indices),data.indices);
assert.deepEqual(Array.from(m.parts[0].topologyMesh.uvs),data.uvs);
assert.equal(g.action({op:'mesh.editVertices',id:'head',edits:[{id:2,position:[1,1,.1]}]}).changed,false);assert.equal(undo,1);
busy=true;assert.equal(g.allowed('head',true),false);
assert.throws(()=>g.action({op:'mesh.editVertices',id:'head',edits:[{id:2,position:[1,1,.2]}]}),/GEOMETRY_TARGET_PROTECTED/);
busy=false;m.rigging={};assert.equal(g.allowed('head',true),false);assert.equal(g.allowed('head',false),true);
console.log('SE610_NATIVE_RECEIPT_UNDO_AND_RIG_GUARD_PASS');
