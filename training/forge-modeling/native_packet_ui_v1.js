/* SWRLZ_NATIVE_PACKET_UI_V1
 * Present the verified packet carried by the existing request-owned message.
 * No HTML or script from the model, no third-party requests, no live project edits.
 */
(()=>{
"use strict";
const SCHEMA="swrlz-native-production-packet-v1", MAX=2600000;
const seen=new WeakSet();
// Exact-packet, bounded verification cache: DOM recreation must not repeat
// decompression and digest work for previously verified immutable content.
// No unverified result survives a rejection.
const verifiedPackets=new Map();
function verifyPacket(raw,p,jpg,wire){
 let promise=verifiedPackets.get(raw);
 if(promise){verifiedPackets.delete(raw);verifiedPackets.set(raw,promise);return promise;}
 promise=Promise.all([hash(jpg),modelBytes(p),wire?hash(wire):Promise.resolve(null)]).then(([digest,source,wireDigest])=>{
  if(digest!==p.previewSha256)throw Error("Native preview hash mismatch");
  if(wire&&wireDigest!==p.wireframeSha256)throw Error("Native wireframe hash mismatch");
  if(wire){
   const doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(source));
   const count=doc.parts.filter(part=>!!part.uvPaintPNG).length,r=p.textureReceipt;
   if(!r||r.parts!==count||(count>0&&(!r.activeGroups||r.activeGroups!==r.activeUploaded)))throw Error("Native texture receipt mismatch");
  }
  return source;
 });
 verifiedPackets.set(raw,promise);
 while(verifiedPackets.size>8)verifiedPackets.delete(verifiedPackets.keys().next().value);
 promise.catch(()=>{if(verifiedPackets.get(raw)===promise)verifiedPackets.delete(raw);});
 return promise;
}
// Scope styling to verified native cards and their enlarged render controls.
const nativeStyle=document.createElement("style");
nativeStyle.textContent=`
.swrlz-native-packet-card button,[data-native-lightbox] button {
  appearance:none; border:1px solid #9181cb88; border-radius:9px;
  background:linear-gradient(155deg,#262241,#181d31); color:#eee8ff;
  font:inherit; font-size:.84em; padding:9px 12px; min-height:40px;
  cursor:pointer; touch-action:manipulation; transition:background .15s,border-color .15s;
}
.swrlz-native-packet-card button:hover,[data-native-lightbox] button:hover {border-color:#a3dfff;background:#30284a}
.swrlz-native-packet-card button:focus-visible,[data-native-lightbox] button:focus-visible {outline:2px solid #82dff9;outline-offset:2px}
.swrlz-native-packet-card button:disabled {opacity:.5;cursor:default}
.swrlz-native-packet-card .native-texture-warning {color:#ffc6ac;white-space:normal}
[data-native-packet] .native-gallery {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:10px;align-items:start}
[data-native-packet] .native-frame,[data-native-lightbox] .native-frame {border-radius:9px;position:relative;overflow:hidden;min-width:0;background:#141827}
[data-native-packet] .native-frame:focus-within {outline:2px solid #9aeee3}
[data-native-version]::after {content:attr(data-native-version);position:absolute;bottom:6px;right:6px;pointer-events:none;
 color:#f2efff;background:#111629de;border-radius:7px;padding:4px 8px;font-size:12px}
[data-native-packet] [data-native-view-picker] {display:flex;gap:5px;flex-wrap:wrap}
[data-native-packet] [data-native-view-picker] button {flex:auto;padding:6px 9px;min-height:36px}
[data-native-packet] [data-native-view-picker] button[aria-pressed=true] {color:#c3fffa;background:#19424e;border-color:#87dfda}
[data-native-packet] [data-native-control-result][data-state=queued] {color:#a6eee1}
[data-native-packet] [data-native-control-result]:is([data-state=error],[data-state=unknown]) {color:#ffd0a6}
.swrlz-native-packet-card canvas {max-width:100%;height:auto;display:block;cursor:grab;outline:1px solid #9181cb44}
.swrlz-native-packet-card input {box-sizing:border-box;max-width:100%;font:inherit;font-size:16px;min-height:40px}

.native-activity,.native-log,.swrlz-native-packet-card[data-native-packet] {
  color:#f0ecff; overflow-wrap:anywhere; font:15px/1.45 system-ui,sans-serif; min-width:0;box-sizing:border-box
}
[data-native-packet] [data-native-checkpoint-controls][hidden],
[data-native-packet]:not([data-verified=true]) [data-native-checkpoint-controls] {display:none!important}
.native-elapsed {font-variant-numeric:tabular-nums;letter-spacing:.04em;font-size:13px;color:#acece7}
/* The live report replaces the current transcript summary. Completed
   checkpoint sections keep their own expandable history while work runs. */
.station-live-message:has(> .native-render-update) .native-activity:not(.native-render-update):not(.assistant-body > div:has([data-verified=true]) *),
.station-live-message:has(> .native-render-update) .native-log:not(.assistant-body > div:has([data-verified=true]) *) {display:none!important}
.native-render-update:not(.native-waiting) .native-activity-bar strong:before {animation:native-pulse 2s ease-in-out infinite}
@keyframes native-pulse {50% {box-shadow:0 0 14px #8eecff;transform:rotate(45deg) scale(.76)}}
@media (prefers-reduced-motion:reduce){.native-render-update:not(.native-waiting) .native-activity-bar strong:before{animation:none}}
.native-activity,.native-log {white-space:normal}
.native-activity {margin:10px 0;border:1px solid #826ac258;border-radius:15px;padding:13px 16px;
 background:linear-gradient(110deg,#161c33 15%,#251e3c);box-shadow:inset 3px 0 #a892fc}
.native-activity-bar,.native-activity-views {display:flex;align-items:center;flex-wrap:wrap;gap:6px}
.native-activity-bar {justify-content:space-between;margin-bottom:6px}
.native-activity-bar strong {display:flex;align-items:center;gap:9px;font-size:13px;color:#cdbcff}
.native-activity-bar strong:before {content:"";display:inline-block;width:9px;height:9px;transform:rotate(45deg);
 border:2px solid #95ede8;box-shadow:0 0 10px #8cdeef77,inset 0 0 5px #99e9ff66}
.native-activity-bar button {cursor:pointer;font:inherit;font-size:12px;background:#100f226b;color:#dfd8ff;
 padding:6px 10px;border-radius:9px;border:1px solid #b3a5ee55;min-height:34px}
.native-activity-bar button::after {content:" ▾"}.native-activity-bar button[aria-expanded=true]::after {content:" ▴"}
.native-activity-bar button:focus-visible {outline:2px solid #8debe7}
.native-activity [role=status] {font-weight:550;line-height:1.4;color:#f6f3ff}
.native-activity-meta:not(:empty) {margin-top:6px;font-size:13px;color:#b9c3df}
.native-activity-views:not(:empty){margin-top:12px}
.native-activity-views span {font-size:12px;color:#b9bdd8;border-bottom:2px solid #77779055;flex:auto;padding:3px 0}
.native-activity-views .done {border-color:#74dcd7;color:#99f5ed}
.native-render-update .native-focus:not(:empty) {margin:7px 0 10px;padding:7px 10px;
 border-left:2px solid #ae97ff;border-radius:0 7px 7px 0;background:#a488fa15;color:#e0d5ff;font-size:13px}
.native-render-update .native-mesh:not(:empty),.native-render-update .native-confirmed:not(:empty) {
 margin-top:5px;font-size:12px;color:#c5cce4;line-height:1.45;font-variant-numeric:tabular-nums}
.native-render-update .native-evidence {margin:10px 0 0;font-size:13px;line-height:1.5;color:#d5d8ec}
.native-render-update .native-evidence summary {cursor:pointer;color:#9eeae4;padding:5px 0}
.native-render-update .native-evidence summary:focus-visible {outline:2px solid #9eeae4;border-radius:3px}
.native-render-update .native-evidence ul {padding-left:18px;margin:5px 0;overflow-wrap:anywhere}
.native-render-update .native-evidence li+li {margin-top:5px}
.native-render-update .native-report {margin-top:11px;padding-top:9px;border-top:1px solid #aa9ae238}
.native-render-update .native-update-time {color:#9fe4dc;font:500 12px/1.5 system-ui;font-variant-numeric:tabular-nums}
.native-render-update .native-worker-detail:not(:empty) {color:#e7eafa;margin-top:3px;font-size:14px;line-height:1.45}
.native-render-update.native-waiting .native-update-time {color:#ffd49d}
.native-render-update.native-waiting .native-activity-bar strong:before {border-color:#ffd49d;box-shadow:none}
.native-render-update .native-updates {margin:6px 0 -6px;font:13px/1.45 system-ui;color:#d4c9ff}
.native-render-update .native-updates[hidden] {display:none!important}
.native-updates summary {width:fit-content;cursor:pointer;touch-action:manipulation;padding:9px 4px 9px 0}
.native-updates summary:focus-visible {outline:2px solid #8debe7;border-radius:4px}
.native-updates ol {max-height:min(225px,32vh);overflow:auto;overscroll-behavior:contain;
 list-style:none;padding:0 10px;margin:0 0 9px;background:#101327;border-radius:9px;color:#d7dff3}
.native-updates li {margin:0;padding:8px 0;font-size:13px;overflow-wrap:anywhere}
.native-updates li+li {border-top:1px solid #ffffff14}
.native-log.native-log-closed {display:none!important}
.native-log:not(.native-log-closed) {max-height:265px;overflow:auto;font-size:13px;background:#121629;padding:10px 10px 10px 30px;border-radius:10px}
.swrlz-native-packet-card[data-native-packet] small {color:#c1cae3;line-height:1.5}
.swrlz-native-packet-card[data-native-packet] button {max-width:100%;white-space:normal}
.swrlz-native-packet-card[data-native-packet] [data-native-checkpoint-controls] {padding-top:12px;border-top:1px solid #c7bef92e}
.swrlz-native-packet-card[data-native-packet] [data-native-checkpoint-controls] input {box-sizing:border-box;max-width:100%}
.swrlz-native-packet-card[data-native-packet] .native-primary {background:#c4b2ff;color:#1a1236;font-weight:650}
.swrlz-native-packet-card[data-native-packet] .native-primary:hover {background:#ddd3ff}
.swrlz-native-packet-card[data-native-packet] .native-title {font-size:1.25em;color:#f7f5ff}
.swrlz-native-packet-card[data-native-packet] .native-note {margin-top:-7px;color:#b1c1e0}
`;
document.head.append(nativeStyle);
function bytes(value,limit){
 if(typeof value!=="string"||value.length>limit*2||!/^[A-Za-z0-9+/]+={0,2}$/.test(value))throw Error("Invalid packet encoding");
 const raw=atob(value);if(raw.length>limit)throw Error("Packet byte limit");
 return Uint8Array.from(raw,c=>c.charCodeAt(0));
}
// WebCrypto is preferred. Some local/self-signed browser contexts do not
// expose SubtleCrypto. The bounded, standard SHA-256 implementation below
// checks the exact same bytes in those contexts; never skip a digest.
function sha256Bytes(value){
 const K=new Uint32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]);
 const h=new Uint32Array([0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]);
 const n=value.length;if(n>9000000)throw Error("Digest byte limit");
 const padded=new Uint8Array(Math.ceil((n+9)/64)*64);padded.set(value);padded[n]=128;
 const dv=new DataView(padded.buffer);dv.setUint32(padded.length-4,n*8,false);
 const w=new Uint32Array(64),r=(x,n)=>(x>>>n)|(x<<(32-n));
 for(let p=0;p<padded.length;p+=64){
  for(let i=0;i<16;i++)w[i]=dv.getUint32(p+i*4,false);
  for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];w[i]=(w[i-16]+(r(x,7)^r(x,18)^(x>>>3))+w[i-7]+(r(y,17)^r(y,19)^(y>>>10)))>>>0;}
  let [a,b,c,d,e,f,g,j]=h;
  for(let i=0;i<64;i++){const t=(j+(r(e,6)^r(e,11)^r(e,25))+((e&f)^(~e&g))+K[i]+w[i])>>>0;const u=((r(a,2)^r(a,13)^r(a,22))+((a&b)^(a&c)^(b&c)))>>>0;j=g;g=f;f=e;e=(d+t)>>>0;d=c;c=b;b=a;a=(t+u)>>>0;}
  [a,b,c,d,e,f,g,j].forEach((v,i)=>h[i]=(h[i]+v)>>>0);
 }
 return Array.from(h,v=>v.toString(16).padStart(8,"0")).join("");
}
async function hash(value){
 if(globalThis.crypto?.subtle){
  const digest=await globalThis.crypto.subtle.digest("SHA-256",value);
  return Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,"0")).join("");
 }
 return sha256Bytes(value);
}
function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;}
function save(blob,name){
 const url=URL.createObjectURL(blob),a=el("a");
 a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
async function modelBytes(packet){
 const compressed=bytes(packet.modelGzip,9000000);
 const reader=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip")).getReader();
 const chunks=[];let size=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>9000000)throw Error("Model exceeds limit");chunks.push(value);}}
 finally{await reader.cancel().catch(()=>{});}
 const data=new Uint8Array(size);let offset=0;
 for(const chunk of chunks){data.set(chunk,offset);offset+=chunk.length;}
 if(await hash(data)!==packet.geometry.sha256)throw Error("Model source hash mismatch");
 const doc=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(data));
 if(doc.schema!=="swyrl-model-atelier-v1"||!Array.isArray(doc.parts)||doc.parts.length!==packet.geometry.parts||Object.hasOwn(doc,"model"))throw Error("Invalid native model");
 return data;
}

