import sys,shutil,subprocess
from pathlib import Path
src,out=map(Path,sys.argv[1:3]);out.mkdir(parents=True,exist_ok=True)
e=(src/'swrlz-engine-v11.552.js').read_text();h=(src/'modeler.html').read_text()
assert (src/'index.html').read_text()==h
def E(a,b):
 global e
 assert e.count(a)==1,(a[:100],e.count(a));e=e.replace(a,b,1)
def H(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a));h=h.replace(a,b,1)
# Existing solo and legacy paths remain exactly available. Civic variants are opt-in.
E("function efGuardianMove(collision,local,dx,dz,npc){","function efGuardianMove(collision,local,dx,dz,npc,npcRadius=.9){")
E("const clearance=.9+collision.radius","const clearance=npcRadius+collision.radius")
E("const roofPass=variant==='nyx-b11'||variant==='aeloria-b11',aeloriaTest=variant==='aeloria-b09'||variant==='aeloria-b11',nyxSolo=variant==='nyx-b09'||variant==='nyx-b11',materialPass=variant==='guardian-b09'||aeloriaTest||nyxSolo,hasGuardian=variant==='guardian'||variant==='guardian-b09',upgraded=hasGuardian||nyxSolo;","const civic=variant.endsWith('-civic'),baseVariant=civic?variant.slice(0,-6):variant,roofPass=baseVariant==='nyx-b11'||baseVariant==='aeloria-b11',aeloriaTest=baseVariant==='aeloria-b09'||baseVariant==='aeloria-b11',nyxSolo=baseVariant==='nyx-b09'||baseVariant==='nyx-b11',materialPass=variant==='guardian-b09'||aeloriaTest||nyxSolo,hasGuardian=variant==='guardian'||variant==='guardian-b09',upgraded=hasGuardian||nyxSolo;")
E("if(!['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09','nyx-b11','aeloria-b11'].includes(variant))","if(!['legacy','guardian','guardian-b09','aeloria-b09','nyx-b09','nyx-b11','aeloria-b11','nyx-b09-civic','aeloria-b09-civic','nyx-b11-civic','aeloria-b11-civic'].includes(variant))")
E("let town,hero,guardian;","let town,hero,guardian,resident;")
E(" onProgress('Preparing town textures');",""" let residentTextures=null,placement=null;
 if(civic){
  onProgress('Preparing civic resident R06');
  let model=await provider.loadGuardianCharacter('rellan',onProgress);
  placement=model.npcPlacement;
  if(placement?.anchorName!=='Ward Dispatch Board'||placement?.displayName!=='Provost Rellan Pike'||placement?.district!=='Embermarket'||![placement.position,placement.interactionSide].every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))||!Number.isFinite(placement.heading)||typeof placement.greeting!=='string')throw Error('Invalid authored civic placement');
  resident=efNativeActorVisual(THREE,model,{nativeAvatarMaterial:true});model=null;
  residentTextures=await resident.loadTextures(16*1024*1024);
  if(!residentTextures.loaded||residentTextures.failed||residentTextures.groupBudget>16*1024*1024)throw Error('Civic resident texture validation failed');
 }
 onProgress('Preparing town textures');""")
E("roofPass?\"990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715\":undefined","roofPass||civic?\"990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715\":undefined")
E(" let heroIdle=null,heroRun=null,npcIdle=null,lastMotion='idle';",""" let heroIdle=null,heroRun=null,npcIdle=null,lastMotion='idle',residentIdle=null;
 if(resident){
  // Preserve authored standing/approach positions; validate both against the actual collision.
  for(const p of [placement.position,placement.interactionSide]){
   const floor=collision.floor(p[0],p[2],p[1]);
   if(floor===null||Math.abs(floor-p[1])>.08||collision.blocked(p[0],floor,p[2]))throw Error('Civic placement is not walkable');
  }
  resident.root.position.set(...placement.position);resident.root.rotation.y=placement.heading;root.add(resident.root);
  residentIdle=efGuardianIdle(resident,{main:'idle_civic_main',variants:[{clip:'idle_watch_market',weight:1},{clip:'idle_listen_neighbor',weight:1}]});
 }
 function residentApproach(){
  if(!resident)return null;
  const p=hero.root.position,n=resident.root.position,anchor=new THREE.Vector3(...placement.interactionSide).add(n.clone().sub(new THREE.Vector3(...placement.position)));
  const distance=Math.hypot(p.x-n.x,p.z-n.z),approachDistance=Math.hypot(p.x-anchor.x,p.z-anchor.z);
  return {distance,approachDistance,near:Math.abs(p.y-anchor.y)<.6&&distance<=2.35&&approachDistance<=1.75,anchor:anchor.toArray()};
 }""")
