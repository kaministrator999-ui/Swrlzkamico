/* Pose Lab v1 — inside native ModelAtelier closure. Native rig remains authoritative. */
const sePoseMath=(function createPoseLabMath(){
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
let sePoseLab=null;
function sePoseLabInstall(){
 if(document.getElementById('sePoseLabOpen'))return;
 const trigger=document.createElement('button');trigger.id='sePoseLabOpen';trigger.type='button';trigger.hidden=true;trigger.disabled=true;
 trigger.textContent='Pose Lab';document.body.append(trigger);trigger.onclick=()=>{if(panel?.dataset.se496Studio!=='pose'){se496MiniStudios.set('pose');return;}sePoseLabShow();};
}
function sePoseLabSync(active){
 sePoseLabInstall();document.getElementById('sePoseLabOpen').disabled=!active;
 if(sePoseLab&&!sePoseLab.valid())sePoseLab.close();
}
function sePoseLabShow(){
 if(!se220RigAvailable()){status2('Load or create a valid rig first.',true);return;}
 if(sePoseLab){sePoseLab.close();return;}
 const r=se220Rig(),owner=model(),bones=r.bones,M=sePoseMath;
 const clone=p=>M.clean(bones,p);
 const actual=()=>clone(Object.fromEntries(bones.map(b=>[b.id,se220Bones?.[b.id]?.rotation?.toArray?.().slice(0,3)||r.pose?.[b.id]||[0,0,0]])));
 const valid=()=>model()===owner&&se220Rig()===r&&!!panel&&!panel.hidden&&panel.dataset.se496Studio==='pose';
 const original=()=>clone(r.pose);
 se220Playing=false;
 const host=document.createElement('section');host.id='sePoseLab';host.setAttribute('role','region');host.setAttribute('aria-label','Pose Lab');
 host.innerHTML='<header><strong>§E · Pose Lab</strong><button type="button" data-pl="close" aria-label="Close Pose Lab">×</button></header><div class="pl-body"><p class="pl-note">Pose the real skeleton, save stances, preview blends and bake native keys. Preview never modifies a clip.</p><label>Joint<select data-pl="joint"></select></label><div class="pl-row pl-axes"><label>X rotation <output data-pl="xval">0°</output><input type="range" data-pl="x" min="-160" max="160" step="1" aria-label="Joint X rotation"></label><label>Y rotation <output data-pl="yval">0°</output><input type="range" data-pl="y" min="-160" max="160" step="1" aria-label="Joint Y rotation"></label><label>Z rotation <output data-pl="zval">0°</output><input type="range" data-pl="z" min="-160" max="160" step="1" aria-label="Joint Z rotation"></label></div><hr><label>Saved / source pose<select data-pl="pose"></select></label><div class="pl-row"><input data-pl="name" maxlength="56" placeholder="New pose name" aria-label="Pose name"><button type="button" data-pl="save">Save current</button></div><div class="pl-row"><button type="button" data-pl="apply">Apply pose</button><button type="button" data-pl="update">Update saved</button><button type="button" data-pl="duplicate">Duplicate</button><button type="button" data-pl="rename">Rename</button></div><div class="pl-row"><button type="button" data-pl="neutral">Neutral</button><button type="button" data-pl="mirror">Mirror current</button><button type="button" data-pl="anchor">Anchor current</button><button type="button" data-pl="undo">Undo pose</button></div><label>Motion mask<select data-pl="mask"><option value="all">All bones</option><option value="selected">Selected joint + descendants</option><option value="upper">Upper body / arms</option><option value="lower">Lower body / legs</option><option value="custom">Custom bone selection</option></select></label><details><summary>Custom motion bones / rotation locks</summary><select data-pl="bones" multiple size="5" aria-label="Bones allowed to move"></select><small>Only selected bones change. Other local rotations remain anchored; this is not world-space IK.</small></details><hr><strong>Transition tester</strong><div class="pl-row"><label>From<select data-pl="from"></select></label><label>To<select data-pl="to"></select></label></div><div class="pl-row"><label>Seconds / segment<input data-pl="seconds" type="number" min=".3" max="4" step=".05" value=".6"></label><label>Curve<select data-pl="curve"><option value="smooth">Smooth</option><option value="linear">Linear</option><option value="out">Ease out</option></select></label></div><label>Scrub <output data-pl="percent">0%</output><input data-pl="scrub" type="range" min="0" max="100" value="0"></label><div class="pl-row"><button type="button" data-pl="play">▶ A → B</button><button type="button" data-pl="ping">↔ Loop A ↔ B</button><button type="button" data-pl="stop">■ Stop / restore</button><button type="button" data-pl="keep">Apply preview</button></div><hr><strong>Animate around anchor</strong><p class="pl-note">Apply the current clip’s rotation offsets to the anchored pose, with the same mask.</p><label>Motion strength<input data-pl="amount" type="range" min="0" max="100" value="100"></label><div class="pl-row"><button type="button" data-pl="layer">▶ Preview layer</button><button type="button" data-pl="bakeLayer">Bake layer</button></div><hr><strong>Pose sequence</strong><div class="pl-row"><button type="button" data-pl="add">Add selected pose</button><button type="button" data-pl="clear">Clear sequence</button></div><ol data-pl="sequence"></ol><div class="pl-row"><button type="button" data-pl="previewSeq">▶ Preview sequence</button><button type="button" data-pl="bakeSeq">Bake sequence</button></div><div class="pl-row"><input data-pl="clip" maxlength="50" placeholder="New clip name" aria-label="New animation clip name"><button type="button" data-pl="bakeAB">Bake A → B</button></div><button type="button" data-pl="key">Save current pose at playhead</button><hr><div class="pl-danger"><button type="button" data-pl="delete">Delete saved pose…</button></div><p data-pl="status" role="status" aria-live="polite"></p></div>';
 const style=document.createElement('style');style.id='sePoseLabStyle';style.textContent='#sePoseLab{position:fixed;z-index:2147482300;right:max(10px,env(safe-area-inset-right));top:90px;width:min(440px,calc(100vw - 20px));max-height:calc(100dvh - 110px);display:flex;flex-direction:column;box-sizing:border-box;background:#192337;color:#e8edf8;border:1px solid #a28bc9;border-radius:14px;box-shadow:0 12px 40px #0008;font:13px system-ui;overflow:hidden}#sePoseLab header{display:flex;align-items:center;justify-content:space-between;padding:8px 12px;background:#312849;flex-shrink:0}#sePoseLab .pl-body{overflow:auto;overscroll-behavior:contain;padding:10px;display:grid;gap:9px}#sePoseLab .pl-row{display:flex;gap:7px;flex-wrap:wrap;align-items:stretch}#sePoseLab .pl-row>*{flex:1 1 95px;min-width:0}#sePoseLab label{display:grid;gap:4px;min-width:0}#sePoseLab button,#sePoseLab input,#sePoseLab select{box-sizing:border-box;background:#243b52;color:#edf3fb;border:1px solid #62788f;border-radius:8px;min-height:40px;padding:7px;font:inherit;max-width:100%}#sePoseLab select{width:100%}#sePoseLab button:disabled{opacity:.45}#sePoseLab input[type=range]{width:100%;padding:0;accent-color:#b48ae8}#sePoseLab header button{flex:0 0 40px;font-size:20px}#sePoseLab hr{border:0;border-top:1px solid #4b526b;width:100%;margin:3px 0}#sePoseLab p,#sePoseLab ol{margin:0}#sePoseLab .pl-note,#sePoseLab small{font-size:11px;color:#b6c7da}#sePoseLab .pl-danger{border-top:1px solid #82626d;padding-top:10px}#sePoseLab .pl-danger button{color:#ffc2c2;border-color:#a36c79}#sePoseLab [data-pl=status]{overflow-wrap:anywhere;color:#c4e6e3}#sePoseLab [data-pl=sequence] li{margin:4px 0}#sePoseLab [data-pl=sequence] li button{min-height:32px;margin-left:5px}@media(max-width:680px){#sePoseLab{top:auto;bottom:10px;max-height:53dvh;width:calc(100vw - 20px);right:10px}}';
 style.textContent+=' #sePoseLab{position:absolute!important;top:8px!important;right:8px!important;bottom:auto!important;width:min(390px,48%)!important;max-height:calc(100% - 16px)!important;z-index:4200!important;background:#141b32f5!important} #sePoseLab .pl-axes{display:grid;grid-template-columns:1fr} #sePoseLab .pl-axes label{grid-template-columns:1fr auto;align-items:center} #sePoseLab .pl-axes input{grid-column:1/-1} @media(max-width:680px),(any-pointer:coarse) and (max-width:1100px){#sePoseLab{top:auto!important;bottom:calc(var(--se-wheel-dock-reserve,52px) + 8px)!important;width:calc(100% - 16px)!important;max-height:min(46dvh,calc(100% - 90px))!important}}';
 document.head.append(style);panel.querySelector('.atelier-scene').append(host);
 const q=k=>host.querySelector('[data-pl="'+k+'"]');
 const say=(s,error=false)=>{q('status').textContent=s;q('status').style.color=error?'#ffc0c0':'';};
 const safe=fn=>()=>{try{fn();}catch(e){say(String(e.message||e),true);}};
 const bind=(k,fn)=>q(k).addEventListener('click',safe(fn));
 let anchor=actual(),preview=null,raf=0,monitor=0,seq=[],undo=[];
 const userPoses=()=>Array.isArray(r.poseLibrary)?r.poseLibrary.filter(x=>x&&typeof x.id==='string'&&typeof x.label==='string'&&x.pose&&typeof x.pose==='object').slice(0,64):[];
 const sources=()=>[{id:'@anchor',label:'Current anchor',pose:anchor},{id:'@neutral',label:'Neutral',pose:{}},...userPoses(),...Object.entries(r.clips||{}).flatMap(([id,c])=>(c.timeline||[]).length?[{id:'@'+id+':start',label:c.label+' · first key',pose:c.timeline[0].pose},{id:'@'+id+':mid',label:c.label+' · middle',pose:M.sample(bones,c.timeline,c.duration/2)}]:[])];
 const by=id=>sources().find(x=>x.id===id)||sources()[0];
 const source=k=>clone(by(q(k).value).pose);
 function refresh(){
  const opts=sources();
  for(const k of ['pose','from','to']){const el=q(k),old=el.value;el.replaceChildren(...opts.map(x=>{const o=document.createElement('option');o.value=x.id;o.textContent=x.label;return o;}));el.value=opts.some(x=>x.id===old)?old:k==='to'?'@neutral':'@anchor';}
  const editable=userPoses().some(x=>x.id===q('pose').value);for(const k of ['update','rename','delete'])q(k).disabled=!editable;
  q('bakeAB').disabled=q('bakeSeq').disabled=q('bakeLayer').disabled=r.schema!=='swyrl-cloth-skin-v1';
  const list=q('sequence');list.replaceChildren();seq.forEach((item,i)=>{const li=document.createElement('li');li.textContent=item.label;for(const [label,delta] of [['↑',-1],['↓',1],['×',0]]){const b=document.createElement('button');b.type='button';b.textContent=label;b.setAttribute('aria-label',(delta===0?'Remove ':delta<0?'Move up ':'Move down ')+item.label);b.disabled=delta!==0&&(i+delta<0||i+delta>=seq.length);b.onclick=()=>{if(delta===0)seq.splice(i,1);else [seq[i],seq[i+delta]]=[seq[i+delta],seq[i]];refresh();};li.append(b);}list.append(li);});
 }
 for(const b of bones){const o=document.createElement('option');o.value=b.id;o.textContent=b.label;q('bones').append(o);}
 function mask(){
  const m=q('mask').value;if(m==='all')return null;
  if(m==='custom')return new Set([...q('bones').selectedOptions].map(o=>o.value));
  const out=new Set();
  if(m==='selected'){out.add(se220Joint);for(const b of bones)if(out.has(b.parent))out.add(b.id);}
  else for(const b of bones)if(m==='upper'?/spine|chest|neck|head|clav|shoulder|arm|elbow|wrist|hand|finger|thumb|index|middle|ring|pinky/i.test(b.id):/thigh|leg|knee|shin|calf|ankle|foot|toe/i.test(b.id))out.add(b.id);
  if(!out.size)throw Error('No matching bones. Choose a custom motion mask.');
  return out;
 }
 const dirty=()=>{owner.editedAt='local';if(typeof markDirty==='function')markDirty();};
 const remember=()=>{undo.push({pose:original(),library:structuredClone(userPoses())});if(undo.length>20)undo.shift();};
 function stop(restore=true){cancelAnimationFrame(raf);raf=0;if(preview&&restore&&valid())se220RigPose(r.pose);preview=null;}
 function apply(p,masked=true){stop();se220Playing=false;remember();se220RigRemember();r.pose=masked?M.blend(bones,original(),p,1,'linear',mask()):clone(p);se220RigPose(r.pose);se220RigJointUI();dirty();}
 function save(label,p){
  label=label.trim().slice(0,56);if(!label)throw Error('Enter a pose name.');
  const lib=userPoses();if(lib.length>=64)throw Error('64 saved poses maximum.');
  remember();const id='pose_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,8);r.poseLibrary=[...lib,{id,label,pose:clone(p)}];dirty();refresh();q('pose').value=id;refresh();say('Saved '+label+' with the model.');
 }
 function selectedUser(){const item=userPoses().find(x=>x.id===q('pose').value);if(!item)throw Error('Select a saved pose first.');return item;}
 function mutateUser(fn){const item=selectedUser();remember();r.poseLibrary=fn(userPoses(),item);dirty();refresh();}
 function seconds(){const n=Number(q('seconds').value);if(!Number.isFinite(n)||n<.3||n>4)throw Error('Duration must be 0.3–4 seconds.');return n;}
 function ab(){return M.sequence(bones,[source('from'),source('to')],seconds(),q('curve').value,mask());}
 function sequence(){return M.sequence(bones,seq.map(x=>x.pose),seconds(),q('curve').value,mask());}
 function layer(){
  const keys=r.timeline;if(!Array.isArray(keys)||keys.length<2)throw Error('Select an existing animation clip.');
  const start=keys[0].pose,selected=mask(),amount=Number(q('amount').value)/100;
  return keys.map(k=>({time:k.time,pose:M.layer(bones,anchor,start,k.pose,amount,selected)}));
 }
 function display(p){if(!valid())return;se220Playing=false;preview=clone(p);se220RigPose(preview);}
 function play(keys,ping=false){
  stop();se220Playing=false;const duration=keys.at(-1).time,start=performance.now();
  function frame(now){if(!valid()){close();return;}const elapsed=(now-start)/1000,t=ping?duration-Math.abs(elapsed%(duration*2)-duration):Math.min(duration,elapsed);display(M.sample(bones,keys,t));q('scrub').value=String(Math.round(100*t/duration));q('percent').textContent=q('scrub').value+'%';if(ping||elapsed<duration)raf=requestAnimationFrame(frame);else{raf=0;say('Preview complete. Apply preview or stop to restore.');}}
  raf=requestAnimationFrame(frame);say(ping?'Looping transition.':'Previewing motion on native skeleton.');
 }
 function bake(keys){
  if(r.schema!=='swyrl-cloth-skin-v1'||!r.clips)throw Error('This rig supports native key editing but not a named clip bank.');
  const label=q('clip').value.trim().slice(0,50);if(!label)throw Error('Name the new animation clip.');
  const id=label.toLowerCase().replace(/[^a-z0-9_-]+/g,'_').replace(/^[^a-z]+/,'').slice(0,30);
  if(id.length<2)throw Error('Use a clip name beginning with a letter.');
  const existing=Object.hasOwn(r.clips,id);if(existing&&!confirm('Replace clip '+r.clips[id].label+'?'))return;
  if(!existing&&Object.keys(r.clips).length>=8)throw Error('This rig has 8 clips. Name an existing clip to explicitly replace it, or save a separate model copy first.');
  const duration=keys.at(-1).time,clip={label,duration,loop:false,timeline:structuredClone(keys)};
  const prior={...r.clips,[r.activeClip]:{...r.clips[r.activeClip],duration:r.duration,loop:r.loop,timeline:structuredClone(r.timeline)}};
  const next={...r,clips:{...prior,[id]:clip},activeClip:id,duration,loop:false,timeline:structuredClone(keys),pose:clone(keys[0].pose)};
  if(!se220RigValidate(next))throw Error('Native clip validation rejected these keys; existing clip unchanged.');
  stop();se220Playing=false;Object.assign(r,next);se220Time=0;se220RigPose(r.pose);se220RigRefresh();se220RigTouched('Pose Lab baked '+label+'.');refresh();say('Baked '+keys.length+' editable keys into '+label+'.');
 }
 function close(){stop();cancelAnimationFrame(monitor);host.remove();style.remove();document.removeEventListener('pointerdown',interrupt,true);document.removeEventListener('keydown',escape,true);sePoseLab=null;}
 function interrupt(e){if(preview&&e.target.closest?.('#modelAtelierRigStudio,#se496ModeTabs,#swWheelyLaunch,#seStudioToolLaunch'))stop();}
 function escape(e){if(e.key==='Escape'&&host.contains(document.activeElement)){e.stopPropagation();close();}}
 document.addEventListener('pointerdown',interrupt,true);document.addEventListener('keydown',escape,true);
 sePoseLab={valid,close,inspect:()=>({open:true,preview:!!preview,poses:userPoses().length,sequence:seq.length,activeClip:r.activeClip,keys:r.timeline.length})};
 const joint=q('joint');for(const b of bones){const o=document.createElement('option');o.value=b.id;o.textContent=b.label;joint.append(o);}joint.value=bones.some(b=>b.id===se220Joint)?se220Joint:bones[0].id;se220Joint=joint.value;
 const axes=['x','y','z'];function syncJoint(force=false){const v=r.pose?.[joint.value]||[0,0,0];axes.forEach((k,i)=>{const el=q(k);if(!force&&document.activeElement===el)return;const n=Math.round(v[i]*180/Math.PI);if(el.value!==String(n))el.value=String(n);const label=n+'°';if(q(k+'val').textContent!==label)q(k+'val').textContent=label;});}
 joint.onchange=()=>{stop();se220Joint=joint.value;se220RigJointUI();syncJoint(true);};axes.forEach((k,i)=>{q(k).oninput=()=>{q(k+'val').textContent=q(k).value+'°';};q(k).onchange=safe(()=>{const next=original();next[joint.value][i]=Number(q(k).value)*Math.PI/180;apply(next,false);syncJoint(true);say('Joint rotation updated. Save current to retain this pose.');});});syncJoint(true);
 function watch(){if(!valid()){close();return;}syncJoint();monitor=requestAnimationFrame(watch);}monitor=requestAnimationFrame(watch);
 q('pose').onchange=refresh;
 bind('close',close);bind('save',()=>save(q('name').value,actual()));bind('apply',()=>{apply(source('pose'));say('Applied selected pose. Edit joint rotations above.');});
 bind('update',()=>{const p=actual();mutateUser((lib,item)=>lib.map(x=>x.id===item.id?{...x,pose:p}:x));say('Saved pose updated.');});
 bind('duplicate',()=>save(q('name').value||by(q('pose').value).label+' copy',source('pose')));
 bind('rename',()=>{const n=q('name').value.trim();if(!n)throw Error('Enter a new pose name.');mutateUser((lib,item)=>lib.map(x=>x.id===item.id?{...x,label:n.slice(0,56)}:x));say('Renamed saved pose.');});
 bind('delete',()=>{const item=selectedUser();if(confirm('Delete saved pose '+item.label+'?')){mutateUser(lib=>lib.filter(x=>x.id!==item.id));say('Pose deleted; animation clips unchanged.');}});
 bind('neutral',()=>{apply({});say('Neutral applied to selected motion bones.');});
 bind('mirror',()=>{apply(M.mirror(bones,actual()));say('Mirrored local rotations across X; verify asymmetric rigs.');});
 bind('anchor',()=>{anchor=actual();stop();refresh();say('Captured anchor.');});
 bind('undo',()=>{stop();const prev=undo.pop();if(!prev)throw Error('No Pose Lab edit to undo.');r.pose=prev.pose;r.poseLibrary=prev.library;se220RigPose(r.pose);se220RigJointUI();dirty();refresh();say('Undid Pose Lab edit.');});
 bind('play',()=>play(ab()));bind('ping',()=>play(ab(),true));bind('stop',()=>{stop();say('Restored editable pose.');});bind('keep',()=>{if(!preview)throw Error('Preview a pose first.');const p=preview;apply(p,false);say('Preview applied without changing clip keys.');});
 q('scrub').oninput=safe(()=>{stop();const keys=ab(),v=Number(q('scrub').value);display(M.sample(bones,keys,keys.at(-1).time*v/100));q('percent').textContent=v+'%';});
 bind('layer',()=>play(layer()));bind('bakeLayer',()=>bake(layer()));bind('add',()=>{if(seq.length>=7)throw Error('Maximum seven sequence poses.');seq.push({label:by(q('pose').value).label,pose:source('pose')});refresh();});
 bind('clear',()=>{seq=[];refresh();});bind('previewSeq',()=>play(sequence()));bind('bakeSeq',()=>bake(sequence()));bind('bakeAB',()=>bake(ab()));
 bind('key',()=>{if(preview){const p=preview;apply(p,false);}se220R('Key')?.click();say('Native Save key action sent at current playhead.');});
 refresh();say('Ready. Edit joints, save a pose or use an existing clip pose.');
}
window.SWYRL_ENGINE_POSE_LAB=Object.freeze({inspect:()=>sePoseLab?.inspect()||{open:false}});
/* POSE_LAB_V1_END */
