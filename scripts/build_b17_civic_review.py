#!/usr/bin/env python3
"""Add explicit B17 authoring/placement variant to exact #629 review overlay.
No deployment, no mutable prior save references, no private assets or IDs."""
import argparse,hashlib,json,shutil
from pathlib import Path
from patch_gate_cutaway_r04 import gate_cutaway
from patch_metric_surface_r04 import metric_surface
EXPECTED_BASE='8e09b897c5727b42ea78195908170aa8c7cc0bfcd16d7c1ad74e51e73a239437'
JS='swrlz-engine-v11.552.js'
BASE_PINS={'index.html': '90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3', 'modeler.html': '90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3', 'swrlz-engine-v11.552.js': '8e09b897c5727b42ea78195908170aa8c7cc0bfcd16d7c1ad74e51e73a239437', 'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs': '70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a', 'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs': 'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2', 'assets/models/webxr-touch-v3/left.json': '847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7', 'assets/models/webxr-touch-v3/right.json': '055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8', 'assets/models/webxr-touch-v3/LICENSE.md': '463137f1b5d4ad41c2f04868729771da4487a2fe39f2fe4bb9942f3353256ffe'}
def j(x):return json.dumps(x,separators=(',',':'))
def one(s,a,b):
 assert s.count(a)==1,(a[:140],s.count(a))
 return s.replace(a,b,1)