E("function resetAnimations(){lastMotion='idle';","function resetAnimations(){residentIdle?.reset();lastMotion='idle';")
E("const next=guardian?efGuardianMove(collision,local,target.x-local.x,target.z-local.z,guardian.root.position.clone().applyMatrix4(inverse)):collision.move(local,target.x-local.x,target.z-local.z);","const blocker=guardian||resident;const next=blocker?efGuardianMove(collision,local,target.x-local.x,target.z-local.z,blocker.root.position.clone().applyMatrix4(inverse),resident?.root===blocker.root?.55:.9):collision.move(local,target.x-local.x,target.z-local.z);".replace("resident?.root===blocker.root?.55:.9","resident?.root===blocker.root ? .55 : .9"))
E(" return speed;\n }\n function inspect(){return {variant,"," residentIdle?.advance(dt);return speed;\n }\n function inspect(){return {variant,")
E("collision:collision.inspect(),textureReport:{hero:heroTextures,town:townTextures,guardian:guardianTextures}};}","collision:collision.inspect(),...(resident?{resident:{position:resident.root.position.toArray(),rotation:resident.root.rotation.y,animation:resident.inspectAnimation(),meshParts:resident.root.children.filter(p=>p.isMesh).length,idle:residentIdle.inspect(),approach:residentApproach()}}:{}),textureReport:{hero:heroTextures,town:townTextures,guardian:guardianTextures,...(resident?{resident:residentTextures}:{})}};}")
E("return {variant,root,town,hero,guardian,collision,update,resetAnimations,inspect,","return {variant,baseVariant,root,town,hero,guardian,resident,placement,residentApproach,collision,update,resetAnimations,inspect,")
E("dispose(){guardian?.dispose();hero.dispose();town.dispose();root.removeFromParent();}","dispose(){resident?.dispose();guardian?.dispose();hero.dispose();town.dispose();root.removeFromParent();}")
E("}catch(e){guardian?.dispose();hero?.dispose();town?.dispose();throw e;}","}catch(e){resident?.dispose();guardian?.dispose();hero?.dispose();town?.dispose();throw e;}")
# v1-v7 retain every old reference; civic keeps an exact, independently validated schema.
E("function efLanternreachOwnReference(r){return !!r&&[","""const efCivicPin=Object.freeze({npc:'Rellan-Pike-R06-Civic-Idle.swyrl.json',npcSize:19797187,npcHash:'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da',collisionHash:'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715'});
const efCivicRefs=Object.freeze(Object.fromEntries([['nyx-b09-civic',efLanternreachNyxRefs,'v8'],['aeloria-b09-civic',efLanternreachAeloriaRefs,'v9'],['nyx-b11-civic',efLanternreachNyxB11Refs,'v10'],['aeloria-b11-civic',efLanternreachAeloriaB11Refs,'v11']].map(([v,parent,s])=>[v,Object.freeze({...parent,...efCivicPin,schema:'swyrl-lanternreach-assets-'+s})])));
function efCivicVariant(ref){return Object.keys(efCivicRefs).find(v=>efCivicRefs[v].schema===ref?.schema);}
function efLanternreachOwnReference(r){return !!r&&(!!efCivicVariant(r)||[""")
E("efLanternreachAeloriaB11Refs.schema].includes(r.schema);}","efLanternreachAeloriaB11Refs.schema].includes(r.schema));}")
E("refs=prepared?.variant==='nyx-b11'?efLanternreachNyxB11Refs:","refs=efCivicRefs[prepared?.variant]||(prepared?.variant==='nyx-b11'?efLanternreachNyxB11Refs:")
E("prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs;","prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs);")
E(" if(role==='lanternreach-guardian'&&actor===prepared?.guardian?.root)return {...refs,asset:'guardian'};"," if(role==='lanternreach-guardian'&&actor===prepared?.guardian?.root)return {...refs,asset:'guardian'};\n if(role==='lanternreach-civic-resident'&&actor===prepared?.resident?.root)return {...refs,asset:'npc'};")
E(" if(!efLanternreachOwnReference(ref))return false;",""" if(!efLanternreachOwnReference(ref))return false;
 const civic=efCivicVariant(ref);
 if(civic){const pin=efCivicRefs[civic];return Object.keys(ref).length===Object.keys(pin).length+1&&['town','character','npc'].includes(ref.asset)&&Object.entries(pin).every(([key,value])=>ref[key]===value);}""")
