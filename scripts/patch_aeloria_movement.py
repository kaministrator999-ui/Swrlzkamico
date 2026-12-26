import sys,json,subprocess
from pathlib import Path
src,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
PIN={'name':'Aeloria-Emberdrake-R34-Locomotion.swyrl.json','size':30886843,'sha256':'33ebee638376f42dd0d522d505284384cfb446a8ce24dbc02e82d623b3fd7026','bones':37,'triangles':374664,'clips':6}
def replace(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b,1)
e=(src/'swrlz-engine-v11.552.js').read_text();h=(src/'modeler.html').read_text()
def E(a,b):
 global e;e=replace(e,a,b)
def H(a,b):
 global h;h=replace(h,a,b)
# Existing animation callers are unaffected unless this new actor explicitly enables blending.
E("let active='',elapsed=0,activeFrames=null;\n function animate(name,dt){","let active='',elapsed=0,activeFrames=null,blendFrom=null,blendElapsed=0,transition=null;\n function animate(name,dt,realDt=dt){")
E("active=name;activeFrames=frames;elapsed=0;}","""const prior=active,priorDuration=rig?.clips?.[prior]?.duration,motion=n=>n==='walk_regal_staff'||n==='run_regal_staff';
   const phase=options.aeloriaMotion&&motion(prior)&&motion(name)&&prior!==name&&priorDuration>0?(elapsed%priorDuration)/priorDuration:0;
   if(options.aeloriaMotion){blendFrom=new Map([...bones].map(([id,b])=>[id,b.quaternion.clone()]));blendElapsed=0;transition={from:prior,to:name,phase};}
   active=name;activeFrames=frames;elapsed=phase*(Number(clip.duration)||0);}""")
E("for(const [id,bone] of bones){ea.set(...(a.pose[id]||[0,0,0]));eb.set(...(b.pose[id]||[0,0,0]));qa.setFromEuler(ea);qb.setFromEuler(eb);bone.quaternion.copy(qa.slerp(qb,w));}","""if(blendFrom)blendElapsed+=Math.max(0,realDt);
  const weight=blendFrom?Math.min(1,blendElapsed/.18):1;
  for(const [id,bone] of bones){ea.set(...(a.pose[id]||[0,0,0]));eb.set(...(b.pose[id]||[0,0,0]));qa.setFromEuler(ea);qb.setFromEuler(eb);qa.slerp(qb,w);bone.quaternion.copy(blendFrom?blendFrom.get(id).clone().slerp(qa,weight):qa);}
  if(weight>=1)blendFrom=null;""")
E("resetAnimation(name){active='';elapsed=0;return animate(name,0);}","resetAnimation(name){if(options.aeloriaMotion)activeFrames=null;else active='';elapsed=0;return animate(name,0);}")
E("time:clip?.duration?(clip.loop?elapsed%clip.duration:Math.min(elapsed,clip.duration)):0};","time:clip?.duration?(clip.loop?elapsed%clip.duration:Math.min(elapsed,clip.duration)):0,...(options.aeloriaMotion?{transition,blendRemaining:blendFrom?Math.max(0,.18-blendElapsed):0}:{})};")
E("const materialPass=variant==='guardian-b09',upgraded=variant==='guardian'||materialPass;\n if(!['legacy','guardian','guardian-b09'].includes(variant))","const aeloriaTest=variant==='aeloria-b09',materialPass=variant==='guardian-b09'||aeloriaTest,upgraded=variant==='guardian'||variant==='guardian-b09';\n if(!['legacy','guardian','guardian-b09','aeloria-b09'].includes(variant))")
E("if(upgraded&&typeof provider.loadGuardianCharacter!=='function')","if((upgraded||aeloriaTest)&&typeof provider.loadGuardianCharacter!=='function')")
E("onProgress(upgraded?'Preparing Nyxen R11':'Preparing Nyxen');","onProgress(aeloriaTest?'Preparing Aeloria R34 movement test':upgraded?'Preparing Nyxen R11':'Preparing Nyxen');")
E("if(upgraded){archive=null;character=await provider.loadGuardianCharacter('character',onProgress);}","if(upgraded||aeloriaTest){archive=null;character=await provider.loadGuardianCharacter(aeloriaTest?'aeloria':'character',onProgress);}")
E("{nativeAvatarMaterial:upgraded});character=null;\n onProgress('Preparing Nyxen textures');","{nativeAvatarMaterial:upgraded||aeloriaTest,aeloriaMotion:aeloriaTest});character=null;\n onProgress(aeloriaTest?'Preparing Aeloria textures':'Preparing Nyxen textures');")
E("let guardianTextures=null;\n if(upgraded)","if(aeloriaTest&&(!heroTextures.loaded||heroTextures.failed))throw Error('Aeloria texture validation failed');\n let guardianTextures=null;\n if(upgraded)")
E("let heroIdle=null,heroRun=null,npcIdle=null,lastMotion='idle';","""let heroIdle=null,heroRun=null,npcIdle=null,lastMotion='idle';
 let movementSpeed=0,achievedSpeed=0,movementMode='idle',totalDistance=0,moveSeconds=0;
 const regal={walk:{clip:'walk_regal_staff',speed:.7172131147540984},run:{clip:'run_regal_staff',speed:1.757105943152455}};
 if(aeloriaTest){if(!Object.values(regal).every(k=>hero.clips[k.clip]?.timeline?.length===65))throw Error('Missing approved Aeloria walk/run');heroIdle=efGuardianIdle(hero,efGuardianClips.guardian);}""")
