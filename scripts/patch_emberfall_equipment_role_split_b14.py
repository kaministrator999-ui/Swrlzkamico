#!/usr/bin/env python3
"""Compose exact showcase/starter roles. No production build if final starter pin is absent."""
import argparse,json,re,shutil
from pathlib import Path

AEL_SHOW={'name':'Aeloria-Emberdrake-R35-Sovereign-Staff.swyrl.json','size':30989052,'sha256':'d9bb3ec6734e45b326ce026966238a8c698f6226684e1a548b982c04a977c4d2','bones':37,'triangles':374664,'clips':6}
AEL_IDLE={'name':'Aeloria-R35-Grounded-Staff-Menu-Idle-R01.json','size':33829,'sha256':'7415a6d6bd911102f0510380ff1a0a16a02c379af5e1b3cea485e0cc88b20cf8','base':AEL_SHOW['sha256'],'clip':'menu_dragon_ground_idle_r01'}
AEL_INTRO={'name':'Aeloria-R35-Grounded-Staff-Menu-Intro-R03.json','size':72413,'sha256':'c259b2528b40fa8c77e5b1d862dda91fe95e2235b808c605dd9d928fe1e23a9f','base':AEL_SHOW['sha256'],'clip':'menu_dragon_ground_intro_r03'}
def one(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
def j(o):return json.dumps(o,separators=(',',':'))
def validated_aeloria_pin(p):
 # New asset must be explicitly supplied after immutable native QA; no
 # placeholder, guessed checksum, or implicit R35/R34 gameplay fallback.
 if not isinstance(p,dict) or set(p)!={'name','size','sha256','bones','triangles','clips','revision'}:
  raise ValueError('Final verified Aeloria level-one pin required.')
 if not re.fullmatch(r'Aeloria-[A-Za-z0-9_.-]+\.swyrl\.json',p['name']) or not ('Starter' in p['name'] or 'Level-One' in p['name']) or not re.fullmatch('[a-f0-9]{64}',p['sha256']) or p['sha256'] in {'0'*64,AEL_SHOW['sha256'],'33ebee638376f42dd0d522d505284384cfb446a8ce24dbc02e82d623b3fd7026'} or not re.fullmatch(r'aeloria-starter-r[0-9]+',p['revision']):
  raise ValueError('Invalid verified Aeloria starter identity.')
 if p['bones']!=37 or p['clips']!=6 or not 0<p['triangles']<AEL_SHOW['triangles'] or not 0<p['size']<=200*1024*1024:
  raise ValueError('Aeloria starter must preserve the approved rig/clip contract and distinct reduced geometry.')
 return p
def validated_nyx_pin(p):
 if not isinstance(p,dict) or set(p)!={'name','size','sha256','bones','triangles','clips','revision'}:raise ValueError('Exact reviewed Nyx level-one pin required.')
 if not (p['name']=='R11-animation-candidate.json' and p['sha256']=='bb22676f0ff9605b77bfd965e16b5ec8b3029f51586214eda7675185cbd80be4') or not re.fullmatch('[a-f0-9]{64}',p['sha256']) or p['sha256'] in {'0'*64,'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e'} or not re.fullmatch(r'nyx-starter-r[0-9]+(?:-r[0-9]+)?',p['revision']):raise ValueError('Invalid verified Nyx starter identity.')
 if p['bones']!=48 or p['clips']!=24 or not 0<p['triangles']<176275 or not 0<p['size']<=200*1024*1024:raise ValueError('Nyx starter must preserve the approved rig/clip contract and distinct reduced geometry.')
 return p
def validated_nyx_showcase_pin(p):
 if not isinstance(p,dict) or set(p)!={'name','size','sha256','bones','triangles','clips'}:raise ValueError('Exact versioned Nyx showcase native pin required.')
 if not re.fullmatch(r'Nyxen-R11-Showcase-Visual-R[0-9]+\.swyrl\.json',p['name']) or not re.fullmatch('[a-f0-9]{64}',p['sha256']) or p['sha256'] in {'0'*64,'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e'} or p['bones']!=48 or p['triangles']!=176275 or p['clips']!=24 or not 0<p['size']<=200*1024*1024:raise ValueError('Invalid separate Nyx showcase identity.')
 return p
def validated_nyx_menu_pin(p,kind,showcase_sha):
 if not isinstance(p,dict) or set(p)!={'name','size','sha256','base','clip'} or kind not in ('Idle','Intro'):raise ValueError('Exact reviewed Nyx menu pair descriptor required.')
 if not re.fullmatch(r'Nyxen-R11-[A-Za-z0-9_.-]+-Menu-'+kind+r'-R[0-9]+(?:-R[0-9]+)?\.json',p['name']) or not re.fullmatch('[a-f0-9]{64}',p['sha256']) or p['sha256']=='0'*64 or p['base']!=showcase_sha or not re.fullmatch(r'menu_nyx_[a-z0-9_]+',p['clip']) or not 0<p['size']<=1024*1024:raise ValueError('Invalid Nyx menu-only identity.')
 return p
def apply(src,dst,ael,nyx,nyxShowcase,nyxIdle,nyxIntro):
 ael=validated_aeloria_pin(ael);nyx=validated_nyx_pin(nyx);nyxShowcase=validated_nyx_showcase_pin(nyxShowcase);nyxIdle=validated_nyx_menu_pin(nyxIdle,'Idle',nyxShowcase['sha256']);nyxIntro=validated_nyx_menu_pin(nyxIntro,'Intro',nyxShowcase['sha256'])
 if nyxIdle['clip']==nyxIntro['clip'] or nyxIdle['sha256']==nyxIntro['sha256']:raise ValueError('Nyx idle and intro must be distinct exact pins.')
 shutil.copytree(src,dst,dirs_exist_ok=True)
 aelPin={k:v for k,v in ael.items() if k!='revision'};nyxPin={k:v for k,v in nyx.items() if k!='revision'}
 for name in ('modeler.html','index.html'):
  p=dst/name;s=p.read_text()
  # Preserve v1–v7 pinned legacy assets exactly. Dedicated roles prohibit
  # using a showcase request for gameplay (or vice versa).
  mark=re.search(r'const efGuardianPins=Object\.freeze\((\{[^\n]+\})\);',s)
  assert mark;old=json.loads(mark.group(1));assert set(old)=={'character','guardian','aeloria'}
  pins={**old,'showcase-nyx':nyxShowcase,'showcase-aeloria':AEL_SHOW,'starter-nyx':nyxPin,'starter-aeloria':aelPin}
  s=one(s,mark.group(0),'const efGuardianPins=Object.freeze('+j(pins)+');')
  a=s.index('},loadMenuHeroIntro:');b=s.index('},beginMenuPreview',a);v=s[a:b]
  m=re.search(r'const pins=\{nyx:(\{[^\n]+?\}),aeloria:(\{[^\n]+?\})\};',v);assert m
  v=one(v,m.group(0),'const pins={nyx:'+j(nyxIntro)+',aeloria:'+j(AEL_INTRO)+'};')
  v=one(v,"if(hero!=='nyx')throw Error('Unknown menu idle role.');\n  const pin={name:'Nyxen-R11-Shadowstep-Menu-Idle-R02.json',size:55203,sha256:'6c634b106e50d6dc5d95e107a9b342dc26a5d2adfd66ca37c352fa2a33a5bd9c'};","const pins={nyx:"+j(nyxIdle)+",aeloria:"+j(AEL_IDLE)+"};\n  const pin=Object.hasOwn(pins,hero)?pins[hero]:null;if(!pin)throw Error('Unknown menu idle role.');")
  v=one(v,"d.hero==='nyx'&&d.baseSha256==='8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e'&&d.clipId==='menu_nyx_shadow_idle'","d.hero===hero&&d.baseSha256===pin.base&&d.clipId===pin.clip")
  s=s[:a]+v+s[b:]
  a=s.index('loadGuardianCharacter:async(');b=s.index('},loadCollision:',a);v=s[a:b]
  v=one(v,"const pin=Object.hasOwn(efGuardianPins,role)?efGuardianPins[role]:null;if(!pin)throw Error('Unknown Lanternreach guardian asset role');","const pin=Object.hasOwn(efGuardianPins,role)?efGuardianPins[role]:null;if(!pin)throw Error('Unknown Lanternreach guardian asset role');\n  const showcase=['showcase-nyx','showcase-aeloria'].includes(role);if(preview!==showcase)throw Error('Showcase and gameplay equipment roles cannot be interchanged.');if(showcase&&!menuCacheValid())throw Error('Open the authorized character preview first.');")
  v=one(v,"if(showcase&&!menuCacheValid())throw Error('Open the authorized character preview first.');\n  const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');","const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');if(showcase&&!menuCacheValid())throw Error('Open the authorized character preview first.');")
  v=one(v,"const cache=menuCacheValid()&&['character','aeloria'].includes(role)?ef630MenuPreviewCache:null;\n  const cached=cache?.entries.get(role),validate=d=>validateGuardian(d,pin);","const cache=menuCacheValid()&&showcase?ef630MenuPreviewCache:null,cacheKey=role+':'+pin.sha256;\n  const cached=cache?.entries.get(cacheKey),validate=d=>validateGuardian(d,pin);")
  v=one(v,"   // Gameplay consumes the exact preview bytes and drops the cache immediately;\n   // no private model bytes are persisted in browser storage or app state.\n   if(!preview)cache.entries.delete(role);","   // Only the exact showcase role can consume cached showcase bytes.\n   // Gameplay always verifies the separate starter or legacy pin from Drive.")
  v=one(v,'cache.entries.delete(role);const sum=','cache.entries.delete(cacheKey);const sum=')
  v=one(v,'cache.entries.set(role,{id:file.id','cache.entries.set(cacheKey,{id:file.id')
  s=s[:a]+v+s[b:]
  s=one(s,'Local character roster only; game progress is separate.','Legendary showcase; Start Game uses level-one gear. Local roster only.')
  p.write_text(s)
 p=dst/'swrlz-engine-v11.552.js';s=p.read_text()
 # Six new immutable save versions; v16–21 were held QA only and are not reused. Preserve all released prior references.
 anchor='function efLanternreachOwnReference(r)'
 table="""/* SE equipment role split: saved refs v22–27 are new; legacy refs unchanged. */
const efStarterSpecs=Object.freeze(Object.fromEntries([
 ['nyx-b09-starter','nyx-b09','nyx','b09','starter-nyx',22,efLanternreachNyxRefs,%s,%s],
 ['aeloria-b09-starter','aeloria-b09','aeloria','b09','starter-aeloria',23,efLanternreachAeloriaRefs,%s,%s],
 ['nyx-b11-starter','nyx-b11','nyx','b11','starter-nyx',24,efLanternreachNyxB11Refs,%s,%s],
 ['aeloria-b11-starter','aeloria-b11','aeloria','b11','starter-aeloria',25,efLanternreachAeloriaB11Refs,%s,%s],
 ['nyx-b14-starter','nyx-b14','nyx','b14','starter-nyx',26,efLanternreachNyxB14Refs,%s,%s],
 ['aeloria-b14-starter','aeloria-b14','aeloria','b14','starter-aeloria',27,efLanternreachAeloriaB14Refs,%s,%s]
].map(([variant,base,hero,map,role,version,prior,pin,revision])=>{
 const refs=Object.freeze({...prior,schema:'swyrl-lanternreach-assets-v'+version,character:pin.name,characterHash:pin.sha256,characterSize:pin.size,equipmentLoadout:'level-one-starter'});
 return [variant,Object.freeze({variant,base,hero,map,role,template:'emberfall-lanternreach-'+variant,revision:revision+'-town-'+map+(map==='b14'?'-r03':'-r2'),refs})];
})));
const efStarterSpec=variant=>Object.hasOwn(efStarterSpecs,variant)?efStarterSpecs[variant]:null;
const efStarterBySchema=schema=>Object.values(efStarterSpecs).find(x=>x.refs.schema===schema)||null;
const efStarterByTemplate=template=>Object.values(efStarterSpecs).find(x=>x.template===template)||null;
"""%(j(nyxPin),j(nyx['revision']),j(aelPin),j(ael['revision']),j(nyxPin),j(nyx['revision']),j(aelPin),j(ael['revision']),j(nyxPin),j(nyx['revision']),j(aelPin),j(ael['revision']))
 s=one(s,anchor,table+anchor)
 s=one(s,"function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema","function efLanternreachOwnReference(r){return !!r&&(!!efStarterBySchema(r.schema)||[efLanternreachRefs.schema")
 s=one(s,"efLanternreachAeloriaB14Refs.schema].includes(r.schema);}","efLanternreachAeloriaB14Refs.schema].includes(r.schema));}")
 s=one(s,"const prepared=efLanternreach.prepared,role=actor?.userData?.role,refs=prepared?.variant==='nyx-b14'?","const prepared=efLanternreach.prepared,role=actor?.userData?.role,refs=efStarterSpec(prepared?.variant)?.refs||(prepared?.variant==='nyx-b14'?")
 s=one(s,"prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs;","prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs);")
 s=one(s,"if(!efLanternreachOwnReference(ref))return false;\n const materialPass=","if(!efLanternreachOwnReference(ref))return false;\n const starter=efStarterBySchema(ref.schema);if(starter){const expected=starter.refs;return Object.keys(ref).length===Object.keys(expected).length+1&&['town','character'].includes(ref.asset)&&Object.entries(expected).every(([key,value])=>ref[key]===value);}\n const materialPass=")
 s=one(s,"if(!refs.length)return null;\n const materialPass=refs[0].nativeAsset.schema", "if(!refs.length)return null;\n const starter=efStarterBySchema(refs[0].nativeAsset.schema);if(starter){const roles={town:'lanternreach-town',character:'emberfall-player'};if(refs.length!==2||new Set(refs.map(d=>d.nativeAsset.asset)).size!==2||!refs.every(d=>d.nativeAsset.schema===starter.refs.schema&&efLanternreachValidateReference(d.nativeAsset)&&d.role===roles[d.nativeAsset.asset]))throw Error('Invalid starter equipment saved asset references');return starter.variant;}\n const materialPass=refs[0].nativeAsset.schema")
 # Keep all existing base map flags and movement handling; only the new
 # starter role selects the different verified gameplay character bytes.
 a=s.index('async function efPrepareLanternreach');b=s.index('const efLanternreach={',a);v=s[a:b]
 v=one(v,"const bridgePass=variant==='nyx-b14'||variant==='aeloria-b14',roofPass=variant==='nyx-b11'||variant==='aeloria-b11',aeloriaTest=variant==='aeloria-b09'||variant==='aeloria-b11'||variant==='aeloria-b14',nyxSolo=variant==='nyx-b09'||variant==='nyx-b11'||variant==='nyx-b14',materialPass=variant==='guardian-b09'||aeloriaTest||nyxSolo,hasGuardian=variant==='guardian'||variant==='guardian-b09',upgraded=hasGuardian||nyxSolo;","const starter=efStarterSpec(variant),baseVariant=starter?.base||variant;\n const bridgePass=baseVariant==='nyx-b14'||baseVariant==='aeloria-b14',roofPass=baseVariant==='nyx-b11'||baseVariant==='aeloria-b11',aeloriaTest=baseVariant==='aeloria-b09'||baseVariant==='aeloria-b11'||baseVariant==='aeloria-b14',nyxSolo=baseVariant==='nyx-b09'||baseVariant==='nyx-b11'||baseVariant==='nyx-b14',materialPass=baseVariant==='guardian-b09'||aeloriaTest||nyxSolo,hasGuardian=variant==='guardian'||variant==='guardian-b09',upgraded=hasGuardian||nyxSolo;")
 v=one(v,"'nyx-b11','aeloria-b11','nyx-b14','aeloria-b14'].includes(variant))","'nyx-b11','aeloria-b11','nyx-b14','aeloria-b14'].includes(baseVariant))")
 v=one(v,"onProgress(aeloriaTest?'Preparing Aeloria R34 movement test':upgraded?'Preparing Nyxen R11':'Preparing Nyxen');","onProgress(starter?'Preparing '+starter.hero+' level-one equipment':aeloriaTest?'Preparing Aeloria R34 movement test':upgraded?'Preparing Nyxen R11':'Preparing Nyxen');")
 v=one(v,"provider.loadGuardianCharacter(aeloriaTest?'aeloria':'character',onProgress)","provider.loadGuardianCharacter(starter?.role||(aeloriaTest?'aeloria':'character'),onProgress)")
 v=one(v,'return {variant,...(aeloriaTest?','return {variant,equipmentLoadout:starter?\'level-one-starter\':null,equipmentRole:starter?.role||null,...(aeloriaTest?')
 s=s[:a]+v+s[b:]
 # Separate new scene metadata, old saved variants and names remain intact.
 a=s.index("async function efLoadLanternreach(variant='legacy')");b=s.index('function ef',a+40);v=s[a:b]
 v=one(v,"if(efLanternreach.busy||playing||simulating)return false;","if(efLanternreach.busy||playing||simulating)return false;\n const starter=efStarterSpec(variant);")
 v=one(v,"applyProjectMeta({name:variant==='nyx-b14'?","applyProjectMeta({name:starter?'Emberfall · Lanternreach '+starter.map.toUpperCase()+' — '+(starter.hero==='nyx'?'Nyxen':'Aeloria')+' Starter Exploration':variant==='nyx-b14'?")
 v=one(v,"exploration:true,...(variant==='nyx-b14'?","exploration:true,...(starter?{assetRevision:starter.revision,movementTest:true,playableHero:starter.hero,equipmentLoadout:'level-one-starter'}:variant==='nyx-b14'?")
 v=one(v,"name:['nyx-b14','aeloria-b14'].includes(variant)?","name:starter?'Lanternreach '+starter.map.toUpperCase():['nyx-b14','aeloria-b14'].includes(variant)?")
 v=one(v,"name:variant==='aeloria-b09'||variant==='aeloria-b11'||variant==='aeloria-b14'?","name:starter?(starter.hero==='nyx'?'Nyxen':'Aeloria')+' · Level-one Starter':variant==='aeloria-b09'||variant==='aeloria-b11'||variant==='aeloria-b14'?")
 s=s[:a]+v+s[b:]
 s=one(s,"createProjectFromTemplate=function(template,force=false){if(template===efLanternreach.id","createProjectFromTemplate=function(template,force=false){const starter=efStarterByTemplate(template);if(starter){if(dirty&&!force&&!confirm('Open Lanternreach and discard unsaved changes?'))return false;return efLoadLanternreach(starter.variant);}if(template===efLanternreach.id")
 # Existing exploration-only gate is retained for both new starter variants.
 s=one(s,"if(!s||s.dead||paused||s.lanternreach?.variant==='aeloria-b09'","if(!s||s.dead||paused||efStarterSpec(s.lanternreach?.variant)||s.lanternreach?.variant==='aeloria-b09'")
 s=one(s,"['aeloria-b09','aeloria-b11','aeloria-b14'].includes(s?.lanternreach?.variant)?{movementCamera:","(['aeloria-b09','aeloria-b11','aeloria-b14'].includes(s?.lanternreach?.variant)||efStarterSpec(s?.lanternreach?.variant)?.hero==='aeloria')?{movementCamera:")
 # Two distinct legendary showcase roles; corrected menu-only idle for either
 # hero installed into transient parsed scene only. Master/legacy files untouched.
 a=s.index('function ef630CreateMenuVisual');b=s.index('function ef628',a+30);v=s[a:b]
 v=one(v,'const introCache=new Map(),idleCache=new Map(),invalidIdlePairs=new Set();','const introCache=new Map(),idleCache=new Map(),invalidIdlePairs=new Set(),invalidIntroPairs=new Set();')
 v=one(v,"return key==='nyx'&&menuIdleId?menuIdleId:baseIdleName(key);","return menuIdleId||baseIdleName(key);")
 v=one(v,"expected=idle?'menu_nyx_shadow_idle':key==='nyx'?'menu_nyx_shadowstep':'menu_dragon_regal_intro_r02'","expected=idle?(key==='nyx'?"+j(nyxIdle['clip'])+":'menu_dragon_ground_idle_r01'):key==='nyx'?"+j(nyxIntro['clip'])+":'menu_dragon_ground_intro_r03'")
 v=one(v,'introRig={ids,first,originalFirst:first};',"introRig={ids,first,originalFirst:first,base:key==='nyx'?"+j(nyxShowcase['sha256'])+":"+j(AEL_SHOW['sha256'])+"};")
 v=one(v,"if(!r||d?.hero!==key||","if(!r||r.base&&d?.baseSha256!==r.base||d?.hero!==key||")
 # New Nyx showroom blade mount requires its verified corrected idle AND
 # intro pair before any model is displayed. Intro media is prefetched for
 # compatibility validation but never played on initial or reduced-motion open.
 x=v.index(' async function applyMenuIdle(');y=v.index(' function cancelIntro(',x)
 v=v[:x]+''' async function applyMenuIdle(d,key,id,signal){
  const reason=key==='nyx'?'Corrected Nyx showcase pair unavailable.':'Grounded staff showcase idle unavailable.';
  if(invalidIdlePairs.has(key))throw Error(reason);
  try{
   let auxiliary=idleCache.get(key);if(!auxiliary){idleRequests++;auxiliary=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadMenuHeroIdle(key,{signal});}
   if(signal.aborted||id!==serial||!active||mode!=='select')return;
   if(!validateIntro(auxiliary,key,true))throw Error('Invalid corrected menu idle.');
   const first=Object.fromEntries(introRig.ids.map(b=>[b,auxiliary.clip.timeline[0].pose[b].slice()]));
   introRig.first=first;
   let paired=null;
   if(key==='nyx'){
    paired=introCache.get(key);if(!paired){introRequests++;paired=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadMenuHeroIntro(key,{signal});}
    if(signal.aborted||id!==serial||!active||mode!=='select')return;
    if(!validateIntro(paired,key))throw Error('Corrected menu intro and idle endpoints or base do not match.');
   }
   idleCache.set(key,auxiliary);if(paired)introCache.set(key,paired);
   menuIdleId=auxiliary.clipId;d.rigging.clips[menuIdleId]=auxiliary.clip;
  }catch(e){if(!signal.aborted&&id===serial){
   invalidIdlePairs.add(key);idleCache.delete(key);introCache.delete(key);menuIdleId=null;if(introRig)introRig.first=introRig.originalFirst;
   throw Error(reason+' '+String(e?.message||e));
  }}
 }
'''+v[y:]
 v=one(v,"if(heroKey==='nyx'&&!menuIdleId){introPhase='fallback';return;}","if(!menuIdleId||invalidIntroPairs.has(heroKey)){introPhase='fallback';return;}")
 v=one(v,"revertMenuIdle(key);introPhase='fallback';status('Live native model · authored idle');","invalidIntroPairs.add(key);introCache.delete(key);heroVisual.resetAnimation(idleName(key),reduce.matches);introPhase='fallback';status('Legendary showcase · authored idle');")
 v=one(v,"const role=key==='nyx'?'character':'aeloria';","const role=key==='nyx'?'showcase-nyx':'showcase-aeloria';")
 v=one(v,"visual.resetAnimation(clip,reduce.matches)","visual.resetAnimation(clip,true)")
 v=one(v,"status(unavailable?'Connect your authorized Drive in Projects to preview this hero.':'Live model could not load. Try selecting the hero again.',unavailable);","status(String(e?.message||e).startsWith('Corrected Nyx showcase pair unavailable.')?'Corrected Nyx showcase animation pair unavailable. Restore its exact Drive assets and retry.':String(e?.message||e).startsWith('Grounded staff showcase idle unavailable.')?'Grounded staff showcase animation unavailable. Restore its exact Drive asset and retry.':unavailable?'Connect your authorized Drive in Projects to preview this hero.':'Live model could not load. Try selecting the hero again.',unavailable);")

 # All successful idle/intro labels describe showcase rather than owned gear.
 v=v.replace('Live native model · class intro','Legendary showcase · class intro').replace('Live native model · authored idle','Legendary showcase · authored idle')
 v=v.replace('invalidIdlePairs.clear();','invalidIdlePairs.clear();invalidIntroPairs.clear();')
 s=s[:a]+v+s[b:]
 # The menu's local profile format and selection logic remain unchanged.
 # Cache is deliberately released before new gameplay fetch rather than
 # passing the showcase cache through Start Game.
 s=one(s,"const map=selectedMap(),template=efLanternreachSoloTemplate(selectedProfile.hero,map);","const map=selectedMap(),starter=efStarterSpec(selectedProfile.hero+'-'+map+'-starter');if(!starter){status('Level-one equipment not available for this hero and map.',true);return;}const template=starter.template;")
 s=one(s,'busy=true;visual.close({keepCache:true});','busy=true;visual.close();')
 s=one(s,'Could not start. Your character is saved. Connect authorized Drive in Projects if needed, then retry.','Could not load the required level-one gear or town. Your character is saved; reconnect authorized Drive or restore the exact assets, then retry.')
 s=one(s,"efLanternreach.prepared?.variant!==selectedProfile.hero+'-'+map","efLanternreach.prepared?.variant!==starter.variant")
 p.write_text(s)
def main():
 q=argparse.ArgumentParser();q.add_argument('source',type=Path);q.add_argument('output',type=Path);q.add_argument('--aeloria-pin',type=Path,required=True,help='Exact independently validated final starter descriptor; no provisional model accepted.');q.add_argument('--nyx-pin',type=Path,required=True,help='Exact reviewed starter descriptor; review build only until approved.');q.add_argument('--nyx-showcase',type=Path,required=True);q.add_argument('--nyx-menu-idle',type=Path,required=True);q.add_argument('--nyx-menu-intro',type=Path,required=True);a=q.parse_args()
 apply(a.source,a.output,json.loads(a.aeloria_pin.read_text()),json.loads(a.nyx_pin.read_text()),json.loads(a.nyx_showcase.read_text()),json.loads(a.nyx_menu_idle.read_text()),json.loads(a.nyx_menu_intro.read_text()))
if __name__=='__main__':main()