def apply(src,dst):
 receipt=json.loads((Path(__file__).parent/'b17-pins.json').read_text())
 pins=receipt['npcRoster']; mp={k:receipt[k] for k in ('name','size','sha256','mapSize','mapSha256','member')}
 common={'archive':mp['name'],'sha256':mp['sha256'],'archiveSize':mp['size'],'town':mp['member'],'townHash':mp['mapSha256'],'townSize':mp['mapSize']}
 assert set(pins)=={'Bram','Orvath','Draeven','Kaelric','Veyrik','Vaelora','Sylvara','Nymera'}
 src=src.resolve();dst=dst.resolve()
 assert not dst.exists() and '.deploy' not in dst.parts and not dst.is_relative_to(src),'Output must be a new isolated review directory'
 assert all(hashlib.sha256((src/k).read_bytes()).hexdigest()==v for k,v in BASE_PINS.items()),'Wrong exact B14 Gothic R03 eight-file base'
 shutil.copytree(src,dst)
 e=metric_surface(gate_cutaway((src/JS).read_text()))
 # New specs derive from stable old reference values; do NOT rewrite v14–27.
 anchor='const efStarterSpecs=Object.freeze(Object.fromEntries(['
 e=one(e,anchor,'const efB17Map=Object.freeze('+j(common)+');\nconst efB17CivicPins=Object.freeze('+j(pins)+');\n'+anchor)
 a=e.index(" ['nyx-b14-starter'");b=e.index('\n].map(',a)
 v=e[a:b].splitlines();assert len(v)==2 and '26,efLanternreachNyxB14Refs' in v[0] and '27,efLanternreachAeloriaB14Refs' in v[1]
 entries=[]
 for line,hero,num,prev in zip(v,['nyx','aeloria'],[29,30],[26,27]):
  new=line.replace(f"'{hero}-b14-starter'",f"'{hero}-b17-starter'",1).replace(f"'{hero}','b14',",f"'{hero}','b17',",1).replace(f',{prev},',f',{num},',1).rstrip(',')
  entries.append(new)
 e=e[:b]+',\n'+',\n'.join(entries)+e[b:]
 e=one(e,"...prior,schema:'swyrl-lanternreach-assets-v'+version,character:pin.name","...prior,...(map==='b17'?efB17Map:{}),schema:'swyrl-lanternreach-assets-v'+version,character:pin.name")
 e=one(e,"(map==='b14'?'-r03':'-r2')","(map==='b17'?'-civic-r01':map==='b14'?'-r03':'-r2')")
 # Existing menu choices remain defaults; new exact B17 choice is explicit.
 e=one(e,"const mapOptions=['b14','b11','b09'];","const mapOptions=['b17','b14','b11','b09'];")
 e=one(e,"'ef628B09','ef628B11','ef628B14','ef628NewCharacter'","'ef628B09','ef628B11','ef628B14','ef628B17','ef628NewCharacter'")
 e=one(e,"if(map==='b14')return nyx?efLanternreach.nyxB14Id:efLanternreach.aeloriaB14Id;","if(map==='b14')return nyx?efLanternreach.nyxB14Id:efLanternreach.aeloriaB14Id;\n if(map==='b17')return efStarterSpec(hero+'-b17-starter').template;")
 # Scope new archive/provider/quality expectations to B17 only.
 e=one(e,"const starter=efStarterSpec(variant),baseVariant=starter?.base||variant;","const starter=efStarterSpec(variant),baseVariant=starter?.base||variant,civicPass=starter?.map==='b17';")
 e=one(e,"if(bridgePass&&typeof provider.loadB14Town", "if(civicPass&&(typeof provider.loadB17Town!=='function'||typeof provider.loadCivicNpc!=='function'))throw Error('B17 civic providers unavailable');\n if(bridgePass&&!civicPass&&typeof provider.loadB14Town")
 e=one(e,"let map=bridgePass?await provider.loadB14Town(onProgress)","let map=civicPass?await provider.loadB17Town(onProgress):bridgePass?await provider.loadB14Town(onProgress)")
 e=one(e,"if(bridgePass&&(townTextures.loaded!==103","if(bridgePass&&(townTextures.loaded!==(civicPass?104:103)")
 e=one(e,"root.name=bridgePass?'Lanternreach B14'","root.name=civicPass?'Lanternreach B17':bridgePass?'Lanternreach B14'")
 # Civic placement body derived from exact previous review checkpoint.
 e=placement(e)
 (dst/JS).write_text(e)
 for name in ('index.html','modeler.html'):
  s=(src/name).read_text()
  start=s.index('loadB14Town:async(onProgress)=>{');end=s.index('loadMenuStage:',start)
  loader=s[start:end]
  new=loader.replace('B14','B17').replace('!==1213','!==1226').replace('!==880291','!==916717')
  i=new.index(' const pin=Object.freeze(');k=new.index('\n const generation=epoch',i)
  new=new[:i]+' const pin=Object.freeze('+j(mp)+');'+new[k:]
  s=one(s,loader,loader+new)
  s=one(s,'<label><input id="ef628B14"', '<label><input id="ef628B17" name="ef628MapChoice" type="radio" value="b17">B17 · Embermarket civic roster</label><label><input id="ef628B14"')
  s=one(s,'<label><input name="ef626TownRevision" type="radio" value="b14"', '<label><input name="ef626TownRevision" type="radio" value="b17"><span><strong>B17 · Embermarket civic roster</strong><small>Eight stationed residents, exploration only</small></span></label><label><input name="ef626TownRevision" type="radio" value="b14"')
  s=one(s,' },loadCollision:async(id,onProgress,expectedHash)=>',
   ''' },loadCivicNpc:async(role,onProgress)=>{
  const roster=Object.freeze(PINS);const pin=Object.hasOwn(roster,role)?roster[role]:null;
  if(!pin||!connected())throw Error('Unknown or unauthorized civic NPC');const generation=epoch;
  const file=await provider.findPinnedNative(pin,{});
  const result=await provider.read(file.id,d=>validateGuardian(d,{...pin,clips:pin.clips.length})&&d.npcPlacement?.anchorId===pin.anchor&&pin.clips.every(k=>d.rigging.clips[k]?.loop===true),onProgress);
  if(generation!==epoch||!connected()||Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Unexpected civic NPC asset revision');
  return result.model;
 },loadCollision:async(id,onProgress,expectedHash)=>'''.replace('PINS',j(pins)))
  (dst/name).write_text(s)
 info={'schema':'lanternreach-b17-civic-review-r01','qaOnly':True,'deploymentApproved':False,'baseReview':'2151eb874ef7b9cd7dec990417cd887c00d59614','assets':{k:{'sha256':hashlib.sha256((dst/k).read_bytes()).hexdigest(),'bytes':(dst/k).stat().st_size} for k in BASE_PINS}}
 assert all(info['assets'][k]['sha256']==BASE_PINS[k] for k in BASE_PINS if k not in (JS,'index.html','modeler.html'))
 assert (dst/'index.html').read_bytes()==(dst/'modeler.html').read_bytes()
 (dst.parent/'b17-manifest.json').write_text(json.dumps(info,indent=2)+'\n')
 print('B17_JS_SHA256',hashlib.sha256((dst/JS).read_bytes()).hexdigest())
 print('B17_HTML_SHA256',hashlib.sha256((dst/'index.html').read_bytes()).hexdigest())
