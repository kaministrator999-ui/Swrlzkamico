'use strict';
// Public-safe read/cancel/optional byte retention contract. No account or owner asset.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const h=fs.readFileSync(path.resolve(process.argv[2],'overlay','modeler.html'),'utf8');
const marker='function createDriveProvider(fetcher, getToken) {',endMarker='return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize,findPinnedNative,readPinnedMenuIntro});\n}';
const start=h.indexOf(marker),end=h.indexOf(endMarker,start)+endMarker.length;assert(start>=0&&end>start);
const factory=vm.runInNewContext('('+h.slice(start,end)+')',{fetch,crypto:crypto.webcrypto,TextEncoder,TextDecoder,Uint8Array,ReadableStream,Response,DOMException,AbortController,Date,Promise,console});
// The pinned static town stage may retain repeated plaza UVs above editable
// Forge limit 20, but it must reject beyond the narrowly bounded 32 range.
const st=h.indexOf('const staticPart=p=>'),en=h.indexOf('\n  const valid=d=>',st);assert(st>=0&&en>st);const staticPart=vm.runInNewContext(h.slice(st+'const staticPart='.length,en).trim().replace(/;$/,''));
const tile={kind:'topologyMesh',topologyMesh:{positions:[0,0,0,1,0,0,0,0,1],uvs:[0,0,25.8333333,0,0,25.8333333],indices:[0,1,2]}};
assert(staticPart(tile));assert(!staticPart({...tile,topologyMesh:{...tile.topologyMesh,uvs:[0,0,33,0,0,25]}}));assert(!staticPart({...tile,topologyMesh:{...tile.topologyMesh,indices:[0,1,1]}}));assert(!staticPart({...tile,topologyMesh:{...tile.topologyMesh,positions:[0,0,0,101,0,0,0,0,1]}}));
const model={schema:'swyrl-model-atelier-v1',parts:[{id:'synthetic-part'}]},bytes=Buffer.from(JSON.stringify(model)),sha=crypto.createHash('sha256').update(bytes).digest('hex');
const meta={id:'fixture',name:'Synthetic-preview.json',mimeType:'application/json',size:String(bytes.length),version:'1',sha256Checksum:sha,capabilities:{canDownload:true}};
let calls=0,cancelled=0,change=false,metadataReads=0;
const fetcher=async(url,opts)=>{
 calls++;assert.equal(opts.headers.Authorization,'Bearer fixture-token');opts.signal?.throwIfAborted();
 const u=new URL(url);
 if(u.pathname.endsWith('/fixture')&&u.searchParams.get('alt')==='media'){
  return new Response(new ReadableStream({start(c){c.enqueue(bytes.subarray(0,12));},pull(c){if(opts.signal?.aborted)return;c.enqueue(bytes.subarray(12));c.close()},cancel(){cancelled++}}),{status:200});
 }
 if(u.pathname.endsWith('/fixture')){
  metadataReads++;return Response.json(change&&metadataReads>1?{...meta,version:'2'}:meta);
 }
 return Response.json({files:[meta]});
};
const provider=factory(fetcher,()=> 'fixture-token'),valid=d=>d.parts?.length===1;
(async()=>{
 const controller=new AbortController();
 const p=await provider.read('fixture',valid,undefined,{signal:controller.signal,keepBytes:true});
 assert.equal(p.model.parts[0].id,'synthetic-part');assert.equal(Buffer.from(p.bytes).toString(),bytes.toString());
 const ordinary=await provider.read('fixture',valid);assert(!Object.hasOwn(ordinary,'bytes'));
 const inactive=new AbortController();inactive.abort();const before=calls;
 await assert.rejects(provider.read('fixture',valid,undefined,{signal:inactive.signal}),e=>e.name==='AbortError');
 await assert.rejects(provider.findPinnedNative({name:meta.name,size:bytes.length,sha256:sha},{signal:inactive.signal}),e=>e.name==='AbortError');assert.equal(calls,before);
 const midway=new AbortController();
 await assert.rejects(provider.read('fixture',valid,p=>{if(p.phase==='download'&&p.loaded>0)midway.abort()},{signal:midway.signal,keepBytes:true}),e=>e.name==='AbortError');
 assert(cancelled>0);
 metadataReads=0;change=true;await assert.rejects(provider.read('fixture',valid),/changed during download/);
 assert.equal((await provider.findPinnedNative({name:meta.name,size:bytes.length,sha256:sha})).id,'fixture');
 const intro={schema:'swyrl-menu-hero-clip-v1',hero:'fixture',baseSha256:'0'.repeat(64),clipId:'fixture-clip',clip:{label:'Fixture',duration:1,loop:false,timeline:[{time:0,pose:{}},{time:1,pose:{}}]}};
 const raw=Buffer.from(JSON.stringify(intro)),digest=crypto.createHash('sha256').update(raw).digest('hex'),asset={id:'aux-fixture',name:'Synthetic-menu-intro.json',mimeType:'application/json',size:String(raw.length),version:'1',sha256Checksum:digest,capabilities:{canDownload:true}};let auxCalls=0,auxChanged=false,auxMeta=0,auxMid=null,auxCancelled=0;
 const auxFetcher=async(url,opts)=>{auxCalls++;assert.equal(opts.headers.Authorization,'Bearer fixture-token');opts.signal?.throwIfAborted();const u=new URL(url);if(u.pathname.endsWith('/aux-fixture')&&u.searchParams.get('alt')==='media'){if(auxMid)return new Response(new ReadableStream({start(c){c.enqueue(raw.subarray(0,12));auxMid.abort()},cancel(){auxCancelled++}}));return new Response(raw)};if(u.pathname.endsWith('/aux-fixture')){auxMeta++;return Response.json(auxChanged&&auxMeta>1?{...asset,version:'2'}:asset)}return Response.json({files:[asset]})};
 const auxiliary=factory(auxFetcher,()=> 'fixture-token'),pin={name:asset.name,size:raw.length,sha256:digest},validateIntro=x=>x.hero==='fixture'&&x.clip.loop===false;
 await assert.rejects(auxiliary.read('aux-fixture',()=>true),/Not a supported native Model Studio JSON/);
 assert.equal((await auxiliary.readPinnedMenuIntro(pin,validateIntro)).clipId,'fixture-clip');
 await assert.rejects(auxiliary.readPinnedMenuIntro(pin,()=>false),/Invalid menu-only intro/);
 await assert.rejects(auxiliary.readPinnedMenuIntro({...pin,sha256:'1'.repeat(64)},validateIntro),/revision changed/);
 const tooLarge=auxCalls;await assert.rejects(auxiliary.readPinnedMenuIntro({...pin,size:1024*1024+1},validateIntro),/Invalid menu intro pin/);assert.equal(auxCalls,tooLarge);
 const aborted=new AbortController();aborted.abort();const noNet=auxCalls;await assert.rejects(auxiliary.readPinnedMenuIntro(pin,validateIntro,{signal:aborted.signal}),e=>e.name==='AbortError');assert.equal(auxCalls,noNet);
 auxMid=new AbortController();await assert.rejects(auxiliary.readPinnedMenuIntro(pin,validateIntro,{signal:auxMid.signal}),e=>e.name==='AbortError');assert(auxCancelled>0);auxMid=null;
 auxMeta=0;auxChanged=true;await assert.rejects(auxiliary.readPinnedMenuIntro(pin,validateIntro),/changed during download/);
 const js=fs.readFileSync(path.resolve(process.argv[2],'overlay','swrlz-engine-v11.552.js'),'utf8'),vs=js.indexOf('function validateIntro(d,key,idle=false){'),ve=js.indexOf('\n async function applyMenuIdle',vs);assert(vs>=0&&ve>vs);
 const rig={ids:['arm','leg'],first:{arm:[0,0,0],leg:[0,0,0]}},check=vm.runInNewContext('('+js.slice(vs,ve).trim()+')',{introRig:rig});
 const pose={arm:[0,0,0],leg:[0,0,0]},clip={schema:'swyrl-menu-hero-clip-v1',hero:'nyx',clipId:'menu_nyx_shadowstep',clip:{label:'Test intro',duration:1,loop:false,timeline:[{time:0,pose},{time:.5,pose:{arm:[.4,0,0],leg:[0,0,0]}},{time:1,pose}]}};
 assert(check(clip,'nyx'));assert(!check({...clip,clip:{...clip.clip,loop:true}},'nyx'));assert(!check({...clip,clip:{...clip.clip,timeline:[{time:0,pose},{time:1,pose:{arm:[.2,0,0],leg:[0,0,0]}}]}},'nyx'));assert(!check({...clip,clip:{...clip.clip,timeline:[{time:0,pose},{time:1,pose:{arm:[0,0,0],other:[0,0,0]}}]}},'nyx'));
 const corrected={arm:[.2,0,0],leg:[0,0,0]},idleDoc={...clip,clipId:'menu_nyx_shadow_idle',clip:{label:'Corrected menu neutral',duration:4.8,loop:true,timeline:[{time:0,pose:corrected},{time:4.8,pose:corrected}]}};assert(check(idleDoc,'nyx',true));assert(!check(idleDoc,'nyx'));rig.first=corrected;assert(!check(clip,'nyx'));assert(check({...clip,clip:{...clip.clip,timeline:[{time:0,pose:corrected},{time:1,pose:corrected}]}},'nyx'));
 console.log('PASS native import remains strict, verified byte retention/abort, pinned intro-only auxiliary parser, bounded size/no network, metadata-change rejection');
})().catch(e=>{console.error(e.stack);process.exitCode=1});
