(()=>{
"use strict";
const list=document.getElementById("messageList"), field=document.getElementById("prompt");
const make=(tag,label)=>{const n=document.createElement(tag);n.textContent=label||"";return n};
const button=label=>{const n=make("button",label);n.type="button";return n};
const pick=button("3D JSON"), input=make("input"), notice=make("small");
input.id="nativeUploadPicker";input.type="file";input.accept=".json,application/json";input.hidden=true;
pick.onclick=()=>input.click();
notice.setAttribute("role","status");
notice.style.cssText="display:block;white-space:normal;color:#ffc6ac";
field.before(notice,input);
document.getElementById("sendButton").before(pick);
pick.style.cssText="font:inherit;font-size:13px;border-radius:12px;padding:6px;color:#ece3ff;background:#30294c;border:1px solid #8373a5";
let resolveThree;
const three=new Promise(resolve=>resolveThree=resolve);
const marker=/^swrlz-local-model:([a-f0-9]{32})$/;
let pending=null;
const thread=()=>window.swrlzModelThread?.()||"";
const limit=200*1024*1024;
function database(key,value){
 return new Promise((resolve,reject)=>{
  const open=indexedDB.open("swrlz-native-files-v1",1);
  open.onupgradeneeded=()=>open.result.createObjectStore("models");
  open.onerror=()=>reject(open.error);
  open.onsuccess=()=>{
   const db=open.result,tx=db.transaction("models",value?"readwrite":"readonly");
   const store=tx.objectStore("models"),request=value?store.put(value,key):store.get(key);
   tx.oncomplete=()=>{db.close();resolve(request.result)};
   tx.onabort=()=>{db.close();reject(tx.error)};
  };
 });
}
function check(v,msg){if(!v)throw Error(msg)}
const numbers=a=>Array.isArray(a)&&a.every(x=>Number.isFinite(x)&&Math.abs(x)<1e7);
async function parse(file){return (await readModel(file)).doc}
async function readModel(file){
 check(file&&file.size>0&&file.size<=limit,"Attach a native model up to 200 MiB.");
 const root=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer()));
 if(root?.schema!=="swyrl-model-atelier-v1")return {};
 const wrapped=Object.hasOwn(root,"model");
 const doc=wrapped?root.model:root;
 check(!wrapped||(!Object.hasOwn(root,"parts")&&doc?.schema===root.schema&&!Object.hasOwn(doc,"model")),"Choose a single Model Forge or File import JSON.");
 check(Array.isArray(doc.parts)&&doc.parts.length&&doc.parts.length<=2048,"Invalid model part count.");
 let count=0;
 for(const p of doc.parts){
  const m=p?.topologyMesh,a=m?.positions,i=m?.indices;
  check(numbers(a)&&a.length>=9&&a.length%3===0&&Array.isArray(i)&&i.length>=3&&i.length%3===0&&
   i.every(k=>Number.isInteger(k)&&k>=0&&k<a.length/3),"Expected indexed triangle meshes with valid vertices.");
  count+=a.length+i.length;
  check(count<=9000000,"Model exceeds preview geometry budget.");
  for(const t of [p.position,p.rotation,p.scale])if(t!=null)check(numbers(t)&&t.length===3,"Invalid part transform.");
 }
 return {doc,root};
}
const randomKey=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),n=>n.toString(16).padStart(2,"0")).join("");
const replay=/^(?:please\s+|(?:can|could|would) you\s+)?@?(?:re-?)?(?:render|show|preview)(?:\s+(?:me|it|this|that|the|my|last|uploaded|attached|3d|file|json|model|again|here|please|in|chat))*[.!?]*$/i;
function report(e){notice.textContent=String(e.message||e).slice(0,160)}
const pass=new WeakSet();
window.addEventListener("change",async e=>{
 const target=e.target;
 if(pass.has(target)||!(target instanceof HTMLInputElement)||target.type!=="file"||
    target.files?.length!==1||!(/\.json$/i.test(target.files[0].name))||
    !(target===input||target.id==="projectFilePicker"||target.closest("#composerShell")))return;
 const file=target.files[0],owner=thread(),draft=field.value;
 e.stopImmediatePropagation();
 const fallback=()=>{pass.add(target);try{target.dispatchEvent(new Event("change",{bubbles:true}))}finally{pass.delete(target)}};
 try{
  let doc;
  try{doc=await parse(file)}catch(err){
   if(target!==input&&file.size<=262144&&err instanceof SyntaxError)return fallback();
   throw err;
  }
  if(!doc&&target!==input)return fallback();
  check(doc,"Choose a swyrl-model-atelier-v1 model.");
  target.value="";
  check(owner===thread()&&draft===field.value,"Chat changed. Attach the model again.");
  check(!draft.trim()||replay.test(draft.trim()),"Send the current draft separately, then attach the model to preview it.");
  const key=randomKey();
  pending={file,key,owner};
  notice.textContent="Opening "+file.name;
  if(!draft.trim())field.value="@render";
  field.dispatchEvent(new Event("input",{bubbles:true}));
  document.getElementById("sendButton").click();
 }catch(err){target.value="";report(err)}
},true);
// Keep full files only for geometry changes. Moving through history writes a
// small pointer to an immutable file in the same conversation. Legacy keys
// still contain a File and serve as the root of a new branch.
async function checkpoint(tid,key){
 const entry=await database([tid,key]);
 check(entry,"Model unavailable on this device. Reattach the original JSON.");
 if(entry instanceof File)return {file:entry,source:key};
 const source=entry.source||key;
 const revision=entry.source?await database([tid,source]):entry;
 const doc=revision instanceof File?{file:revision}:revision;
 check(doc?.file instanceof File,"Local revision unavailable. Reattach the original JSON.");
 return {...doc,source,redo:entry.redo,summary:entry.summary||doc.change};
}
const historyAction=/^(?:@render\s+)?(?:please\s+)?(undo|redo)(?: (?:that|this|(?:the |my )?(?:last )?(?:edit|change|revision)))?[.!?]*$/i;
const partReference=/^(?:it|them|that|this|those|these|(?:this|that|those|these|same|last) (?:one|ones|part|parts|group|selection))$/i;
function editSummary(target,count,move,rotate,scale,visibility){
 const subject=target+(count===1?"":" ("+count+" parts)");
 if(move)return "Moved "+subject+" "+move[2].toLowerCase()+" by "+Number(move[3]||.1)+" model units";
 if(rotate)return "Rotated "+subject+" "+Number(rotate[3])+"° around "+rotate[2].toUpperCase();
 if(scale)return "Scaled "+subject+" to "+(scale[3]?Number(scale[2])+"%":Number(scale[2])+"×")+" of its previous size";
 return (visibility[1].toLowerCase()==="hide"?"Hid ":"Showed ")+subject;
}
async function revise(tid,id,text,action){
 notice.textContent="Opening the current local revision…";
 const last=await checkpoint(tid,id);
 if(action){
  const undo=action[1].toLowerCase()==="undo",to=undo?last.parent:last.redo;
  check(to,undo?"This is the first local version.":"There is no edit to redo on this branch.");
  const restored=await checkpoint(tid,to);
  const summary=(undo?"Undid “"+last.change:"Redid “"+restored.change)+"”";
  const key=randomKey();
  check(thread()===tid,"Conversation changed.");
  await database([tid,key],{source:restored.source,redo:undo?id:restored.redo,summary});
  notice.textContent="";
  return key;
 }
 const file=last.file;
 const {doc,root}=await readModel(file);
 check(doc,"Active model unavailable.");
 const command=text.replace(/^(?:@render\s+)?(?:please\s+)?(?:(?:i need|i want) you to\s+|(?:can|could|would) you\s+)?(?:now\s+)?/i,"").replace(/\s+in the (?:render|model)[.!]?$/i,"").replace(/[.!?]$/,"");
 const move=command.match(/^(?:move|translate|raise|lower)\s+(?:the\s+)?(.+?)(?:\s+only)?\s+(up|down|left|right|forward|backward)(?:\s+(?:by\s+)?(\d+(?:\.\d+)?))?$/i);
 const rotate=command.match(/^rotate\s+(?:the\s+)?(.+?)\s+(?:around|on)\s+([xyz])(?:\s+axis)?\s+by\s+(-?\d+(?:\.\d+)?)\s*(?:°|degrees?)?$/i);
 const scale=command.match(/^scale\s+(?:the\s+)?(.+?)\s+by\s+(\d+(?:\.\d+)?)(%)?$/i);
 const visibility=command.match(/^(hide|show)\s+(?:the\s+)?(.+)$/i);
 check(move||rotate||scale||visibility,"Try “move the helmet up by 0.02”, “rotate it around Y by 5 degrees” or “hide the cape”.");
 const query=(visibility?visibility[2]:(move||rotate||scale)[1]).trim().toLowerCase();
 const follow=partReference.test(query);
 if(follow)check(last.indices?.length,"Name a part first. Open Inspect parts to find its name.");
 const target=follow?last.target:query;
 const indices=follow?last.indices:resolveComponent(doc,target).indices;
 const parts=indices.map(i=>doc.parts[i]);
 check(parts.length>0&&parts.every(Boolean),"No match for “"+target+"”. Use Inspect parts to check the name.");
 const change=editSummary(target,parts.length,move,rotate,scale,visibility);
 if(move){
  const direction=move[2].toLowerCase(),amount=move[3]?Number(move[3]):0.1;
  check(Number.isFinite(amount)&&amount>0&&amount<=10,"Move by more than 0 and at most 10 model units.");
  const axis=/up|down/.test(direction)?1:/forward|backward/.test(direction)?2:0,sign=/up|right|forward/.test(direction)?1:-1;
  for(const p of parts){p.position=[...(p.position||[0,0,0])];p.position[axis]+=sign*amount}
 }else if(rotate){
  const axis="xyz".indexOf(rotate[2].toLowerCase()),angle=Number(rotate[3]);
  check(Math.abs(angle)<=360&&angle!==0,"Choose a nonzero rotation within 360 degrees.");
  check(parts.length===1,"A group needs a shared pivot. Choose one part to rotate.");
  for(const p of parts){p.rotation=[...(p.rotation||[0,0,0])];p.rotation[axis]+=angle*Math.PI/180}
 }else if(scale){
  const factor=Number(scale[2])/(scale[3]?100:1);
  check(factor>=0.05&&factor<=10&&factor!==1,"Choose a scale from 0.05 to 10 that changes the size.");
  check(parts.length===1,"A group needs a shared pivot. Choose one part to scale.");
  for(const p of parts)p.scale=(p.scale||[1,1,1]).map(v=>v*factor);
 }else{
  const show=visibility[1].toLowerCase()==="show";
  check(parts.some(p=>(p.visible!==false)!==show),"Those parts are already "+(show?"visible.":"hidden."));
  for(const p of parts)p.visible=show;
 }
 notice.textContent="Checking the edited mesh and saving this version…";
 const key=randomKey(),next=new File([JSON.stringify(root)],file.name.replace(/(?:-revision)?\.json$/i,"")+"-revision.json",{type:"application/json"});
 await parse(next);
 check(thread()===tid,"Conversation changed.");
 await database([tid,key],{file:next,parent:id,target,indices,change});
 notice.textContent="";
 return key;
}
function prepare(prompt,current,other){
 const text=prompt.value.trim();
 if(pending&&pending.owner!==thread()){pending=null;notice.textContent=""}
 const action=text.match(historyAction);
 // Ordinary questions should reach chat even while a model is open.
 const discussion=/^(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:now\s+)?(?:show\s+(?:me|us|how|why|what|which|the changes|the differences|the steps)\b|move\s+on\b|(?:raise|lower)\s+(?:the )?(?:quality|resolution|detail|poly count)\b)/i.test(text);
 const edit=action||!discussion&&/^(?:@render\s+)?(?:please\s+)?(?:(?:i need|i want) you to\s+|(?:can|could|would) you\s+)?(?:now\s+)?(?:move|translate|raise|lower|rotate|scale|hide|show)\b/i.test(text) && !replay.test(text);
 if(pending?.copy&&(!replay.test(text)||other)){pending=null;notice.textContent="Local copy cancelled. Send the new request separately.";return false}
 if((!replay.test(text)&&!edit)||other){pending=null;notice.textContent="";return null}
 const upload=pending;
 if(upload){
  pending=null;
  return async tid=>{
   try{await database([tid,upload.key],upload.file);notice.textContent="";return upload.key}
   catch(err){report("Could not store this model. Check browser storage.");throw err}
  };
 }
 const messages=current?.messages||[];
 for(let i=messages.length-1;i>=0;i--){
  const row=messages[i];
  if(row.role==="user"&&row.meta?.codeArtifactId){
   const artifact=current.codeArtifacts?.find(a=>a.importedUserSource&&a.id===row.meta.codeArtifactId);
   const files=artifact?.files?.filter(f=>/\.json$/i.test(f.path)&&typeof f.content==="string"&&f.content.includes("swyrl-model-atelier-v1"));
   if(edit&&files?.length)return null;
   if(files?.length===1)return async tid=>{
    check(tid===current.id,"Conversation changed");
    const key=randomKey(),file=new File([files[0].content],files[0].path,{type:"application/json"});
    await database([tid,key],file);return key;
   };
  }
  if(row.role!=="assistant")continue;
  const raw=String(row.text||row.content||"");
  if(raw.includes("swrlz-native-production-packet-v1"))break;
  const id=raw.match(/\nswrlz-local-model:([a-f0-9]{32})\n/);
  // Do not apply a pronoun or undo to a stale device model across an unrelated response.
  if(edit&&!id)break;
  if(id)return async tid=>{
   check(tid===current.id,"Conversation changed");
   if(!edit)return id[1];
   try{return await revise(tid,id[1],text,action)}
   catch(err){report(err);throw err}
  };
 }
 return null;
}
window.swrlzUpload={ready:resolveThree,prepare,view};
const active=new Map();
// uvPaintPNG is a legacy field name. Native exports also store JPEG atlases.
// Read only a bounded header before allocating an image or uploading to WebGL.
function textureSize(url){
 const prefix=typeof url==="string"&&/^data:image\/(png|jpeg);base64,/i.exec(url);
 check(prefix,"Unsupported texture.");
 const start=prefix[0].length;
 const bytes=Uint8Array.from(atob(url.slice(start,start+349524)),c=>c.charCodeAt(0));
 const data=new DataView(bytes.buffer);
 if(prefix[1].toLowerCase()==="png"){
  check(data.getUint32(0)===0x89504e47&&data.getUint32(4)===0x0d0a1a0a&&
    data.getUint32(8)===13&&data.getUint32(12)===0x49484452,"Invalid PNG header.");
  return [data.getUint32(16),data.getUint32(20)];
 }
 check(data.getUint16(0)===0xffd8,"Invalid JPEG header.");
 for(let i=2;i<bytes.length;){
  check(bytes[i++]===255,"Invalid JPEG marker.");
  while(bytes[i]===255)i++;
  const tag=bytes[i++];
  if(tag===0xda||tag===0xd9)break;
  const size=data.getUint16(i);
  check(size>=2,"Invalid JPEG segment.");
  if(tag===0xc0||tag===0xc1||tag===0xc2){
   check(size>=11,"Invalid JPEG frame.");
   return [data.getUint16(i+5),data.getUint16(i+3)];
  }
  i+=size;
 }
 throw Error("Unsupported JPEG frame.");
}
// Compact inspection records: measured geometry and authored metadata, not guessed anatomy.
const normalizeComponent=v=>String(v??"").replace(/([a-z0-9])([A-Z])/g,"$1 $2").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
const componentAliases=[["helmet","helm","headgear"],["visor","faceplate"],["horn","horns"],["pauldron","pauldrons","shoulder armor"],["gauntlet","gauntlets"],["greave","greaves","shin armor"],["chestplate","breastplate","chest armor"],["sword","blade"],["hair"],["cape","cloak","mantle"],["bracer","bracers"],["boot","boots"],["arm","arms"],["hand","hands"]];
// Semantic selection takes precedence over legacy names. Partial meshes fail closed.
function semanticSelection(doc,target){
 const q=normalizeComponent(target).replace(/^(?:all|both)\s+/,"").replace(/\s+pieces?$/,"");
 const aliases={"body mesh":"body","main body":"body","bracers":"bracer","boots":"boot","chest piece":"chestplate","clavicle piece":"pauldron","clavicle armor":"pauldron"};
 const words=q.split(" "),side=words.includes("left")?"left":words.includes("right")?"right":null;
 const base=words.filter(w=>w!=="left"&&w!=="right").join(" "),term=aliases[base]||base;
 const indices=[],partial=[];
 let tagged=false;
 for(const [i,p] of doc.parts.entries()){
  const m=p.semantic;if(!m||typeof m!=="object")continue;
  tagged=true;
  const labels=[m.system,m.category,m.component,m.assembly,...(Array.isArray(m.tags)?m.tags:[]),...(Array.isArray(m.selectionPaths)?m.selectionPaths:[])].map(normalizeComponent);
  const match=labels.some(v=>v===term||v===q);
  if(!match)continue;
  const actual=normalizeComponent(m.side);
  if(side&&actual!==side){if(actual==="bilateral"||actual==="both"||!actual)partial.push(i);continue}
  indices.push(i);
 }
 if(partial.length)throw Error("Selection includes shared or unclassified geometry; explicit region mapping required.");
 if(indices.length)return {indices,evidence:"semantic registry"};
 if(tagged&&side)throw Error("No verified "+side+" semantic component: "+term);
 return null;
}
function resolveComponent(doc,target){
 const semantic=semanticSelection(doc,target);if(semantic)return semantic;
 const text=normalizeComponent(target);
 const q=text.replace(/^(?:both|all) /,"");
 check(q,"Name the part to change.");
 const rows=doc.parts.map((p,i)=>({i,group:normalizeComponent(p.group),name:normalizeComponent(p.name),id:normalizeComponent(p.id)}));
 const exact=rows.filter(r=>r.group===q);
 if(exact.length)return {indices:exact.map(r=>r.i),evidence:"authored group"};
 const single=rows.filter(r=>r.name===q||r.id===q);
 if(single.length===1)return {indices:[single[0].i],evidence:"authored identity"};
 const side=q.match(/^(left|right) (.+)$/);
 const term=side?side[2]:q;
 const aliases=componentAliases.find(a=>a.includes(term))||[term];
 const contains=(value,term)=>(" "+value+" ").includes(" "+term+" ");
 const candidates=rows.filter(r=>{
  const labels=[r.group,r.name,r.id];
  return (!side||labels.some(v=>contains(v,side[1])))&&aliases.some(t=>labels.some(v=>contains(v,t)));
 });
 if(!side&&text===q&&!q.endsWith("s")&&!["cape","cloak","mantle","hair"].includes(q)
    &&["left","right"].every(k=>candidates.some(r=>contains(r.id,k)||contains(r.name,k))))
  throw Error("Choose left "+q+", right "+q+" or both "+q+".");
 // Only use explicitly named assembly members; proximity alone is not proof.
 return {indices:candidates.map(r=>r.i),evidence:"component label match"};
}
window.swrlzUpload.resolveComponent=resolveComponent;
// Match the §E editor's string presets while preserving numeric material
// overrides, including deliberately polished or nonmetallic zero values.
function surfaceResponse(spec){
 const roughness=spec==="gloss"?.19:spec==="metal"?.28:spec==="silk"?.53:.85;
 return {
  roughness:Number.isFinite(spec?.roughness)?spec.roughness:roughness,
  metalness:Number.isFinite(spec?.metalness)?spec.metalness:spec==="metal"?.68:.05
 };
}
function inspectModel(doc,T){
 return doc.parts.map((p,index)=>{
  const a=p.topologyMesh.positions,lo=new T.Vector3(Infinity,Infinity,Infinity),hi=new T.Vector3(-Infinity,-Infinity,-Infinity);
  const matrix=new T.Matrix4().compose(new T.Vector3().fromArray(p.position||[0,0,0]),new T.Quaternion().setFromEuler(new T.Euler(...(p.rotation||[0,0,0]))),new T.Vector3().fromArray(p.scale||[1,1,1]));
  const v=new T.Vector3();
  for(let i=0;i<a.length;i+=3){v.fromArray(a,i).applyMatrix4(matrix);lo.min(v);hi.max(v)}
  const round=v=>v.toArray().map(n=>Math.round(n*100000)/100000);
  return {index,id:p.id??null,name:p.name??null,group:p.group??null,semantic:p.semantic??null,vertices:a.length/3,triangles:p.topologyMesh.indices.length/3,bounds:{min:round(lo),max:round(hi)},center:round(lo.clone().add(hi).multiplyScalar(.5)),size:round(hi.clone().sub(lo)),material:{color:p.material?.albedoColor??p.color??null,...surfaceResponse(p.material),textured:!!p.uvPaintPNG},visible:p.visible!==false};
 });
}
function spatialInventory(parts){
 const min=[0,1,2].map(k=>Math.min(...parts.map(p=>p.bounds.min[k]))),max=[0,1,2].map(k=>Math.max(...parts.map(p=>p.bounds.max[k])));
 const extent=max.map((v,k)=>v-min[k]),diagonal=Math.hypot(...extent)||1;
 const round=n=>Math.round(n*100000)/100000;
 const groups=new Map();
 for(const p of parts){if(p.group){if(!groups.has(p.group))groups.set(p.group,[]);groups.get(p.group).push(p.index)}}
 const relations=parts.map(p=>{
  const nearest=[];
  for(const q of parts){
   if(p.index===q.index)continue;
   const gap=Math.hypot(...[0,1,2].map(k=>Math.max(0,p.bounds.min[k]-q.bounds.max[k],q.bounds.min[k]-p.bounds.max[k])));
   const centerDistance=Math.hypot(...p.center.map((v,k)=>v-q.center[k]));
   nearest.push({index:q.index,gap:round(gap/diagonal),centerDistance:round(centerDistance/diagonal),boundsIntersect:gap===0,sameAuthoredGroup:!!p.group&&p.group===q.group});
  }
  nearest.sort((a,b)=>a.gap-b.gap||a.centerDistance-b.centerDistance||a.index-b.index);
  return {index:p.index,normalizedCenter:p.center.map((v,k)=>round(extent[k]?(v-min[k])/extent[k]:.5)),relativeSize:p.size.map((v,k)=>round(extent[k]?v/extent[k]:0)),nearest:nearest.slice(0,6)};
 });
 return {schema:"swrlz-mesh-inspection-v2",coordinateSystem:"model XYZ; no inferred anatomical orientation",bounds:{min,max},parts,authoredGroups:[...groups].map(([name,indices])=>({name,indices})),relations};
}
window.swrlzUpload.inspect=async(file)=>spatialInventory(inspectModel(await parse(file),await three));
async function view(card,file,status){
 const [T,doc]=await Promise.all([three,parse(file)]);
 if(!card.isConnected)return;
 check(doc,"Unsupported native file.");
 if(active.size>=4){
  const [old,release]=active.entries().next().value;
  const restore=button("Reopen 3D preview");
  const snapshot=old.querySelector("canvas");
  if(snapshot){
   const photo=make("img");photo.src=snapshot.toDataURL("image/jpeg",.87);photo.style.width="100%";
   snapshot.nextElementSibling?.remove();snapshot.replaceWith(photo,restore);
   restore.onclick=()=>{photo.remove();restore.remove();old.resume()};
   release();
  }
 }
 card.resume=()=>view(card,file,status).catch(report);
 const scene=new T.Scene(),root=new T.Group(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,100);
 const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
 renderer.setSize(800,800,false);renderer.setClearColor(0x111521);
 const canvas=renderer.domElement;
 canvas.style.cssText="display:block;width:100%;max-width:640px;aspect-ratio:1;touch-action:none;border-radius:12px;cursor:grab";
 const meshes=[],textureCache=new Map();
 let released=false;
 const dispose=()=>{
  if(released)return;
  released=true;
  for(const m of meshes){m.geometry.dispose();m.material.dispose()}
  for(const texture of textureCache.values())texture.dispose();
  textureCache.clear();
  renderer.dispose();renderer.forceContextLoss();active.delete(card);
 };
 active.set(card,dispose);
 try{
 let triangles=0,pixels=0,missing=0;
 const unique=new Map();
 for(const p of doc.parts){if(p.uvPaintPNG&&!unique.has(p.uvPaintPNG)){try{const [w,h]=textureSize(p.uvPaintPNG);if(w&&h&&w<=8192&&h<=8192)unique.set(p.uvPaintPNG,w*h)}catch{}}}
 const totalPixels=[...unique.values()].reduce((a,b)=>a+b,0);
 const budget=24000000,ratio=Math.min(1,Math.sqrt(budget/Math.max(1,totalPixels)));
 for(const p of doc.parts){
  const m=p.topologyMesh,g=new T.BufferGeometry();
  g.setAttribute("position",new T.Float32BufferAttribute(m.positions,3));
  g.setIndex(m.indices);g.computeVertexNormals();triangles+=m.indices.length/3;
  const spec=p.material||{},rgb=spec.albedoColor;
  const color=numbers(rgb)&&rgb.length>=3?new T.Color().fromArray(rgb).convertSRGBToLinear():
   new T.Color(/^#[0-9a-f]{6}$/i.test(p.color)?p.color:"#b9b5ca");
  const mat=new T.MeshStandardMaterial({color,side:T.DoubleSide,...surfaceResponse(spec)});
  if(spec==="emissive")mat.emissive.copy(color);
  const mesh=new T.Mesh(g,mat);meshes.push(mesh);
  mesh.position.fromArray(p.position||[0,0,0]);mesh.rotation.fromArray(p.rotation||[0,0,0]);
  mesh.scale.fromArray(p.scale||[1,1,1]);mesh.visible=p.visible!==false;root.add(mesh);
  if(p.uvPaintPNG){
   if(meshes.length===1||meshes.length%8===0)status.textContent="Preparing textures · part "+meshes.length+" of "+doc.parts.length;
   try{
    check(numbers(m.uvs)&&m.uvs.length*3===m.positions.length*2,"Invalid UV coordinates.");
    const [w,h]=textureSize(p.uvPaintPNG);
    check(w&&h&&w<=8192&&h<=8192,"Texture dimensions exceeded.");
    let texture=textureCache.get(p.uvPaintPNG);
    if(!texture){
     const tw=Math.max(1,Math.floor(w*ratio)),th=Math.max(1,Math.floor(h*ratio));
     check(pixels+tw*th<=budget,"Texture budget exceeded.");
     const loaded=await new T.TextureLoader().loadAsync(p.uvPaintPNG);
     if(released||!card.isConnected){loaded.dispose();dispose();return}
     texture=loaded;
     if(tw<w||th<h){const c=document.createElement("canvas");c.width=tw;c.height=th;c.getContext("2d").drawImage(loaded.image,0,0,tw,th);texture=new T.CanvasTexture(c);loaded.dispose()}
     texture.colorSpace=T.SRGBColorSpace;
     textureCache.set(p.uvPaintPNG,texture);pixels+=tw*th;
    }
    g.setAttribute("uv",new T.Float32BufferAttribute(m.uvs,2));
    // Native procedural atlases already contain the final albedo.
    // Leave the original material tint intact if texture decoding failed.
    if(doc.editedAt==="native-production-v1")mat.color.setHex(0xffffff);
    mat.map=texture;
   }catch{
    missing++;
   }
  }
 }
 if(missing){
  const warning=make("div",missing+" texture(s) unavailable. Showing base colors for affected parts.");
  warning.className="native-texture-warning";
  card.append(warning);
 }
 const box=new T.Box3().setFromObject(root),pivot=new T.Group();
 root.position.sub(box.getCenter(new T.Vector3()));
 pivot.add(root);scene.add(pivot);
 const size=box.getSize(new T.Vector3()),extent=Math.max(size.x,size.y,size.z);
 check(extent>0,"Empty bounds.");pivot.scale.setScalar(1.76/extent);
 camera.position.z=5;
 scene.add(new T.HemisphereLight(0xfffaff,0x998fbc,1.55));
 const key=new T.DirectionalLight(0xfff2df,2.1);key.position.set(-3,5,4);scene.add(key);
 const draw=()=>renderer.render(scene,camera);
 const pointers=new Map();
 canvas.setAttribute("aria-label","3D model. Drag to rotate. Pinch or scroll to zoom. Use two fingers or Shift-drag to pan.");
 canvas.onpointerdown=e=>{
  if(pointers.size>=2)return;
  canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,e);
 };
 canvas.onpointermove=e=>{
  const last=pointers.get(e.pointerId);
  if(!last)return;
  const other=[...pointers.values()].find(p=>p.pointerId!==e.pointerId);
  pointers.set(e.pointerId,e);
  const dx=e.clientX-last.clientX,dy=e.clientY-last.clientY;
  if(other||e.shiftKey){
   const unit=(other?1:2)/(Math.max(1,canvas.clientWidth)*camera.zoom);
   camera.position.x-=dx*unit;camera.position.y+=dy*unit;
   if(other){
    const distance=p=>Math.max(4,Math.hypot(p.clientX-other.clientX,p.clientY-other.clientY));
    zoom(distance(e)/distance(last));return;
   }
  }else{
   pivot.rotation.y+=dx*.012;pivot.rotation.x+=dy*.012;
  }
  draw();
 };
 canvas.onlostpointercapture=canvas.onpointerup=canvas.onpointercancel=e=>pointers.delete(e.pointerId);
 function zoom(f){camera.zoom=Math.min(10,Math.max(.3,camera.zoom*f));camera.updateProjectionMatrix();draw()}
 canvas.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.12:1/1.12)};
 const controls=make("div");controls.style.cssText="display:flex;gap:6px;flex-wrap:wrap";
 const action=(name,fn)=>{const n=button(name);n.onclick=fn;controls.append(n)};
 action("−",()=>zoom(.8));action("+",()=>zoom(1.25));
 action("Reset",()=>{pivot.rotation.set(0,0,0);camera.position.set(0,0,5);camera.zoom=1;zoom(1)});
 action("Wireframe",()=>{for(const m of meshes)m.material.wireframe=!m.material.wireframe;draw()});
 action("Inspect parts",()=>{
  const old=card.querySelector("[data-mesh-inventory]");
  if(old){old.remove();return}
  const panel=make("details");panel.dataset.meshInventory="true";panel.open=true;
  panel.append(make("summary","Mesh inventory"));
  const records=inspectModel(doc,T);
  for(const record of records){
   const row=button([record.group,record.name||record.id||("Part "+record.index)].filter(Boolean).join(" / ")+" · "+record.triangles+" triangles");
   row.style.cssText="display:block;max-width:100%;white-space:normal;text-align:left";
   row.onclick=()=>{for(let i=0;i<meshes.length;i++)meshes[i].visible=i===record.index;draw()};
   panel.append(row);
  }
  const restore=button("Restore visibility");restore.onclick=()=>{for(let i=0;i<meshes.length;i++)meshes[i].visible=doc.parts[i].visible!==false;draw()};panel.append(restore);
  const exportInventory=button("Export inspection JSON");exportInventory.onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(spatialInventory(records),null,2)],{type:"application/json"}));const a=make("a");a.href=url;a.download="mesh-inspection.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000)};panel.append(exportInventory);card.append(panel);
 });
 if(card.hasAttribute("data-checkpoint-view")&&card.closest('[data-native-packet][data-verified="true"]')){
  const owner=thread();
  action("Edit local copy",()=>{
   if(!owner||thread()!==owner||!card.isConnected)return report("Reopen this checkpoint in its conversation.");
   if(field.disabled||field.value.trim()||pending)return report("Finish your current message before editing a copy.");
   pending={file,key:randomKey(),owner,copy:true};
   field.value="@render";
   field.dispatchEvent(new Event("input",{bubbles:true}));
   notice.textContent="Send to open an editable copy of "+file.name+" on this device. ";
   const cancel=button("Cancel");
   cancel.onclick=()=>{pending=null;notice.textContent="";if(field.value==="@render"){field.value="";field.dispatchEvent(new Event("input",{bubbles:true}))}};
   notice.append(cancel);field.focus();
  });
 }
 if(!card.hasAttribute("data-checkpoint-view"))action("Download JSON",()=>{const a=make("a");a.href=URL.createObjectURL(file);a.download=file.name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)});
 draw();card.append(canvas,controls);
 status.style.overflowWrap="anywhere";
 status.textContent=card.hasAttribute("data-checkpoint-view")?"Drag to rotate · Pinch or scroll to zoom · Two fingers or Shift-drag to pan":file.name+" · "+meshes.length+" parts · "+triangles+" triangles · static preview";
 }catch(err){dispose();throw err}
}
const seen=new WeakSet();
// Only new or edited local-model markers need inspection. A progress tick
// must never read every multi-megabyte checkpoint in the conversation.
function scan(records){
 const candidates=new Set();
 const collect=node=>{
  if(node.nodeType!==1)return;
  if(node.matches("code"))candidates.add(node);
  node.querySelectorAll("pre code").forEach(code=>candidates.add(code));
 };
 if(!records||records.some(r=>r.type==="attributes"))collect(list);
 else for(const record of records){
  if(record.target.nodeName==="CODE")candidates.add(record.target);
  for(const node of record.addedNodes)collect(node);
 }
 for(const [card,dispose] of active)if(!card.isConnected)dispose();
 for(const code of candidates){
  if(!code.isConnected||!code.matches(".assistant-body pre code"))continue;
  if(code.childNodes.length===1&&code.firstChild.nodeType===3&&code.firstChild.length>64)continue;
  if(seen.has(code)||code.textContent.length>64)continue;
  const id=marker.exec(code.textContent.trim());
  if(!id||!thread())continue;
  seen.add(code);
  const card=make("section"),status=make("small","Loading local model…");
  card.className="swrlz-native-packet-card";card.style.cssText="display:grid;gap:10px;min-width:0";card.append(status);
  (code.closest(".code-block")||code.closest("pre")).replaceWith(card);
  const owner=thread();
  status.setAttribute("role","status");
  checkpoint(owner,id[1]).then(revision=>{
   if(!card.isConnected||owner!==thread())return;
   if(revision.summary){
    const summary=make("strong",revision.summary);
    summary.style.cssText="font-weight:600;line-height:1.4;color:#abeaff;overflow-wrap:anywhere";
    card.prepend(summary);
   }
   const hint=make("small");
   hint.style.cssText="color:#ccc3ed;white-space:normal;line-height:1.5";
   const text=revision.target?"Try “move it up by 0.02” to adjust "+revision.target+". ":"Use Inspect parts to find a name. ";
   hint.textContent=text+[revision.parent&&"Undo",revision.redo&&"Redo"].filter(Boolean).join(" or ")+(revision.parent||revision.redo?" in chat.":"");
   return view(card,revision.file,status).then(()=>card.append(hint));
  }).catch(err=>status.textContent=String(err.message||"Could not display this model."));
 }
}
new MutationObserver(scan).observe(list,{childList:true,subtree:true,attributes:true,attributeFilter:["data-model-thread"]});
scan();
})();