def placement(e):
 def rep(a,b):
  nonlocal e
  e=one(e,a,b)
 rep('let town,hero,guardian;','let town,hero,guardian,civicRoster=null;const civic=[];')
 rep('town=efNativeActorVisual(THREE,map,{mapQuality:materialPass,arrivalTextureQuality:bridgePass,detailTextureUris:materialPass?map.materialRevision?.detailTextures:null});map=null;', '''civicRoster=map.gameplayLayout?.npcRoster||null;
 if(civicPass!==!!civicRoster)throw Error('Town civic roster does not match pinned variant');
 town=efNativeActorVisual(THREE,map,{mapQuality:materialPass,arrivalTextureQuality:bridgePass,detailTextureUris:materialPass?map.materialRevision?.detailTextures:null});map=null;''')
 rep("onProgress('Checking arrival spawn');",'''if(civicPass){
  const approved=efB17CivicPins;
  if(civicRoster.schema!=='swyrl-lanternreach-npc-roster-v1'||civicRoster.servicesEnabled!==false||JSON.stringify(civicRoster.assets)!==JSON.stringify(approved))throw Error('Invalid pinned civic roster');
  for(const [role,pin] of Object.entries(approved)){
   const [x,,z]=pin.position,y=collision.floor(x,z,0);
   if(y===null||collision.blocked(x,y,z))throw Error('NPC station obstructed: '+role);
   const ax=x+Math.sin(pin.yaw)*1.6,az=z+Math.cos(pin.yaw)*1.6,ay=collision.floor(ax,az,y);
   if(ay===null||Math.abs(ay-y)>.1||collision.blocked(ax,ay,az))throw Error('NPC approach obstructed: '+role);
   onProgress('Preparing '+role+' station');
   const model=await provider.loadCivicNpc(role,onProgress);
   const actor=efNativeActorVisual(THREE,model,{nativeAvatarMaterial:true,menuMotion:true});
   try{
    const texture=await actor.loadTextures(3*1024*1024);
    if(!texture.loaded||texture.failed||texture.groupBudget>3*1024*1024)throw Error('Civic texture validation: '+role);
    actor.root.name=pin.displayName;actor.root.userData.civicNpc={role,service:pin.service,anchor:pin.anchor,servicesEnabled:false};
    actor.root.position.set(x,y,z);actor.root.rotation.y=pin.yaw;
    const idle=efGuardianIdle(actor,{main:'idle_main',variants:pin.clips.filter(k=>k!=='idle_main').map(clip=>({clip,weight:1}))});
    idle.reset();
    town.root.add(actor.root);civic.push({role,pin,actor,idle,texture,approach:[ax,ay,az]});
   }catch(e){actor.dispose();throw e;}
  }
 }
 onProgress('Checking arrival spawn');''')
 # Preserve existing floor and barriers; additional fixed conservative occupied circles.
 rep("function resetAnimations(){lastMotion='idle';","function resetAnimations(){for(const n of civic){n.actor.root.visible=true;n.idle.reset();}lastMotion='idle';")
 rep('const next=guardian?efGuardianMove(collision,local,target.x-local.x,target.z-local.z,guardian.root.position.clone().applyMatrix4(inverse)):collision.move(local,target.x-local.x,target.z-local.z);',
     '''const next=civic.length?efB17CivicMove(collision,local,target.x-local.x,target.z-local.z,civic):guardian?efGuardianMove(collision,local,target.x-local.x,target.z-local.z,guardian.root.position.clone().applyMatrix4(inverse)):collision.move(local,target.x-local.x,target.z-local.z);''')
 rep('p.copy(next.applyMatrix4(town.root.matrixWorld));','''if(civic.length){for(const n of civic){const q=n.actor.root.position,d=Math.hypot(next.x-q.x,next.z-q.z);n.actor.root.visible=d<(n.actor.root.visible?38:36);if(n.actor.root.visible)n.idle.advance(dt);}}
 p.copy(next.applyMatrix4(town.root.matrixWorld));''')
 rep('async function efPrepareLanternreach', '''function efB17CivicMove(collision,local,dx,dz,civic){
 if(!civic.some(n=>Math.hypot(local.x-n.actor.root.position.x,local.z-n.actor.root.position.z)<Math.hypot(dx,dz)+2))return collision.move(local,dx,dz);
 const canMove=(from,to)=>civic.every(n=>{const q=n.actor.root.position;if(Math.abs(q.y-to.y)>1)return true;const before=Math.hypot(from.x-q.x,from.z-q.z),after=Math.hypot(to.x-q.x,to.z-q.z),r=n.pin.radius+collision.radius;return after>=r-1e-6||(before<r&&after>before+1e-6);});
 let out=local.clone();const count=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.18));
 for(let i=0;i<count;i++)for(const [xx,zz] of [[dx/count,dz/count],[dx/count,0],[0,dz/count]]){if(Math.abs(xx)+Math.abs(zz)<1e-10)continue;const next=collision.move(out,xx,zz);if(canMove(out,next)){out=next;break;}}
 return out;
}
async function efPrepareLanternreach''')
 rep('function inspect(){return {variant,equipmentLoadout:',"function inspect(){return {variant,...(civicPass?{civic:civic.map(n=>({role:n.role,service:n.pin.service,position:n.actor.root.position.toArray(),yaw:n.actor.root.rotation.y,approach:n.approach,visible:n.actor.root.visible,animation:n.actor.inspectAnimation(),triangles:n.pin.triangles,texture:n.texture}))}:{}),equipmentLoadout:")
 rep('dispose(){guardian?.dispose();hero.dispose();town.dispose();root.removeFromParent();}','dispose(){for(const n of civic)n.actor.dispose();guardian?.dispose();hero.dispose();town.dispose();root.removeFromParent();}')
 rep('}catch(e){guardian?.dispose();hero?.dispose();town?.dispose();throw e;}','}catch(e){for(const n of civic)n.actor.dispose();guardian?.dispose();hero?.dispose();town?.dispose();throw e;}')
 return e
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('out',type=Path);a=p.parse_args();apply(a.base,a.out)
