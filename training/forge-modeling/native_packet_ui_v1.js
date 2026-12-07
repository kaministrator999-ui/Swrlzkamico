/* SWRLZ_NATIVE_PACKET_UI_V1
 * Present the verified packet carried by the existing request-owned message.
 * No HTML or script from the model, no third-party requests, no live project edits.
 */
(()=>{
"use strict";
const SCHEMA="swrlz-native-production-packet-v1", MAX=110000;
const seen=new WeakSet();
function bytes(value,limit){
 if(typeof value!=="string"||value.length>limit*2||!/^[A-Za-z0-9+/]+={0,2}$/.test(value))throw Error("Invalid packet encoding");
 const raw=atob(value);if(raw.length>limit)throw Error("Packet byte limit");
 return Uint8Array.from(raw,c=>c.charCodeAt(0));
}
async function hash(value){
 const digest=await crypto.subtle.digest("SHA-256",value);
 return Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,"0")).join("");
}
function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;}
function save(blob,name){
 const url=URL.createObjectURL(blob),a=el("a");
 a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function modelBytes(packet){
 const compressed=bytes(packet.modelGzip,200000);
 const reader=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
 const chunks=[];let size=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>200000)throw Error("Model exceeds limit");chunks.push(value);}}
 finally{await reader.cancel().catch(()=>{});}
 const data=new Uint8Array(size);let offset=0;
 for(const chunk of chunks){data.set(chunk,offset);offset+=chunk.length;}
 if(await hash(data)!==packet.geometry.sha256)throw Error("Model source hash mismatch");
 const doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(data));
 if(doc.schema!=="swyrl-model-atelier-v1"||!Array.isArray(doc.parts)||doc.parts.length!==packet.geometry.parts||Object.hasOwn(doc,"model"))throw Error("Invalid native model");
 return data;
}
function render(code){
 if(seen.has(code))return;
 const raw=code.textContent.trim();
 if(!raw.startsWith('{"schema":"'+SCHEMA+'"')||raw.length>MAX)return;
 let p;try{p=JSON.parse(raw);}catch(_){return;}
 if(p.schema!==SCHEMA||p.renderer!=="§E"||!["cube","sword"].includes(p.family)||p.modelEncoding!=="gzip+base64"||!p.geometry||!Array.isArray(p.viewReceipts)||p.viewReceipts.length!==4)return;
 if(!/^[a-f0-9]{64}$/.test(p.previewSha256)||!/^[a-f0-9]{64}$/.test(p.geometry.sha256)||!Number.isInteger(p.geometry.parts)||p.geometry.parts<1||p.geometry.parts>64)return;
 let jpg;try{jpg=bytes(p.previewJpeg,45000);if(jpg[0]!==255||jpg[1]!==216)return;}catch(_){return;}
 const pre=code.closest("pre"),host=pre?.closest(".code-block")||pre?.parentElement;
 if(!host||!pre)return;
 seen.add(code);
 const panel=el("section");panel.className="swrlz-native-packet-card";panel.dataset.nativePacket=SCHEMA;
 Object.assign(panel.style,{display:"grid",gap:"10px",padding:"12px",border:"1px solid #9181cb66",borderRadius:"12px",background:"#141827"});
 const title=el("strong",String(p.name||"Native §E model").slice(0,120));panel.append(title);
 const note=el("div",p.geometry.parts+" editable parts · "+p.geometry.triangles+" triangles · native §E capture");
 note.style.fontSize=".85em";panel.append(note);
 const img=el("img");img.alt="Four captured native §E viewport views: front, side, rear, and three-quarter.";
 Object.assign(img.style,{display:"block",width:"100%",height:"auto",borderRadius:"8px"});panel.append(img);
 const actions=el("div");Object.assign(actions.style,{display:"flex",flexWrap:"wrap",gap:"8px"});
 const download=el("button","Download editable §E JSON");download.type="button";download.disabled=true;
 const preview=el("button","Save render views");preview.type="button";preview.disabled=true;
 const state=el("small","Verifying the model and preview…");actions.append(download,preview);panel.append(actions,state);
 const name=p.family==="sword"?"eclipse-sovereign.model.json":"native-cube.model.json";
 download.onclick=async()=>{download.disabled=true;try{save(new Blob([await modelBytes(p)],{type:"application/json"}),name);state.textContent="Native source verified and prepared.";}catch(e){state.textContent=String(e.message||e);}finally{download.disabled=false;}};
 preview.onclick=()=>save(new Blob([jpg],{type:"image/jpeg"}),p.family+"-native-views.jpg");
 pre.parentElement.insertBefore(panel,pre);pre.hidden=true;
 const head=host.querySelector(".code-head");if(head)head.hidden=true;
 Promise.all([hash(jpg),modelBytes(p)]).then(([digest])=>{
  if(digest!==p.previewSha256)throw Error("Native preview hash mismatch");
  // A data URL is created solely from verified JPEG bytes, never arbitrary URI.
  img.src="data:image/jpeg;base64,"+p.previewJpeg;download.disabled=false;preview.disabled=false;
  state.textContent="Source and preview hashes verified · visual quality review pending";
  panel.dataset.verified="true";
 }).catch(e=>{state.textContent="Artifact verification failed: "+String(e.message||e);pre.hidden=false;if(head)head.hidden=false;panel.dataset.verified="false";});
}
let pending=false;
function scan(){pending=false;document.querySelectorAll("pre code").forEach(render);}
function queue(){if(!pending){pending=true;requestAnimationFrame(scan);}}
new MutationObserver(queue).observe(document.body,{childList:true,subtree:true,characterData:true});queue();
})();