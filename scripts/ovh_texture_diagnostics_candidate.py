#!/usr/bin/env python3
"""Repair placeholder GPU allocation and add on-device texture diagnostics."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
R=ROOT/'.deploy/engine-runtime/payload'
JS='swrlz-engine-v11.552.js'
def rec(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
QUEUE=r"""
/* SE613_TEXTURE_QUEUE_BEGIN */
const se613Groups=new Map();
let se613Busy=false,se613Timer=null,se613Doc=null,se613BudgetCap=2048,se613Placeholder=null;
let se613Decoded=0,se613Failed=0,se613Peak=0;
let se614Phase="idle",se614LastError="",se614LastSize="",se614LastReport="",se614Previous=null;
try{se614Previous=JSON.parse(localStorage.getItem("swrlz.texture.receipt.614")||"null")}catch(_){} 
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
 let g=sizes.get(cap);if(!g){g={uri,cap,source:new THREE.Source(se613White()),members:new Set(),state:"queued",rebinding:false,uploaded:false};sizes.set(cap,g)}
 // A shared Source shares decoded pixels and compatible GPU storage; each
 // Texture still owns its own offset/repeat/rotation and disposal lifecycle.
 const tex=new THREE.Texture();tex.source=g.source;g.members.add(tex);tex.needsUpdate=true;
 tex.onUpdate=()=>{if(g.state==="ready"&&tex.source===g.source){g.uploaded=true;se614Phase="uploaded";se614Refresh()}};
 tex.addEventListener("dispose",()=>{
  if(g.rebinding)return;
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
function se614Blob(uri){
 const comma=uri.indexOf(",");
 if(comma<0||!/^data:image\/(?:png|jpeg|jpg|webp);base64$/i.test(uri.slice(0,comma)))throw Error("Unsupported embedded image data");
 const type=uri.slice(5,uri.indexOf(";")),chunks=[];
 for(let i=comma+1;i<uri.length;i+=65536){const raw=atob(uri.slice(i,i+65536)),bytes=new Uint8Array(raw.length);for(let j=0;j<raw.length;j++)bytes[j]=raw.charCodeAt(j);chunks.push(bytes)}
 return new Blob(chunks,{type});
}
async function se613Decode(g){
 // Prefer decoder resize when source dimensions are known. Never upload an
 // uncapped image after a failed resize. Only one image is decoded at a time.
 if(typeof createImageBitmap==="function"){
  se614Phase="reading image bytes";se614Refresh();const blob=se614Blob(g.uri);
  const dim=await se613Header(blob);
  if(dim&&dim[0]>0&&dim[1]>0&&Math.max(...dim)>g.cap){
   const [w,h]=se613Size(...dim,g.cap);
   se614Phase="resizing image";se614LastSize=dim.join("x")+" → "+w+"x"+h;se614Refresh();const bitmap=await createImageBitmap(blob,{resizeWidth:w,resizeHeight:h,resizeQuality:"high"});
   try{return se613Canvas(bitmap,w,h)}finally{bitmap.close()}
  }
 }
 se614Phase="decoding image";se614Refresh();const image=await se613LoadImage(g.uri);
 const w=image.naturalWidth,h=image.naturalHeight;
 if(!w||!h)throw Error("Empty texture");
 if(Math.max(w,h)<=g.cap)return image;
 try{return se613Canvas(image,...se613Size(w,h,g.cap))}finally{image.src=""}
}
async function se613Pump(){
 if(se613Busy)return;
 const g=se613Next();if(!g)return;
 se613Busy=true;se613Peak=Math.max(se613Peak,1);g.state="decoding";se614Phase="decoding";se614LastError="";se614Refresh();
 try{
  const pixels=await se613Decode(g);
  if(!g.members.size)return;
  // Three r169 allocates immutable storage per Source/cache key. Dispose
  // placeholder GPU allocations before assigning a fresh shared Source.
  // The rebinding flag retains queue ownership during this internal disposal.
  g.rebinding=true;
  try{for(const tex of g.members)tex.dispose()}finally{g.rebinding=false}
  g.source=new THREE.Source(pixels);
  for(const tex of g.members){tex.source=g.source;tex.needsUpdate=true}
  g.state="ready";se613Decoded++;se614Phase="GPU upload";se614LastSize=(pixels.width||pixels.naturalWidth)+"x"+(pixels.height||pixels.naturalHeight);se614Refresh();
  const visible=se613Wanted(g,se613ActiveMaps());
  if(visible&&renderer2?.initTexture&&!(renderer2.getContext?.()?.isContextLost?.()))renderer2.initTexture(visible);
  atelierHDDirty=true;
 }catch(error){
  g.state="failed";se613Failed++;se614LastError=String(error?.message||error).replace(/data:image[^\s]+/gi,"[image]").slice(0,180);se614Phase="failed";console.warn("§E texture queue:",se614LastError);
 }finally{se613Busy=false;se614Refresh();se613Kick()}
}
window.SWYRL_ENGINE_TEXTURE_QUEUE=Object.freeze({inspect(){
 let queued=0,ready=0,failed=0,groups=0,instances=0,uploaded=0,activeGroups=0,activeUploaded=0;
 const active=se613ActiveMaps();
 for(const sizes of se613Groups.values())for(const g of sizes.values()){groups++;instances+=g.members.size;if(g.state==="queued")queued++;if(g.state==="ready")ready++;if(g.state==="failed")failed++;if(g.uploaded)uploaded++;if(se613Wanted(g,active)){activeGroups++;if(g.uploaded&&g.state==="ready")activeUploaded++}}
 return {build:"SE614",groups,instances,queued,ready,failed,uploaded,activeGroups,activeUploaded,phase:se614Phase,lastSize:se614LastSize,lastError:se614LastError,decoding:se613Busy?1:0,decodedTotal:se613Decoded,failedTotal:se613Failed,peakConcurrent:se613Peak,mobilePreviewCap:se613Mobile()?se613BudgetCap:null};
}});
function se614Refresh(){
 try{
  if(typeof window.SWYRL_ENGINE_TEXTURE_QUEUE?.inspect!=="function")return;
  const stats=window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect(),root=document.getElementById("se455ViewSwitch");
  if(!root)return;
  let box=document.getElementById("se614TextureStatus");
  if(!box){
   box=document.createElement("div");box.id="se614TextureStatus";box.style.cssText="position:relative;margin-top:3px;pointer-events:auto;z-index:3";
   const button=document.createElement("button");button.type="button";button.id="se614TextureToggle";button.style.cssText="font-size:10px;padding:3px 7px;min-height:22px;max-width:100%;color:#dce7ff;background:#17233b;border:1px solid #7991b4;border-radius:8px";
   const detail=document.createElement("div");detail.id="se614TextureDetail";detail.hidden=true;detail.style.cssText="position:absolute;top:100%;left:0;width:min(270px,72vw);white-space:pre-wrap;overflow-wrap:anywhere;font:11px/1.4 monospace;background:#101a2b;color:#e0eaff;padding:8px;border:1px solid #7991b4;border-radius:8px;z-index:99";
   button.addEventListener("click",e=>{e.stopPropagation();detail.hidden=!detail.hidden});box.addEventListener("pointerdown",e=>e.stopPropagation());box.append(button,detail);root.append(box);
  }
  const gl=renderer2?.getContext?.(),lost=!!gl?.isContextLost?.();
  const phase=lost?"context lost":stats.failed?"failed":stats.activeGroups&&stats.activeUploaded===stats.activeGroups?"uploaded":stats.decoding?"decoding":stats.activeGroups?"queued":"idle";
  box.dataset.se614State=phase;
  const btn=box.querySelector("button"),detail=box.querySelector("#se614TextureDetail");
  const label="TX614 "+stats.activeUploaded+"/"+stats.activeGroups+" · "+phase;
  if(btn.textContent!==label)btn.textContent=label;
  const report="SE614 | "+phase+"\nSources "+stats.groups+" / meshes "+stats.instances+"\nQueued "+stats.queued+" / decoded "+stats.ready+" / uploaded "+stats.uploaded+" / failed "+stats.failed+"\nStage: "+stats.phase+"\nPreview cap: "+(stats.mobilePreviewCap||"desktop")+"\nLast image: "+(stats.lastSize||"none")+"\nGPU textures: "+(renderer2?.info?.memory?.textures??"?")+"\nError: "+(stats.lastError||"none")+(se614Previous?"\nPrevious session: "+se614Previous.phase+" ("+se614Previous.activeUploaded+"/"+se614Previous.activeGroups+")":"");
  if(detail.textContent!==report)detail.textContent=report;
  if(stats.groups&&report!==se614LastReport){
   se614LastReport=report;
   try{localStorage.setItem("swrlz.texture.receipt.614",JSON.stringify({phase,activeUploaded:stats.activeUploaded,activeGroups:stats.activeGroups,stage:stats.phase,lastSize:stats.lastSize,lastError:stats.lastError}))}catch(_){}
  }
 }catch(_){}
}
setInterval(()=>{try{se614Refresh();if(!se613Busy&&se613Next())se613Kick()}catch(_){}},500);
/* SE613_TEXTURE_QUEUE_END */
"""
def patch(s):
    a='/* SE613_TEXTURE_QUEUE_BEGIN */'
    b='/* SE613_TEXTURE_QUEUE_END */'
    assert s.count(a)==s.count(b)==1
    assert 'g.source.data=pixels;for(const tex of g.members)tex.needsUpdate=true;' in s
    i=s.index(a);j=s.index(b,i)+len(b)
    return s[:i]+QUEUE.strip()+s[j:]
TEST=r"""
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const s=fs.readFileSync(process.argv[1],"utf8"),start=s.indexOf("/* SE613_TEXTURE_QUEUE_BEGIN */"),end=s.indexOf("/* SE613_TEXTURE_QUEUE_END */",start);
const ctx=vm.createContext({setTimeout,clearTimeout,setInterval:()=>0,console});
vm.runInContext('const navigator={userAgent:"Android"};const doc={parts:[{uvPaintPNG:"A"},{uvPaintPNG:"A"}]};const model=()=>doc;const modelRoot2={children:[]};let uploads=0,atelierHDDirty=false;const renderer2={capabilities:{maxTextureSize:8192},initTexture(t){uploads++;t.onUpdate()}};class Source{constructor(data){this.data=data}}class Texture{constructor(){this.listeners=[];this.disposals=0}addEventListener(k,f){this.listeners.push(f)}dispose(){this.disposals++;this.listeners.forEach(f=>f())}}const THREE={Source,Texture};const document={createElement(){return{getContext(){return{fillRect(){}}}}}};const window={};'+s.slice(start,end)+';globalThis.run=async()=>{se613Decode=async()=>({width:32,height:32});const a=se613Texture(doc.parts[0]),b=se613Texture(doc.parts[1]),placeholder=a.source;modelRoot2.children=[a,b].map(map=>({isMesh:true,material:{map}}));se613Kick();await new Promise(r=>setTimeout(r,250));const stats=window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect();const result={stats,uploads,shared:a.source===b.source,reallocated:a.source!==placeholder,disposals:a.disposals+b.disposals};a.dispose();b.dispose();result.remaining=window.SWYRL_ENGINE_TEXTURE_QUEUE.inspect().groups;return result}',ctx);
(async()=>{const r=await ctx.run();assert.equal(r.shared,true);assert.equal(r.reallocated,true);assert.equal(r.disposals,2);assert.equal(r.stats.activeUploaded,1);assert.equal(r.stats.instances,2);assert.equal(r.remaining,0);assert.equal(r.uploads,1);console.log("TEXTURE_STORAGE_REBIND_MOCK_PASS")})().catch(e=>{console.error(e);process.exitCode=1});
"""
def build(dest):
    m=json.loads((R/'manifest.json').read_text())
    assert not m['qaOnly'] and m['browserReceipt']['realStarterCard'] and m.get('textureQueue',{}).get('originalsPreserved')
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
    m['textureDiagnostics']={'schema':'swrlz-texture-diagnostics-v1','build':'SE614','freshGpuStorage':True,'uploadCallback':True,'visualApproval':False}
    (dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: ovh_texture_diagnostics_candidate.py OUTPUT_DIRECTORY')
    dest=Path(sys.argv[1]).resolve()
    if dest==R.resolve() or dest.is_relative_to(R.resolve()):raise SystemExit('Use isolated output directory')
    dest.mkdir(parents=True,exist_ok=True);build(dest)