function openNativeLightbox(source){
 // Only open images sourced from a fully SHA-verified native checkpoint.
 if(!source?.naturalWidth||source.closest("[data-native-packet]")?.dataset.verified!=="true")return;
 const previousFocus=document.activeElement,previousOverflow=document.body.style.overflow;
 const overlay=el("div");overlay.dataset.nativeLightbox="true";
 overlay.setAttribute("role","dialog");overlay.setAttribute("aria-modal","true");
 overlay.setAttribute("aria-label","Enlarged native §E model capture");
 Object.assign(overlay.style,{position:"fixed",inset:"0",zIndex:"2147483600",
   background:"rgba(2,5,12,.97)",display:"flex",flexDirection:"column",
   alignItems:"stretch",justifyContent:"center",padding:"12px",gap:"8px"});
 const toolbar=el("div");Object.assign(toolbar.style,{display:"flex",gap:"10px",justifyContent:"space-between",alignItems:"center"});
 toolbar.style.color="#f0edff";
 const title=el("strong",source.dataset.nativeView==="wireframe"?"Native §E wireframe":"Native §E material views");
 const close=el("button","Close ×");close.type="button";close.setAttribute("aria-label","Close enlarged render");
 toolbar.append(title,close);
 const stage=el("div");stage.dataset.nativeZoomStage="true";
 Object.assign(stage.style,{position:"relative",flex:"1",minHeight:"0",
   overflow:"hidden",touchAction:"none",display:"flex",alignItems:"center",
   justifyContent:"center",cursor:"grab"});
 const big=el("img");big.src=source.src;big.alt=source.alt;
 Object.assign(big.style,{display:"block",maxWidth:"100%",maxHeight:"100%",width:"auto",
   height:"auto",objectFit:"contain",transformOrigin:"center center",userSelect:"none",pointerEvents:"none"});
 let target=big;
 const angle=source.parentNode.dataset.nativeFrame;
 if(viewAngles.includes(angle)){
   title.textContent=(source.dataset.nativeView==="previous"?"Previous · ":"§E · ")+viewNames[viewAngles.indexOf(angle)];
   target=el("div");target.className="native-frame";target.append(big);
   stage.append(target);
   target.style.width="min(100%, calc((100dvh - 98px) * 384 / 332))";
   const crop=()=>cropCapture(target,big,angle);
   if(big.naturalWidth)crop();else big.addEventListener("load",crop,{once:true});
 }else stage.append(big);
 overlay.append(toolbar,stage);
 let zoom=1,offsetX=0,offsetY=0,lastPinch=null;
 const pointers=new Map();
 const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 const paint=()=>{target.style.transform="translate("+offsetX+"px,"+offsetY+"px) scale("+zoom+")";};
 const shiftZoom=ratio=>{const next=clamp(zoom*ratio,1,8);zoom=next;
   if(next===1){offsetX=0;offsetY=0;}paint();};
 const distance=()=>{const a=Array.from(pointers.values());return a.length>=2?Math.hypot(a[0].x-a[1].x,a[0].y-a[1].y):null;};
 stage.addEventListener("pointerdown",e=>{
   if(e.button!==undefined&&e.button!==0)return;
   pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
   stage.setPointerCapture?.(e.pointerId);lastPinch=distance();
   stage.style.cursor="grabbing";e.preventDefault();
 });
 stage.addEventListener("pointermove",e=>{
   const old=pointers.get(e.pointerId);if(!old)return;
   pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
   if(pointers.size>=2){const d=distance();
     if(lastPinch&&d)shiftZoom(d/lastPinch);lastPinch=d;
   }else if(zoom>1){offsetX+=e.clientX-old.x;offsetY+=e.clientY-old.y;paint();}
   e.preventDefault();
 });
 const release=e=>{pointers.delete(e.pointerId);lastPinch=distance();if(!pointers.size)stage.style.cursor="grab";};
 stage.addEventListener("pointerup",release);stage.addEventListener("pointercancel",release);
 stage.addEventListener("wheel",e=>{e.preventDefault();shiftZoom(e.deltaY<0?1.15:1/1.15);},{passive:false});
 stage.addEventListener("dblclick",()=>shiftZoom(zoom>1?1/zoom:2));
 const onKey=e=>{if(e.key==="Tab"){e.preventDefault();close.focus();}else if(e.key==="Escape")dismiss();else if(e.key==="+"||e.key==="=")shiftZoom(1.2);else if(e.key==="-")shiftZoom(1/1.2);};
 const dismiss=()=>{document.removeEventListener("keydown",onKey);overlay.remove();
   document.body.style.overflow=previousOverflow;previousFocus?.focus?.();};
 close.onclick=dismiss;
 overlay.addEventListener("pointerdown",e=>{if(e.target===overlay)dismiss();});
 document.addEventListener("keydown",onKey);
 document.body.append(overlay);document.body.style.overflow="hidden";close.focus();
}
function enableNativeZoom(image){
 image.tabIndex=0;image.setAttribute("role","button");image.setAttribute("aria-label","Tap to enlarge this verified native render");
 image.style.cursor="zoom-in";image.addEventListener("click",()=>openNativeLightbox(image));
 image.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();openNativeLightbox(image);}});
}