E(" if(!refs.length)return null;\n const materialPass=refs[0].nativeAsset.schema",""" if(!refs.length)return null;
 const civic=efCivicVariant(refs[0].nativeAsset);
 if(civic){
  const roles={town:'lanternreach-town',character:'emberfall-player',npc:'lanternreach-civic-resident'};
  if(refs.length!==3||new Set(refs.map(d=>d.nativeAsset.asset)).size!==3||!refs.every(d=>efLanternreachValidateReference(d.nativeAsset)&&d.nativeAsset.schema===refs[0].nativeAsset.schema&&d.role===roles[d.nativeAsset.asset]))throw Error('Invalid civic project references');
  return civic;
 }
 const materialPass=refs[0].nativeAsset.schema""")
E(" prepared=await efPrepareLanternreach(THREE,{variant,onProgress:report});"," prepared=await efPrepareLanternreach(THREE,{variant,onProgress:report});\n const civic=!!prepared.resident;const base=prepared.baseVariant;")
# Only in the load function, use base variant for project/actor metadata. Keep exact actual variant elsewhere.
a=e.index("async function efLoadLanternreach");b=e.index("function efInstallLanternreachSerialization",a)
sub=e[a:b];sub=sub.replace("variant==='","base==='").replace(".includes(variant)",".includes(base)")
sub=sub.replace("name:base==='nyx-b11'?","name:(base==='nyx-b11'?").replace(":'Emberfall · Lanternreach',template:efLanternreach.id",":'Emberfall · Lanternreach')+(civic?' · Civic resident':''),template:efLanternreach.id").replace("exploration:true,...(base", "exploration:true,...(civic?{civicResident:true}:{}),...(base").replace("role:'emberfall-player',colliderRadius:prepared.collision.radius});","role:'emberfall-player',colliderRadius:prepared.collision.radius});\n if(civic)markActor(prepared.resident.root,'group',{name:'Provost Rellan Pike',team:'neutral',baked:true,folder:'Lanternreach/NPCs/Embermarket',role:'lanternreach-civic-resident',colliderRadius:.55,components:[]});")
sub=sub.replace("window.SWYRL_ENGINE_WORKSPACES?.onNativeLoad?.(projectData());","window.SWYRL_ENGINE_WORKSPACES?.onNativeLoad?.(projectData());\n if(civic)window.SWYRL_ENGINE_WORKSPACES?.change?.('game');")
sub=sub.replace("ef194Status('Lanternreach prepared · Play to explore');","ef194Status(civic?'Lanternreach prepared · Meet the dispatch provost':'Lanternreach prepared · Play to explore');")
e=e[:a]+sub+e[b:]
E("data.nativeAsset.asset==='character'?prepared.hero.root:prepared.guardian?.root;","data.nativeAsset.asset==='character'?prepared.hero.root:data.nativeAsset.asset==='npc'?prepared.resident?.root:prepared.guardian?.root;")
E("actor===efLanternreach.prepared?.guardian?.root||actor.userData?.role","actor===efLanternreach.prepared?.guardian?.root||actor===efLanternreach.prepared?.resident?.root||actor.userData?.role")
E("['emberfall-player','lanternreach-guardian'].includes(actor.userData?.role)","['emberfall-player','lanternreach-guardian','lanternreach-civic-resident'].includes(actor.userData?.role)")
E("template===efLanternreach.aeloriaB11Id){if(dirty","template===efLanternreach.aeloriaB11Id||['emberfall-lanternreach-nyx-b09-civic','emberfall-lanternreach-aeloria-b09-civic','emberfall-lanternreach-nyx-b11-civic','emberfall-lanternreach-aeloria-b11-civic'].includes(template)){if(dirty")
E("return efLoadLanternreach(template===efLanternreach.nyxB11Id?","return efLoadLanternreach(template.endsWith('-civic')?template.slice('emberfall-lanternreach-'.length):template===efLanternreach.nyxB11Id?")
E("nyx=b.dataset.lanternreachHero===\"nyx\";return void se183OpenStarter(b09?","nyx=b.dataset.lanternreachHero===\"nyx\",civic=document.getElementById('ef627IncludeCivic')?.checked;return void se183OpenStarter(civic?('emberfall-lanternreach-'+(nyx?'nyx':'aeloria')+'-'+(b09?'b09':'b11')+'-civic'):b09?")
E('#ef625HeroRoster input[name=ef626TownRevision]")];','#ef625HeroRoster input[name=ef626TownRevision], #ef627IncludeCivic")];')
E('+" · "+(b09?"B09":"B11"));});$("hubSaveBtn")','+" · "+(b09?"B09":"B11")+(civic?" · Civic resident":""));});$("hubSaveBtn")')
H('</fieldset><div class="ef625-hero-options">','</fieldset><label class="ef627-civic-choice"><input id="ef627IncludeCivic" type="checkbox"><span><strong>Meet the dispatch provost</strong><small>Optional civic resident and first conversation · one additional verified Drive model</small></span></label><div class="ef625-hero-options">')
# Session-only conversation; no quests/rewards/civic NPC combat. Use F (not E).
E("quest:currentProject?.arpg?.exploration?'Explore the town':'Defeat the Cinder Warden'","quest:lanternreach?.resident?'Find the Ward Dispatch Board':currentProject?.arpg?.exploration?'Explore the town':'Defeat the Cinder Warden'")
E("look:new THREE.Vector3(0,0,-1),cameraDistance:1.0","civicDialogue:false,civicTalks:0,look:new THREE.Vector3(0,0,-1),cameraDistance:1.0")
E("||s.lanternreach?.variant==='nyx-b11')return false;","||s.lanternreach?.variant==='nyx-b11'||s.lanternreach?.resident)return false;")
E("function ef194Update(dt){","""function ef627CivicRefresh(){
 const s=ef194.session,h=ef194.hud;if(!h)return;
 const a=s?.lanternreach?.residentApproach?.(),active=!!a;
 const p=h.querySelector('#ef627Talk'),d=h.querySelector('#ef627Dialogue'),hint=h.querySelector('#ef627CivicHint');
 const hide=(node,value)=>{if(node.hidden!==value)node.hidden=value;};
 if(h.classList.contains('ef627-civic-play')!==active)h.classList.toggle('ef627-civic-play',active);
 if(!active){hide(p,true);hide(d,true);hide(hint,true);return;}
 const unavailable=paused||!!renderer.xr?.isPresenting;
 if(!a.near||unavailable)s.civicDialogue=false;
 hide(p,!a.near||s.civicDialogue||unavailable);hide(d,!s.civicDialogue);hide(hint,a.near||s.civicDialogue||unavailable);
 const hero=s.hero.position,dx=a.anchor[0]-hero.x,dz=a.anchor[2]-hero.z;
 const angle=Math.atan2(dx,-dz),dir=['N','NE','E','SE','S','SW','W','NW'][(Math.round(angle/(Math.PI/4))+8)%8];
 const label='Ward Dispatch Board · '+Math.ceil(a.approachDistance)+' m '+dir;
 if(hint.textContent!==label)hint.textContent=label;
}
function ef627CivicTalk(){
 const s=ef194.session,a=s?.lanternreach?.residentApproach?.();
 if(!a?.near||paused||s.dead||renderer.xr?.isPresenting)return false;
 if(s.civicDialogue)return ef627CivicClose();
 s.target=null;s.attackTarget=null;ef194.down.clear();ef194.resetStick?.();
 s.civicDialogue=true;s.civicTalks++;
 const greeting=ef194.hud.querySelector('#ef627Greeting');greeting.textContent=s.lanternreach.placement.greeting;
 ef627CivicRefresh();ef194.hud.querySelector('#ef627Leave')?.focus({preventScroll:true});return true;
}
function ef627CivicClose(){
 const s=ef194.session;if(!s?.civicDialogue)return false;
 s.civicDialogue=false;ef627CivicRefresh();if(!ef194.hud.querySelector('#ef627Talk').hidden)ef194.hud.querySelector('#ef627Talk').focus({preventScroll:true});return true;
}
function ef194Update(dt){""")
E(" const s=ef194.session;if(!s||paused)return;\n dt="," const s=ef194.session;if(!s)return;if(paused){ef627CivicRefresh();return;}\n dt=")
E(" ef194Pickup();ef194MoveCamera();"," ef194Pickup();ef194MoveCamera();ef627CivicRefresh();")
E(" ef194.hud.hidden=!show;\n if(!show){"," ef194.hud.hidden=!show;ef627CivicRefresh();\n if(!show){")
E("  '<div class=\"ef194-tip\">Tap ground to move","  '<div id=\"ef627CivicHint\" hidden role=\"status\"></div><button id=\"ef627Talk\" hidden type=\"button\" aria-controls=\"ef627Dialogue\">Talk · F<br><small>Provost Rellan Pike</small></button><section id=\"ef627Dialogue\" hidden role=\"region\" aria-labelledby=\"ef627Speaker\"><header><small>EMBERMARKET · WARD DISPATCH</small><strong id=\"ef627Speaker\">Provost Rellan Pike</strong></header><p id=\"ef627Greeting\"></p><p>For now, take a walk through the market and learn the streets. The lanterns will guide you home.</p><button id=\"ef627Leave\" type=\"button\">Farewell · Esc</button></section>'+\n  '<div class=\"ef194-tip\">Tap ground to move")
E(" const el=id=>hud.querySelector('#'+id);\n el('ef194Slash')"," const el=id=>hud.querySelector('#'+id);\n el('ef627Talk').onclick=ef627CivicTalk;el('ef627Leave').onclick=ef627CivicClose;\n el('ef194Slash')")
E("  const key=event.key.toLowerCase(),accept=['w'","  const key=event.key.toLowerCase();if(ef194.session.lanternreach?.resident&&(key==='f'||key==='escape'&&ef194.session.civicDialogue)){event.preventDefault();event.stopImmediatePropagation();if(!event.repeat)(key==='f'?ef627CivicTalk():ef627CivicClose());return;}\n  const accept=['w'")
E("  quest:s?.quest||null,lastError:ef194.lastError,","  quest:s?.quest||null,lastError:ef194.lastError,...(s?.lanternreach?.resident?{civicInteraction:{open:s.civicDialogue,talks:s.civicTalks,near:!!s.lanternreach.residentApproach().near}}:{}),")
E("['aeloria-b09','aeloria-b11'].includes(s?.lanternreach?.variant)","['aeloria-b09','aeloria-b11'].includes(s?.lanternreach?.baseVariant||s?.lanternreach?.variant)")
H('\"triangles\":374664,\"clips\":6}});','\"triangles\":374664,\"clips\":6},\"rellan\":{\"name\":\"Rellan-Pike-R06-Civic-Idle.swyrl.json\",\"size\":19797187,\"sha256\":\"9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da\",\"bones\":19,\"triangles\":67597,\"clips\":3}});')

