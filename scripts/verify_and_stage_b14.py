#!/usr/bin/env python3
"""Exact B14 stage-only gate. Verification is read-only unless explicit authorized main workflow --seal."""
import argparse,hashlib,json,os,re,shutil
from pathlib import Path

MODULE='swrlz-engine-v11.552.js'
BASE_COMMIT='a863bd830b722f76edf9ada0d652211272888255'
OLD_JS='6bb66bb2ef87638ca3c62b7484fd0a728e9999429a61176db5462e78d2581e18'
OLD_HTML='e0eaac4fcb5cde2fb926ee615d0e255525558ad8aa19eb88f657f72c3955675b'
NEW_JS='ea627cb6c4f2043daa81a8e464800cef161db877f6947573991c4e18eeb69349'
NEW_HTML='fdf0120d24f24e7d39b4e1acbf0569c4bab9502c87ab314f4292c2c951ded139'
UV={'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':{'sha256':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a','bytes':7710},
    'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':{'sha256':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2','bytes':10091}}
FIXED={'index.html','modeler.html',MODULE,*UV}
BASE_ASSETS={**UV,MODULE:{'sha256':OLD_JS,'bytes':10794802},'index.html':{'sha256':OLD_HTML,'bytes':922290},'modeler.html':{'sha256':OLD_HTML,'bytes':922290}}
NEW_ASSETS={**UV,MODULE:{'sha256':NEW_JS,'bytes':10798709},'index.html':{'sha256':NEW_HTML,'bytes':925834},'modeler.html':{'sha256':NEW_HTML,'bytes':925834}}
PIN={'name':'Act-I-Lanternreach-B14-Cinderwood-Arrival-R03.zip','size':39729863,'sha256':'7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0','mapSize':108404194,'mapSha256':'97a450d9d3a79a1ef52f9341d09b9264c41d9408a12c22a5fb191225045efb81','member':'Act-I-Lanternreach-B14-R03.json','collisionHash':'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715','parts':1213,'triangles':880291,'textureGroups':103,'visualSceneryParts':13}
POS=[{'role':'lanternreach-town','position':[0,0,0]},{'role':'emberfall-player','position':[0,0,150]}]
PUBLIC_HASHES={k:NEW_ASSETS[k]['sha256'] for k in ['modeler.html','index.html',MODULE]}
class GateError(RuntimeError):pass
def require(condition,label):
 if not condition:raise GateError(label)
def read(p):return json.loads(Path(p).read_text())
def rec(p):
 data=Path(p).read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def assets_on_disk(root,expected):
 files={p.relative_to(root/'overlay').as_posix() for p in (root/'overlay').rglob('*') if p.is_file()}
 require(files==FIXED,f'five asset constraint: {root.name}')
 require(all(not (root/'overlay'/k).is_symlink() and rec(root/'overlay'/k)==v for k,v in expected.items()),f'exact asset bytes: {root.name}')
 require((root/'overlay/index.html').read_bytes()==(root/'overlay/modeler.html').read_bytes(),f'paired HTML: {root.name}')
def verify(candidate,baseline,qa,private):
 m,b=read(candidate/'manifest.json'),read(baseline/'manifest.json')
 require(b.get('qaOnly') is False and b['emberfallStageCohesion']['revision']=='SE635' and b['lanternreachLandscapePlay']['revision']=='SE633','sealed SE635 prerequisite')
 require(b['browserReceipt']['realStarterCard'] is True and b['browserReceipt']['errors']==[],'prior verified public browser')
 require(not any(k in b for k in ('lanternreachB14','lanternreachBridge','lanternreachCivic')),'independent B14 only')
 require(b['assets']==BASE_ASSETS and m['assets']==NEW_ASSETS,'exact prior and candidate manifest asset records')
 assets_on_disk(baseline,BASE_ASSETS);assets_on_disk(candidate,NEW_ASSETS)
 require(m.get('qaOnly') is True and m['browserReceipt']['realStarterCard'] is False,'unsealed review candidate')
 require(m['priorBrowserReceipt']==b['browserReceipt'],'previous browser receipt preserved')
 changed={'assets','qaOnly','priorBrowserReceipt','browserReceipt','lanternreachB14'}
 require({k:v for k,v in m.items() if k not in changed}=={k:v for k,v in b.items() if k not in changed},'preserve all prior manifest fields')
 bb=m['lanternreachB14']
 require(bb['revision']=='B14-review' and bb['baseline']==BASE_ASSETS and bb['candidate']==NEW_ASSETS and bb['pin']==PIN,'exact B14 revision and archive pin')
 require(bb['patch']==rec(private/'patch_lanternreach_b14.py'),'source patch hash')
 require(bb['visualApproval'] is False,'no unearned visual approval')

 ny=read(private/'b14-private-nyx-receipt.json')
 ae=read(private/'b14-private-aeloria-reopen-receipt.json')
 ap=read(private/'b14-private-aeloria-partial-receipt.json')
 for hero,n,x,media in [('nyx',14,ny,'Nyx R11 hero'),('aeloria',15,ae,'Aeloria R34 hero')]:
  require(x['candidateAssets']=={'modeler.html':NEW_HTML,MODULE:NEW_JS} and x['freshServed']=={'index.html':NEW_HTML,MODULE:NEW_JS},hero+' exact browser served assets')
  require(x['hero']==hero and x['variant']==hero+'-b14' and x['referenceSchema']=='swyrl-lanternreach-assets-v'+str(n) and x['nativeActorCount']==2,hero+' exact reference set')
  require(x['originalPositions']==POS and x['restoredPositions']==POS and x['freshReopenPassed'] is True,hero+' fresh native reopen')
  require(x['actualMediaRoles']==['B14 archive',media,'collision'] and x['launchReadCount']==3 and x['reopenReadCount']==3,hero+' exact private reads')
  require(x['townTextureGroups']==103 and x['townTextureFailures']==0 and x['collisionParts']==119,hero+' native geometry/texture gates')
  require(x['pageErrors']==[] and x['shaderErrors']==[] and x['production'] is False and x['fixtureOAuth'] is True and x['optionalPreviewMediaWithheld'] is True,hero+' honest fixture/preview scope')
 require(ny['nativeLaunchPassed'] is True and ny['moved'] is True and ny['returnToSelectPassed'] is True and ny['viewport']==[915,412] and ny['cameraFov']==42,'Nyx actual mobile landscape and return')
 require(ae['regeneratedNativeLaunchAndSavePassed'] is True and ae['profileHero']=='aeloria' and ae['launchAndReopenSeparateBrowserProcesses'] is True and ae['previousLandscapeMovementPassed'] is True and ae['previousLandscapeReturnFinalReceiptUnavailable'] is True,'Aeloria native save/reopen; prior return not claimed')
 require(ap['candidateAssets']=={'modelerHTML':NEW_HTML,'js':NEW_JS} and ap['hero']=='aeloria' and ap['variant']=='aeloria-b14' and ap['referenceSchema']=='swyrl-lanternreach-assets-v15' and ap['nativeActorCount']==2,'Aeloria prior mobile exact source/refs')
 require(ap['viewport']==[915,412] and ap['nativeLaunchPassed'] is True and ap['positionMoved'] is True and ap['optionalPreviewMediaWithheld'] is True and ap['returnToSelectFinalReceiptRecovered'] is False,'Aeloria prior mobile launch/movement; return unknown')
 require(ap['actualMediaRoles']==['B14 archive','Aeloria R34 hero','collision'] and ap['actualMediaReadCount']==3 and ap['townTextureGroups']==103 and ap['townTextureFailures']==0 and ap['collisionParts']==119,'Aeloria prior observed counts')
 require(ap['observedPageErrorsBeforeReset']==[] and ap['observedShaderErrorsBeforeReset']==[] and ap['production'] is False and ap['fixtureOAuth'] is True,'Aeloria prior observed error scope')

 v=read(qa/'b14-visual-qa/receipt.json');menu=read(qa/'b14-menu-qa/receipt.json')
 r=read(qa/'b14-browser-qa/receipt.json');chat=read(qa/'b14-chat-qa/receipt.json')
 require(len(v)==2 and sorted(x['mobile'] for x in v)==[False,True],'public two viewport visual QA')
 for x in v:
  require(x['hashes']==PUBLIC_HASHES and not x['errors'] and not x['shaderErrors'] and x['noOrphanFrames'] and x['disconnectedFallback'] and x['profileCreationRetained'] and x['fullWorldCanvas'],'public exact visual QA')
  require(x['closed']['created']==x['closed']['disposed'] and not x['closed']['loop'] and not x['closed']['context'],'public visual disposal')
  require(all(y['stageAsset']['mode']=='fallback' and not y['stageAsset']['ready'] and not y['stageAsset']['loading'] and y['stageAsset']['requests']==0 for y in [x['main'],x['selection'],x['closed']]),'public disconnected preview fallback')
 require(any(x['animated'] for x in v) and any(x['reducedMotionHonored'] for x in v),'public animation and reduced motion')
 require(len(menu)==2 and sorted(x['mobile'] for x in menu)==[False,True],'public two viewport menu QA')
 for x in menu:
  require(x['hashes']==PUBLIC_HASHES and x['errors']==[] and x['createdTwo'] and x['duplicateRejected'] and x['invalidNameRejected'] and x['reloadSelection'] and x['disconnectedSafeFailure'] and x['priorEditorIntact'] and x['oldCards']==4 and x['corruptStoragePreserved'],'public exact menu prior regression')
  require(x['defaultB14'] and x['b14DisconnectedSafeFailure'] and x['explicitEarlierFallback'] and x['profileStorageUntouched'] and x['heldCivicAbsent'],'public B14 menu gates')
 require(r['realStarterCard'] is True and r['errors']==[] and r['clips']==128 and r['keys']==1024 and r['reads']==1 and r['metadata']>=2 and r['bytes']>32*1024*1024,'public actual large starter card browser regression')
 require(r['hash']==m['requiredStarterAssets']['scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json']['sha256'],'public actual starter hash')
 require(all(r['served'][k]==PUBLIC_HASHES[k] for k in ('modeler.html',MODULE)),'public starter exact source')
 require(len(chat)==2 and all(not x['errors'] and not x['failures'] and x['sourceHashes']=={'html':NEW_HTML,'js':NEW_JS} for x in chat),'public chat exact source and regressions')
 return m,b,v,menu,r,chat,ny,ae,ap
def seal(candidate,baseline,verified):
 require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('B14_STAGE_CONFIRMATION')=='true','explicit manual main-only stage authorization')
 sha=os.environ.get('GITHUB_SHA','');run=os.environ.get('GITHUB_RUN_ID','')
 require(re.fullmatch('[0-9a-f]{40}',sha) is not None and run.isdigit() and int(run)>0,'valid stage workflow identity')
 m,b,v,menu,r,chat,ny,ae,ap=verified
 # Only this revision, three changed runtime files, unchanged UVs and prior manifest records.
 m['qaOnly']=False;m['sourceCommit']=sha;m['browserRun']=int(run)
 m['browserReceipt']={'realStarterCard':True,'errors':[],'hash':r['hash'],'profiles':{'mobile':r}}
 m['lanternreachB14'].update(revision='SE636',assetRevision='B14-R03',releaseMode='browser-tested-stage-only',
  privateNativeQA={'nyx':ny,'aeloriaFreshReopen':ae,'aeloriaLandscapePartial':ap},
  publicVisualQA=v,publicMenuQA=menu,publicChatQA=chat,userVisualApproval=False,
  rollback={'sealedStageCommit':BASE_COMMIT,'assets':BASE_ASSETS})
 require(m['priorBrowserReceipt']==b['browserReceipt'],'previous browser receipt preserved for rollback')
 raw=json.dumps(m,indent=2)+'\n';require(len(raw.encode())<=256*1024,'sealed manifest size cap')
 for k in sorted(FIXED):
  if BASE_ASSETS[k]!=NEW_ASSETS[k]:shutil.copyfile(candidate/'overlay'/k,baseline/'overlay'/k)
 (baseline/'manifest.json').write_text(raw)
 assets_on_disk(baseline,NEW_ASSETS)
 print('Verified B14 stage-only payload sealed; no deployment.')
def main():
 p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--qa-dir',type=Path,required=True);p.add_argument('--private-dir',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--seal',action='store_true');a=p.parse_args()
 require(a.candidate.resolve()!=a.baseline.resolve(),'candidate and baseline distinct')
 result=verify(a.candidate,a.baseline,a.qa_dir,a.private_dir)
 if a.seal:seal(a.candidate,a.baseline,result)
 else:print('PASS exact B14 private and public stage gates (read-only); candidate remains qaOnly.')
if __name__=='__main__':main()
