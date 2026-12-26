#!/usr/bin/env python3
"""Add exact B13 R2 solo choices alongside existing pins. Source-only; does not deploy."""
import sys,shutil,subprocess,json
from pathlib import Path
PIN={"name":"Act-I-Lanternreach-B13-Cohesive-Bridge-R2.zip","size":37397236,"sha256":"b075f9b2974eb17fb6034c25add28846c8bbdac308b60898334ac7b036d4eae6","mapSize":105182435,"mapSha256":"04ee70fa5d139804c4af88f3e280a4168b6a74cf47d6df50bae3680a9b0241d4","member":"Act-I-Lanternreach-B13-R2.json"}
COLLISION_SHA="990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715"
MODULE='swrlz-engine-v11.552.js'
def patch(e,h):
 def E(a,b):
  nonlocal e
  assert e.count(a)==1,(a[:140],e.count(a));e=e.replace(a,b,1)
 def H(a,b):
  nonlocal h
  assert h.count(a)==1,(a[:140],h.count(a));h=h.replace(a,b,1)
 assert 'efLanternreachNyxB13Refs' not in e and 'loadB13Town:' not in h
 civic='const efCivicRefs=' in e
 # B13 has independent exact archive/member hashes and counts. Never mutate earlier pins.
 start=h.index('loadB11Town:async(onProgress)=>{');end=h.index('beginMenuPreview,endMenuPreview:clearMenuPreview,menuPreviewStatus,',start)
 b11=h[start:end];b13=b11.replace('B11','B13').replace('!==1193','!==1200').replace('!==864839','!==876004')
 a=b13.index(' const pin=Object.freeze(');b=b13.index('\n const generation=epoch',a)
 b13=b13[:a]+' const pin=Object.freeze('+json.dumps(PIN,separators=(',',':'))+');'+b13[b:]
 H(b11,b11+b13)
 # Strictly solo bridge variant selection; civic remains opt-in only on earlier maps.
 variant='baseVariant' if civic else 'variant'
 E(f"roofPass={variant}==='nyx-b11'||{variant}==='aeloria-b11',aeloriaTest={variant}==='aeloria-b09'||{variant}==='aeloria-b11',nyxSolo={variant}==='nyx-b09'||{variant}==='nyx-b11',",
   f"bridgePass=variant==='nyx-b13'||variant==='aeloria-b13',roofPass={variant}==='nyx-b11'||{variant}==='aeloria-b11',aeloriaTest={variant}==='aeloria-b09'||{variant}==='aeloria-b11'||variant==='aeloria-b13',nyxSolo={variant}==='nyx-b09'||{variant}==='nyx-b11'||variant==='nyx-b13',")
 if civic:E("'nyx-b11-civic','aeloria-b11-civic'].includes(variant))","'nyx-b11-civic','aeloria-b11-civic','nyx-b13','aeloria-b13'].includes(variant))")
 else:E("'nyx-b11','aeloria-b11'].includes(variant))throw Error('Unknown Lanternreach variant')","'nyx-b11','aeloria-b11','nyx-b13','aeloria-b13'].includes(variant))throw Error('Unknown Lanternreach variant')")
 E("if(roofPass&&typeof provider.loadB11Town!=='function')","if(bridgePass&&typeof provider.loadB13Town!=='function')throw Error('B13 texture provider unavailable');\n if(roofPass&&typeof provider.loadB11Town!=='function')")
 E("if(materialPass&&!roofPass&&typeof provider.loadB09Town", "if(materialPass&&!roofPass&&!bridgePass&&typeof provider.loadB09Town")
 E("let map=roofPass?await provider.loadB11Town", "let map=bridgePass?await provider.loadB13Town(onProgress):roofPass?await provider.loadB11Town")
 E("if(roofPass&&(townTextures.loaded!==102", "if(bridgePass&&(townTextures.loaded!==103||townTextures.failed||townTextures.detailMaps!==2||townTextures.groupBudget>96*1024*1024))throw Error('B13 material texture validation failed');\n if(roofPass&&(townTextures.loaded!==102")
 E("if(materialPass&&!roofPass&&(townTextures.failed","if(materialPass&&!roofPass&&!bridgePass&&(townTextures.failed")
 if civic:E('roofPass||civic?'+json.dumps(COLLISION_SHA)+':undefined','bridgePass||roofPass||civic?'+json.dumps(COLLISION_SHA)+':undefined')
 else:E('roofPass?'+json.dumps(COLLISION_SHA)+':undefined','bridgePass||roofPass?'+json.dumps(COLLISION_SHA)+':undefined')
 E("root.name=roofPass?'Lanternreach B11'","root.name=bridgePass?'Lanternreach B13':roofPass?'Lanternreach B11'")
 E("aeloriaB11Id:'emberfall-lanternreach-aeloria-b11',prepared:null","aeloriaB11Id:'emberfall-lanternreach-aeloria-b11',nyxB13Id:'emberfall-lanternreach-nyx-b13',aeloriaB13Id:'emberfall-lanternreach-aeloria-b13',prepared:null")
 common="archive:"+json.dumps(PIN['name'])+",sha256:"+json.dumps(PIN['sha256'])+",archiveSize:"+str(PIN['size'])+",town:"+json.dumps(PIN['member'])+",townHash:"+json.dumps(PIN['mapSha256'])+",townSize:"+str(PIN['mapSize'])+",collisionHash:"+json.dumps(COLLISION_SHA)
 anchor="const efCivicPin=" if civic else "function efLanternreachOwnReference(r)"
 E(anchor,"const efLanternreachNyxB13Refs=Object.freeze({...efLanternreachNyxB11Refs,schema:'swyrl-lanternreach-assets-v12',"+common+"});\nconst efLanternreachAeloriaB13Refs=Object.freeze({...efLanternreachAeloriaB11Refs,schema:'swyrl-lanternreach-assets-v13',"+common+"});\n"+anchor)
 E("efLanternreachAeloriaB11Refs.schema].includes(r.schema)","efLanternreachAeloriaB11Refs.schema,efLanternreachNyxB13Refs.schema,efLanternreachAeloriaB13Refs.schema].includes(r.schema)")
 # Retain every previous reference object and exact key count semantics.
 if civic:E("refs=efCivicRefs[prepared?.variant]||(prepared?.variant==='nyx-b11'?", "refs=efCivicRefs[prepared?.variant]||(prepared?.variant==='nyx-b13'?efLanternreachNyxB13Refs:prepared?.variant==='aeloria-b13'?efLanternreachAeloriaB13Refs:prepared?.variant==='nyx-b11'?")
 else:E("refs=prepared?.variant==='nyx-b11'?","refs=prepared?.variant==='nyx-b13'?efLanternreachNyxB13Refs:prepared?.variant==='aeloria-b13'?efLanternreachAeloriaB13Refs:prepared?.variant==='nyx-b11'?")
 E("expected=ref.schema===efLanternreachNyxB11Refs.schema?", "expected=ref.schema===efLanternreachNyxB13Refs.schema?efLanternreachNyxB13Refs:ref.schema===efLanternreachAeloriaB13Refs.schema?efLanternreachAeloriaB13Refs:ref.schema===efLanternreachNyxB11Refs.schema?")
 E("const roofPass=expected===efLanternreachNyxB11Refs||expected===efLanternreachAeloriaB11Refs;", "const roofPass=expected===efLanternreachNyxB11Refs||expected===efLanternreachAeloriaB11Refs;\n const bridgePass=expected===efLanternreachNyxB13Refs||expected===efLanternreachAeloriaB13Refs;")
 E("(!roofPass||Object.keys(ref).length===Object.keys(expected).length+1)", "(!(roofPass||bridgePass)||Object.keys(ref).length===Object.keys(expected).length+1)")
 E("||refs[0].nativeAsset.schema===efLanternreachAeloriaB11Refs.schema){const roles=", "||refs[0].nativeAsset.schema===efLanternreachAeloriaB11Refs.schema||refs[0].nativeAsset.schema===efLanternreachNyxB13Refs.schema||refs[0].nativeAsset.schema===efLanternreachAeloriaB13Refs.schema){const roles=")
 E("return refs[0].nativeAsset.schema===efLanternreachNyxB11Refs.schema?", "return refs[0].nativeAsset.schema===efLanternreachNyxB13Refs.schema?'nyx-b13':refs[0].nativeAsset.schema===efLanternreachAeloriaB13Refs.schema?'aeloria-b13':refs[0].nativeAsset.schema===efLanternreachNyxB11Refs.schema?")
 base='base' if civic else 'variant'
 E(f"name:{'(' if civic else ''}{base}==='nyx-b11'?",f"name:{'(' if civic else ''}{base}==='nyx-b13'?'Emberfall · Lanternreach B13 — Nyxen Exploration':{base}==='aeloria-b13'?'Emberfall · Lanternreach B13 — Aeloria Exploration':{base}==='nyx-b11'?")
 E(f"...({base}==='nyx-b11'?{{assetRevision:",f"...({base}==='nyx-b13'?{{assetRevision:'nyx-r11-town-b13-r2',movementTest:true,playableHero:'nyx'}}:{base}==='aeloria-b13'?{{assetRevision:'aeloria-r34-town-b13-r2',movementTest:true,playableHero:'aeloria'}}:{base}==='nyx-b11'?{{assetRevision:")
 E(f"name:['nyx-b11','aeloria-b11'].includes({base})?'Lanternreach B11'",f"name:['nyx-b13','aeloria-b13'].includes({base})?'Lanternreach B13':['nyx-b11','aeloria-b11'].includes({base})?'Lanternreach B11'")
 E(f"name:{base}==='aeloria-b09'||{base}==='aeloria-b11'?'Aeloria R34",f"name:{base}==='aeloria-b09'||{base}==='aeloria-b11'||{base}==='aeloria-b13'?'Aeloria R34")
 E("||s.lanternreach?.variant==='nyx-b11'","||s.lanternreach?.variant==='nyx-b11'||s.lanternreach?.variant==='nyx-b13'||s.lanternreach?.variant==='aeloria-b13'")
 E("['aeloria-b09','aeloria-b11'].includes(s?.lanternreach?", "['aeloria-b09','aeloria-b11','aeloria-b13'].includes(s?.lanternreach?")
 # This predicate and ternary occur separately: change only the precise condition.
 anchor="template===efLanternreach.aeloriaB11Id||['emberfall-lanternreach-nyx-b09-civic'" if civic else "template===efLanternreach.aeloriaB11Id){if(dirty"
 new="template===efLanternreach.aeloriaB11Id||template===efLanternreach.nyxB13Id||template===efLanternreach.aeloriaB13Id"+("||['emberfall-lanternreach-nyx-b09-civic'" if civic else "){if(dirty")
 E(anchor,new)
 E("template===efLanternreach.nyxB11Id?'nyx-b11':", "template===efLanternreach.nyxB13Id?'nyx-b13':template===efLanternreach.aeloriaB13Id?'aeloria-b13':template===efLanternreach.nyxB11Id?'nyx-b11':")
 # Shared map-to-solo-template routing used by both starter roster and functional game menu.
 E("const efLanternreachRefs=Object.freeze({","""function efLanternreachSoloTemplate(hero,map){
 if(hero!=='nyx'&&hero!=='aeloria')throw Error('Unknown Lanternreach hero');
 const nyx=hero==='nyx';
 if(map==='b09')return nyx?efLanternreach.nyxId:efLanternreach.aeloriaId;
 if(map==='b11')return nyx?efLanternreach.nyxB11Id:efLanternreach.aeloriaB11Id;
 if(map==='b13')return nyx?efLanternreach.nyxB13Id:efLanternreach.aeloriaB13Id;
 throw Error('Unknown Lanternreach town revision');
}
const efLanternreachRefs=Object.freeze({""")
 start=e.index('document.querySelectorAll("#ef625HeroRoster button[data-lanternreach-hero]").forEach');end=e.index('$("#hubSaveBtn")',start) if '$("#hubSaveBtn")' in e[start:start+1500] else e.index('$("hubSaveBtn")',start)
 old=e[start:end]
 assert old.endswith('});') and old.count('se183OpenStarter')==1
 # If composed after civic, retain its opt-in but deliberately prevent unsupported B13 civic.
 civicdecl=",civic=document.getElementById('ef627IncludeCivic')?.checked" if civic else ""
 guard="if(civic&&map==='b13'){ef194Status('Civic preview is available only on B09 or B11. Choose an earlier town or uncheck civic.');return;}" if civic else ""
 call="civic?('emberfall-lanternreach-'+hero+'-'+map+'-civic'):efLanternreachSoloTemplate(hero,map)" if civic else "efLanternreachSoloTemplate(hero,map)"
 suffix="+(civic?' · Civic resident':'')" if civic else ""
 new='document.querySelectorAll("#ef625HeroRoster button[data-lanternreach-hero]").forEach(b=>b.onclick=()=>{const map=document.querySelector("#ef625HeroRoster input[name=ef626TownRevision]:checked")?.value||"b13",hero=b.dataset.lanternreachHero'+civicdecl+';'+guard+'return void se183OpenStarter('+call+',"Lanternreach · "+(hero==="nyx"?"Nyxen":"Aeloria")+" · "+map.toUpperCase()'+suffix+');});'
 E(old,new)
 H('<input name="ef626TownRevision" type="radio" value="b11" checked><span><strong>B11 · Clay roofs</strong><small>Latest terrain materials</small>','<input name="ef626TownRevision" type="radio" value="b13" checked><span><strong>B13 · Weathered bridge</strong><small>Sandstone, roofs and refined bridge</small></span></label><label><input name="ef626TownRevision" type="radio" value="b11"><span><strong>B11 · Clay roofs</strong><small>Previous verified terrain materials</small>')
 # Existing character roster data and local profile key/schema untouched. Independent explicit map preference.
 E("const key='swyrl.emberfall.character-roster.v1',maxProfiles=12,maxRaw=16000;","const key='swyrl.emberfall.character-roster.v1',maxProfiles=12,maxRaw=16000;\n const mapPreferenceKey='swyrl.emberfall.town-revision.v1';")
 E("if(!dialog||!form)return;","""if(!dialog||!form)return;
 const mapOptions=['b13','b11','b09'];
 const mapInput=value=>q('ef628'+value.toUpperCase());
 const selectedMap=()=>mapOptions.find(value=>mapInput(value)?.checked)||'b13';
 try{const previousTown=localStorage.getItem(mapPreferenceKey);if(mapOptions.includes(previousTown)&&mapInput(previousTown))mapInput(previousTown).checked=true}catch(_error){}
 function updateCivicChoice(){
  const allowed=selectedMap()!=='b13',choice=q('ef628Civic');
  if(!allowed)choice.checked=false;
  choice.disabled=busy||!allowed;
  q('ef628CivicNotice').textContent=allowed?'Optional civic resident':'Available on B09 or B11 only';
 }
 for(const value of mapOptions)mapInput(value)?.addEventListener('change',()=>{if(mapInput(value).checked){try{localStorage.setItem(mapPreferenceKey,value)}catch(_error){}updateCivicChoice();}});
""")
 E("'ef628SinglePlayer','ef628B09','ef628Civic','ef628NewCharacter'","'ef628SinglePlayer','ef628B09','ef628B11','ef628B13','ef628NewCharacter'")
 E("q(id).disabled=busy;updatePreview();","q(id).disabled=busy;updateCivicChoice();updatePreview();")
 E("const map=q('ef628B09').checked?'b09':'b11',nyx=selectedProfile.hero==='nyx',civic=q('ef628Civic').checked;\n  const template=civic?('emberfall-lanternreach-'+selectedProfile.hero+'-'+map+'-civic'):map==='b09'?(nyx?efLanternreach.nyxId:efLanternreach.aeloriaId):(nyx?efLanternreach.nyxB11Id:efLanternreach.aeloriaB11Id);","const map=selectedMap(),civic=q('ef628Civic').checked;\n  if(civic&&map==='b13'){updateCivicChoice();status('Civic resident requires B09 or B11.');return;}\n  const template=civic?('emberfall-lanternreach-'+selectedProfile.hero+'-'+map+'-civic'):efLanternreachSoloTemplate(selectedProfile.hero,map);")
 E("civicOptIn:q('ef628Civic').checked})","civicOptIn:q('ef628Civic').checked,selectedMap:selectedMap()})")
 H('<label><input id="ef628B09" type="checkbox">Use classic B09 town</label>','<fieldset id="ef628TownChoice" aria-label="Choose town revision"><legend>Town revision</legend><label><input id="ef628B13" name="ef628MapChoice" type="radio" value="b13" checked>B13 · Weathered bridge</label><label><input id="ef628B11" name="ef628MapChoice" type="radio" value="b11">B11 · Clay roofs</label><label><input id="ef628B09" name="ef628MapChoice" type="radio" value="b09">B09 · Southgate</label></fieldset>')
 H('<small>Optional civic resident</small></label></div>','<small id="ef628CivicNotice" aria-live="polite">Available on B09 or B11 only</small></label></div>')
 H('#ef628GameMenu #ef628StartGame{min-width:min(100%,185px)}','#ef628GameMenu #ef628TownChoice{display:flex;gap:8px 12px;flex-wrap:wrap;min-width:0;margin:0;padding:0;border:0}#ef628GameMenu #ef628TownChoice legend{font-size:12px;color:#eacb94;font-weight:700}#ef628GameMenu #ef628StartGame{min-width:min(100%,185px)}')
 return e,h
def main():
 src,out=map(Path,sys.argv[1:3]);assert src.resolve()!=out.resolve() and not out.exists()
 e=(src/MODULE).read_text();h=(src/'modeler.html').read_text();assert (src/'index.html').read_text()==h
 e,h=patch(e,h);out.mkdir(parents=True)
 (out/MODULE).write_text(e);(out/'modeler.html').write_text(h);(out/'index.html').write_text(h)
 shutil.copytree(src/'assets',out/'assets')
 subprocess.run(['node','--check',str(out/MODULE)],check=True)
if __name__=='__main__':main()

