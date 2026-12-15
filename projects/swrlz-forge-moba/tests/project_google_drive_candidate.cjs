const assert=require('node:assert/strict');
const make=require('../runtime/project_google_drive_transport_candidate.cjs');
const good={id:'model_1',name:'Nyxen.json',mimeType:'application/json',size:'21226638',version:'7'};
(async()=>{
 let calls=[];let token='mock';
 const p=make(async(url,opts)=>{calls.push([url,opts]);return {ok:true,json:async()=>url.includes('pageToken=next')?{files:[{...good,id:'model_2'}]}:{files:[good,{...good,id:'oversize',size:'100000000'},{...good,id:'native',mimeType:'application/vnd.google-apps.document'}],nextPageToken:'next'}}},()=>token);
 assert.deepEqual((await p.list()).map(x=>x.id),['model_1','model_2']);
 assert.equal(calls.length,2);assert.equal(calls[0][1].headers.Authorization,'Bearer mock');
 assert.equal(p.eligible({...good,trashed:true}),false);
 assert.equal(p.eligible({...good,name:'not-a-model.pdf'}),false);
 assert.ok(decodeURIComponent(calls[0][0]).includes('appProperties'));
 assert.equal(p.eligible({...good,size:'33554433'}),false);
 assert.throws(()=>p.parseModel('{"schema":"bad"}',()=>true),/native/);
 assert.throws(()=>p.parseModel('{"schema":"swyrl-model-atelier-v1","parts":[{}]}',()=>false),/native/);
 assert.equal(p.parseModel('{"schema":"swyrl-model-atelier-v1","parts":[{}]}',()=>true).parts.length,1);
 await assert.rejects(()=>p.meta('../secret'),/Invalid Drive file ID/);
 token='';await assert.rejects(()=>p.list(),/Connect Google Drive/);
 console.log('Drive transport candidate tests passed');
})().catch(e=>{console.error(e);process.exitCode=1});