E("function resetAnimations(){lastMotion='idle';if(upgraded){heroIdle.reset();npcIdle.reset();}else hero.resetAnimation('idle');}","function resetAnimations(){lastMotion='idle';movementSpeed=achievedSpeed=totalDistance=moveSeconds=0;movementMode='idle';if(aeloriaTest)heroIdle.reset();else if(upgraded){heroIdle.reset();npcIdle.reset();}else hero.resetAnimation('idle');}")
E("const p=hero.root.position,old=p.clone();\n town.root.updateWorldMatrix", """const p=hero.root.position,old=p.clone();
 if(aeloriaTest){
  const length=Math.hypot(dx,dz),strength=dt>0?Math.min(1,length/(7*dt)):0;
  const desired=strength<.015?'idle':strength<.58?'walk':'run';movementMode=desired;
  const target=desired==='idle'?0:regal[desired].speed;
  if(desired==='idle'){movementSpeed=0;dx=dz=0;}
  else {movementSpeed+=Math.max(-5*dt,Math.min(5*dt,target-movementSpeed));const factor=length>0?Math.min(movementSpeed*dt,length)/length:0;dx*=factor;dz*=factor;}
 }
 town.root.updateWorldMatrix""")
E("if(upgraded){\n  const motion=speed<.05?'idle'","""if(aeloriaTest){
  achievedSpeed=speed;totalDistance+=distance;if(speed>.025)moveSeconds+=dt;
  const motion=speed<.025?'idle':movementMode==='run'?'run':'walk';
  if(motion==='idle'){if(lastMotion!=='idle')heroIdle.reset();heroIdle.advance(dt);}
  else {const clip=regal[motion];hero.animate(clip.clip,dt*speed/clip.speed,dt);}
  lastMotion=motion;
 }else if(upgraded){
  const motion=speed<.05?'idle'""")
