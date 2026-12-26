#!/usr/bin/env python3
"""Compose exact native R02/R03 menu environment pins; no public owner bytes."""
import sys,shutil,re
from pathlib import Path
src,dst=map(Path,sys.argv[1:]);shutil.copytree(src,dst,dirs_exist_ok=True)
def replace(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b)
for name in ['modeler.html','index.html']:
 p=dst/name;s=p.read_text()
 # Both current and prior pin are allowed. Only exact missing prior pin lookup
 # falls back; abort, auth and validation failures are never silently ignored.
 specs=[('loadMenuStage','Emberfall-Hollow-Sun-Menu-Stage-R02.swyrl.json',5917807,'2b3d1be03d617b307a02946b093b6efc1e6f71401f512bfe527388478f27950d','R02-weathered-courtyard',76,58947,8),('loadTownMenuStage','Emberfall-Lanternreach-Character-Stage-R03.swyrl.json',4795718,'0324c27c1e69b83f51b6c808153dc3091c61096817dde0c993e878671d57d8eb','R03-lived-in-square',106,38360,15)]
 for fn,file,size,digest,revision,parts,tris,textures in specs:
  a=s.index('},'+fn+':async');b=s.index(' },load',a+3);v=s[a:b]
  pin=re.search(r'const pin=(\{[^\n]+\});',v).group(1)
  new="{name:'%s',size:%d,sha256:'%s'}"%(file,size,digest)
  v=replace(v,'const pin='+pin+';',f'const preferred={new},prior={pin};let pin=preferred;')
  v=replace(v,'const file=await provider.findPinnedNative(pin,{signal});signal?.throwIfAborted();',"""let file;try{file=await provider.findPinnedNative(pin,{signal});}catch(e){if(signal?.aborted||!String(e?.message||'').startsWith('Required private Drive asset unavailable or revision changed: '))throw e;pin=prior;file=await provider.findPinnedNative(pin,{signal});}signal?.throwIfAborted();""")
  if fn=='loadMenuStage':
   v=replace(v,"d.menuStage.revision==='R01-menu'",f"d.menuStage.revision===(pin===preferred?'{revision}':'R01-menu')")
   v=replace(v,'d.parts?.length===51',f'd.parts?.length===(pin===preferred?{parts}:51)')
   v=replace(v,'===99054',f'===(pin===preferred?{tris*3}:99054)')
   v=replace(v,'.size===6',f'.size===(pin===preferred?{textures}:6)')
  else:
   v=replace(v,'d.parts?.length===99',f'd.parts?.length===(pin===preferred?{parts}:99)')
   v=replace(v,'===102474',f'===(pin===preferred?{tris*3}:102474)')
   v=replace(v,"d.menuStage?.heroFront==='+Z'",f"d.menuStage?.heroFront==='+Z'&&(pin!==preferred||d.menuStage.revision==='{revision}')")
  s=s[:a]+v+s[b:]
 p.write_text(s)
p=dst/'swrlz-engine-v11.552.js';s=p.read_text()
a=s.index('function ef630CreateMenuVisual');b=s.index('function ef628',a+30);v=s[a:b]
v=replace(v,'visual=efNativeActorVisual(THREE,d);d=null;slot.pending=visual;slot.created++;',"""const spec={parts:d.parts.length,triangles:d.parts.reduce((n,p)=>n+p.topologyMesh.indices.length/3,0),textures:new Set(d.parts.map(p=>p.uvPaintPNG).filter(Boolean)).size,revision:d.menuStage.revision||'R02'};visual=efNativeActorVisual(THREE,d);d=null;slot.pending=visual;slot.created++;""")
v=replace(v,"r.loaded!==(kind==='town'?15:6)","r.loaded!==spec.textures")
v=replace(v,'slot.pending=null;slot.visual=visual;slot.report=r;','slot.pending=null;slot.visual=visual;slot.report=r;slot.spec=spec;')
v=replace(v,"parts:v?(stageKind==='town'?99:51):0,triangles:v?(stageKind==='town'?34158:33018):0","parts:v?.spec?.parts||0,triangles:v?.spec?.triangles||0,revision:v?.spec?.revision||null")
v=replace(v,'slot.pending=null;slot.visual=null;slot.report=null;','slot.pending=null;slot.visual=null;slot.report=null;slot.spec=null;')
# Scene-only lighting and atmospheric tone, no camera, animation, hero or menu flow changes.
v=replace(v,'hero?0x50364e:0x84546a','hero?0x50364e:0x6f6370')
v=replace(v,'new THREE.FogExp2(0x30354e,.026)','new THREE.FogExp2(0x53515f,.035)')
v=replace(v,'s.add(new THREE.HemisphereLight(0xb6c9f1,0x404055,2.0));light(s,0xffd299,2.25,[-5,9,5]);light(s,0x829cfe,1.6,[5,4,-6]);','s.add(new THREE.HemisphereLight(0xc5cfdf,0x56545f,2.35));light(s,0xffd1a1,2.1,[-5,9,5]);light(s,0xa0b2d8,1.2,[5,4,-6]);')
v=replace(v,'const floating=new THREE.Group();floating.position.set(0,4.85,gateZ);world.add(floating);','const nativeLanternLights=[];for(const x of [-3.75,3.75]){const l=new THREE.PointLight(0xffb56a,0,5.0,2);l.position.set(x,1.05,-3.65);s.add(l);nativeLanternLights.push(l);}const floating=new THREE.Group();floating.position.set(0,4.85,gateZ);world.add(floating);')
v=replace(v,'useNative(native){world.visible=!native;nativeFX.visible=native;}','useNative(native){world.visible=!native;nativeFX.visible=native;nativeLanternLights.forEach(l=>l.intensity=native?7:0);}')
# Restrained warmth on town's stage; keep character framing and full scene unchanged.
v=replace(v,'hemisphere.intensity=town?2.5:2.25;','hemisphere.intensity=town?2.15:2.25;')
v=replace(v,'keyLight.intensity=town?3.3:3.15;','keyLight.intensity=town?2.75:3.15;')
s=s[:a]+v+s[b:];p.write_text(s)
print('Composed stage cohesion candidate')
