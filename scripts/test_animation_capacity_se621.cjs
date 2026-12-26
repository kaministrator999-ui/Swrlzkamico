'use strict';
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path'), assert=require('node:assert/strict'), crypto=require('node:crypto');
const candidate=process.argv[2];if(!candidate)throw Error('Supply SE621 review candidate path');
const source=fs.readFileSync(path.join(candidate,'overlay','swrlz-engine-v11.552.js'),'utf8');
const html=fs.readFileSync(path.join(candidate,'overlay','modeler.html'),'utf8');
const cut=(s,a,b)=>{let i=s.indexOf(a),j=s.indexOf(b,i);assert(i>=0&&j>i,a);return s.slice(i,j);};
const validator=cut(source,'function se489ClothRigValidate(','se220RigValidate=function(rig)');
const interpolator=cut(source,'function se220RigInterpolate(','function se220RigWeights(');
const runtimeAvailable=cut(source,'function se220RigAvailable(){','function se220RigMesh(');
const frame=cut(source,'let se621Playback=null;function se220RigFrame(){','/* Pose Lab v1');
const driveFactory=cut(html,'function createDriveProvider(fetcher, getToken) {','});\n\n</script>')+'}';
const makeDrive=new Function('return ('+driveFactory+')')();
const boneIds=['root','body','head'];
const bones=[{id:'root',label:'Root',parent:null,rest:[0,0,0]}, {id:'body',label:'Body',parent:'root',rest:[0,.5,0]}, {id:'head',label:'Head',parent:'body',rest:[0,1,0]}];
const poseAt=(time,index)=>({root:[0,0,0],body:[0,0,0],head:[0,Math.sin(time*Math.PI/2)*((index+1)/128)*.15,0]});
const clip=(index,n=1024)=>({label:'Motion '+index,duration:2,loop:true,timeline:Array.from({length:n},(_,i)=>({time:2*i/(n-1),pose:poseAt(2*i/(n-1),index)}))});
function fixture(n=128,k=1024){
 const clips=Object.fromEntries(Array.from({length:n},(_,i)=>['clip_'+i,clip(i,k)]));
 return {schema:'swyrl-cloth-skin-v1',algorithm:'linear-blend-4',targetPartId:'fixture-body',bones:structuredClone(bones),envelopes:[{bone:'body',center:[0,.5,0],radii:[1,1,1],strength:1}],duration:2,loop:true,pose:poseAt(0,0),timeline:structuredClone(clips.clip_0.timeline),clips,activeClip:'clip_0'};
}
function modelFixture(n=128,k=1024){
 return {schema:'swyrl-model-atelier-v1',name:'SE621 capacity fixture',parts:[{id:'fixture-body',name:'Fixture body',kind:'topologyMesh',group:'Body',position:[0,0,0],rotation:[0,0,0],scale:[1,1,1],color:'#ab7292',material:'matte',topologyMesh:{positions:[-.2,0,0,.2,0,0,0,1,0],uvs:[0,0,1,0,.5,1],indices:[0,1,2]},skinning:{schema:'swyrl-explicit-skin-v1',indices:[0,0,0,0,0,0,0,0,2,0,0,0],weights:[1,0,0,0,1,0,0,0,1,0,0,0]}}],meshGroups:[],references:[],referenceLayout:{},editedAt:'local',rigging:fixture(n,k)};
}
module.exports={modelFixture};
if(require.main===module)(async()=>{
 let rig=fixture();let availabilityCalls=0,posed=0,readouts=0,now=0;
 const c={structuredClone,performance:{now:()=>now},se220Rig:()=>rig,se220RigValidate:()=>false,se220Playing:true,se220Skeleton:{},se220PlayBegin:0,se220Time:0,se220RigPose:(p,validated)=>{assert(validated);assert(Number.isFinite(p.head[1]));posed++},se220R:()=>null,se621TimeReadout:()=>readouts++,se220Clamp:(x,a,b)=>Math.max(a,Math.min(b,x)),se220Smooth:t=>t*t*(3-2*t)};
 vm.createContext(c);
 vm.runInContext(validator+'\n'+interpolator+'\n'+runtimeAvailable+'\n'+frame+'\nthis.runFrame=se220RigFrame;this.available=se220RigAvailable;this.valid=se489ClothRigValidate;this.interpolate=se220RigInterpolate;',c);
 const start=performance.now();assert.equal(c.valid(rig),true);const fullMs=performance.now()-start;
 rig.clips.clip_128=clip(128,2);assert.equal(c.valid(rig),false);delete rig.clips.clip_128;
 rig.clips.clip_127.timeline=clip(127,1025).timeline;assert.equal(c.valid(rig),false);rig.clips.clip_127=clip(127);
 let old=rig.clips.clip_127.timeline[10].pose.head;rig.clips.clip_127.timeline[10].pose.head=[0,100,0];assert.equal(c.valid(rig),false);rig.clips.clip_127.timeline[10].pose.head=old;
 assert.equal(c.valid(rig),true);
 // Instrument a non-selected clip: playback and interactive readiness must not read its timeline.
 let inactiveReads=0;const notSelected=rig.clips.clip_127.timeline;
 Object.defineProperty(rig.clips.clip_127,'timeline',{get(){inactiveReads++;return notSelected}});
 assert.equal(c.available(),true);assert.equal(inactiveReads,0);
 // Ensure resize does not force per-frame full/active validation, and binary interpolation remains exact.
 const originalAvailable=c.se220RigAvailable;c.se220RigAvailable=()=>{availabilityCalls++;return originalAvailable()};
 for(let i=0;i<600;i++){now=i*17;c.runFrame()}
 assert.equal(availabilityCalls,1);assert.equal(posed,600);assert.equal(readouts,600);assert.equal(inactiveReads,0);
 const t=.849321,keys=rig.timeline,hi=keys.findIndex(k=>k.time>=t),a=keys[hi-1],b=keys[hi],u=(t-a.time)/(b.time-a.time),w=u*u*(3-2*u);
 assert(Math.abs(c.interpolate(rig,t).head[1]-(a.pose.head[1]+(b.pose.head[1]-a.pose.head[1])*w))<1e-12);
 rig=structuredClone(fixture(1,32));assert.equal(c.valid(rig),true);
 console.log('SE621 strict 128 x 1024, malformed inactive rejection, playback 600 frames / 1 validation / 0 inactive reads PASS', {fullMs:Math.round(fullMs)});
 const LIMIT=200*1024*1024;
 const prefix=Buffer.from('{"schema":"swyrl-model-atelier-v1","parts":[{}]}');
 const blank=Buffer.alloc(1024*1024,32);
 const digest=crypto.createHash('sha256').update(prefix);
 let remain=LIMIT-prefix.length;while(remain){const n=Math.min(remain,blank.length);digest.update(blank.subarray(0,n));remain-=n}
 const checksum=digest.digest('hex');let meta={id:'model_1',name:'Model.json',mimeType:'application/json',size:String(LIMIT),version:'7',sha256Checksum:checksum};
 let mode='correct',cancelled=false,attempt=0,token='mock-token';
 const mock=async(url,opts)=>{
  assert.equal(opts.headers.Authorization,'Bearer mock-token');
  if(url.includes('alt=media')){
   let offset=0;
   return {ok:true,body:{getReader(){return {async read(){if(offset===0){offset+=prefix.length;return {done:false,value:prefix}}
    let size=Number(meta.size);if(mode==='overflow')size+=1;if(mode==='short')size-=1;
    if(offset>=size)return {done:true};
    const n=Math.min(blank.length,size-offset);offset+=n;return {done:false,value:blank.subarray(0,n)};
   },async cancel(){cancelled=true},releaseLock(){}}}}};
  }
  attempt++;return {ok:true,json:async()=>({...meta,...(mode==='changed'&&attempt===2?{version:'8'}:{})})};
 };
 const p=makeDrive(mock,()=>token);
 assert(p.eligible(meta));assert(!p.eligible({...meta,size:String(LIMIT+1)}));
 const res=await p.read('model_1',x=>x.parts.length===1);
 assert.equal(res.model.parts.length,1);assert.equal(res.metadata.size,String(LIMIT));assert.equal(attempt,2);
 meta={...meta,size:'64',sha256Checksum:undefined};mode='overflow';attempt=0;await assert.rejects(()=>p.read('model_1',()=>true),/declared size/);assert(cancelled);
 mode='short';attempt=0;await assert.rejects(()=>p.read('model_1',()=>true),/changed during download/);
 mode='changed';attempt=0;await assert.rejects(()=>p.read('model_1',()=>true),/changed during download/);
 console.log('SE621 exact 200 MiB streamed SHA-256 parse, >200 MiB rejection, overflow/short/version checks PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
