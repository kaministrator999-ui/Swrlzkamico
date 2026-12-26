#!/usr/bin/env python3
"""Add owner-local R11/R32 starter variant to the exact SE621 runtime; review only."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.deploy/engine-runtime/payload'
MODULE='swrlz-engine-v11.552.js'
RUNTIME=ROOT/'projects/swrlz-forge-moba/runtime'
ASSETS={
 'character':{'name':'Nyxen-R11-Gameplay-24Clips.swyrl.json','size':17245211,'sha256':'8b4c60f1ee876e9602fc0d58bc359936c73eec48914178685f87debf6330d46e','bones':48,'triangles':176275,'clips':24},
 'guardian':{'name':'Aeloria-Emberdrake-R32-Idle.swyrl.json','size':30592795,'sha256':'4d2219d8564bdec708df3c606b8da717d501d69a2d72d8ff1d6cc8a0a424a531','bones':27,'triangles':374664,'clips':4}
}
def rec(b):return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def once(s,a,b):
 if s.count(a)!=1:raise ValueError('Unexpected anchor '+a[:110])
 return s.replace(a,b,1)
def patch_module(s):
 if "revision:'SE621'" not in s or 'timeline.length<=1024' not in s or 'Object.keys(r.clips).length>128' not in s:
  raise ValueError('SE621 animation-capacity runtime must be staged first')
 # Only replace the original Lanternreach module, preserving current game actor/SE621 runtime additions.
 start='// Lanternreach preparation is transactional: no scene mutation until all assets validate.'
 end='const ef194='
 assert s.count(start)==1 and s.count(end)==1
 a,b=s.index(start),s.index(end)
 assert a<b
 s=s[:a]+(RUNTIME/'emberfall_lanternreach_guardian.js').read_text()+'\n'+s[b:]
 s=once(s,'if(template===efLanternreach.id){if(dirty&&!force&&!confirm(\'Open Lanternreach and discard unsaved changes?\'))return false;return efLoadLanternreach()}',
    "if(template===efLanternreach.id||template===efLanternreach.guardianId){if(dirty&&!force&&!confirm('Open Lanternreach and discard unsaved changes?'))return false;return efLoadLanternreach(template===efLanternreach.guardianId?'guardian':'legacy')}")
 # Newly imported avatar's native material appearance, without changing map or original starter materials.
 s=once(s,'function efNativeActorVisual(THREE, document) {','function efNativeActorVisual(THREE, document, options={}) {')
 s=once(s,"const m=new THREE.MeshStandardMaterial({color:p.color||'#ffffff',roughness:.85});",
   "const m=new THREE.MeshStandardMaterial({color:p.color||'#ffffff',roughness:options.nativeAvatarMaterial&&p.material==='gloss'?.19:.85,metalness:options.nativeAvatarMaterial?.05:0});")
 s=once(s,'return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose};',
   '''return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose,
   resetAnimation(name){active='';elapsed=0;return animate(name,0);},
   inspectAnimation(){const clip=rig?.clips?.[active];return {clip:active,elapsed,time:clip?.duration?(clip.loop?elapsed%clip.duration:Math.min(elapsed,clip.duration)):0};}
 };''')
 s=once(s,"if(y!==null)hero.position.y=y;lanternreach.hero.animate('idle',0);","if(y!==null)hero.position.y=y;lanternreach.resetAnimations();")
 s=once(s,"s.lanternreach.hero.animate('idle',0);","s.lanternreach.resetAnimations();")
 s=once(s,"quest:s?.quest||null,lastError:ef194.lastError};","quest:s?.quest||null,lastError:ef194.lastError,lanternreach:efLanternreach.prepared?.inspect?.()||null};")
 s=once(s,"revision:'SE621'","revision:'SE622'")
 s=once(s,"badge.textContent='SE621 · '","badge.textContent='SE622 · '")
 return s
def patch_html(s):
 assert 'const LIMIT=200*1024*1024;' in s
 # No private Drive IDs in the new lookup. OAuth sees only the two exact, digest-bound filenames.
 pins=json.dumps(ASSETS,separators=(',',':'))
 bridge="""const efGuardianPins=Object.freeze("""+pins+""");
 window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadGuardianCharacter:async(role,onProgress)=>{
  const pin=Object.hasOwn(efGuardianPins,role)?efGuardianPins[role]:null;if(!pin)throw Error('Unknown Lanternreach guardian asset role');
  const generation=epoch;if(!connected())throw Error('Connect Google Drive first.');
  const file=await provider.findPinnedNative(pin);
  const result=await provider.read(file.id,d=>{
   if(d?.schema!=='swyrl-model-atelier-v1'||d.parts?.length!==1||d.rigging?.bones?.length!==pin.bones||Object.keys(d.rigging?.clips||{}).length!==pin.clips||d.parts[0].topologyMesh?.indices?.length!==pin.triangles*3)return false;
   if(window.SWYRL_ENGINE_CLOTH_RIG_489?.validate(d.rigging)!==true)throw Error('SE621 animation-capacity runtime or a valid native rig is required.');
   return window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel?.(d)===true&&window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate?.(d)===true;
  },onProgress);
  if(generation!==epoch||!connected())throw Error('Drive authorization changed.');
  if(Number(result.metadata.size)!==pin.size||result.metadata.sha256Checksum?.toLowerCase()!==pin.sha256)throw Error('Unexpected guardian asset revision.');
  return result.model;
 },loadCollision:"""
 s=once(s,'window.SWYRL_ENGINE_LANTERNREACH_ASSETS=Object.freeze({loadCollision:',bridge)
 find="""async function findPinnedNative(pin){
  if(!pin||typeof pin.name!=='string'||!/^[a-zA-Z0-9_.-]{1,120}$/.test(pin.name)||! /^[a-f0-9]{64}$/.test(pin.sha256)||!Number.isSafeInteger(pin.size)||pin.size<=0||pin.size>LIMIT)throw Error('Invalid native asset pin.');
  const matches=[];let pageToken='';let pages=0;
  do{
   const params={q:"trashed = false and name = '"+pin.name+"'",fields:'nextPageToken,files('+FIELDS+')',pageSize:'100'};
   if(pageToken)params.pageToken=pageToken;
   const body=await (await request(query(ROOT,params))).json();
   if(!Array.isArray(body.files))throw Error('Invalid Drive listing.');
   for(const m of body.files)if(eligible(m)&&m.name===pin.name&&Number(m.size)===pin.size&&m.sha256Checksum?.toLowerCase()===pin.sha256){fileId(m.id);matches.push(m);}
   pageToken=body.nextPageToken||'';
   if(++pages>=20&&pageToken)throw Error('Pinned asset lookup exceeds safe page limit.');
  }while(pageToken);
  if(!matches.length)throw Error('Required private Drive asset unavailable or revision changed: '+pin.name);
  return matches.sort((a,b)=>a.id.localeCompare(b.id))[0];
 }
 """
 s=once(s,'function parseModel(raw,validate){',find+'function parseModel(raw,validate){')
 s=once(s,'return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize});',
    'return Object.freeze({list,meta,read,readArchive,saveCopy,parseModel,eligible,organize,findPinnedNative});')
 marker='data-project-template="emberfall-lanternreach"'
 assert s.count(marker)==1
 b=s.index('</button>',s.index(marker))+len('</button>')
 card='<button class="project-card ef194-project-card" data-project-template="emberfall-lanternreach-guardian"><span class="project-icon">🐉</span><strong>Emberfall · Lanternreach — Dragon Guardian</strong><span class="template-tag">NYXEN R11 · AELORIA R32</span><p>Explore the original B08 town as Nyxen, with Aeloria near Southgate. Connect your authorized Google Drive first.</p><span class="hint">Open Dragon Guardian</span></button>'
 return s[:b]+card+s[b:]
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=BASE);p.add_argument('--output',type=Path,required=True);p.add_argument('--allow-qa-base',action='store_true',help='Private/local tests only; never a release')
 a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text());assert a.allow_qa_base or not m.get('qaOnly')
 if not a.allow_qa_base:assert m.get('animationCapacity',{}).get('revision')=='SE621' and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 for k,v in m['assets'].items():assert rec((src/'overlay'/k).read_bytes())==v,k
 shutil.copytree(src,out);prior={}
 for name,patch in [(MODULE,patch_module),('index.html',patch_html),('modeler.html',patch_html)]:
  f=out/'overlay'/name;raw=f.read_bytes();prior[name]=rec(raw);f.write_bytes(patch(raw.decode()).encode());m['assets'][name]=rec(f.read_bytes())
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
 subprocess.run(['node','--check',str(out/'overlay'/MODULE)],check=True)
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE622 Guardian variant review pending']}
 m['qaOnly']=True;m['lanternreachGuardian']={'revision':'SE622','requires':'SE621 staged animation-capacity runtime','assetPins':ASSETS,'baseline':prior,'candidate':{k:m['assets'][k] for k in prior},'visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 print('SE622 Guardian review candidate',json.dumps(m['lanternreachGuardian'],indent=2))
if __name__=='__main__':main()