// Open only on request. Removing the mount releases its WebGL resources
// through the same observer used for device-local model previews.
function addViewport(img,getSource,name){
 const toggle=el("button","Open 3D view");
 toggle.type="button";toggle.setAttribute("aria-expanded","false");
 const slot=el("div");
 slot.style.minWidth="0";
 img.after(toggle,slot);
 toggle.onclick=async()=>{
  if(slot.firstChild){
   slot.replaceChildren();
   toggle.textContent="Open 3D view";toggle.setAttribute("aria-expanded","false");
   return;
  }
  const mount=el("div"),status=el("small","Loading checkpoint geometry…");
  mount.dataset.checkpointView="";
  mount.style.cssText="display:grid;grid-template-columns:minmax(0,1fr);gap:8px";
  status.setAttribute("role","status");
  mount.append(status);slot.append(mount);
  toggle.textContent="Close 3D view";toggle.setAttribute("aria-expanded","true");
  try{
   const file=new File([await getSource()],name,{type:"application/json"});
   await window.swrlzUpload.view(mount,file,status);
  }catch{
   status.textContent="Couldn’t open this model in 3D. Check WebGL support or download the editable JSON.";
  }
 };
}
// Enhance only a modeling log in an assistant response. The original list
// remains the accessible, exportable fallback for other Markdown clients.
const activities=new WeakMap(), activityQueue=new Set();
// Station can put the entire prose segment in a single pre-wrapped
// text node. Normalize just the modeling log, never interpreting HTML.
function plainActivity(node){
 if(!node.isConnected||node.childElementCount||node.closest("pre,[data-native-packet]"))return;
 const text=node.textContent,marker="**Modeling activity**\n\n";
 if(!text.includes(marker))return;
 const rows=text.split("\n"),at=rows.indexOf("**Modeling activity**");
 if(at<0||rows[at+1]!==""||!rows[at+2]?.startsWith("- "))return;
 const list=el("ul"),title=el("strong","Modeling activity");
 let end=at+2;
 while(rows[end]?.startsWith("- "))list.append(el("li",rows[end++].slice(2)));
 const prefix=rows.slice(0,at).join("\n").trimEnd();
 const tail=rows.slice(end).join("\n").trimStart();
 const label=tail.match(/^\*\*(Revision \d+|Checkpoint \d+|Restored checkpoint \d+|Restored starting model)\*\*/);
 node.replaceChildren(prefix,title,list);
 if(label)node.append(el("strong",label[1]),tail.slice(label[0].length));
 else if(tail)node.append(tail);
 activityQueue.add(list);
}
function activityCandidate(node){
 const base=node.nodeType===1?node:node.parentElement;
 if(!base||base.closest("pre,.native-activity,[data-native-packet]"))return;
 const prose=base.closest(".assistant-body .message-text");
 if(prose)plainActivity(prose);
 base.querySelectorAll(".assistant-body .message-text").forEach(plainActivity);
 const list=base.closest(".assistant-body ul");
 if(list)activityQueue.add(list);
 if(base.nodeType===1)base.querySelectorAll(".assistant-body ul").forEach(u=>activityQueue.add(u));
}
function presentActivity(list){
 if(!list.isConnected||!list.closest(".assistant-body"))return;
 let card=activities.get(list);
 if(!card){
   const header=list.previousElementSibling;
   if(!header||header.textContent.trim()!=="Modeling activity"||
      !(header.matches("strong")||header.matches("p")&&header.querySelector("strong")))return;
   const host=el("section"),bar=el("div"),name=el("strong","Modeling activity");
   const toggle=el("button","Steps"),current=el("div"),views=el("div"),meta=el("div");
   host.className="native-activity";bar.className="native-activity-bar";
   current.setAttribute("role","status");current.setAttribute("aria-atomic","true");
   toggle.type="button";toggle.setAttribute("aria-expanded","false");
   const expand=()=>{
     list.classList.toggle("native-log-closed");
     toggle.setAttribute("aria-expanded",String(!list.classList.contains("native-log-closed")));
   };
   toggle.onclick=expand;
   meta.className="native-activity-meta";views.className="native-activity-views";
   bar.append(name,toggle);host.append(bar,current,meta,views);
   list.before(host);header.hidden=true;
   list.classList.add("native-log","native-log-closed");
   card={host,current,views,meta,toggle};activities.set(list,card);
 }
 const lines=Array.from(list.children,node=>node.textContent.trim()).filter(Boolean);
 if(!lines.length)return;
 const latest=lines.at(-1);
 const summary=lines.findLast(v=>/^Checked \d+ parts|^Updated |^Removed |^Added |^Fitted reference/.test(v))||"";
 const capture=lines.findLastIndex(v=>/^Render finished material views/.test(v));
 const pass=lines.slice(capture);
 const states=["Front","Side","Rear","Three-quarter"];
 const labels=states.filter(v=>pass.includes(v+" view captured."));
 const key=[latest,lines.length,summary,capture,labels.join()].join("|");
 if(card.key===key)return;
 card.key=key;
 card.toggle.textContent=lines.length===1?"1 step":lines.length+" steps";
 card.current.textContent=latest;
 // Completed revisions have their own change summary directly below the log.
 card.meta.textContent=summary===latest||latest==="Verified JSON and views"?"":summary;
 card.views.replaceChildren();
 if(capture>=0){
   card.views.setAttribute("aria-label",labels.length+" of 4 material views captured");
   for(const label of states){
     const ok=labels.includes(label),tag=el("span",(ok?"✓ ":"")+label);
     if(ok)tag.className="done";
     card.views.append(tag);
   }
 }
}
// Keep using the exact verified image. A tile is a clipped viewport onto
// swrlz_native_worker.render's 384 × 332 cell grid, never a new image.
const viewAngles=["front","side","rear","three","face","profile"];
const viewNames=["Front","Side","Rear","Three-quarter","Face","Profile detail"];
function captureCount(img){
 return img.naturalWidth===768&&[664,996].includes(img.naturalHeight)?img.naturalHeight/166:0;
}
function cropCapture(frame,img,angle){
 const n=viewAngles.indexOf(angle);
 const crop=n>=0&&n<captureCount(img);
 frame.dataset.nativeFrame=crop?angle:"all";
 frame.style.aspectRatio=crop?"384 / 332":"auto";
 Object.assign(img.style,{position:crop?"absolute":"static",maxWidth:"none",maxHeight:"none",
   width:crop?"200%":"100%",height:"auto",display:"block",borderRadius:"0",
   left:crop&&n%2?"-100%":"0",top:crop?(-100*Math.floor(n/2))+"%":"0"});
 img.setAttribute("aria-label","Enlarge "+(img.dataset.nativeView==="previous"?"previous ":"")+
   (crop?viewNames[n].toLowerCase()+" view":"material views"));
}
function enableNativePicker(panel,img,finishLabel){
 const gallery=el("div"),frame=el("div"),picker=el("div");
 picker.dataset.nativeViewPicker="true";picker.setAttribute("role","group");
 picker.setAttribute("aria-label","Choose a captured view");
 gallery.className="native-gallery";frame.className="native-frame";
 img.before(picker,gallery);gallery.append(frame);frame.append(img);
 const init=()=>{
   const count=captureCount(img);
   if(!count){picker.remove();return;}
   const select=angle=>{
     for(const button of picker.children)button.setAttribute("aria-pressed",String(button.dataset.nativeAngle===angle));
     const prior=gallery.querySelector('img[data-native-view="previous"]');
     cropCapture(frame,img,angle);
     if(prior)cropCapture(prior.parentNode,prior,angle);
     finishLabel.textContent=angle==="all"?"Material views":"Material views · "+viewNames[viewAngles.indexOf(angle)];
   };
   for(let i=-1;i<count;i++){
     const angle=viewAngles[i]||"all",button=el("button",viewNames[i]||"All views");
     button.type="button";button.dataset.nativeAngle=angle;button.onclick=()=>select(angle);
     picker.append(button);
   }
   select("all");
 };
 if(img.naturalWidth)init();else img.addEventListener("load",init,{once:true});
 return gallery;
}
function compareParent(panel,p,img){
 const parent=p.lineage?.parentSha256;
 if(!/^[a-f0-9]{64}$/.test(parent)||parent===p.geometry.sha256)return;
 const list=panel.closest("#messageList");
 if(!list)return;
 const original=Array.from(list.querySelectorAll('[data-native-packet][data-verified=true]')).find(
   n=>n.dataset.nativeDigest===parent&&(n.compareDocumentPosition(panel)&Node.DOCUMENT_POSITION_FOLLOWING));
 const previous=original?.querySelector('img[data-native-view="material"]');
 if(!previous||panel.dataset.compareReady)return;
 panel.dataset.compareReady="true";
 const gallery=img.closest(".native-gallery"),button=el("button","Compare with previous render");
 const view=el("div"),current=img.parentNode;
 view.className="native-frame";
 button.type="button";button.setAttribute("aria-expanded","false");
 button.onclick=()=>{
   const opened=view.isConnected;
   if(opened){
     view.remove();view.replaceChildren();delete current.dataset.nativeVersion;
   }else{
     const before=el("img");before.alt="Previous version · material views";before.dataset.nativeView="previous";
     view.dataset.nativeVersion="Previous version";current.dataset.nativeVersion="This revision";
     view.append(before);gallery.prepend(view);
     enableNativeZoom(before);
     const sync=()=>cropCapture(view,before,current.dataset.nativeFrame);
     before.addEventListener("load",sync,{once:true});before.src=previous.src;
     if(before.naturalWidth)sync();
   }
   button.setAttribute("aria-expanded",String(!opened));
   button.textContent=opened?"Compare with previous render":"Hide previous render";
 };
 gallery.before(button);
}
function render(code){
 if(seen.has(code))return;
 const raw=code.textContent.trim();
 if(raw.length>MAX||!raw.startsWith("{")||!raw.slice(0,300).includes(SCHEMA))return;
 let p;try{p=JSON.parse(raw);}catch(_){return;}
 if(p.schema!==SCHEMA)return;
 if(p.renderer!=="\u00a7E"||!["cube","sword","authored"].includes(p.family)||p.modelEncoding!=="gzip+base64"||!p.geometry||!Array.isArray(p.viewReceipts)||p.viewReceipts.length!==4){
  code.dataset.nativeError="Invalid native packet metadata";return;
 }
 if(!/^[a-f0-9]{64}$/.test(p.previewSha256)||!/^[a-f0-9]{64}$/.test(p.geometry.sha256)||!Number.isInteger(p.geometry.parts)||p.geometry.parts<1||p.geometry.parts>64){code.dataset.nativeError="Invalid native packet digest or part count";return;}
 let jpg,wire=null;try{jpg=bytes(p.previewJpeg,45000);if(jpg[0]!==255||jpg[1]!==216)throw Error("Invalid preview JPEG signature");if(p.wireframeJpeg!==undefined){if(!/^[a-f0-9]{64}$/.test(p.wireframeSha256))throw Error("Invalid wireframe digest");wire=bytes(p.wireframeJpeg,15000);if(wire[0]!==255||wire[1]!==216)throw Error("Invalid wireframe JPEG signature");}}catch(e){code.dataset.nativeError=String(e.message||e).slice(0,160);return;}
 const pre=code.closest("pre"),host=pre?.closest(".code-block")||pre?.parentElement;
 if(!host||!pre){code.dataset.nativeError="Missing native packet display container";return;}
 seen.add(code);
 const panel=el("section");panel.className="swrlz-native-packet-card";panel.dataset.nativePacket=SCHEMA;panel.dataset.verified="pending";
 Object.assign(panel.style,{display:"grid",gridTemplateColumns:"minmax(0,1fr)",gap:"10px",padding:"12px",border:"1px solid #9181cb66",borderRadius:"12px",background:"#141827"});
 const title=el("strong",String(p.name||"Native §E model").slice(0,120));title.className="native-title";panel.append(title);
 const note=el("div",(Number.isInteger(p.lineage?.revision)?"Revision "+p.lineage.revision+" · ":"")+p.geometry.parts+" editable parts · "+Number(p.geometry.triangles).toLocaleString()+" triangles · native §E capture");
 note.style.fontSize=".85em";note.className="native-note";panel.append(note);
 const wireLabel=el("strong","Wireframe");
 wireLabel.style.fontSize=".9em";
 const wireImg=el("img");wireImg.alt="Actual §E wireframe capture of the editable model before surface finishing.";wireImg.dataset.nativeView="wireframe";
 Object.assign(wireImg.style,{display:"block",width:"100%",maxWidth:"250px",height:"auto",borderRadius:"8px",margin:"0 auto"});

 const finishLabel=el("strong",wire?"Material views":"Native render");finishLabel.style.fontSize=".9em";panel.append(finishLabel);
 const img=el("img");img.alt="Four captured native §E viewport views: front, side, rear, and three-quarter.";img.dataset.nativeView="material";
 Object.assign(img.style,{display:"block",width:"100%",height:"auto",borderRadius:"8px"});panel.append(img);
 if(wire)panel.append(wireLabel,wireImg);
 const actions=el("div");Object.assign(actions.style,{display:"flex",flexWrap:"wrap",gap:"8px"});
 const download=el("button","Download editable §E JSON");download.className="native-primary";download.type="button";download.disabled=true;
 const preview=el("button","Save render views");preview.type="button";preview.disabled=true;
 const state=el("small","Verifying source and native captures…");actions.append(download,preview);if(wire){const saveWire=el("button","Save wireframe");saveWire.type="button";saveWire.disabled=true;saveWire.onclick=()=>save(new Blob([wire],{type:"image/jpeg"}),slug+"-wireframe.jpg");actions.append(saveWire);panel._enableWire=()=>{saveWire.disabled=false;};}panel.append(actions,state);

 // Checkpoint controls are attached only to the current owner-verified
 // request by the Station endpoint. Old renders remain viewable/downloadable.
 const cp=p.checkpoint;
 if(cp&&Number.isSafeInteger(cp.number)&&cp.number>=1){
   const heading=el("strong",cp.resumed?"Restored starting model":"Checkpoint "+cp.number+(cp.continuous?"":" / "+cp.maxCheckpoints));
   panel.insertBefore(heading,finishLabel);
   const quality=p.qualityReview||{};
   const feedback=el("div");
   feedback.textContent=({revise:"Suggested refinement",acceptable:"Visual review passed"})[quality.verdict]||"Visual review unavailable";
   feedback.textContent+=
     (quality.feedback?" · "+String(quality.feedback).slice(0,220):"");
   feedback.style.fontSize=".86em";
   panel.insertBefore(feedback,finishLabel);
   if(Array.isArray(quality.defects)&&quality.defects.length){
     const defects=el("ul");defects.setAttribute("aria-label","Geometry corrections to consider");
     quality.defects.slice(0,4).forEach(entry=>{if(typeof entry==="string"&&entry.trim())defects.append(el("li",entry.slice(0,180)));});
     Object.assign(defects.style,{margin:"0",paddingLeft:"18px",fontSize:".85em"});
     panel.insertBefore(defects,finishLabel);
   }
   const idOk=v=>typeof v==="string"&&/^[A-Za-z0-9._:-]{1,160}$/.test(v);
   if(idOk(cp.requestId)&&idOk(cp.threadId)){
     const controls=el("div");controls.dataset.nativeCheckpointControls="true";
     controls.dataset.request=cp.requestId;controls.dataset.thread=cp.threadId;
     if(code.closest("#messageList"))controls.hidden=true;
     Object.assign(controls.style,{display:"flex",gap:"8px",flexWrap:"wrap",alignItems:"center"});
     const pause=el("button","Pause at next checkpoint");
     const stop=el("button","Stop at next checkpoint");
     const clear=el("button","Clear scheduled stop");
     const steer=el("input");
     steer.type="text";steer.placeholder="Steer the next revision…";
     steer.maxLength=1000;steer.setAttribute("aria-label","Steer the next model revision");
     Object.assign(steer.style,{minWidth:"120px",flex:"1 1 180px",padding:"7px",color:"inherit",background:"transparent",border:"1px solid #9181cb66",borderRadius:"8px"});
     const sendSteer=el("button","Queue steering");
     const result=el("small","While the job is running, send a change for the next checkpoint. Once it ends, use a new chat message.");
     result.setAttribute("role","status");result.dataset.nativeControlResult="true";
     result.style.flexBasis="100%";
     const endpoint="/api/lalm_station/native-model-control";
     let busy=false;
     const report=(state,text)=>{result.dataset.state=state;result.textContent=text;};
     const update=()=>{
       controls.setAttribute("aria-busy",String(busy));
       for(const button of [pause,stop,clear])button.disabled=busy;
       sendSteer.disabled=busy||!steer.value.trim();
     };
     const submit=async(mode,instruction="")=>{
       if(busy)return;
       busy=true;update();
       report("sending",mode==="steer"?"Sending your direction…":"Sending checkpoint control…");
       const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),15000);
       try{
         const res=await fetch(endpoint,{method:"POST",credentials:"same-origin",cache:"no-store",
           signal:abort.signal,headers:{"Content-Type":"application/json"},
           body:JSON.stringify({requestId:cp.requestId,threadId:cp.threadId,mode,instruction})});
         const body=await res.json().catch(()=>null);
         if(body?.ok===false){
           const messages={
             NOT_ACTIVE_OWNER_JOB:"This job is no longer active here. Send a new chat message to continue.",
             STEERING_QUEUE_FULL:"The direction queue is full. Wait for the next checkpoint.",
             BODY_TOO_LARGE:"Shorten your direction and try again.",
             INVALID_STEERING:"Enter a shorter direction and try again.",
             OWNER_SYNC_UNAVAILABLE:"Couldn’t verify the running job. Try again in a moment."
           };
           report("error","No control was applied. "+(messages[body.code]||"Check the active job and try again."));
           return;
         }
         // A lost response cannot tell us whether the worker received this.
         if(!res.ok||body?.ok!==true||body.requestId!==cp.requestId||body.threadId!==cp.threadId||
            (mode==="steer"?!(Number.isSafeInteger(body.steeringQueued)&&body.steeringQueued>0):
             body.mode!==(mode==="clear"?"":mode)))throw Error("Unconfirmed checkpoint receipt");
         report("queued",mode==="steer"?"Queued for the next revision · "+instruction:
           mode==="clear"?"Scheduled checkpoint action cleared.":
           (mode==="pause_next"?"Pause":"Stop")+" scheduled after the next full render and visual inspection.");
         if(mode==="steer"&&steer.value.trim()===instruction)steer.value="";
       }catch{report("unknown","Couldn’t confirm delivery. Check the next worker update before trying again.");}
       finally{clearTimeout(timer);busy=false;update();}
     };
     steer.addEventListener("input",update);update();
     pause.onclick=()=>submit("pause_next");
     stop.onclick=()=>submit("stop_next");
     clear.onclick=()=>submit("clear");
     sendSteer.onclick=()=>{if(steer.value.trim())submit("steer",steer.value.trim());};
     steer.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing){e.preventDefault();sendSteer.click();}});
     const help=el("strong","Adjust the next revision");
     help.style.flexBasis="100%";
     controls.append(help,steer,sendSteer,result,pause,stop,clear);panel.append(controls);
   }
 }

 const slug=String(p.name||"native-model").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,70)||"native-model";
 const name=slug+(Number.isInteger(p.lineage?.revision)?"-v"+p.lineage.revision:"")+".model.json";
 download.onclick=async()=>{download.disabled=true;try{save(new Blob([await verifyPacket(raw,p,jpg,wire)],{type:"application/json"}),name);state.textContent="Native source verified and prepared.";}catch(e){state.textContent=String(e.message||e);}finally{download.disabled=false;}};
 preview.onclick=()=>save(new Blob([jpg],{type:"image/jpeg"}),slug+"-native-views.jpg");
 pre.parentElement.insertBefore(panel,pre);pre.hidden=true;
 const head=host.querySelector(".code-head");if(head)head.hidden=true;
 verifyPacket(raw,p,jpg,wire).then(()=>{
  if(wire){wireImg.src="data:image/jpeg;base64,"+p.wireframeJpeg;panel._enableWire?.();}
  // A data URL is created solely from verified JPEG bytes, never arbitrary URI.
  img.src="data:image/jpeg;base64,"+p.previewJpeg;download.disabled=false;preview.disabled=false;
  if(wire)enableNativeZoom(wireImg);
  enableNativeZoom(img);
  const gallery=enableNativePicker(panel,img,finishLabel);
  addViewport(gallery,()=>verifyPacket(raw,p,jpg,wire),name);
  const q=p.qualityReview;
  const quality=q?.correction==="captured"?"initial draft reviewed; refinement captured (not re-reviewed)":q?.verdict==="revise"?"Vision recommends further refinement":q?.verdict==="acceptable"?"first-pass Vision review completed":q?.verdict==="unavailable"?"Vision review unavailable":"visual quality review pending";
  state.textContent=(wire?"Verified JSON and views · "+p.textureReceipt.parts+" textured parts":"Verified JSON and preview")+(q&&!cp?" · "+quality:"");
  panel.dataset.verified="true";
  panel.dataset.nativeDigest=p.geometry.sha256;
  if(p.lineage?.parentSha256){
    panel.dataset.nativeParent=p.lineage.parentSha256;
    panel._compareParent=()=>compareParent(panel,p,img);
    panel._compareParent();
  }
  // Earlier and later packets may finish digest verification out of order.
  const list=panel.closest("#messageList");
  if(list)for(const other of list.querySelectorAll('[data-native-packet][data-verified=true]')){
    if(other.dataset.nativeParent===p.geometry.sha256)other._compareParent?.();
  }
 }).catch(e=>{state.textContent="Artifact verification failed: "+String(e.message||e);pre.hidden=false;if(head)head.hidden=false;panel.dataset.verified="false";});
}
// Examine only new/changed code nodes, not every historical code block
// on each streamed token, UI animation, or packet verification update.
let pending=false;
const candidates=new Set();
function add(code){if(code&&!seen.has(code))candidates.add(code);}
function collect(node){
 activityCandidate(node);
 if(node.nodeType!==1){add(node.parentElement?.closest("pre code"));return;}
 add(node.closest("pre code"));
 node.querySelectorAll("pre code").forEach(add);
}
function scan(){
 pending=false;
 for(const list of activityQueue)presentActivity(list);
 activityQueue.clear();
 const batch=Array.from(candidates);candidates.clear();
 for(const code of batch){if(!code.isConnected||seen.has(code))continue;
  try{render(code);}catch(e){code.dataset.nativeError=String(e.message||e).slice(0,160);}
 }
}
function queue(){if((candidates.size||activityQueue.size)&&!pending){pending=true;requestAnimationFrame(scan);}}
new MutationObserver(records=>{
 for(const record of records){
  if(record.target.nodeType===3||record.target.matches?.("ul,li"))activityCandidate(record.target);
  if(record.type==="characterData")add(record.target.parentElement?.closest("pre code"));
  else{
   add(record.target.nodeType===1?record.target.closest("pre code"):null);
   for(const node of record.addedNodes)collect(node);
  }
 }
 queue();
}).observe(document.body,{childList:true,subtree:true,characterData:true});
document.querySelectorAll(".assistant-body .message-text").forEach(plainActivity);
document.querySelectorAll(".assistant-body ul").forEach(u=>activityQueue.add(u));
document.querySelectorAll("pre code").forEach(add);queue();
})();