# Opt-in menu launch preference is session-only and intentionally not part of
# local profile records or persisted roster schema. Menu default still loads
# the unchanged solo starter; an explicit civic check adds the existing suffix.
H('<label><input id="ef628B09" type="checkbox">Use classic B09 town</label>', '<div class="ef627-menu-options"><label><input id="ef628B09" type="checkbox">Use classic B09 town</label><label><input id="ef628Civic" type="checkbox">Meet the dispatch provost<small>Optional civic resident</small></label></div>')
E("['ef628Exit','ef628Back','ef628SinglePlayer','ef628B09','ef628NewCharacter']","['ef628Exit','ef628Back','ef628SinglePlayer','ef628B09','ef628Civic','ef628NewCharacter']")
E("const map=q('ef628B09').checked?'b09':'b11',nyx=selectedProfile.hero==='nyx';", "const map=q('ef628B09').checked?'b09':'b11',nyx=selectedProfile.hero==='nyx',civic=q('ef628Civic').checked;")
E("const template=map==='b09'?(nyx?efLanternreach.nyxId:efLanternreach.aeloriaId):(nyx?efLanternreach.nyxB11Id:efLanternreach.aeloriaB11Id);","const template=civic?('emberfall-lanternreach-'+selectedProfile.hero+'-'+map+'-civic'):map==='b09'?(nyx?efLanternreach.nyxId:efLanternreach.aeloriaId):(nyx?efLanternreach.nyxB11Id:efLanternreach.aeloriaB11Id);")
E("efLanternreach.prepared?.variant!==selectedProfile.hero+'-'+map||currentProject===previous","efLanternreach.prepared?.variant!==selectedProfile.hero+'-'+map+(civic?'-civic':'')||currentProject===previous")
E("se183OpenStarter(template,'Emberfall · '+heroLabels[selectedProfile.hero]+' · '+map.toUpperCase())","se183OpenStarter(template,'Emberfall · '+heroLabels[selectedProfile.hero]+' · '+map.toUpperCase()+(civic?' · Civic resident':''))")
E("selectedHero:profiles.find(p=>p.id===selected)?.hero??null})","selectedHero:profiles.find(p=>p.id===selected)?.hero??null,civicOptIn:q('ef628Civic').checked})")

