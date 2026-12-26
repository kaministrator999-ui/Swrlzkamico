#!/usr/bin/env python3
"""Read-only verification; seal only explicit manual main stage workflow. Never deploy."""
import argparse,hashlib,json,os,re,shutil
from pathlib import Path
MODULE='swrlz-engine-v11.552.js'
BASE_COMMIT='5800f112ba78779cb6fc21457fd7ca75eba68579'
OLD_JS='ea627cb6c4f2043daa81a8e464800cef161db877f6947573991c4e18eeb69349'
OLD_HTML='fdf0120d24f24e7d39b4e1acbf0569c4bab9502c87ab314f4292c2c951ded139'
NEW_JS='5624ef6f29affbe09abd26c4a172a18407c9d8dae4fa6cc554fad200a2e5d522'
NEW_HTML='8b99ab783a63ce3e43ee43e3a14cf38d540d9e2af61942904b3da78b38cc44a2'
UV={'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':{'sha256':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a','bytes':7710},'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':{'sha256':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2','bytes':10091}}
BASE_ASSETS={**UV,MODULE:{'sha256':OLD_JS,'bytes':10798709},'index.html':{'sha256':OLD_HTML,'bytes':925834},'modeler.html':{'sha256':OLD_HTML,'bytes':925834}}
NEW_ASSETS={**UV,MODULE:{'sha256':NEW_JS,'bytes':10809876},'index.html':{'sha256':NEW_HTML,'bytes':932312},'modeler.html':{'sha256':NEW_HTML,'bytes':932312}}
FIXED=set(BASE_ASSETS);HASHES={k:NEW_ASSETS[k]['sha256'] for k in ('modeler.html','index.html',MODULE)}
POS=[{'role':'lanternreach-town','position':[0,0,0]},{'role':'emberfall-player','position':[0,0,150]}]
PATCH_FILES=('patch_emberfall_equipment_role_split_b14.py','patch_lanternreach_hero_panels.py','lanternreach_hero_panels.js','lanternreach_hero_panels.css')
def require(c,m):
 if not c:raise RuntimeError(m)
def read(p):return json.loads(Path(p).read_text())
def rec(p):
 b=Path(p).read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def assets_on_disk(root,expected):
 require({p.relative_to(root/'overlay').as_posix() for p in (root/'overlay').rglob('*') if p.is_file()}==FIXED,'exact five asset paths')
 require(all(not (root/'overlay'/k).is_symlink() and rec(root/'overlay'/k)==v for k,v in expected.items()),'exact asset bytes')
 require((root/'overlay/index.html').read_bytes()==(root/'overlay/modeler.html').read_bytes(),'paired HTML')
