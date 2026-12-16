'use strict';
module.exports=(function createPoseLabMath(){
 const cap=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
 const zero=()=>[0,0,0];
 const clean=(bones,p)=>Object.fromEntries(bones.map(b=>[b.id,(Array.isArray(p?.[b.id])&&p[b.id].length===3&&p[b.id].every(Number.isFinite)?p[b.id]:zero()).map(n=>cap(n,-2.8,2.8))]));
 const ease=(t,curve)=>curve==='linear'?t:curve==='out'?1-(1-t)**3:t*t*(3-2*t);
 function blend(bones,a,b,t,curve='smooth',mask=null){
  a=clean(bones,a);b=clean(bones,b);t=ease(cap(t,0,1),curve);
  return Object.fromEntries(bones.map(j=>[j.id,a[j.id].map((x,i)=>mask&&!mask.has(j.id)?x:x+(b[j.id][i]-x)*t)]));
 }
 function mirror(bones,p){
  p=clean(bones,p);const ids=new Set(bones.map(b=>b.id));
  return Object.fromEntries(bones.map(b=>{const id=b.id,other=id.endsWith('_l')?id.slice(0,-2)+'_r':id.endsWith('_r')?id.slice(0,-2)+'_l':id.startsWith('left_')?'right_'+id.slice(5):id.startsWith('right_')?'left_'+id.slice(6):id;const q=p[ids.has(other)?other:id];return [id,[q[0],-q[1],-q[2]]];}));
 }
 function layer(bones,base,start,current,amount,mask=null){
  base=clean(bones,base);start=clean(bones,start);current=clean(bones,current);
  return Object.fromEntries(bones.map(j=>[j.id,base[j.id].map((x,i)=>mask&&!mask.has(j.id)?x:cap(x+(current[j.id][i]-start[j.id][i])*amount,-2.8,2.8))]));
 }
 function sample(bones,keys,t,curve='linear'){
  if(!keys.length)return clean(bones,{});
  if(t<=keys[0].time)return clean(bones,keys[0].pose);
  for(let i=1;i<keys.length;i++)if(t<=keys[i].time)return blend(bones,keys[i-1].pose,keys[i].pose,(t-keys[i-1].time)/(keys[i].time-keys[i-1].time),curve);
  return clean(bones,keys.at(-1).pose);
 }
 function sequence(bones,poses,seconds,curve,mask=null,steps=5){
  if(poses.length<2||poses.length>7||!Number.isFinite(seconds)||seconds<.3||seconds>4)throw Error('Choose 2–7 poses and 0.3–4 seconds per segment.');
  if((poses.length-1)*seconds>30)throw Error('Sequence exceeds 30 seconds.');
  const keys=[{time:0,pose:clean(bones,poses[0])}];
  let from=keys[0].pose;
  for(let i=1;i<poses.length;i++){
   const target=blend(bones,from,poses[i],1,'linear',mask);
   for(let s=1;s<=steps;s++)keys.push({time:+(((i-1)+s/steps)*seconds).toFixed(5),pose:blend(bones,from,target,s/steps,curve)});
   from=target;
  }
  if(keys.length>32)throw Error('Native timeline supports at most 32 keys.');
  return keys;
 }
 return Object.freeze({clean,blend,mirror,layer,sample,sequence});
})();
