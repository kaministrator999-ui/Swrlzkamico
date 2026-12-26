import json,hashlib,os,re,subprocess,sys
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
pin={'name': 'Act-I-Lanternreach-B09-Southgate-Materials-R2.zip', 'size': 35992768, 'sha256': '0afb866f80c3e328f620472be0632f9d77799e23a64119ca49eb100de853dd95', 'mapSize': 102905552, 'mapSha256': 'b920a741a19abaf2702d5bad664b5cc0da8da94d3d8006c91b6ad2cc28e234d9', 'member': 'Act-I-Lanternreach-B09.json'}
def once(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b,1)
engine=(src/'swrlz-engine-v11.552.js').read_text();html=(src/'modeler.html').read_text()
a=engine.index('function efNativeActorVisual');b=engine.index('const ef194=',a)
native=Path(sys.argv[3]).read_text()+'\n'+engine[engine.index('const efLanternreach={',a):b]
native=once(native,"if(options.mapQuality){detailMaps={road:await detailMap('/road-detail.jpg'),earth:await detailMap('/earth-detail.jpg')};}","""if(options.mapQuality){
  const payload=options.detailTextureUris;
  const good=v=>typeof v==='string'&&v.startsWith('data:image/jpeg;base64,')&&v.length<512*1024;
  if(!payload||!good(payload.road)||!good(payload.earth))throw Error('B09 detail texture payload missing/invalid');
  detailMaps={road:await detailMap(payload.road),earth:await detailMap(payload.earth)};
 }""")
