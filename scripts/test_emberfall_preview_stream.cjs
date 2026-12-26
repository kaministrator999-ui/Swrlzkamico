'use strict';
// Public-safe read/cancel/optional byte retention contract. No account or owner asset.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const h=fs.readFileSync(path.resolve(process.argv[2],'overlay','modeler.html'),'utf8');
const marker='function createDriveProvider(fetcher, getToken) {',endMarker='return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize,findPinnedNative});\n}';
const start=h.indexOf(marker),end=h.indexOf(endMarker,start)+endMarker.length;assert(start>=0&&end>start);
const factory=vm.runInNewContext('('+h.slice(start,end)+')',{fetch,crypto:crypto.webcrypto,TextEncoder,TextDecoder,Uint8Array,ReadableStream,Response,DOMException,AbortController,Date,Promise,console});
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
 console.log('PASS optional verified bytes, unchanged ordinary reads, abort before network/midstream, version-change rejection and pinned lookup');
})().catch(e=>{console.error(e.stack);process.exitCode=1});
