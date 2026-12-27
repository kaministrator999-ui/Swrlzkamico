#!/usr/bin/env python3
"""Refine the original weathered B14 candidate, preserving district tone and adding bounded local lantern lights."""
import hashlib,sys
from pathlib import Path
a,b=map(Path,sys.argv[1:]);raw=a.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='41d4bbba71e892d68fbab495464d452e4c849389fd514adbfd4b162a1f7dea09'
s=raw.decode()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:140],s.count(old))
 s=s.replace(old,new)
rep('const gothicBytes=(4*gothicSize*gothicSize+gothicLightSize*gothicLightSize)*10;','const gothicBytes=(5*gothicSize*gothicSize+gothicLightSize*gothicLightSize)*10;')
rep('let gothicReport=null;','let gothicReport=null,gothicLightUpdate=null;')
rep("['plant',51]]","['plant',51],['water',67]]")
rep("    }else{\n     const veining=", """    }else if(family==='water'){
     // Long, shallow irregular overlapping wave bands; all frequencies tile.
     const wave=.5+.5*Math.sin((v*11+Math.sin(u*Math.PI*4)*.22+Math.sin(u*Math.PI*8)*.14+coarse*.22)*Math.PI*2);
     grain=.40+.24*wave+.24*medium+.12*fine;shape=.3+.38*wave+.23*medium;moss=0;
    }else{
     const veining=""")
rep("  for(const lamp of placements){","""  // Include actual glass/lantern geometry centers for local fixtures, not generic map spots.
  const anchorLights=placements.filter(l=>l.position[1]<20).map(l=>({position:l.position,tone:l.tone,power:l.power||42}));
  for(const j of gothicJobs){if(!/lantern glass|wardlight glass|bridge lights|gate lanterns/i.test(j.name))continue;
   j.mesh.geometry.computeBoundingBox();j.mesh.updateWorldMatrix(true,false);const box=j.mesh.geometry.boundingBox.clone().applyMatrix4(j.mesh.matrixWorld),size=box.getSize(new THREE.Vector3()),v=box.getCenter(new THREE.Vector3());
   // Grouped multi-lantern meshes don't represent a single actual fixture.
   if(Math.max(size.x,size.y,size.z)>2.2||!Number.isFinite(v.x+v.y+v.z))continue;
   if(anchorLights.some(l=>Math.hypot(l.position[0]-v.x,l.position[2]-v.z)<1.25&&Math.abs(l.position[1]-v.y)<2))continue;
   const co=new THREE.Color(j.color||'#ffc789');anchorLights.push({position:[v.x,v.y,v.z],tone:co.b>co.r||co.g>co.r?'teal':'amber',power:35});
  }
  for(const lamp of anchorLights){""")
rep("  const lampMap=new THREE.CanvasTexture(c);","""  // Four reusable, shadowless local point lights. Never instantiate one per
  // fixture; the fixed pool follows the current player and maintains shader count.
  const physicalLights=Array.from({length:4},(_,i)=>{const l=new THREE.PointLight(0xffb271,0,8.2,2);l.name='Lanternreach bounded local lamp '+(i+1);root.add(l);return l;});
  const lastLightPosition=new THREE.Vector3(Infinity,0,Infinity),lightPositions=anchorLights.map(l=>({position:new THREE.Vector3(...l.position),tone:l.tone,power:l.power}));
  gothicLightUpdate=heroPosition=>{
   if(!heroPosition||lastLightPosition.distanceToSquared(heroPosition)<.60)return;
   lastLightPosition.copy(heroPosition);
   const ordered=lightPositions.map(l=>({l,d:l.position.distanceToSquared(heroPosition)})).sort((a,b)=>a.d-b.d);
   physicalLights.forEach((light,i)=>{const v=ordered[i];if(!v||v.d>300){light.intensity=0;return;}light.position.copy(v.l.position);light.color.set(v.l.tone==='teal'?0x87ced4:0xffb676);light.intensity=v.l.tone==='teal'?12:19;light.distance=8.2;});
  };
  gothicLightUpdate(new THREE.Vector3(0,0,150));
  const lampMap=new THREE.CanvasTexture(c);""")
rep("ground:['stone',.52,.32,[.83,.97,1.10],.94,.48]","ground:['stone',.55,.20,[.93,.99,1.05],.94,.48]")
rep("water:['stone',.47,.33,[.65,.89,1.06],.42,.32]","water:['water',.50,.20,[.70,.90,1.04],.40,.48]")
# Existing ground shader gives actual pave/earth metric. Use this to preserve olive
# verge against cool stone and keep source ward colors on high-chroma emblem ink.
old="const surf='vec3 b15N"
new="const groundSetup=group==='ground'?'float b15Pave='+ (groundMetric?'b14pave':groundStrip?'b09mask':'1.0') + '; vec3 b15GroundTone=mix(vec3(0.84,1.10,0.73),b15Tone,b15Pave); float b15GroundFactor=mix(0.64,b15Factor,b15Pave);':'float b15Pave=1.0; vec3 b15GroundTone=b15Tone; float b15GroundFactor=b15Factor;';\n    const surf='vec3 b15N"
rep(old,new)
# Use dynamic tone/factor; blend only tonal, not full-value border around crest.
rep("vec3 b15Pigment=mix(diffuseColor.rgb,vec3(b15L)*b15Tone,b15Muted)*b15Tone*b15Factor;","'+groundSetup+' "+ "vec3 b15Pigment=mix(diffuseColor.rgb,vec3(b15L)*b15GroundTone,b15Muted)*b15GroundTone*b15GroundFactor;")
rep("b15Tex.b*0.22","b15Tex.b*mix(0.40,0.22,b15Pave)")
rep("diffuseColor.rgb=mix(b15Pigment,b15Original*0.81,b15Keep)*(vec3(1.0)+b15Warm);","float b15Spread=(max(max(b15Original.r,b15Original.g),b15Original.b)-min(min(b15Original.r,b15Original.g),b15Original.b))/max(max(max(b15Original.r,b15Original.g),b15Original.b),0.001); vec3 b15Crest=b15Original*mix(0.57,0.76,smoothstep(0.12,0.65,b15Spread)); diffuseColor.rgb=mix(b15Pigment,b15Crest,b15Keep)*(vec3(1.0)+b15Warm*0.65);")
rep("textureMaps:5,localLampFields:placements.length,geometry","textureMaps:6,localLampFields:anchorLights.length,physicalLightPool:physicalLights.length,geometry")
rep("gothicReport?.textureMaps!==5","gothicReport?.textureMaps!==6")
rep(" return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose,"," return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose,updateGothicLights:position=>gothicLightUpdate?.(position),")
rep(" const p=hero.root.position,old=p.clone();"," const p=hero.root.position,old=p.clone();town.updateGothicLights?.(p);")
rep("const townBudget=(bridgePass?176:96)*1024*1024;","const townBudget=(bridgePass?176:96)*1024*1024;") if False else None
b.write_text(s);print(hashlib.sha256(b.read_bytes()).hexdigest())