native=once(native,"const upgraded=variant==='guardian';","const materialPass=variant==='guardian-b09',upgraded=variant==='guardian'||materialPass;\n if(!['legacy','guardian','guardian-b09'].includes(variant))throw Error('Unknown Lanternreach variant');")
native=once(native,"let archive=await provider.open(onProgress);","let archive=materialPass?null:await provider.open(onProgress);\n if(materialPass&&typeof provider.loadB09Town!=='function')throw Error('B09 texture provider unavailable');")
native=once(native,"let map=await archive.readModel('Act-I-Lanternreach-B08.json');\n town=efNativeActorVisual(THREE,map,{mapQuality:window.reviewMode===\"selective\"});map=null;","let map=materialPass?await provider.loadB09Town(onProgress):await archive.readModel('Act-I-Lanternreach-B08.json');\n town=efNativeActorVisual(THREE,map,{mapQuality:materialPass,detailTextureUris:materialPass?map.materialRevision?.detailTextures:null});map=null;")
native=once(native,"const root=new THREE.Group();root.name='Lanternreach B08';root.add(town.root,hero.root);","const root=new THREE.Group();root.name=materialPass?'Lanternreach B09':'Lanternreach B08';root.add(town.root,hero.root);")
native=once(native,"const townTextures=await town.loadTextures(96*1024*1024);","const townTextures=await town.loadTextures(96*1024*1024);\n if(materialPass&&(townTextures.failed||townTextures.detailMaps!==2||townTextures.groupBudget>96*1024*1024))throw Error('B09 material texture validation failed');")
native=once(native,"guardianId:'emberfall-lanternreach-guardian',prepared:null","guardianId:'emberfall-lanternreach-guardian',materialId:'emberfall-lanternreach-southgate-b09',prepared:null")
native=once(native,"function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema].includes(r.schema);}","""const efLanternreachB09Refs=Object.freeze({...efLanternreachGuardianRefs,schema:'swyrl-lanternreach-assets-v3',archive:"""+json.dumps(pin['name'])+""",sha256:"""+json.dumps(pin['sha256'])+""",town:"""+json.dumps(pin['member'])+""",townHash:"""+json.dumps(pin['mapSha256'])+"""});
function efLanternreachOwnReference(r){return !!r&&[efLanternreachRefs.schema,efLanternreachGuardianRefs.schema,efLanternreachB09Refs.schema].includes(r.schema);}""")
native=once(native,"refs=prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs;","refs=prepared?.variant==='guardian-b09'?efLanternreachB09Refs:prepared?.variant==='guardian'?efLanternreachGuardianRefs:efLanternreachRefs;")
native=once(native,"const upgraded=ref.schema===efLanternreachGuardianRefs.schema,expected=upgraded?efLanternreachGuardianRefs:efLanternreachRefs;","const materialPass=ref.schema===efLanternreachB09Refs.schema,upgraded=materialPass||ref.schema===efLanternreachGuardianRefs.schema,expected=materialPass?efLanternreachB09Refs:upgraded?efLanternreachGuardianRefs:efLanternreachRefs;")
native=once(native,"const upgraded=refs[0].nativeAsset.schema===efLanternreachGuardianRefs.schema,expected=upgraded?['town','character','guardian']:['town','character'];","const materialPass=refs[0].nativeAsset.schema===efLanternreachB09Refs.schema,upgraded=materialPass||refs[0].nativeAsset.schema===efLanternreachGuardianRefs.schema,expected=upgraded?['town','character','guardian']:['town','character'];")
native=once(native,"return upgraded?'guardian':'legacy';","return materialPass?'guardian-b09':upgraded?'guardian':'legacy';")
native=once(native,"name:variant==='guardian'?'Emberfall · Lanternreach — Dragon Guardian':'Emberfall · Lanternreach'","name:variant==='guardian-b09'?'Emberfall · Lanternreach — Southgate B09':variant==='guardian'?'Emberfall · Lanternreach — Dragon Guardian':'Emberfall · Lanternreach'")
native=once(native,"...(variant==='guardian'?{assetRevision:'guardian-r11-r32'}:{})","...(variant==='guardian-b09'?{assetRevision:'guardian-r11-r32-town-b09-r2'}:variant==='guardian'?{assetRevision:'guardian-r11-r32'}:{})")
native=once(native,"markActor(town,'group',{name:'Lanternreach B08'","markActor(town,'group',{name:variant==='guardian-b09'?'Lanternreach B09':'Lanternreach B08'")
native=once(native,"name:variant==='guardian'?'Nyxen R11 · Player':'Nyxen · Player'","name:variant!=='legacy'?'Nyxen R11 · Player':'Nyxen · Player'")
native=once(native,"name:'Aeloria R32 · Dragon Guardian',team:'neutral',baked:true,folder:'Lanternreach/NPCs'","name:variant==='guardian-b09'?'Aeloria R32 · Playable Character Preview':'Aeloria R32 · Dragon Guardian',team:'neutral',baked:true,folder:variant==='guardian-b09'?'Lanternreach/Character Previews':'Lanternreach/NPCs'")
engine=engine[:a]+native+'\n'+engine[b:]
engine=once(engine,"if(template===efLanternreach.id||template===efLanternreach.guardianId){if(dirty&&!force&&!confirm('Open Lanternreach and discard unsaved changes?'))return false;return efLoadLanternreach(template===efLanternreach.guardianId?'guardian':'legacy')}","if(template===efLanternreach.id||template===efLanternreach.guardianId||template===efLanternreach.materialId){if(dirty&&!force&&!confirm('Open Lanternreach and discard unsaved changes?'))return false;return efLoadLanternreach(template===efLanternreach.materialId?'guardian-b09':template===efLanternreach.guardianId?'guardian':'legacy')}")
# Exact private ZIP pin by name/hash. The existing secure provider performs streamed hash + metadata re-read.
html=once(html,"async function findPinnedNative(pin){","async function findPinnedNative(pin,{archive=false}={}){")
html=once(html,"pin.size<=0||pin.size>LIMIT)throw Error('Invalid native asset pin.');","pin.size<=0||pin.size>(archive?64*1024*1024:LIMIT))throw Error('Invalid native asset pin.');")
html=once(html,"for(const m of body.files)if(eligible(m)&&m.name===pin.name","for(const m of body.files)if((archive?!m.trashed&&m.capabilities?.canDownload!==false&&/\\.zip$/i.test(m.name||'')&&!!m.version:eligible(m))&&m.name===pin.name")
bridge="""window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadB09Town:async(onProgress)=>{
 const pin=Object.freeze(PIN_JSON);
 const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');
 const f=await provider.findPinnedNative(pin,{archive:true}),result=await provider.readArchive(f.id,onProgress);
 if(generation!==epoch||!connected()||Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('B09 pinned archive revision changed.');
 const bytes=result.bytes,view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),u16=p=>view.getUint16(p,true),u32=p=>view.getUint32(p,true);
 const end=bytes.length-22;if(end<30||u32(end)!==0x06054b50||u16(end+4)||u16(end+6)||u16(end+8)!==1||u16(end+10)!==1||u16(end+20)!==0)throw Error('Expected one exact B09 ZIP member');
 const d=u32(end+16),dl=u32(end+12);if(d+dl!==end||d+46>end||u32(d)!==0x02014b50)throw Error('Bad B09 ZIP directory');
 const flags=u16(d+8),method=u16(d+10),packed=u32(d+20),size=u32(d+24),nl=u16(d+28),extra=u16(d+30),comm=u16(d+32),local=u32(d+42);
 if(local!==0||flags&1||method!==8||size!==pin.mapSize||d+46+nl+extra+comm!==end||u32(0)!==0x04034b50)throw Error('B09 ZIP member differs');
 const name=new TextDecoder('utf-8',{fatal:true}).decode(bytes.subarray(d+46,d+46+nl)),start=30+u16(26)+u16(28);
 if(name!==pin.member||start+packed!==d||u32(18)!==packed||u32(22)!==size)throw Error('Unexpected B09 ZIP payload bounds');
 const stream=new Blob([bytes.subarray(start,start+packed)]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
 const reader=stream.getReader(),out=new Uint8Array(size);let offset=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;if(offset+value.byteLength>size)throw Error('B09 expands beyond pinned size');out.set(value,offset);offset+=value.byteLength;}}catch(e){await reader.cancel().catch(()=>{});throw e;}finally{reader.releaseLock();}
 if(offset!==size)throw Error('B09 expansion is not pinned size');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',out)),x=>x.toString(16).padStart(2,'0')).join('');
 if(hash!==pin.mapSha256)throw Error('B09 map hash differs');
 const model=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(out));
 if(model?.schema!=='swyrl-model-atelier-v1'||model.parts?.length!==1193||model.parts.reduce((n,p)=>n+(p.topologyMesh?.indices?.length||0)/3,0)!==864839||model.materialRevision?.schema!=='swyrl-lanternreach-material-study-v1')throw Error('Invalid B09 native map');
 return model;
 },loadGuardianCharacter:""".replace('PIN_JSON',json.dumps(pin,separators=(',',':')))
html=once(html,"window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadGuardianCharacter:",bridge)
card='data-project-template="emberfall-lanternreach-guardian"';i=html.index('</button>',html.index(card))+len('</button>')
html=html[:i]+'<button class="project-card ef194-project-card" data-project-template="emberfall-lanternreach-southgate-b09"><span class="project-icon">🏰</span><strong>Emberfall · Lanternreach — Southgate B09</strong><span class="template-tag">MATERIAL PASS · GAME STARTER</span><p>Explore the original town as Nyx beside Aeloria’s animated playable-character preview, with refined Southgate materials. Connect the owner-authorized Google Drive.</p><span class="hint">Open Southgate B09</span></button>'+html[i:]
(out/'swrlz-engine-v11.552.js').write_text(engine);(out/'modeler.html').write_text(html);(out/'index.html').write_text(html)
subprocess.run(['node','--check',str(out/'swrlz-engine-v11.552.js')],check=True)
(out/'review-manifest.json').write_text(json.dumps({'scope':'local-only candidate; no publication','base':'SE622 exact verified runtime','pin':pin,'assets':{str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file() and p.name!='review-manifest.json'}},indent=2))
print('B09 local runtime candidate built; original two cards preserved.')
