#!/usr/bin/env python3
"""Build a scoped, sealed OVH texture-queue candidate. Original model data is not rewritten."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.deploy/engine-runtime/payload'
JS='swrlz-engine-v11.552.js'
def rec(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def once(s,old,new):
    if s.count(old)!=1:raise ValueError('Unexpected source anchor: '+old[:100])
    return s.replace(old,new,1)

QUEUE=r"""
/* SE613_TEXTURE_QUEUE_BEGIN */
const se613Groups=new Map();
let se613Busy=false,se613Timer=null,se613Doc=null,se613BudgetCap=2048,se613Placeholder=null;
let se613Decoded=0,se613Failed=0,se613Peak=0;
function se613Mobile(){return /Android|iPhone|iPad|Quest|Mobile/i.test(navigator.userAgent||"")||(navigator.deviceMemory>0&&navigator.deviceMemory<=4)}
function se613Cap(part){
 const gpu=Math.max(64,Math.min(8192,renderer2?.capabilities?.maxTextureSize||8192));
 const selected=part?.uvPaintMaxSize||8192;
 if(!se613Mobile())return Math.min(gpu,selected);
 const doc=model();
 if(doc!==se613Doc){
  se613Doc=doc;const distinct=new Map();
  for(const p of doc?.parts||[]){if(!p?.uvPaintPNG)continue;let sizes=distinct.get(p.uvPaintPNG);if(!sizes)distinct.set(p.uvPaintPNG,sizes=new Set());sizes.add(p.uvPaintMaxSize||8192)}
  let count=0;for(const sizes of distinct.values())count+=sizes.size;
  // CPU pixels + GPU RGBA mip chain, conservative 10 bytes/texel estimate.
  const dim=Math.sqrt((192*1024*1024)/(10*Math.max(1,count)));
  se613BudgetCap=Math.max(64,Math.min(2048,2**Math.floor(Math.log2(dim))));
 }
 return Math.min(gpu,selected,se613BudgetCap);
}
function se613Size(w,h,cap){const f=Math.min(1,cap/Math.max(w,h));return [Math.max(1,Math.round(w*f)),Math.max(1,Math.round(h*f))]}
function se613White(){
 if(!se613Placeholder){se613Placeholder=document.createElement("canvas");se613Placeholder.width=se613Placeholder.height=1;const ctx=se613Placeholder.getContext("2d");ctx.fillStyle="#ffffff";ctx.fillRect(0,0,1,1)}
 return se613Placeholder;
}
function se613Texture(part){
 const uri=part.uvPaintPNG,cap=se613Cap(part);
 let sizes=se613Groups.get(uri);if(!sizes)se613Groups.set(uri,sizes=new Map());
 let g=sizes.get(cap);if(!g){g={uri,cap,source:new THREE.Source(se613White()),members:new Set(),state:"queued"};sizes.set(cap,g)}
 // A shared Source shares decoded pixels and compatible GPU storage; each
 // Texture still owns its own offset/repeat/rotation and disposal lifecycle.
 const tex=new THREE.Texture();tex.source=g.source;g.members.add(tex);tex.needsUpdate=true;
 tex.addEventListener("dispose",()=>{
  g.members.delete(tex);
  if(!g.members.size){if(sizes.get(cap)===g)sizes.delete(cap);if(!sizes.size&&se613Groups.get(uri)===sizes)se613Groups.delete(uri);g.source.data=se613White()}
 });
 se613Kick();return tex;
}
function se613ActiveMaps(){
 const active=new Set();
 if(!modelRoot2||modelRoot2.visible===false)return active;
 for(const mesh of modelRoot2.children){
  if(!mesh?.isMesh||mesh.visible===false)continue;
  for(const mat of Array.isArray(mesh.material)?mesh.material:[mesh.material])if(mat?.map)active.add(mat.map);
 }
 return active;
}
function se613Wanted(g,active){for(const t of g.members)if(active.has(t))return t;return null}
function se613Next(){
 const active=se613ActiveMaps();
 for(const sizes of se613Groups.values())for(const g of sizes.values())if(g.state==="queued"&&se613Wanted(g,active))return g;
 return null;
}
function se613Kick(){
 if(se613Busy||se613Timer!==null)return;
 se613Timer=setTimeout(()=>{se613Timer=null;void se613Pump()},100);
}
async function se613Header(blob){
 const a=new Uint8Array(await blob.slice(0,262144).arrayBuffer());
 if(a.length>=24&&a[0]===137&&a[1]===80&&a[2]===78&&a[3]===71){const v=new DataView(a.buffer);return [v.getUint32(16),v.getUint32(20)]}
 if(a[0]===255&&a[1]===216){
  let i=2;
  while(i+3<a.length){
   if(a[i++]!==255)break;
   while(a[i]===255)i++;
   const m=a[i++];if(m===218||m===217)break;
   if(m===1||(m>=208&&m<=215))continue;
   const len=(a[i]<<8)|a[i+1];if(len<2||i+len>a.length)break;
   if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(m)&&len>=7)return [(a[i+5]<<8)|a[i+6],(a[i+3]<<8)|a[i+4]];
   i+=len;
  }
 }
 return null;
}
function se613LoadImage(uri){
 return new Promise((resolve,reject)=>{
  const img=new Image();
  const timer=setTimeout(()=>{img.onload=img.onerror=null;img.src="";reject(Error("Texture decode timed out"))},30000);
  img.onload=()=>{clearTimeout(timer);resolve(img)};
  img.onerror=()=>{clearTimeout(timer);reject(Error("Texture decode failed"))};
  img.src=uri;
 });
}
function se613Canvas(image,w,h){
 const canvas=document.createElement("canvas");canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext("2d",{alpha:true});if(!ctx)throw Error("Texture preview canvas unavailable");
 ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality="high";ctx.drawImage(image,0,0,w,h);
 return canvas;
}
async function se613Decode(g){
 // Prefer decoder resize when source dimensions are known. Never upload an
 // uncapped image after a failed resize. Only one image is decoded at a time.
 if(typeof createImageBitmap==="function"){
  const blob=await (await fetch(g.uri)).blob();
  const dim=await se613Header(blob);
  if(dim&&dim[0]>0&&dim[1]>0&&Math.max(...dim)>g.cap){
   const [w,h]=se613Size(...dim,g.cap);
   const bitmap=await createImageBitmap(blob,{resizeWidth:w,resizeHeight:h,resizeQuality:"high"});
   try{return se613Canvas(bitmap,w,h)}finally{bitmap.close()}
  }
 }
 const image=await se613LoadImage(g.uri);
 const w=image.naturalWidth,h=image.naturalHeight;
 if(!w||!h)throw Error("Empty texture");
 if(Math.max(w,h)<=g.cap)return image;
 try{return se613Canvas(image,...se613Size(w,h,g.cap))}finally{image.src=""}
}
async function se613Pump(){
 if(se613Busy)return;
 const g=se613Next();if(!g)return;
 se613Busy=true;se613Peak=Math.max(se613Peak,1);g.state="decoding";
 try{
  const pixels=await se613Decode(g);
  if(!g.members.size)return;
  g.source.data=pixels;for(const tex of g.members)tex.needsUpdate=true;
  g.state="ready";se613Decoded++;
  const visible=se613Wanted(g,se613ActiveMaps());
  if(visible&&renderer2?.initTexture&&!(renderer2.getContext?.()?.isContextLost?.()))renderer2.initTexture(visible);
  atelierHDDirty=true;
 }catch(error){
  g.state="failed";se613Failed++;console.warn("§E texture queue:",String(error?.message||error));
 }finally{se613Busy=false;se613Kick()}
}
window.SWYRL_ENGINE_TEXTURE_QUEUE=Object.freeze({inspect(){
 let queued=0,ready=0,failed=0,groups=0,instances=0;
 for(const sizes of se613Groups.values())for(const g of sizes.values()){groups++;instances+=g.members.size;if(g.state==="queued")queued++;if(g.state==="ready")ready++;if(g.state==="failed")failed++}
 return {groups,instances,queued,ready,failed,decoding:se613Busy?1:0,decodedTotal:se613Decoded,failedTotal:se613Failed,peakConcurrent:se613Peak,mobilePreviewCap:se613Mobile()?se613BudgetCap:null};
}});
/* SE613_TEXTURE_QUEUE_END */
"""
def patch(s):
    if '/* SE613_TEXTURE_QUEUE_REV2 */' in s: return s
    if '/* SE613_TEXTURE_QUEUE_BEGIN */' in s:
        a=s.index('/* SE613_TEXTURE_QUEUE_BEGIN */')
        end='/* SE613_TEXTURE_QUEUE_END */'
        b=s.index(end,a)+len(end)
        return s[:a]+"/* SE613_TEXTURE_QUEUE_BEGIN */\nconst se613Groups=new Map();\nlet se613Busy=false,se613Timer=null,se613Doc=null,se613BudgetCap=2048,se613Placeholder=null;\nlet se613Replacing=false;\nlet se613Decoded=0,se613Failed=0,se613Peak=0;\nfunction se613Mobile(){return /Android|iPhone|iPad|Quest|Mobile/i.test(navigator.userAgent||\"\")||(navigator.deviceMemory>0&&navigator.deviceMemory<=4)}\nfunction se613Cap(part){\n const gpu=Math.max(64,Math.min(8192,renderer2?.capabilities?.maxTextureSize||8192));\n const selected=part?.uvPaintMaxSize||8192;\n if(!se613Mobile())return Math.min(gpu,selected);\n const doc=model();\n if(doc!==se613Doc){\n  se613Doc=doc;const distinct=new Map();\n  for(const p of doc?.parts||[]){if(!p?.uvPaintPNG)continue;let sizes=distinct.get(p.uvPaintPNG);if(!sizes)distinct.set(p.uvPaintPNG,sizes=new Set());sizes.add(p.uvPaintMaxSize||8192)}\n  let count=0;for(const sizes of distinct.values())count+=sizes.size;\n  // CPU pixels + GPU RGBA mip chain, conservative 10 bytes/texel estimate.\n  const dim=Math.sqrt((96*1024*1024)/(10*Math.max(1,count)));\n  se613BudgetCap=Math.max(64,Math.min(2048,2**Math.floor(Math.log2(dim))));\n }\n return Math.min(gpu,selected,se613BudgetCap);\n}\nfunction se613Size(w,h,cap){const f=Math.min(1,cap/Math.max(w,h));return [Math.max(1,Math.round(w*f)),Math.max(1,Math.round(h*f))]}\nfunction se613White(){\n if(!se613Placeholder){se613Placeholder=document.createElement(\"canvas\");se613Placeholder.width=se613Placeholder.height=1;const ctx=se613Placeholder.getContext(\"2d\");ctx.fillStyle=\"#ffffff\";ctx.fillRect(0,0,1,1)}\n return se613Placeholder;\n}\nfunction se613Texture(part){\n const uri=part.uvPaintPNG,cap=se613Cap(part);\n let sizes=se613Groups.get(uri);if(!sizes)se613Groups.set(uri,sizes=new Map());\n let g=sizes.get(cap);if(!g){g={uri,cap,source:new THREE.Source(se613White()),members:new Set(),state:\"queued\"};sizes.set(cap,g)}\n // A shared Source shares decoded pixels and compatible GPU storage; each\n // Texture still owns its own offset/repeat/rotation and disposal lifecycle.\n const tex=new THREE.Texture();tex.source=g.source;g.members.add(tex);tex.needsUpdate=true;\n tex.addEventListener(\"dispose\",()=>{\n  if(se613Replacing)return;\n  g.members.delete(tex);\n  if(!g.members.size){if(sizes.get(cap)===g)sizes.delete(cap);if(!sizes.size&&se613Groups.get(uri)===sizes)se613Groups.delete(uri);g.source.data=se613White()}\n });\n se613Kick();return tex;\n}\nfunction se613ActiveMaps(){\n const active=new Set();\n if(!modelRoot2||modelRoot2.visible===false)return active;\n for(const mesh of modelRoot2.children){\n  if(!mesh?.isMesh||mesh.visible===false)continue;\n  for(const mat of Array.isArray(mesh.material)?mesh.material:[mesh.material])if(mat?.map)active.add(mat.map);\n }\n return active;\n}\nfunction se613Wanted(g,active){for(const t of g.members)if(active.has(t))return t;return null}\nfunction se613Next(){\n const active=se613ActiveMaps();\n for(const sizes of se613Groups.values())for(const g of sizes.values())if(g.state===\"queued\"&&se613Wanted(g,active))return g;\n if(active.size)for(const sizes of se613Groups.values())for(const g of sizes.values())if(g.state===\"queued\"&&g.members.size)return g;\n return null;\n}\nfunction se613Kick(){\n if(se613Busy||se613Timer!==null)return;\n se613Timer=setTimeout(()=>{se613Timer=null;void se613Pump()},100);\n}\nasync function se613Header(blob){\n const a=new Uint8Array(await blob.slice(0,262144).arrayBuffer());\n if(a.length>=24&&a[0]===137&&a[1]===80&&a[2]===78&&a[3]===71){const v=new DataView(a.buffer);return [v.getUint32(16),v.getUint32(20)]}\n if(a[0]===255&&a[1]===216){\n  let i=2;\n  while(i+3<a.length){\n   if(a[i++]!==255)break;\n   while(a[i]===255)i++;\n   const m=a[i++];if(m===218||m===217)break;\n   if(m===1||(m>=208&&m<=215))continue;\n   const len=(a[i]<<8)|a[i+1];if(len<2||i+len>a.length)break;\n   if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(m)&&len>=7)return [(a[i+5]<<8)|a[i+6],(a[i+3]<<8)|a[i+4]];\n   i+=len;\n  }\n }\n return null;\n}\nfunction se613LoadImage(uri){\n return new Promise((resolve,reject)=>{\n  const img=new Image();\n  const timer=setTimeout(()=>{img.onload=img.onerror=null;img.src=\"\";reject(Error(\"Texture decode timed out\"))},30000);\n  img.onload=()=>{clearTimeout(timer);resolve(img)};\n  img.onerror=()=>{clearTimeout(timer);reject(Error(\"Texture decode failed\"))};\n  img.src=uri;\n });\n}\nfunction se613Canvas(image,w,h){\n const canvas=document.createElement(\"canvas\");canvas.width=w;canvas.height=h;\n const ctx=canvas.getContext(\"2d\",{alpha:true});if(!ctx)throw Error(\"Texture preview canvas unavailable\");\n ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality=\"high\";ctx.drawImage(image,0,0,w,h);\n return canvas;\n}\nasync function se613Decode(g){\n // Prefer decoder resize when source dimensions are known. Never upload an\n // uncapped image after a failed resize. Only one image is decoded at a time.\n if(typeof createImageBitmap===\"function\"){\n  const blob=await (await fetch(g.uri)).blob();\n  const dim=await se613Header(blob);\n  if(dim&&dim[0]>0&&dim[1]>0&&Math.max(...dim)>g.cap){\n   const [w,h]=se613Size(...dim,g.cap);\n   const bitmap=await createImageBitmap(blob,{resizeWidth:w,resizeHeight:h,resizeQuality:\"high\"});\n   try{return se613Canvas(bitmap,w,h)}finally{bitmap.close()}\n  }\n }\n const image=await se613LoadImage(g.uri);\n const w=image.naturalWidth,h=image.naturalHeight;\n if(!w||!h)throw Error(\"Empty texture\");\n if(Math.max(w,h)<=g.cap)return image;\n try{return se613Canvas(image,...se613Size(w,h,g.cap))}finally{image.src=\"\"}\n}\nasync function se613Pump(){\n if(se613Busy)return;\n const g=se613Next();if(!g)return;\n se613Busy=true;se613Peak=Math.max(se613Peak,1);g.state=\"decoding\";\n try{\n  const pixels=await se613Decode(g);\n  if(!g.members.size)return;\n  // Release placeholder GPU allocation before assigning the final shared source.\n  const members=[...g.members];se613Replacing=true;\n  try{for(const tex of members)tex.dispose()}finally{se613Replacing=false}\n  g.source=new THREE.Source(pixels);for(const tex of members){tex.source=g.source;tex.needsUpdate=true}\n  g.state=\"ready\";se613Decoded++;\n  const visible=se613Wanted(g,se613ActiveMaps());\n  if((visible||g.members.size)&&renderer2?.initTexture&&!(renderer2.getContext?.()?.isContextLost?.()))renderer2.initTexture(visible||g.members.values().next().value);\n  atelierHDDirty=true;\n }catch(error){\n  g.state=\"failed\";se613Failed++;console.warn(\"§E texture queue:\",String(error?.message||error));\n }finally{se613Busy=false;se613Kick()}\n}\nwindow.SWYRL_ENGINE_TEXTURE_QUEUE=Object.freeze({inspect(){\n let queued=0,ready=0,failed=0,groups=0,instances=0;\n for(const sizes of se613Groups.values())for(const g of sizes.values()){groups++;instances+=g.members.size;if(g.state===\"queued\")queued++;if(g.state===\"ready\")ready++;if(g.state===\"failed\")failed++}\n return {groups,instances,queued,ready,failed,decoding:se613Busy?1:0,decodedTotal:se613Decoded,failedTotal:se613Failed,peakConcurrent:se613Peak,mobilePreviewCap:se613Mobile()?se613BudgetCap:null};\n}});\n/* SE613_TEXTURE_QUEUE_REV2 */\n/* SE613_TEXTURE_QUEUE_END */"+s[b:]
    for old,new in json.loads("[[\"const se336BaseMaterial=material;\",\"\\n/* SE613_TEXTURE_QUEUE_BEGIN */\\nconst se613Groups=new Map();\\nlet se613Busy=false,se613Timer=null,se613Doc=null,se613BudgetCap=2048,se613Placeholder=null;\\nlet se613Replacing=false;\\nlet se613Decoded=0,se613Failed=0,se613Peak=0;\\nfunction se613Mobile(){return /Android|iPhone|iPad|Quest|Mobile/i.test(navigator.userAgent||\\\"\\\")||(navigator.deviceMemory>0&&navigator.deviceMemory<=4)}\\nfunction se613Cap(part){\\n const gpu=Math.max(64,Math.min(8192,renderer2?.capabilities?.maxTextureSize||8192));\\n const selected=part?.uvPaintMaxSize||8192;\\n if(!se613Mobile())return Math.min(gpu,selected);\\n const doc=model();\\n if(doc!==se613Doc){\\n  se613Doc=doc;const distinct=new Map();\\n  for(const p of doc?.parts||[]){if(!p?.uvPaintPNG)continue;let sizes=distinct.get(p.uvPaintPNG);if(!sizes)distinct.set(p.uvPaintPNG,sizes=new Set());sizes.add(p.uvPaintMaxSize||8192)}\\n  let count=0;for(const sizes of distinct.values())count+=sizes.size;\\n  // CPU pixels + GPU RGBA mip chain, conservative 10 bytes/texel estimate.\\n  const dim=Math.sqrt((96*1024*1024)/(10*Math.max(1,count)));\\n  se613BudgetCap=Math.max(64,Math.min(2048,2**Math.floor(Math.log2(dim))));\\n }\\n return Math.min(gpu,selected,se613BudgetCap);\\n}\\nfunction se613Size(w,h,cap){const f=Math.min(1,cap/Math.max(w,h));return [Math.max(1,Math.round(w*f)),Math.max(1,Math.round(h*f))]}\\nfunction se613White(){\\n if(!se613Placeholder){se613Placeholder=document.createElement(\\\"canvas\\\");se613Placeholder.width=se613Placeholder.height=1;const ctx=se613Placeholder.getContext(\\\"2d\\\");ctx.fillStyle=\\\"#ffffff\\\";ctx.fillRect(0,0,1,1)}\\n return se613Placeholder;\\n}\\nfunction se613Texture(part){\\n const uri=part.uvPaintPNG,cap=se613Cap(part);\\n let sizes=se613Groups.get(uri);if(!sizes)se613Groups.set(uri,sizes=new Map());\\n let g=sizes.get(cap);if(!g){g={uri,cap,source:new THREE.Source(se613White()),members:new Set(),state:\\\"queued\\\"};sizes.set(cap,g)}\\n // A shared Source shares decoded pixels and compatible GPU storage; each\\n // Texture still owns its own offset/repeat/rotation and disposal lifecycle.\\n const tex=new THREE.Texture();tex.source=g.source;g.members.add(tex);tex.needsUpdate=true;\\n tex.addEventListener(\\\"dispose\\\",()=>{\\n  if(se613Replacing)return;\\n  g.members.delete(tex);\\n  if(!g.members.size){if(sizes.get(cap)===g)sizes.delete(cap);if(!sizes.size&&se613Groups.get(uri)===sizes)se613Groups.delete(uri);g.source.data=se613White()}\\n });\\n se613Kick();return tex;\\n}\\nfunction se613ActiveMaps(){\\n const active=new Set();\\n if(!modelRoot2||modelRoot2.visible===false)return active;\\n for(const mesh of modelRoot2.children){\\n  if(!mesh?.isMesh||mesh.visible===false)continue;\\n  for(const mat of Array.isArray(mesh.material)?mesh.material:[mesh.material])if(mat?.map)active.add(mat.map);\\n }\\n return active;\\n}\\nfunction se613Wanted(g,active){for(const t of g.members)if(active.has(t))return t;return null}\\nfunction se613Next(){\\n const active=se613ActiveMaps();\\n for(const sizes of se613Groups.values())for(const g of sizes.values())if(g.state===\\\"queued\\\"&&se613Wanted(g,active))return g;\\n if(active.size)for(const sizes of se613Groups.values())for(const g of sizes.values())if(g.state===\\\"queued\\\"&&g.members.size)return g;\\n return null;\\n}\\nfunction se613Kick(){\\n if(se613Busy||se613Timer!==null)return;\\n se613Timer=setTimeout(()=>{se613Timer=null;void se613Pump()},100);\\n}\\nasync function se613Header(blob){\\n const a=new Uint8Array(await blob.slice(0,262144).arrayBuffer());\\n if(a.length>=24&&a[0]===137&&a[1]===80&&a[2]===78&&a[3]===71){const v=new DataView(a.buffer);return [v.getUint32(16),v.getUint32(20)]}\\n if(a[0]===255&&a[1]===216){\\n  let i=2;\\n  while(i+3<a.length){\\n   if(a[i++]!==255)break;\\n   while(a[i]===255)i++;\\n   const m=a[i++];if(m===218||m===217)break;\\n   if(m===1||(m>=208&&m<=215))continue;\\n   const len=(a[i]<<8)|a[i+1];if(len<2||i+len>a.length)break;\\n   if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(m)&&len>=7)return [(a[i+5]<<8)|a[i+6],(a[i+3]<<8)|a[i+4]];\\n   i+=len;\\n  }\\n }\\n return null;\\n}\\nfunction se613LoadImage(uri){\\n return new Promise((resolve,reject)=>{\\n  const img=new Image();\\n  const timer=setTimeout(()=>{img.onload=img.onerror=null;img.src=\\\"\\\";reject(Error(\\\"Texture decode timed out\\\"))},30000);\\n  img.onload=()=>{clearTimeout(timer);resolve(img)};\\n  img.onerror=()=>{clearTimeout(timer);reject(Error(\\\"Texture decode failed\\\"))};\\n  img.src=uri;\\n });\\n}\\nfunction se613Canvas(image,w,h){\\n const canvas=document.createElement(\\\"canvas\\\");canvas.width=w;canvas.height=h;\\n const ctx=canvas.getContext(\\\"2d\\\",{alpha:true});if(!ctx)throw Error(\\\"Texture preview canvas unavailable\\\");\\n ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality=\\\"high\\\";ctx.drawImage(image,0,0,w,h);\\n return canvas;\\n}\\nasync function se613Decode(g){\\n // Prefer decoder resize when source dimensions are known. Never upload an\\n // uncapped image after a failed resize. Only one image is decoded at a time.\\n if(typeof createImageBitmap===\\\"function\\\"){\\n  const blob=await (await fetch(g.uri)).blob();\\n  const dim=await se613Header(blob);\\n  if(dim&&dim[0]>0&&dim[1]>0&&Math.max(...dim)>g.cap){\\n   const [w,h]=se613Size(...dim,g.cap);\\n   const bitmap=await createImageBitmap(blob,{resizeWidth:w,resizeHeight:h,resizeQuality:\\\"high\\\"});\\n   try{return se613Canvas(bitmap,w,h)}finally{bitmap.close()}\\n  }\\n }\\n const image=await se613LoadImage(g.uri);\\n const w=image.naturalWidth,h=image.naturalHeight;\\n if(!w||!h)throw Error(\\\"Empty texture\\\");\\n if(Math.max(w,h)<=g.cap)return image;\\n try{return se613Canvas(image,...se613Size(w,h,g.cap))}finally{image.src=\\\"\\\"}\\n}\\nasync function se613Pump(){\\n if(se613Busy)return;\\n const g=se613Next();if(!g)return;\\n se613Busy=true;se613Peak=Math.max(se613Peak,1);g.state=\\\"decoding\\\";\\n try{\\n  const pixels=await se613Decode(g);\\n  if(!g.members.size)return;\\n  // Release placeholder GPU allocation before assigning the final shared source.\\n  const members=[...g.members];se613Replacing=true;\\n  try{for(const tex of members)tex.dispose()}finally{se613Replacing=false}\\n  g.source=new THREE.Source(pixels);for(const tex of members){tex.source=g.source;tex.needsUpdate=true}\\n  g.state=\\\"ready\\\";se613Decoded++;\\n  const visible=se613Wanted(g,se613ActiveMaps());\\n  if((visible||g.members.size)&&renderer2?.initTexture&&!(renderer2.getContext?.()?.isContextLost?.()))renderer2.initTexture(visible||g.members.values().next().value);\\n  atelierHDDirty=true;\\n }catch(error){\\n  g.state=\\\"failed\\\";se613Failed++;console.warn(\\\"§E texture queue:\\\",String(error?.message||error));\\n }finally{se613Busy=false;se613Kick()}\\n}\\nwindow.SWYRL_ENGINE_TEXTURE_QUEUE=Object.freeze({inspect(){\\n let queued=0,ready=0,failed=0,groups=0,instances=0;\\n for(const sizes of se613Groups.values())for(const g of sizes.values()){groups++;instances+=g.members.size;if(g.state===\\\"queued\\\")queued++;if(g.state===\\\"ready\\\")ready++;if(g.state===\\\"failed\\\")failed++}\\n return {groups,instances,queued,ready,failed,decoding:se613Busy?1:0,decodedTotal:se613Decoded,failedTotal:se613Failed,peakConcurrent:se613Peak,mobilePreviewCap:se613Mobile()?se613BudgetCap:null};\\n}});\\n/* SE613_TEXTURE_QUEUE_REV2 */\\n/* SE613_TEXTURE_QUEUE_END */\\nconst se336BaseMaterial=material;\"],[\"const texture=new THREE.TextureLoader().load(part.uvPaintPNG);\",\"const texture=se613Texture(part);\"],[\"const se472BaseMaterial=material;material=function(part){const mat2=se472BaseMaterial(part);if(!part?.uvPaintPNG||!mat2?.map?.isTexture)return mat2;const original=mat2.map;se472ApplyFiltering(original);const size=se472DisplaySize(part),selected2=part.uvPaintMaxSize||0;if(!selected2||!size||Math.max(size[0],size[1])>=Math.max(part.uvPaintSourceW,part.uvPaintSourceH))return mat2;const preview=se472ApplyFiltering(new THREE.Texture);preview.center.copy(original.center);preview.offset.copy(original.offset);preview.repeat.copy(original.repeat);preview.rotation=original.rotation;mat2.map=preview;mat2.needsUpdate=true;original.dispose();const image=new Image,expectedSource=part.uvPaintPNG;image.onload=()=>{if(mat2.map!==preview)return;try{const w=image.naturalWidth,h=image.naturalHeight;if(!w||!h)throw Error(\\\"Image has no dimensions.\\\");const factor=Math.min(1,selected2/Math.max(w,h));const canvas=document.createElement(\\\"canvas\\\");canvas.width=Math.max(1,Math.round(w*factor));canvas.height=Math.max(1,Math.round(h*factor));const ctx=canvas.getContext(\\\"2d\\\",{alpha:true});if(!ctx)throw Error(\\\"Unable to make a GPU texture preview.\\\");ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality=\\\"high\\\";ctx.drawImage(image,0,0,canvas.width,canvas.height);preview.image=canvas;preview.needsUpdate=true}catch(error){preview.image=image;preview.needsUpdate=true;status2(\\\"Display downscale failed; using original texture: \\\"+error.message,true)}};image.onerror=()=>{if(mat2.map===preview)status2(\\\"Unable to decode saved texture for display.\\\",true)};image.src=expectedSource;return mat2};\",\"const se472BaseMaterial=material;material=function(part){const mat2=se472BaseMaterial(part);if(part?.uvPaintPNG&&mat2?.map?.isTexture)se472ApplyFiltering(mat2.map);return mat2};\"],[\"wipeModel=function(){if(modelRoot2)for(const mesh of modelRoot2.children){const mats=Array.isArray(mesh.material)?mesh.material:[mesh.material];\",\"wipeModel=function(){se613Doc=null;if(modelRoot2)for(const mesh of modelRoot2.children){const mats=[...new Set([...(Array.isArray(mesh.material)?mesh.material:[mesh.material]),mesh.userData?.se455OriginalMaterial])];\"],[\"const isPreview=inspect().previewActive;if(isPreview){\",\"const isPreview=inspect().previewActive;if(modelRoot2){\"],[\"status2(\\\"Viewport \\\"+next+\\\" · display only; model and Undo unchanged.\\\");\",\"se613Kick();status2(\\\"Viewport \\\"+next+\\\" · display only; model and Undo unchanged.\\\");\"]]"):
        s=once(s,old,new)
    return s
TEST=r"""
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const s=fs.readFileSync(process.argv[1],"utf8");
const start=s.indexOf("/* SE613_TEXTURE_QUEUE_BEGIN */"),end=s.indexOf("/* SE613_TEXTURE_QUEUE_END */",start);
assert(start>=0&&end>start);
const ctx=vm.createContext({setTimeout,clearTimeout,console});
vm.runInContext('const navigator={userAgent:"Android"};const doc={parts:[{uvPaintPNG:"A"},{uvPaintPNG:"A"},{uvPaintPNG:"B"}]};const model=()=>doc;const modelRoot2={children:[]};let uploads=0,atelierHDDirty=false;const renderer2={capabilities:{maxTextureSize:8192},initTexture(){uploads++}};class Source{constructor(data){this.data=data}}class Texture{constructor(){this.listeners=[]}addEventListener(k,f){this.listeners.push(f)}dispose(){this.listeners.forEach(f=>f())}}const THREE={Source,Texture};const document={createElement(){return{getContext(){return{fillRect(){}}}}}};const window={};'+s.slice(start,end)+';globalThis.run=async()=>{let active=0,peak=0;se613Decode=async g=>{active++;peak=Math.max(peak,active);await new Promise(r=>setTimeout(r,15));active--;return {width:32,height:32}};const a=se613Texture(doc.parts[0]),b=se613Texture(doc.parts[1]),c=se613Texture(doc.parts[2]);if(a===b||a.source!==b.source||a.source===c.source)throw Error("dedup identity");await new Promise(r=>setTimeout(r,140));if(window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect().decodedTotal!==0)throw Error("decoded hidden textures");modelRoot2.children=[a,b,c].map(map=>({isMesh:true,material:{map}}));se613Kick();await new Promise(r=>setTimeout(r,450));const stats=window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect();a.dispose();b.dispose();c.dispose();return {stats,peak,uploads,remaining:window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect().groups,dirty:atelierHDDirty}};',ctx);
(async()=>{const r=await ctx.run();assert.equal(r.stats.groups,2);assert.equal(r.stats.instances,3);assert.equal(r.stats.ready,2);assert.equal(r.stats.mobilePreviewCap,2048);assert.equal(r.peak,1);assert.equal(r.uploads,2);assert.equal(r.remaining,0);assert.equal(r.dirty,true);console.log("TEXTURE_QUEUE_SERIAL_DEDUP_MOCK_PASS")})().catch(e=>{console.error(e);process.exitCode=1});
"""
def build(dest):
    m=json.loads((R/'manifest.json').read_text())
    assert not m['qaOnly'] and m['browserReceipt']['realStarterCard'],'Require sealed baseline'
    assert not m['qaOnly'],'Require sealed baseline'
    for rel,meta in m['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        assert rec(raw)==meta,rel
        if rel==JS:raw=patch(raw.decode()).encode()
        p=dest/'overlay'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);m['assets'][rel]=rec(raw)
    js=dest/'overlay'/JS;check=dest/'syntax-check.mjs';check.write_bytes(js.read_bytes())
    try:
        subprocess.run(['node','--check',str(check)],check=True)
        subprocess.run(['node','-e',TEST,str(js)],check=True)
    finally:check.unlink(missing_ok=True)
    m['priorBrowserReceipt']=m['browserReceipt'];m.pop('capturePlan',None);m['qaOnly']=True
    m['browserReceipt']={'realStarterCard':False,'errors':['Browser verification pending']}
    m['textureQueue']={'schema':'swrlz-serial-texture-queue-v1','concurrentDecodes':1,'deduplicateSources':True,'mobilePreviewBudgetMiB':96,'originalsPreserved':True,'visualApproval':False}
    (dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: ovh_texture_queue_candidate.py OUTPUT_DIRECTORY')
    dest=Path(sys.argv[1]).resolve()
    if dest==R.resolve() or dest.is_relative_to(R.resolve()):raise SystemExit('Use isolated output directory')
    dest.mkdir(parents=True,exist_ok=True);build(dest)
