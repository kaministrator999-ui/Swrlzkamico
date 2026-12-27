#!/usr/bin/env python3
"""Read-only exact R09 gates; seal only after explicit main workflow and installed server capability."""
import argparse,hashlib,json,os,re,shutil
from pathlib import Path
from ovh_engine_publish import RUNTIME_CORE,RUNTIME_EIGHT,RUNTIME_CONTROLLERS
HERE=Path(__file__).resolve().parent
MODULE='swrlz-engine-v11.552.js'
BASE_COMMIT='5800f112ba78779cb6fc21457fd7ca75eba68579'
REVIEW_COMMIT='0202aa50c2b85c147241fb1d472b90a11d162f85'
OLD_HTML='fdf0120d24f24e7d39b4e1acbf0569c4bab9502c87ab314f4292c2c951ded139'
NEW_HTML='d69fbd04345941e83287939a49c947a1586b7c6f0785a6baa2db04c45f88bb96'
NEW_JS='7392c691a0208054ec9ace17cf251d03e34ef098df577fdeecf5d8dac13f9482'
OLD_JS='ea627cb6c4f2043daa81a8e464800cef161db877f6947573991c4e18eeb69349'
UV={'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs':{'sha256':'70547b1b8386be0e5452d71c7aee230a520c5ba3d41f51259d255b2c257ddc2a','bytes':7710},'assets/uv-unwrapper/uv_lscm_core_v11_555.mjs':{'sha256':'f8745cb5cf3f871a366821dc5dc393426c7541ab4f42a3950709e790102636e2','bytes':10091}}
BASE={**UV,'index.html':{'sha256':OLD_HTML,'bytes':925834},'modeler.html':{'sha256':OLD_HTML,'bytes':925834},MODULE:{'sha256':OLD_JS,'bytes':10798709}}
NEW={**UV,'index.html':{'sha256':NEW_HTML,'bytes':972632},'modeler.html':{'sha256':NEW_HTML,'bytes':972632},MODULE:{'sha256':NEW_JS,'bytes':10872811},**RUNTIME_CONTROLLERS}
def require(condition,label):
    if not condition:raise RuntimeError(label)
def read(p):return json.loads(Path(p).read_text())
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def disk(root,expected):
    root=Path(root)/'overlay';require(root.is_dir() and not root.is_symlink(),'overlay must be a real directory')
    paths=list(root.rglob('*'));require(all(not p.is_symlink() for p in paths),'no overlay symlinks')
    require({p.relative_to(root).as_posix() for p in paths if p.is_file()}==set(expected),'exact overlay asset path set')
    require(all(rec(root/k)==v for k,v in expected.items()),'exact overlay hashes and sizes')
    require((root/'index.html').read_bytes()==(root/'modeler.html').read_bytes(),'paired entry pages')
def verify_live(log):
    rows=Path(log).read_text().splitlines()
    require('SWRLZ_ENGINE_GATE_OK' in rows and 'SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1' in rows,'installed root gate eight-file capability required')
    for k,r in BASE.items():require('SWRLZ_ENGINE_LIVE_RUNTIME_OK '+r['sha256']+' '+k in rows,'live prior runtime differs: '+k)
    require(not any(x.startswith('SWRLZ_ENGINE_CONTROLLER_MISMATCH ') for x in rows),'unknown existing controller bytes; inspect before promotion')
    for k,r in RUNTIME_CONTROLLERS.items():
        require(any(x in rows for x in ['SWRLZ_ENGINE_CONTROLLER_MISSING '+k,'SWRLZ_ENGINE_CONTROLLER_MATCH '+r['sha256']+' '+k]),'missing live controller preflight: '+k)
