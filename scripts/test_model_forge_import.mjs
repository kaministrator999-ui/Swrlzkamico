import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(new URL('../projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js',import.meta.url),'utf8');
const start=source.indexOf('function forgeBuild('),end=source.indexOf('function forgePhase(',start);
assert(start>=0&&end>start);
const fixture={schema:'swyrl-model-atelier-v1',name:'Import test',parts:[{id:'fixture-1',kind:'sphere'}]};
const blank={schema:'swyrl-model-atelier-v1',name:'Blank',parts:[]};
const original=JSON.stringify(blank,null,2);
const ctx=vm.createContext({TextEncoder,forgeBusy:false,forgePages:null,forgePageIndex:0,forgePageBar:null,forgeDialog:null,forgeInput:{value:original},forgeLast:original,forgeToken:7,forgeStatus:{dataset:{}},pending:()=>false,forgeCurrent:()=>({token:7,document:structuredClone(blank)}),window:{confirm:()=>true,SWYRL_ENGINE_MODEL_FORGE_RENDER:{validate:d=>d.parts.every(p=>p.kind==='sphere')}}});
vm.runInContext(source.slice(start,end),ctx);
const file=(raw,name='model.json',size=raw.length)=>({name,size,text:async()=>raw});
const raw=JSON.stringify(fixture),formatted=JSON.stringify(fixture,null,2);
await ctx.forgeImport(file(raw));
assert.equal(ctx.forgeInput.value,formatted);
assert.equal(ctx.forgeInput.scrollTop,0);
assert.equal(ctx.forgeInput.scrollLeft,0);
assert.equal(ctx.forgeStatus.dataset.error,'false');
assert.match(ctx.forgeStatus.textContent,/Scene unchanged/);
assert.deepEqual(blank.parts,[]);
for(const bad of [file('{'),file(raw,'model.txt'),file(raw,'model.json',128*1024*1024+1),file(JSON.stringify({...fixture,parts:[fixture.parts[0],fixture.parts[0]]})),file(JSON.stringify({...fixture,parts:[{id:'fixture-2',kind:'bad'}]}))]){
 await ctx.forgeImport(bad);assert.equal(ctx.forgeStatus.dataset.error,'true');assert.equal(ctx.forgeInput.value,formatted);
}
ctx.window.confirm=()=>false;
await ctx.forgeImport(file(JSON.stringify(blank)));assert.equal(ctx.forgeInput.value,formatted);
ctx.window.confirm=()=>true;
await ctx.forgeImport({name:'model.json',size:raw.length,text:async()=>{ctx.forgeInput.value='new user edit';return raw}});
assert.equal(ctx.forgeInput.value,'new user edit');assert.equal(ctx.forgeStatus.dataset.error,'true');
// Scene identity change must replace stale code, even when the old source is dirty.
let state={token:8,document:structuredClone(blank)};
Object.assign(ctx,{activeModel:()=>true,forgeNative:()=>({identity:()=>state.token}),forgeCurrent:()=>structuredClone(state),forgePreviousSource:null,forgePreviousButton:{hidden:true},forgeDialog:{setAttribute(){}}});
assert.equal(ctx.forgeFollow(),true);
assert.equal(ctx.forgeToken,8);
assert.equal(ctx.forgeInput.value,original);
assert.equal(ctx.forgePreviousSource,'new user edit');
assert.equal(ctx.forgePreviousButton.hidden,false);
ctx.forgeInput.value='same scene edit';
assert.equal(ctx.forgeFollow(),false);
assert.equal(ctx.forgeInput.value,'same scene edit');
state={token:9,document:structuredClone(fixture)};
assert.equal(ctx.forgeFollow(),true);
assert.deepEqual(JSON.parse(ctx.forgeInput.value),fixture);
assert.equal(ctx.forgeToken,9);
// In-place native edits must refresh clean source, not just object-identity changes.
state.document.parts[0].position=[2,3,4];
state.document.references=[{id:'reference-a'}];
assert.equal(ctx.forgeFollow(true),true);
assert.deepEqual(JSON.parse(ctx.forgeInput.value),state.document);
ctx.forgeInput.value='unapplied code';
state.document.parts[0].position=[5,6,7];
assert.equal(ctx.forgeFollow(true),false);
assert.equal(ctx.forgeInput.value,'unapplied code');
assert.equal(ctx.forgeStatus.dataset.error,'true');
ctx.forgeLoad(true);
assert.deepEqual(JSON.parse(ctx.forgeInput.value),state.document);
// A large imported document is kept in full; only the active source page is rendered.
const large={...fixture,parts:Array.from({length:96},(_,i)=>({id:'large-'+i,kind:'sphere',name:'Mesh '+i,extra:'x'.repeat(512)}))};
ctx.forgeInput.value=ctx.forgeLast;
await ctx.forgeImport(file(JSON.stringify(large)));
const full=JSON.stringify(large,null,2);
assert.ok(ctx.forgePages.length>1);
assert.ok(ctx.forgeInput.value.length<=16384);
assert.equal(ctx.forgeSource(),full);
const first=ctx.forgeInput.value;
ctx.forgePageMove(1);
assert.equal(ctx.forgePageIndex,1);
ctx.forgePageMove(-1);
assert.equal(ctx.forgeInput.value,first);
ctx.forgeInput.value=first.replace('Mesh 0','Revised mesh 0');
assert.equal(JSON.parse(ctx.forgeSource()).parts[0].name,'Revised mesh 0');
assert.equal(JSON.parse(ctx.forgeSource()).parts.length,96);
// Exercise the old 32 MiB boundary with actual large source, not just file metadata.
const big={...fixture,parts:[{...fixture.parts[0],uvPaintPNG:'data:image/png;base64,'+'A'.repeat(34*1024*1024),uvPaintSourceW:8192,uvPaintSourceH:8192,uvPaintSourceBytes:26738688,uvPaintMaxSize:0}]};
const bigRaw=JSON.stringify(big);
assert.ok(Buffer.byteLength(bigRaw)>32*1024*1024);
await ctx.forgeImport(file(bigRaw,'large-8k.json'));
assert.equal(ctx.forgeStatus.dataset.error,'false');
assert.ok(ctx.forgePages.length>1);
const bigPrepared=ctx.forgeBuild(ctx.forgeSource());
assert.equal(bigPrepared.parts[0].uvPaintPNG,big.parts[0].uvPaintPNG);
assert.equal(bigPrepared.parts[0].uvPaintSourceW,8192);
assert.equal(bigPrepared.parts[0].uvPaintSourceH,8192);
ctx.forgeWrite(full);
const split=ctx.forgeSplit('x'.repeat(16383)+'😀'+'y'.repeat(20000));
assert.equal(split.join(''),'x'.repeat(16383)+'😀'+'y'.repeat(20000));
assert.equal(split[0].length,16383);
// Pasting a complete document over a selected page must not leave old pages attached.
ctx.forgePageMove(1);
ctx.forgeInput.selectionStart=0;
ctx.forgeInput.selectionEnd=ctx.forgeInput.value.length;
assert.equal(ctx.forgeFullPaste(raw),true);
const oldFull=ctx.forgeSource();
await ctx.forgeImport(file(raw),true);
assert.equal(ctx.forgePages,null);
assert.equal(ctx.forgeSource(),formatted);
assert.equal(ctx.forgePreviousSource,oldFull);
assert.equal(ctx.forgeToken,state.token);
assert.deepEqual(state.document.parts[0].position,[5,6,7]);
await ctx.forgeImport(file(JSON.stringify(large)));
ctx.forgePageMove(1);
ctx.forgeReplaceSource();
assert.equal(ctx.forgePages,null);
assert.equal(ctx.forgeSource(),'');
assert.equal(ctx.forgePreviousSource,full);
assert.equal(ctx.forgeFullPaste(raw),true);
// Test the worker's own source and structured result without requiring a browser.
let workerBlob,terminated=false,revoked=false;
Object.assign(ctx,{Blob,URL:{createObjectURL:b=>{workerBlob=b;return 'blob:mock'},revokeObjectURL:()=>{revoked=true}},setTimeout,clearTimeout,
 Worker:class{
  postMessage(data){void workerBlob.text().then(code=>{
   const self={postMessage:result=>this.onmessage({data:structuredClone(result)})};
   vm.runInNewContext(code,{self,TextEncoder});self.onmessage({data});
  }).catch(error=>this.onerror({preventDefault(){},message:error.message}));}
  terminate(){terminated=true;}
 }});
const prepared=await ctx.forgePrepare(JSON.stringify(large));
assert.deepEqual(prepared.document,large);
assert.equal(prepared.formatted,full);
assert.ok(terminated&&revoked);
ctx.Worker=class{constructor(){throw Error('CSP blocked worker')}};
assert.equal((await ctx.forgePrepare(JSON.stringify(large))).formatted,full);
ctx.forgeWrite('{}');
assert.equal(ctx.forgePages,null);
assert.equal(ctx.forgeSource(),'{}');
console.log('FORGE_IMPORT_PAGINATION_AND_SCENE_SWITCH_TESTS_OK (mock native validation, no browser file picker)');
