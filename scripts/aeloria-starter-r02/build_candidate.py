import argparse,json,hashlib,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.overlay.resolve();out=a.output.resolve()
assert src!=out and not out.exists()
shutil.copytree(src,out)
js=out/'swrlz-engine-v11.552.js';s=js.read_text()
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
pin={"name":"Aeloria-Ashwayfarer-Starter-R02.swyrl.json","size":15178856,"sha256":"a17684666fa2543cb0aba04b17b4137abf8e15598a2fa8e50050a7200792c2d4","bones":37,"triangles":117897,"clips":7}
once("motion=n=>n==='walk_regal_staff'||n==='run_regal_staff';","motion=n=>n==='walk_regal_staff'||n==='run_regal_staff'||n==='sprint_regal_staff';")
once("const regal={walk:{clip:'walk_regal_staff',speed:.7172131147540984},run:{clip:'run_regal_staff',speed:1.757105943152455}};",
"""const aeloriaR02=variant==='aeloria-b14-starter-r02';
 const regal=aeloriaR02?{walk:{clip:'walk_regal_staff',speed:.9617494,target:1.02},run:{clip:'run_regal_staff',speed:2.4234361,target:2.70},sprint:{clip:'sprint_regal_staff',speed:2.8604639,target:3.65}}:{walk:{clip:'walk_regal_staff',speed:.7172131147540984},run:{clip:'run_regal_staff',speed:1.757105943152455}};""")
once("""if(aeloriaTest){
  const length=Math.hypot(dx,dz),strength=dt>0?Math.min(1,length/(7*dt)):0;
  const desired=strength<.015?'idle':strength<.58?'walk':'run';movementMode=desired;""",
"""if(aeloriaR02){
  const length=Math.hypot(dx,dz),strength=dt>0?Math.min(1,length/(7*dt)):0;
  const desired=strength<.025?'idle':strength<.52?'walk':strength<.86?'run':'sprint';movementMode=desired;
  if(desired==='idle'){movementSpeed=0;dx=dz=0;}
  else{
   const yaw=Math.atan2(dx,dz),delta=Math.atan2(Math.sin(yaw-hero.root.rotation.y),Math.cos(yaw-hero.root.rotation.y));
   const turn=Math.max(-5*Math.PI*dt,Math.min(5*Math.PI*dt,delta));hero.root.rotation.y+=turn;
   const alignment=Math.max(0,Math.cos(delta-turn)),target=regal[desired].target*alignment;
   movementSpeed+=Math.max(-7*dt,Math.min(5*dt,target-movementSpeed));
   const move=Math.min(length,movementSpeed*dt)*alignment;
   dx=Math.sin(hero.root.rotation.y)*move;dz=Math.cos(hero.root.rotation.y)*move;
  }
 }else if(aeloriaTest){
  const length=Math.hypot(dx,dz),strength=dt>0?Math.min(1,length/(7*dt)):0;
  const desired=strength<.015?'idle':strength<.58?'walk':'run';movementMode=desired;""")
# compose on both the live base and Nyx #631 candidate
if "if(distance>1e-5&&!nyxMotion){" in s:once("if(distance>1e-5&&!nyxMotion){","if(distance>1e-5&&!nyxMotion&&!aeloriaR02){")
else:once("if(distance>1e-5){const targetYaw=Math.atan2(p.x-old.x,p.z-old.z)","if(distance>1e-5&&!aeloriaR02){const targetYaw=Math.atan2(p.x-old.x,p.z-old.z)")
once("const motion=speed<.025?'idle':movementMode==='run'?'run':'walk';","const motion=speed<.025?'idle':aeloriaR02?(speed<1.18?'walk':speed<3.08?'run':'sprint'):movementMode==='run'?'run':'walk';")
# preserve immutable v27, introduce independent explicit v28 and strict role
needle="\"aeloria-starter-r01\"]\n].map(([variant";assert s.count(needle)==1
s=s.replace(needle,"\"aeloria-starter-r01\"],\n ['aeloria-b14-starter-r02','aeloria-b14','aeloria','b14','starter-aeloria-r02',28,efLanternreachAeloriaB14Refs,"+json.dumps(pin,separators=(',',':'))+",'aeloria-starter-r02']\n].map(([variant")
once("selectedProfile.hero+'-'+map+'-starter'","selectedProfile.hero==='aeloria'&&map==='b14'?'aeloria-b14-starter-r02':selectedProfile.hero+'-'+map+'-starter'")
js.write_text(s)
for file in ['index.html','modeler.html']:
 f=out/file;h=f.read_text();needle='"starter-aeloria":'+json.dumps({"name":"Aeloria-Ashwayfarer-Starter-R01.swyrl.json","size":15063660,"sha256":"b4f02df58f093cbd14e674d6dd54c2342d0b71ec0f15b99f815015a5e8ea7a9d","bones":37,"triangles":117897,"clips":6},separators=(',',':'))
 assert h.count(needle)==1
 f.write_text(h.replace(needle,needle+',"starter-aeloria-r02":'+json.dumps(pin,separators=(',',':')),1))
print('candidate',hashlib.sha256(js.read_bytes()).hexdigest())