E("return {variant,hero:{position:hero.root.position.toArray()","return {variant,...(aeloriaTest?{movement:{mode:movementMode,speed:achievedSpeed,target:movementSpeed,totalDistance,moveSeconds,idle:heroIdle.inspect()}}:{}),hero:{position:hero.root.position.toArray()")
E("materialId:'emberfall-lanternreach-southgate-b09',prepared:null","materialId:'emberfall-lanternreach-southgate-b09',aeloriaId:'emberfall-lanternreach-aeloria-movement-b09',prepared:null")
E("function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema,efLanternreachB09Refs.schema].includes(r.schema);}","const efLanternreachAeloriaRefs=Object.freeze(Object.fromEntries(Object.entries({...efLanternreachB09Refs,schema:'swyrl-lanternreach-assets-v4',character:"+json.dumps(PIN['name'])+",characterHash:"+json.dumps(PIN['sha256'])+"}).filter(([k])=>k!=='guardian'&&k!=='guardianHash')));\nfunction efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema,efLanternreachB09Refs.schema,efLanternreachAeloriaRefs.schema].includes(r.schema);}")
E("refs=prepared?.variant==='guardian-b09'?efLanternreachB09Refs:","refs=prepared?.variant==='aeloria-b09'?efLanternreachAeloriaRefs:prepared?.variant==='guardian-b09'?efLanternreachB09Refs:")
E("expected=materialPass?efLanternreachB09Refs:upgraded?efLanternreachGuardianRefs:efLanternreachRefs;","expected=ref.schema===efLanternreachAeloriaRefs.schema?efLanternreachAeloriaRefs:materialPass?efLanternreachB09Refs:upgraded?efLanternreachGuardianRefs:efLanternreachRefs;")
E("if(upgraded){const roles={town:'lanternreach-town'","if(upgraded||refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema){const roles={town:'lanternreach-town'")
E("return materialPass?'guardian-b09':upgraded?'guardian':'legacy';","return refs[0].nativeAsset.schema===efLanternreachAeloriaRefs.schema?'aeloria-b09':materialPass?'guardian-b09':upgraded?'guardian':'legacy';")
E("name:variant==='guardian-b09'?'Emberfall · Lanternreach — Southgate B09'","name:variant==='aeloria-b09'?'Emberfall · Lanternreach — Aeloria Movement Test':variant==='guardian-b09'?'Emberfall · Lanternreach — Southgate B09'")
E("...(variant==='guardian-b09'?{assetRevision:","...(variant==='aeloria-b09'?{assetRevision:'aeloria-r34-town-b09-r2',movementTest:true}:variant==='guardian-b09'?{assetRevision:")
E("name:variant==='guardian-b09'?'Lanternreach B09':'Lanternreach B08'","name:variant==='guardian-b09'||variant==='aeloria-b09'?'Lanternreach B09':'Lanternreach B08'")
E("name:variant!=='legacy'?'Nyxen R11 · Player'","name:variant==='aeloria-b09'?'Aeloria R34 · Movement Test Player':variant!=='legacy'?'Nyxen R11 · Player'")
E("template===efLanternreach.materialId){if(dirty","template===efLanternreach.materialId||template===efLanternreach.aeloriaId){if(dirty")
E("efLoadLanternreach(template===efLanternreach.materialId?'guardian-b09':","efLoadLanternreach(template===efLanternreach.aeloriaId?'aeloria-b09':template===efLanternreach.materialId?'guardian-b09':")
E("const s=ef194.session;if(!s||s.dead||paused)return false;\n if(s.cooldowns[which]>0)","const s=ef194.session;if(!s||s.dead||paused||s.lanternreach?.variant==='aeloria-b09')return false;\n if(s.cooldowns[which]>0)")
E("quest:s?.quest||null,lastError:ef194.lastError,lanternreach:","quest:s?.quest||null,lastError:ef194.lastError,...(s?.lanternreach?.variant==='aeloria-b09'?{movementCamera:{position:perspectiveCamera.position.toArray(),distance:s.cameraDistance}}:{}),lanternreach:")
H('"clips":4}});\n window.SWYRL_ENGINE_LANTERNREACH_ASSETS','"clips":4},"aeloria":'+json.dumps(PIN,separators=(',',':'))+'});\n window.SWYRL_ENGINE_LANTERNREACH_ASSETS')
card='data-project-template="emberfall-lanternreach-southgate-b09"';i=h.index('</button>',h.index(card))+len('</button>');h=h[:i]+'<button class="project-card ef194-project-card" data-project-template="emberfall-lanternreach-aeloria-movement-b09"><span class="project-icon">🐉</span><strong>Emberfall · Lanternreach — Aeloria Movement Test</strong><span class="template-tag">LOCOMOTION TEST · B09</span><p>Play Aeloria R34 on Southgate B09. Test regal idle, walk and run with original terrain, camera and controls. No combat or permanent selection change.</p><span class="hint">Open Aeloria Movement Test</span></button>'+h[i:]
(out/'swrlz-engine-v11.552.js').write_text(e);(out/'modeler.html').write_text(h);(out/'index.html').write_text(h)
subprocess.run(['node','--check',str(out/'swrlz-engine-v11.552.js')],check=True)
print('Aeloria movement-only B09 generated',PIN)
