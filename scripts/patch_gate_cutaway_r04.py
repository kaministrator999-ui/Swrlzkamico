#!/usr/bin/env python3
"""Verified gated B16 R04 geometry/material transformation; only marked native maps receive it."""

def gate_cutaway(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
 rep('let gothicReport=null,gothicLightUpdate=null;','let gothicReport=null,gothicLightUpdate=null,gothicGateVisibility=null;')
 rep("if(j.id==='lanternreach-art-047-02'||j.id==='lanternreach-art-048-02'){","if((j.id==='lanternreach-art-047-02'&&!document.gothicNativeRevision)||j.id==='lanternreach-art-048-02'){")
 # Use a limited actual geometry raycast only when near the arrival gate. Preserve original material flags on restore.
 rep(' return {families:counts,textureBytes:gothicBytes,textureMaps:6,localLampFields:anchorLights.length,physicalLightPool:physicalLights.length,geometry};', ''' const gateCutaway={enabled:false,active:false,hits:0,restores:0};
   if(document.gothicNativeRevision?.schema==='swyrl-lanternreach-gothic-native-v1'){
    const gates=gothicJobs.filter(j=>j.id.startsWith('lanternreach-art-047-')||(j.id.startsWith('lanternreach-b15-gothic-')&&!j.id.endsWith('-roots')));
    const blockers=gates.filter(j=>['lanternreach-art-047-01','lanternreach-art-047-02','lanternreach-b15-gothic-roofs','lanternreach-b15-gothic-insets','lanternreach-b15-gothic-masonry'].includes(j.id)).map(j=>j.mesh);
    if(gates.length!==10||blockers.length!==5)throw Error('Invalid native gate cutaway group');
    const original=gates.map(j=>({m:j.mesh.material,transparent:j.mesh.material.transparent,opacity:j.mesh.material.opacity,depthWrite:j.mesh.material.depthWrite}));
    const ray=new THREE.Raycaster(),aim=new THREE.Vector3(),direction=new THREE.Vector3();
    gateCutaway.enabled=true;
    let misses=0;
    const set=active=>{
     if(active===gateCutaway.active)return;
     gateCutaway.active=active;if(active)gateCutaway.hits++;else gateCutaway.restores++;
     for(const v of original){v.m.transparent=active?true:v.transparent;v.m.opacity=active?.13:v.opacity;v.m.depthWrite=active?false:v.depthWrite;v.m.needsUpdate=true;}
    };
    gothicGateVisibility=(hero,camera)=>{
     if(!hero||!camera||Math.abs(hero.x)>12||hero.z<111||hero.z>132){misses=0;set(false);return;}
     aim.copy(hero);aim.y+=.92;
     direction.subVectors(aim,camera);const len=direction.length();if(len<.35){set(false);return;}
     ray.set(camera,direction.normalize());ray.near=.05;ray.far=len-.22;
     if(ray.intersectObjects(blockers,false).length){misses=0;set(true);}
     else if(++misses>=3){set(false);}
    };
   }
  return {families:counts,textureBytes:gothicBytes,textureMaps:6,localLampFields:anchorLights.length,physicalLightPool:physicalLights.length,geometry,gateCutaway};''')
 rep('updateGothicLights:position=>gothicLightUpdate?.(position),','updateGothicLights:position=>gothicLightUpdate?.(position),updateGateVisibility:(position,camera)=>gothicGateVisibility?.(position,camera),')
 rep('s.xrRig.updateMatrixWorld(true);\n  return;\n }\n ef194ReleaseCameraRig(s);','s.xrRig.updateMatrixWorld(true);\n  s.lanternreach?.town?.updateGateVisibility?.(p,gameFrame?.eye||s.xrRig.position);\n  return;\n }\n ef194ReleaseCameraRig(s);')
 rep('perspectiveCamera.updateMatrixWorld(true);\n  return;\n }\n perspectiveCamera.position.copy(desired);','perspectiveCamera.updateMatrixWorld(true);\n  s.lanternreach?.town?.updateGateVisibility?.(p,perspectiveCamera.position);\n  return;\n }\n perspectiveCamera.position.copy(desired);')
 return s