# Hide inherited fake combat affordances in civic exploration only; leave others unchanged.
css='''<style id="ef627CivicStyle">
#projectHub .ef627-civic-choice{display:flex;align-items:center;gap:9px;min-height:48px;padding:8px;margin:0 0 10px;border:1px solid #8c7756;border-radius:8px;color:#ffe4a5;background:#2c2930;font-size:12px;cursor:pointer}
#projectHub .ef627-civic-choice input{width:20px;height:20px;accent-color:#cba35e;flex-shrink:0}
#projectHub .ef627-civic-choice small{display:block;color:#ddd2e2;font-size:10px;margin-top:3px}
#projectHub .ef627-civic-choice:focus-within{outline:2px solid #ffe5a1;outline-offset:2px}
#ef194Hud #ef627Talk[hidden],#ef194Hud #ef627Dialogue[hidden],#ef194Hud #ef627CivicHint[hidden]{display:none!important}
#ef194Hud.ef627-civic-play .ef194-actions,#ef194Hud.ef627-civic-play .ef194-side,#ef194Hud.ef627-civic-play .ef194-tip{display:none}
#ef194Hud #ef627CivicHint{position:absolute;bottom:140px;right:12px;max-width:calc(100% - 155px);padding:9px 12px;border:1px solid #9d8653;background:#141d28ed;border-radius:9px;color:#ffe6b4;font-weight:700;font-size:11px;text-align:right}
#ef194Hud #ef627Talk{position:absolute;right:14px;bottom:140px;min-height:54px;max-width:calc(100% - 155px);pointer-events:auto;border-color:#efd29c;font-size:13px;font-weight:700;box-shadow:0 4px 16px #0009}
#ef194Hud #ef627Talk small{font-weight:400}
#ef194Hud #ef627Talk:focus-visible,#ef194Hud #ef627Leave:focus-visible{outline:2px solid #ffe2ab;outline-offset:2px}
#ef194Hud #ef627Dialogue{position:absolute;right:10px;bottom:140px;width:min(340px,calc(100% - 155px));max-height:calc(100% - 225px);overflow:auto;pointer-events:auto;background:linear-gradient(145deg,#252532fa,#191e29fb);color:#f4e9d4;padding:14px;border:1px solid #c5a56f;border-radius:12px;box-shadow:0 16px 45px #000b}
#ef194Hud #ef627Dialogue header{display:grid;gap:4px}
#ef194Hud #ef627Dialogue header small{font-size:9px;letter-spacing:1px;color:#d7b474}
#ef194Hud #ef627Dialogue header strong{font:700 17px/1.2 Georgia,serif;color:#ffe2ab}
#ef194Hud #ef627Dialogue p{margin:10px 0;line-height:1.45;font-size:12px}
#ef194Hud #ef627Leave{min-height:44px;width:100%;touch-action:manipulation}
#ef628GameMenu .ef627-menu-options{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;min-width:0}
#ef628GameMenu .ef627-menu-options label{gap:8px;flex-wrap:wrap;min-height:44px}
#ef628GameMenu .ef627-menu-options label small{font-size:10px;color:#c7b5a0}
html body.ef628-game-session #ef194Hud :is(#ef627Talk,#ef627Dialogue,#ef627CivicHint){bottom:22px}
html body.ef628-game-session #ef194Hud #ef627Dialogue{max-height:calc(100% - 110px)}
@media(max-width:700px){#ef628GameMenu .ef627-menu-options{display:grid;gap:0}html body.ef628-game-session #ef194Hud #ef627Dialogue{max-height:calc(100% - 145px)}}
@media(max-height:430px){#ef194Hud #ef627Dialogue{bottom:96px;max-height:calc(100% - 145px)}#ef194Hud #ef627Talk{bottom:96px}#ef194Hud #ef627CivicHint{bottom:96px}}
</style>'''
H('<style id="ef626TownRevisionStyle">',css+'<style id="ef626TownRevisionStyle">')
# Preserve the existing dock diagnostic and version stamp; release integration assigns a final revision.

(out/'swrlz-engine-v11.552.js').write_text(e);(out/'modeler.html').write_text(h);(out/'index.html').write_text(h)
shutil.copytree(src/'assets',out/'assets',dirs_exist_ok=True)
subprocess.run(['node','--check',str(out/'swrlz-engine-v11.552.js')],check=True)