def verify(candidate,baseline,public,receipt,menu=None):
    assert set(BASE)==RUNTIME_CORE and set(NEW)==RUNTIME_EIGHT
    c,b=read(candidate/'manifest.json'),read(baseline/'manifest.json')
    require(b['assets']==BASE and b.get('qaOnly') is False and b['lanternreachB14']['revision']=='SE636','sealed SE636 baseline')
    require(b['browserReceipt']['realStarterCard'] is True and not b['browserReceipt']['errors'],'prior real starter proof')
    disk(baseline,BASE);disk(candidate,NEW)
    require(c['assets']==NEW and c.get('qaOnly') is True and c['vrInventoryR09']['deploymentApproved'] is False,'R09 remains unsealed review')
    require(c['browserReceipt']['realStarterCard'] is False and c['priorBrowserReceipt']==b['browserReceipt'],'no inherited or fabricated candidate proof')
    changed={'assets','browserReceipt','priorBrowserReceipt','qaOnly'}
    require(all(c[k]==v for k,v in b.items() if k not in changed),'prior sealed baseline metadata preserved')
    p=read(public)
    require(p['realStarterCard'] is True and p['errors']==[] and p['hash']==c['requiredStarterAssets']['scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json']['sha256'],'fresh public real starter')
    require(p['bytes']>32*1024*1024 and p['clips']==128 and p['keys']==1024 and p['reads']==1 and p['metadata']>=2,'fresh actual import/animation capacity')
    require(p['served']=={'modeler.html':NEW_HTML,MODULE:NEW_JS},'exact public candidate bytes')
    require(p['accountIntegrationVerified'] is False,'honest isolated public QA scope')
    ms=[]
    if menu:
        ms=read(menu);require(len(ms)==2 and sorted(x['mobile'] for x in ms)==[False,True],'two public menu viewport receipts')
        for x in ms:
            require(x['hashes']=={'index.html':NEW_HTML,'modeler.html':NEW_HTML,MODULE:NEW_JS} and x['errors']==[] and x['createdTwo'] and x['reloadSelection'] and x['disconnectedSafeFailure'] and x['profileStorageUntouched'] and x['priorEditorIntact'],'public actual menu regressions')
    e=read(receipt)
    require(e['assets']==NEW and e['sourceReviewCommit']==REVIEW_COMMIT and e['production'] is False and e['physicalHeadsetVerified'] is False,'exact private test source and honest scope')
    require([x['hero'] for x in e['nativeHeroes']]==['nyx','aeloria'],'both actual native hero tests required')
    for h,n,x in zip(['nyx','aeloria'],[26,27],e['nativeHeroes']):
        require(x['variant']==h+'-b14-starter' and x['viewport']==[915,412] and x['fixtureOAuth'] and x['production'] is False,'native role and scope')
        require(x['launchServed']['index.html']==x['freshServed']['index.html']==NEW_HTML and x['launchServed'][MODULE]==x['freshServed'][MODULE]==NEW_JS,'native launch and fresh exact served bytes')
        require(x['launchReads']==x['freshReads']==3 and x['nativeSaveBytes']>0 and re.fullmatch('[a-f0-9]{64}',x['nativeSaveSha256']),'actual native reads and saved bytes')
        require(x['originalRefs']==[{'role':'lanternreach-town','schema':'swyrl-lanternreach-assets-v'+str(n),'position':[0,0,0]},{'role':'emberfall-player','schema':'swyrl-lanternreach-assets-v'+str(n),'position':[0,0,150]}],'native reference role/schema/positions')
        require(all(x[k] is True for k in ['nativeLaunch','saved','returnedToSelect','moved','freshReopenPassed','freshBrowser','freshPlay','profileAndNativeRefsPreserved']),'actual native save and fresh reopen')
        require(x['townGroups']==[103]*3 and x['townFailures']==[0]*3 and x['collisionParts']==[119]*3 and x['errors']==[[],[],[],[]],'native town texture/collision and page/shader errors')
    v=e['vr'];require(v['simulatedQuestStereo'] and v['viewport']==[1920,1080] and v['actualNativeMediaReads']==3 and v['allActualAssertionsPassed'] and not v['pageErrors'],'actual emulated VR QA')
    require(v['controllerHoldActions']==4 and v['rayClicks']==5 and v['movementRestored'] and v['browserGameplayActiveAfterExit'] and v['xrInactiveAfterExit'],'actual controller/hold/ray/exit regression')
    require(v['bothControllerHashes']==[RUNTIME_CONTROLLERS['assets/models/webxr-touch-v3/left.json']['sha256'],RUNTIME_CONTROLLERS['assets/models/webxr-touch-v3/right.json']['sha256']] and v['inventorySlots']==10 and v['backpackCells']==60,'native controller and slots')
    for eye in range(2):
        sk=v['candidateRects']['skills'][eye];iv=v['candidateRects']['inventory'][eye]
        require(-.99<sk['left']<sk['right']<iv['left']<iv['right']<.99,'both stereo panels separated and horizontally unclipped')
        require(all(-.99<q['bottom']<q['top']<.99 for q in [sk,iv]),'both stereo panels vertically unclipped')
        for role,min_scale in [('skills',1.17),('inventory',1.10)]:
            a=v['baselineRects'][role][eye];q=v['candidateRects'][role][eye]
            require((q['right']-q['left'])/(a['right']-a['left'])>min_scale and (q['top']-q['bottom'])/(a['top']-a['bottom'])>min_scale,'projected size larger '+role)
    return c,b,p,e,ms
def seal(candidate,baseline,result,live):
    require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('R09_STAGE_CONFIRMATION')=='true','explicit manual main-only stage required')
    sha=os.environ.get('GITHUB_SHA','');run=os.environ.get('GITHUB_RUN_ID','')
    require(re.fullmatch('[a-f0-9]{40}',sha) and run.isdigit() and int(run)>0,'workflow identity')
    require(live is not None,'fresh server capability proof required');verify_live(live)
    c,b,p,e,ms=result;require(len(ms)==2,'fresh public menu tests required to seal')
    c['qaOnly']=False;c['sourceCommit']=sha;c['browserRun']=int(run)
    c['browserReceipt']={'realStarterCard':True,'errors':[],'hash':p['hash'],'profiles':{'mobile':p}}
    c['vrInventoryR09'].update(revision='R09',releaseMode='browser-tested-stage-only',deploymentApproved=True,physicalHeadsetVerified=False,sourceReviewCommit=REVIEW_COMMIT,privateNativeVR=e,publicMenuQA=ms,rollback={'sealedStageCommit':BASE_COMMIT,'assets':BASE})
    raw=json.dumps(c,indent=2)+'\n';require(len(raw.encode())<=256*1024,'publisher manifest size limit')
    for k,v in NEW.items():
        if BASE.get(k)!=v:
            dst=baseline/'overlay'/k;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(candidate/'overlay'/k,dst)
    (baseline/'manifest.json').write_text(raw)
    disk(baseline,NEW)
    print('R09_STAGE_ONLY_EXACT_EIGHT_READY')
def main():
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--public',type=Path,required=True);p.add_argument('--menu',type=Path);p.add_argument('--private',type=Path,default=HERE/'r09-private-native-vr-receipt.json');p.add_argument('--live',type=Path);p.add_argument('--seal',action='store_true');a=p.parse_args()
    require(a.candidate.resolve()!=a.baseline.resolve(),'candidate and baseline must differ')
    result=verify(a.candidate,a.baseline,a.public,a.private,a.menu)
    if a.seal:seal(a.candidate,a.baseline,result,a.live)
    else:print('PASS R09 exact eight assets, private actual both-hero + VR and public real-starter gate (read-only)')
if __name__=='__main__':main()
