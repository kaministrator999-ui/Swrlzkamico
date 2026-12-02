import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source=readFileSync(new URL('../projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js',import.meta.url),'utf8');
const start=source.indexOf('function forgeBuild('),end=source.indexOf('function forgeGenerate(',start);
assert(start>=0&&end>start);
const fixture={schema:'swyrl-model-atelier-v1',name:'Import test',parts:[{id:'fixture-1',kind:'sphere'}]};
const blank={schema:'swyrl-model-atelier-v1',name:'Blank',parts:[]};
const original=JSON.stringify(blank,null,2);
const ctx=vm.createContext({TextEncoder,forgeInput:{value:original},forgeLast:original,forgeToken:7,forgeStatus:{dataset:{}},pending:()=>false,forgeCurrent:()=>({token:7,document:structuredClone(blank)}),window:{confirm:()=>true,SWYRL_ENGINE_MODEL_FORGE_RENDER:{validate:d=>d.parts.every(p=>p.kind==='sphere')}}});
vm.runInContext(source.slice(start,end),ctx);
const file=(raw,name='model.json',size=raw.length)=>({name,size,text:async()=>raw});
const raw=JSON.stringify(fixture);
await ctx.forgeImport(file(raw));
assert.equal(ctx.forgeInput.value,raw);
assert.equal(ctx.forgeStatus.dataset.error,'false');
assert.match(ctx.forgeStatus.textContent,/Scene unchanged/);
assert.deepEqual(blank.parts,[]);
for(const bad of [file('{'),file(raw,'model.txt'),file(raw,'model.json',33554433),file(JSON.stringify({...fixture,parts:[fixture.parts[0],fixture.parts[0]]})),file(JSON.stringify({...fixture,parts:[{id:'fixture-2',kind:'bad'}]}))]){
 await ctx.forgeImport(bad);assert.equal(ctx.forgeStatus.dataset.error,'true');assert.equal(ctx.forgeInput.value,raw);
}
ctx.window.confirm=()=>false;
await ctx.forgeImport(file(JSON.stringify(blank)));assert.equal(ctx.forgeInput.value,raw);
ctx.window.confirm=()=>true;
await ctx.forgeImport({name:'model.json',size:raw.length,text:async()=>{ctx.forgeInput.value='new user edit';return raw}});
assert.equal(ctx.forgeInput.value,'new user edit');assert.equal(ctx.forgeStatus.dataset.error,'true');
console.log('FORGE_IMPORT_SOURCE_TESTS_OK (mock native validation, no browser file picker)');