def verify(candidate,baseline,qa,pdir):
 m,b=read(candidate/'manifest.json'),read(baseline/'manifest.json')
 require(b['qaOnly'] is False and b['lanternreachB14']['revision']=='SE636' and b['browserReceipt']['realStarterCard'] is True and b['browserReceipt']['errors']==[],'sealed verified SE636 prerequisite')
 require(b['assets']==BASE_ASSETS and m['assets']==NEW_ASSETS,'exact base and candidate records')
 assets_on_disk(baseline,BASE_ASSETS);assets_on_disk(candidate,NEW_ASSETS)
 require(m['qaOnly'] is True and m['browserReceipt']['realStarterCard'] is False and m['priorBrowserReceipt']==b['browserReceipt'],'review overlay not prematurely sealed')
 changed={'assets','qaOnly','priorBrowserReceipt','browserReceipt','emberfallEquipmentPanelsReview'}
 require({k:v for k,v in m.items() if k not in changed}=={k:v for k,v in b.items() if k not in changed},'all prior manifest fields retained')
 e=m['emberfallEquipmentPanelsReview'];require(e['reviewOnly'] is True and e['baseline']==BASE_ASSETS and e['candidate']==NEW_ASSETS,'exact candidate identity')
 require(e['patches']=={k:rec(pdir/k) for k in PATCH_FILES},'exact composition inputs')
 pinfile=pdir/'emberfall_equipment_panels_b14_pins_review.json';pins=read(pinfile);require(e['pins']==rec(pinfile) and pins['expectedRuntime']=={'js':NEW_JS,'html':NEW_HTML},'exact pin descriptor')
 private=read(pdir/'se637-private-combined-receipts.json')
 require(private['candidate']=={'js':NEW_JS,'html':NEW_HTML} and private['fixtureOAuth'] is True and private['production'] is False,'truthful private proof scope')
 for hero,n,clips in [('nyx',20,['idle_armed_main_r02','walk_armed_refined_r01','run_sprint_armed_refined_r02','idle_armed_main_r02']),('aeloria',21,['idle_regal_main','walk_regal_staff','run_regal_staff','idle_regal_main'])]:
  x=private['heroes'][hero];g=x['gameplay'];r=x['reopen'];p=x['preview']
  require(g['served']=={'modeler.html':NEW_HTML,MODULE:NEW_JS} and r['served']=={'index.html':NEW_HTML,MODULE:NEW_JS} and p['served']==g['served'],hero+' exact runtime across sessions')
  require(g['variant']==hero+'-b14-starter' and g['schema']=='swyrl-lanternreach-assets-v'+str(n) and g['equipmentRole']=='starter-'+hero and g['equipmentLoadout']=='level-one-starter' and g['actorCount']==2 and g['starterPin']==pins[hero],hero+' separate starter identity')
  require(g['originalPositions']==POS and r['originalPositions']==POS and r['restoredPositions']==POS and r['schema']==g['schema'] and r['freshReopenPassed'] and r['profileHero']==hero,hero+' native fresh reopen')
  require(g['media']==r['media']==['fixture_b14','fixture_starter','collision'] and g['optionalPreviewMediaWithheld'] is True,hero+' exact three native reads and declared split sessions')
  require(g['townTextureGroups']==103 and g['townTextureFailures']==0 and g['collisionParts']==119 and g['clips']==clips and g['positionMoved'] and g['movementPassed'],hero+' native geometry textures and authored motion')
  require(g['allFourPanels'] and g['soloInventoryAnd24Cells'] and g['panelsClosed'] and g['returnMenuPanelCleanup'] and g['menuDisposed'] and g['nativeSnapshotSaved'],hero+' panels and cleanup')
  require(p['media']==['fixture_stage','fixture_town','fixture_'+hero+'_showcase','fixture_'+hero+'_idle','fixture_'+hero+'_intro'] and p['noStarterPreload'] and p['previewPassed'] and p['resourcesDisposed'] and p['townRevision']=='R03-lived-in-square' and p['titleRevision']=='R02-weathered-courtyard',hero+' actual full-stage legend preview')
  require(p['hero']==hero and p['introCompleted'] and p['idleClip']==('menu_nyx_shadow_idle' if hero=='nyx' else 'menu_dragon_ground_idle_r01'),hero+' class intro and corrected idle')
  require(all(y['passed'] and y['errors']==[] and y['shaderErrors']==[] for y in (g,r,p)),hero+' no page/shader errors')
 v=read(qa/'se637-visual-qa/receipt.json');menu=read(qa/'se637-menu-qa/receipt.json');r=read(qa/'se637-browser-qa/receipt.json');chat=read(qa/'se637-chat-qa/receipt.json')
 require(len(v)==2 and sorted(x['mobile'] for x in v)==[False,True],'public both viewport visual QA')
 for x in v:
  require(x['hashes']==HASHES and not x['errors'] and not x['shaderErrors'] and x['noOrphanFrames'] and x['disconnectedFallback'] and x['profileCreationRetained'] and x['fullWorldCanvas'],'public exact visual QA')
  require(x['closed']['created']==x['closed']['disposed'] and not x['closed']['loop'] and not x['closed']['context'],'public visual disposal')
  require(all(y['stageAsset']['mode']=='fallback' and not y['stageAsset']['ready'] and not y['stageAsset']['loading'] and y['stageAsset']['requests']==0 for y in [x['main'],x['selection'],x['closed']]),'public disconnected no fetch')
 require(any(x['animated'] for x in v) and any(x['reducedMotionHonored'] for x in v),'public motion modes')
 require(len(menu)==2 and sorted(x['mobile'] for x in menu)==[False,True],'public both viewport menu QA')
 for x in menu:
  require(x['hashes']==HASHES and x['errors']==[] and x['createdTwo'] and x['duplicateRejected'] and x['invalidNameRejected'] and x['reloadSelection'] and x['disconnectedSafeFailure'] and x['priorEditorIntact'] and x['oldCards']==4 and x['corruptStoragePreserved'],'public profile and old card regression')
  require(x['defaultB14'] and x['b14DisconnectedSafeFailure'] and x['explicitEarlierFallback'] and x['profileStorageUntouched'] and x['heldCivicAbsent'],'public current B14 default/fallback')
 require(r['realStarterCard'] and r['errors']==[] and r['clips']==128 and r['keys']==1024 and r['reads']==1 and r['metadata']>=2 and r['bytes']>32*1024*1024,'public actual large model regression')
 require(r['hash']==m['requiredStarterAssets']['scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json']['sha256'] and all(r['served'][k]==HASHES[k] for k in ('modeler.html',MODULE)),'public exact starter receipt')
 require(len(chat)==2 and all(not x['errors'] and not x['failures'] and x['sourceHashes']=={'html':NEW_HTML,'js':NEW_JS} for x in chat),'public exact chat regressions')
 return m,b,v,menu,r,chat,private
