#!/usr/bin/env python3
'''Source-only opt-in Act I checkpoint, composition from exact held B17.'''
import json,hashlib,pathlib,shutil,sys
D=pathlib.Path(__file__).resolve().parent/'act1-route';SRC=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve()
assert not OUT.exists() and '.deploy' not in OUT.parts and not OUT.is_relative_to(SRC),'Output must be isolated'
OUT.mkdir(parents=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
js=(SRC/'swrlz-engine-v11.552.js').read_text();html=(SRC/'index.html').read_text()
assert sha(js.encode())=='7958e4a0652573fab25a7e0830536d11fad6a70049d2dfd22633137f12a982ce'
assert sha(html.encode())=='43b0262045473172a7db0d461ce4883c0839218d5575fc43ade3a842a460a318'
assert (SRC/'modeler.html').read_bytes()==(SRC/'index.html').read_bytes()
route=json.loads((D/'route.json').read_text());pins=json.loads((D/'pins.json').read_text());quests=json.loads((D/'quests.json').read_text());encounters=json.loads((D/'encounters.json').read_text());mob=json.loads((D/'mob-pins.json').read_text());hero=json.loads((D/'hero-pins.json').read_text());civic=json.loads((D/'civic-overrides.json').read_text())
def jsjson(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
asset_contract=sha(jsjson({'route':route,'encounters':encounters,'quests':quests,'pins':pins,'heroPins':hero,'mobPins':mob,'civicOverrides':civic}).encode())
def replace(old,new,count=1):
 global js
 assert js.count(old)==count,(old[:120],js.count(old));js=js.replace(old,new,count)
def hrep(old,new,count=1):
 global html
 assert html.count(old)==count,(old[:120],html.count(old));html=html.replace(old,new,count)
# Route-only named content constant, loaded before use; leave legacy spec rows unchanged.
jstext='\nconst EF_ACT1_ROUTE=Object.freeze('+jsjson(route)+');\nconst EF_ACT1_ENCOUNTERS=Object.freeze('+jsjson(encounters)+');\nconst EF_ACT1_QUESTS=Object.freeze('+jsjson(quests)+');\nconst EF_ACT1_CIVIC_OVERRIDES=Object.freeze('+jsjson(civic)+');\nconst EF_ACT1_CONTENT_SHA='+jsjson(asset_contract)+';\n'
quest=(D/'hearthcross-quest-system.cjs').read_text();quest=quest.replace("'use strict';","",1);quest=quest.split("if(typeof module==='object'&&module.exports)")[0]
replace('const efStarterSpecs=Object.freeze(Object.fromEntries([',jstext+quest+'\n'+(D/'act1_gameplay.js').read_text()+'\nconst efStarterSpecs=Object.freeze(Object.fromEntries([')
row=" ['aeloria-b17-starter','aeloria-b14','aeloria','b17','starter-aeloria',30,efLanternreachAeloriaB14Refs,"
idx=js.index(row);end=js.index('\n].map',idx)
old=js[idx:end];new=old+",\n ['nyx-act1-starter','nyx-b14','nyx','act1','act1-starter-nyx',35,efLanternreachNyxB14Refs,{\"name\":\"nyx-face-lod-shoulder-R06.json\",\"size\":27193831,\"sha256\":\"c920f3e9a595b06a2e142ce314a467f60f14b319106f51559609fcec309c1d15\"},\"nyx-face-shoulder-r06\"],\n ['aeloria-act1-starter','aeloria-b14','aeloria','act1','act1-starter-aeloria',36,efLanternreachAeloriaB14Refs,{\"name\":\"aeloria-starter-grip-R05.json\",\"size\":25603043,\"sha256\":\"f24cded56a87fc69f39c4d4f802abfe70363224037051ac121dd8e3138aadc40\"},\"aeloria-staff-grip-r05\"]"
replace(old,new)
replace("const refs=Object.freeze({...prior,...(map==='b17'?efB17Map:{}),schema:'swyrl-lanternreach-assets-v'+version,character:pin.name,characterHash:pin.sha256,characterSize:pin.size,equipmentLoadout:'level-one-starter'});","const refs=Object.freeze(map==='act1'?{schema:'swyrl-lanternreach-assets-v'+version,routeRegistryHash:EF_ACT1_ROUTE.registrySha256,routeContentHash:EF_ACT1_CONTENT_SHA,character:pin.name,characterHash:pin.sha256,characterSize:pin.size,equipmentLoadout:'level-one-starter'}:{...prior,...(map==='b17'?efB17Map:{}),schema:'swyrl-lanternreach-assets-v'+version,character:pin.name,characterHash:pin.sha256,characterSize:pin.size,equipmentLoadout:'level-one-starter'});")
replace("async function efPrepareLanternreach(THREE,{loadCollision,onProgress=()=>{},variant='legacy'}={}){","async function efPrepareLanternreach(THREE,{loadCollision,onProgress=()=>{},variant='legacy',restore=null}={}){\n if(efStarterSpec(variant)?.map==='act1')return efAct1Prepare(THREE,{variant,onProgress,restore});")
replace("async function efLanternreachPreload(records){","async function efLanternreachPreload(records,project=null){")
replace("return efPrepareLanternreach(THREE,{variant,onProgress:p=>ef194Status(typeof p==='string'?p:'Restoring Lanternreach assets…')});","return efPrepareLanternreach(THREE,{variant,restore:efStarterSpec(variant)?.map==='act1'?project?.project?.arpg?.act1Progress:null,onProgress:p=>ef194Status(typeof p==='string'?p:'Restoring Lanternreach assets…')});")
replace("prepared=await efLanternreachPreload(project.scene.actors);","prepared=await efLanternreachPreload(project.scene.actors,project);")
replace("const town=prepared.town.root,hero=prepared.hero.root;","if(starter?.map==='act1')currentProject.arpg={...currentProject.arpg,act1Progress:prepared.state};\n const town=prepared.town.root,hero=prepared.hero.root;")
replace("const mapOptions=['b17','b14','b11','b09'];","const mapOptions=['act1','b17','b14','b11','b09'];")
replace("'ef628B17','ef628NewCharacter'","'ef628B17','ef628ACT1','ef628NewCharacter'")
replace("currentProject.arpg={...currentProject.arpg,characterProfile:{...selectedProfile}};","currentProject.arpg={...currentProject.arpg,characterProfile:{...selectedProfile}};\n   if(starter.map==='act1'){const saved=efAct1ReadProfile(selectedProfile);if(saved){await efLanternreach.prepared.changeZone(saved.zone,false,saved.position);currentProject.arpg.act1Progress=saved;}}")
# Runtime start, update, cast and select are explicitly branch-scoped.
replace("ef194.down.clear();\n orbit.enabled=false;document.exitPointerLock?.();","if(lanternreach?.act1)efAct1InitSession(ef194.session);\n ef194.down.clear();\n orbit.enabled=false;document.exitPointerLock?.();")
replace("const s=ef194.session;if(!s||s.dead||paused||efStarterSpec(s.lanternreach?.variant)","const s=ef194.session;if(s?.act1){if(which==='slash')return efAct1Basic(s,enemy);if(which==='nova')return efAct1Interact(s);return false;}if(!s||s.dead||paused||efStarterSpec(s.lanternreach?.variant)")
replace("const s=ef194.session;if(!s||paused||ef638InventoryActive())return;\n dt=Math.max(0,Math.min(.05,Number(dt)||0));s.time+=dt;","const s=ef194.session;if(!s||paused||ef638InventoryActive())return;\n if(s.act1)return efAct1Update(s,dt);\n dt=Math.max(0,Math.min(.05,Number(dt)||0));s.time+=dt;")
replace("const s=ef194.session;if(!s||s.dead||!p)return false;\n let target=null,dist=1.45;","const s=ef194.session;if(!s||s.dead||!p)return false;\n if(s.act1){if(s.act1.loading||s.act1.talk)return false;if(s.lanternreach.zoneId==='hearthcross'){const n=[...EF_ACT1_QUESTS.npcs,...EF_ACT1_QUESTS.interactionTargets].find(q=>Math.hypot(q.position[0]-p.x,q.position[2]-p.z)<1.4);if(n){const ctx=efAct1QuestContext(s,n);if(ctx.lineOfSight&&Math.hypot(ctx.position[0]-n.position[0],ctx.position[2]-n.position[2])<=2){s.act1.talk=n;s.target=null;efAct1Hud(s);}else{s.target=new THREE.Vector3(...n.verifiedApproach);}return true;}}}\n let target=null,dist=1.45;")
replace("return ef194.ray.ray.intersectPlane(ef194.plane,new THREE.Vector3());","if(ef194.session?.act1){let y=ef194.session.hero.position.y,p=null;for(let i=0;i<3;i++){p=ef194.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0,1,0),-y),new THREE.Vector3());if(!p)return null;const v=ef194.session.lanternreach.worldFloor(p.x,p.z,Infinity);if(v===null)return null;y=v;}p.y=y;return p;}\n return ef194.ray.ray.intersectPlane(ef194.plane,new THREE.Vector3());")
replace("if(!show){ef637ClearHeroPanels();ef194.down.clear();ef194.resetStick?.();}","if(!show){ef637ClearHeroPanels();ef194.hud?.querySelector('#efAct1Panel')?.remove();ef194.down.clear();ef194.resetStick?.();}")
replace("const revive=by('ef194Retry');if(revive)revive.hidden=!s.dead;","const revive=by('ef194Retry');if(revive)revive.hidden=!s.dead;\n efAct1Hud(s);")
replace("const s=ef194.session;ef194ReleaseCameraRig(s);ef194.session=null;","const s=ef194.session;if(s.act1){efAct1Save(s);efAct1RestoreAtmosphere(s);s.lanternreach.cancel();s.lanternreach.map?.cutaway?.restore();for(const e of s.lanternreach.map?.mobs||[])e.actor.visible=false;}ef194ReleaseCameraRig(s);ef194.session=null;")
replace("if(owned&&currentProject?.kind===ef194.kind)ef194FrameMap(true);return result","if(owned&&currentProject?.kind===ef194.kind){const a=efLanternreach.prepared;if(a?.act1){const p=currentProject.arpg?.act1Progress?.position;if(p&&a.zoneId===currentProject.arpg.act1Progress.zone)try{a.hero.root.position.copy(efAct1FloorPoint(a.collision,p));}catch(_){}ef194FrameMap(false);}else ef194FrameMap(true);}return result")
replace("(named?profile.name+' · Lanternreach':'SHATTERED VALE')","(named?profile.name+' · '+(s.act1?s.lanternreach.zone.name:'Lanternreach'):'SHATTERED VALE')")
# Act I diagnostic is read-only, no test-only mutator.
replace("quest:s?.quest||null,lastError:ef194.lastError,","quest:s?.quest||null,lastError:ef194.lastError,...(s?.act1?{act1:{zone:s.lanternreach.zoneId,loading:s.act1.loading,quests:s.act1.questSystem.objectives(),enemies:s.monsters.map(e=>({id:e.id,hp:e.hp,alive:e.alive,position:e.actor.position.toArray(),clip:e.visual.inspectAnimation()})),defeated:s.act1.state.defeated.slice(),gold:s.gold,xp:s.xp}}:{}),")
# Player click-to-move is scoped by contact radius, basic keyboard mode uses native UI; no legacy input change.
# New, distinct Act I roles: never alter legacy or showcase assets.
start=html.index("const efGuardianPins=Object.freeze({")
end=html.index("});",start)+1
old=html[start:end];original=json.loads(old[old.index('{'):])
assert all(k not in original for k in hero)
hrep(old,"const efGuardianPins=Object.freeze("+jsjson({**original,**hero}))
# Act I only visual override. Original B17 roster, transforms and provider stay untouched.
civic_provider="const roster=Object.freeze("+jsjson(civic)+");const pin=Object.hasOwn(roster,role)?roster[role]:null;if(!pin||!connected())throw Error('Unknown or unauthorized Act I civic NPC');const generation=epoch;const file=await provider.findPinnedNative(pin,{});const result=await provider.read(file.id,d=>validateGuardian(d,{...pin,clips:pin.clips.length})&&d.npcPlacement?.anchorId===pin.anchor&&pin.clips.every(k=>d.rigging.clips[k]?.loop===true),onProgress);if(generation!==epoch||!connected()||Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Unexpected Act I civic NPC asset revision');return result.model;"
hrep("},loadCollision:async(id,onProgress,expectedHash)=>{","},loadAct1CivicNpc:async(role,onProgress)=>{"+civic_provider+"},loadCollision:async(id,onProgress,expectedHash)=>{")
# Provider only accepts specific names/size/sha, resolves authorized Drive file using same workflow as B17 (no owner IDs).
provider="const pin=Object.freeze("+jsjson(pins)+")[key];if(!pin)throw Error('Unknown Act I asset role');const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');const f=await provider.findPinnedNative(pin);const result=await provider.read(f.id,d=>d?.schema==='swyrl-model-atelier-v1'&&Array.isArray(d.parts)&&d.parts.length===pin.parts&&d.parts.every(p=>p.kind==='topologyMesh'&&p.topologyMesh?.positions?.length%3===0&&p.topologyMesh?.uvs?.length===p.topologyMesh?.positions?.length*2/3&&p.topologyMesh?.indices?.length%3===0),onProgress);if(generation!==epoch||!connected()||Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Act I pin changed: '+key);return result.model;"
hrep("},loadCollision:async(id,onProgress,expectedHash)=>{","},loadAct1Asset:async(key,onProgress)=>{"+provider+"},loadCollision:async(id,onProgress,expectedHash)=>{")
hrep('<legend>Town revision</legend><label><input id="ef628B17"', '<legend>Start destination</legend><label><input id="ef628ACT1" name="ef628MapChoice" type="radio" value="act1">Act I · Begin the journey</label><label><input id="ef628B17"')
# preserve the established default B14 and older saved preferences.
# Prevent in-game HUD from displaying legacy skill bars as interactive on route. Existing other games unchanged.
styles='''<style id="efAct1ScopedStyle">body.ef628-game-session #ef194Hud:has(#efAct1Panel) .ef194-actions,body.ef628-game-session #ef194Hud:has(#efAct1Panel) .ef194-upgrades{display:none!important}#efAct1Panel button{padding:7px 10px;background:#1c2c35;color:#f5e6cb;border:1px solid #a68d63;border-radius:6px;font-size:13px}#efAct1Panel button:disabled{opacity:.45}#efAct1Talk p{margin:.5em 0;line-height:1.45}#efAct1Talk button{margin:.2em 0}</style>'''
hrep('</head>',styles+'</head>')
for f in ['index.html','modeler.html']:(OUT/f).write_text(html)
(OUT/'swrlz-engine-v11.552.js').write_text(js)
if not (OUT/'assets').exists():shutil.copytree(SRC/'assets',OUT/'assets')
(OUT.parent/'act1-runtime-receipt.json').write_text(json.dumps({'sourceBase':'f7def2cb817d1610520d0a8c115579fc54177205','contentSHA256':asset_contract,'jsSHA256':sha(js.encode()),'htmlSHA256':sha(html.encode()),'mobPins':mob,'hasFinalOwnerMobPins':True},indent=2))
print('PASS review composition',asset_contract,sha(js.encode()),sha(html.encode()))
