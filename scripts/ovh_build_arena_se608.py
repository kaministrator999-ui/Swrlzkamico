#!/usr/bin/env python3
"""SE608: separate arena starter, exact SE607 baseline, no deployment."""
import hashlib,json,subprocess
from pathlib import Path
T=Path('.deploy/engine-runtime/payload')
def sha(b):return hashlib.sha256(b).hexdigest()
base='9c348797d1c6fdd7924e2d28635bcddb0c20b0c9'
def released(path):return subprocess.check_output(['git','show',base+':'+str(path)])
m=json.loads(released(T/'manifest.json'));p=T/'overlay/swrlz-engine-v11.552.js';data=released(p)
assert not m['qaOnly'] and sha(data)==m['assets'][p.name]['sha256']=='570c76c629840bd97ac5ed3d219b89ebf3c7a16f61e3dbefb13fa60ac64d448e'
assert m['assets']['modeler.html']['sha256']=='f8e2f488aa8c2911cdc0cbad8cb35af80b5a9b78e537117023535bca924993c6'
s=data.decode()
def patch(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b,1)
patch('async function se607Create(){','async function se607Create(arena=false){')
patch('name:"Synthia · VR Embodiment Lab",template:SE607_GAME_ID,kind:SE607_GAME_ID,environment:"starter",avatar:', 'name:arena?"Synthia · Fractured Reality":"Synthia · VR Embodiment Lab",template:arena?SE608_ID:SE607_GAME_ID,kind:SE607_GAME_ID,environment:arena?"spatial-workspace":"starter",environmentSettings:arena?{background:"#0b1021",fogNear:18,fogFar:42,showTerrain:false,showScenery:false,exposure:1.08}:{},avatar:')
patch('setProjectBackground("#111827");rebuildTerrain();makeGroundActor();finishTemplate("hero");const s=se607State();','setProjectBackground(arena?"#0b1021":"#111827");rebuildTerrain();makeGroundActor();if(arena)se608BuildArena();finishTemplate("hero");const s=se607State();')
patch('orbit.target.set(0,.9,0);camera.position.set(2.3,1.65,3.2);orbit.update()}initializeHistory("Created Synthia VR embodiment lab");','orbit.target.set(0,.9,arena?-2:0);camera.position.set(arena?10:2.3,arena?8:1.65,arena?13:3.2);orbit.update()}initializeHistory(arena?"Created Fractured Reality arena":"Created Synthia VR embodiment lab");')
patch('function se607LeaveSession(){const s=se607State();','function se607LeaveSession(){se608Reset();const s=se607State();')
patch('avatar.sample(sample,now);se607Buttons(s,inputs);avatar.tick(dt,now,speed);','avatar.sample(sample,now);se607Buttons(s,inputs);avatar.tick(dt,now,speed);se608Input(inputs,sample,avatar);')
patch('if(id!==SE607_GAME_ID)return se607PriorTemplate(id,force);','if(id!==SE607_GAME_ID&&id!==SE608_ID)return se607PriorTemplate(id,force);')
patch('return se607Create()\n};','return se607Create(id===SE608_ID)\n};')
patch('if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>setTimeout(se607InstallCard,0),{once:true});else setTimeout(se607InstallCard,0);','function se608InstallBoth(){se607InstallCard();se608InstallCard()}\nif(document.readyState==="loading")document.addEventListener("DOMContentLoaded",()=>setTimeout(se608InstallBoth,0),{once:true});else setTimeout(se608InstallBoth,0);')
patch('/* SE607_GAME_AVATAR_END */','/* SE607_GAME_AVATAR_END */\n'+Path('scripts/ovh_synthia_arena_se608.js').read_text())
out=Path('arena-evidence');out.mkdir(exist_ok=True);b=s.encode();(out/'clean-runtime.js').write_bytes(b)
(out/'build.json').write_text(json.dumps(dict(baseline=sha(data),candidate=sha(b),bytes=len(b),assetsUnchanged=True,starter='synthia-fractured-reality'),indent=2))
print('SE608_ARENA_BUILD',sha(b))