def seal(candidate,baseline,verified):
 require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('SE637_STAGE_CONFIRMATION')=='true','explicit manual main stage authorization')
 sha=os.environ.get('GITHUB_SHA','');run=os.environ.get('GITHUB_RUN_ID','')
 require(re.fullmatch('[0-9a-f]{40}',sha) is not None and run.isdigit() and int(run)>0,'valid workflow identity')
 m,b,v,menu,r,chat,private=verified
 m['qaOnly']=False;m['sourceCommit']=sha;m['browserRun']=int(run);m['browserReceipt']={'realStarterCard':True,'errors':[],'hash':r['hash'],'profiles':{'mobile':r}}
 m['emberfallEquipmentPanelsReview'].update(reviewOnly=False,revision='SE637',releaseMode='browser-tested-stage-only',privateNativeQA=private,publicVisualQA=v,publicMenuQA=menu,publicChatQA=chat,userVisualApproval=False,rollback={'sealedStageCommit':BASE_COMMIT,'assets':BASE_ASSETS})
 raw=json.dumps(m,indent=2)+'\n';require(len(raw.encode())<=256*1024,'sealed manifest size limit')
 for k in sorted(FIXED):
  if BASE_ASSETS[k]!=NEW_ASSETS[k]:shutil.copyfile(candidate/'overlay'/k,baseline/'overlay'/k)
 (baseline/'manifest.json').write_text(raw);assets_on_disk(baseline,NEW_ASSETS)
 print('Verified SE637 stage-only payload sealed. No deployment.')
def main():
 q=argparse.ArgumentParser();q.add_argument('--candidate',type=Path,required=True);q.add_argument('--baseline',type=Path,required=True);q.add_argument('--qa-dir',type=Path,required=True);q.add_argument('--private-dir',type=Path,default=Path(__file__).resolve().parent);q.add_argument('--seal',action='store_true');a=q.parse_args();require(a.candidate.resolve()!=a.baseline.resolve(),'candidate and baseline distinct')
 z=verify(a.candidate,a.baseline,a.qa_dir,a.private_dir)
 if a.seal:seal(a.candidate,a.baseline,z)
 else:print('PASS exact SE637 stage gates (read-only).')
if __name__=='__main__':main()
