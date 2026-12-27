#!/usr/bin/env python3
"""Exact approved cumulative runtime stage and fixed publisher receipt verification."""
import argparse,json,hashlib,os,re,shutil
from pathlib import Path
from verify_and_stage_lanternreach_r09 import NEW as BASE,disk,require,read
from ovh_engine_publish import RUNTIME_CORE,RUNTIME_CONTROLLERS,RUNTIME_EIGHT
HERE=Path(__file__).resolve().parent
REVIEW='c7d5ef1ed82ebf5aa05bc3792a1747c8d1290777'
BASE_COMMIT='901959472dd48d561062dac7f5117db59a7e7de8'
NEW=read(HERE/'lanternreach-cumulative-review-manifest.json')['assets']
JS='swrlz-engine-v11.552.js'
CHANGED={k for k in BASE if BASE[k]!=NEW[k]}
assert set(BASE)==set(NEW)==RUNTIME_EIGHT and CHANGED=={'index.html','modeler.html',JS}
assert NEW[JS]['sha256']=='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
assert NEW['index.html']==NEW['modeler.html'] and NEW['index.html']['sha256']=='90eb21024d453cdafbc31d88b4c82a9ac542330f9a251c388a62215b453711b3'
def verify_live(rows,expected):
    require('SWRLZ_ENGINE_GATE_OK' in rows and 'SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1' in rows,'actual installed eight-file root gate required')
    for k in RUNTIME_CORE:
        require('SWRLZ_ENGINE_LIVE_RUNTIME_OK '+expected[k]['sha256']+' '+k in rows,'live core differs: '+k)
    for k in RUNTIME_CONTROLLERS:
        require('SWRLZ_ENGINE_CONTROLLER_MATCH '+expected[k]['sha256']+' '+k in rows,'exact live controller differs: '+k)
    require(not any(r.startswith(('SWRLZ_ENGINE_CONTROLLER_MISMATCH ','SWRLZ_ENGINE_CONTROLLER_MISSING ')) for r in rows),'unknown or missing live controller')
def receipt():
    # This is a bounded attestation of actual prior isolated QA, not a claim of a
    # fresh private test on CI or real Quest/account credentials.
    r=read(HERE/'lanternreach-cumulative-native-qa.json')
    require(r['sourceReviewCommit']==REVIEW and r['assets']==NEW and r['sourceCIRun']==52071037280,'exact approved private QA scope')
    require(r['physicalHeadsetVerified'] is False and r['production'] is False and r['realGoogleLoginVerified'] is False,'honest private QA limits')
    v=r['nativeVR'];require(v['nativeMediaReads']==3 and v['townGroups']==103 and v['townFailures']==0 and v['arrivalMetricParts']==4 and v['arrivalStrips']==2 and v['collisionParts']==119 and 7.5<v['cameraDistance']<8.2,'actual native VR quality proof')
    require(v['bothMenusFit'] and v['controllerGripAndRays'] and v['inventoryCells']==60 and v['holdToggle'] and v['movement'] and v['xrExit'] and v['errors']==[],'actual native VR control proof')
    a=r['studio'];require(a['pairings']==1 and a['googleCalls']==0 and a['existingIdentityReads']==1 and a['cloudReads']==1 and a['logout'] and a['forgedEventRejected'] and a['dragonDenActors']==170 and a['dragonDenMenuDisabled'] and a['errors']==[],'actual isolated account/project proof')
    return r
def verify_candidate(candidate,baseline,public,menu):
    b,c=read(baseline/'manifest.json'),read(candidate/'manifest.json')
    require(b['assets']==BASE and b['qaOnly'] is False and b['vrInventoryR09']['deploymentApproved'] is True,'exact sealed R09 predecessor')
    require(c['assets']==NEW and c['qaOnly'] is True and c['deploymentApproved'] is False and c['base']==BASE_COMMIT,'exact unsealed cumulative review')
    disk(baseline,BASE);disk(candidate,NEW)
    p=read(public); m=read(menu); r=receipt()
    require(p['realStarterCard'] is True and p['errors']==[] and p['hash']==b['requiredStarterAssets']['scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json']['sha256'],'fresh actual public native starter')
    require(p['bytes']>32*1024*1024 and p['clips']==128 and p['keys']==1024 and p['reads']==1 and p['metadata']>=2 and p['accountIntegrationVerified'] is False,'fresh native import/animation proof')
    require(p['served']=={'modeler.html':NEW['modeler.html']['sha256'],JS:NEW[JS]['sha256']},'exact public native runtime served')
    require(len(m)==2 and sorted(x['mobile'] for x in m)==[False,True],'both public menu viewport receipts')
    for x in m:
        require(x['hashes']=={k:NEW[k]['sha256'] for k in CHANGED} and x['errors']==[],'exact public menu runtime served')
        require(all(x[k] is True for k in ('createdTwo','reloadSelection','disconnectedSafeFailure','profileStorageUntouched','priorEditorIntact','activeGenericDisabled','explicitStarterMenu')),'public scoped explicit starter menu regressions')
    return b,p,m,r
def seal(candidate,baseline,public,menu,live):
    require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('CUMULATIVE_STAGE_CONFIRMATION')=='true','explicit main-only staging required')
    sha=os.environ.get('GITHUB_SHA','');run=os.environ.get('GITHUB_RUN_ID','')
    require(re.fullmatch('[a-f0-9]{40}',sha) and run.isdigit() and int(run)>0,'stage identity')
    b,p,m,r=verify_candidate(candidate,baseline,public,menu)
    verify_live(live.read_text().splitlines(),BASE)
    b['priorBrowserReceipt']=b['browserReceipt'];b['browserReceipt']={'realStarterCard':True,'errors':[],'hash':p['hash'],'profiles':{'mobile':p}}
    b['assets']=NEW;b['sourceCommit']=sha;b['browserRun']=int(run);b['qaOnly']=False
    b['deploymentApproved']=True # Existing fixed installed publisher also checks vrInventoryR09 flag.
    b['lanternreachCumulativeR10R03Context']={'deploymentApproved':True,'reviewCommit':REVIEW,'stageOnly':True,'privateNativeQA':r,'publicMenuQA':m,'rollback':{'sealedStageCommit':BASE_COMMIT,'assets':BASE}}
    raw=json.dumps(b,indent=2)+'\n';require(len(raw.encode())<=256*1024,'publisher manifest size limit')
    for k in CHANGED:shutil.copyfile(candidate/'overlay'/k,baseline/'overlay'/k)
    (baseline/'manifest.json').write_text(raw)
    disk(baseline,NEW)
    print('CUMULATIVE_STAGE_ONLY_EXACT_EIGHT_READY')
def promotion(manifest,phase,log):
    b=read(manifest);a=b.get('lanternreachCumulativeR10R03Context',{})
    require(b['qaOnly'] is False and b['deploymentApproved'] is True and b['vrInventoryR09']['deploymentApproved'] is True and a.get('deploymentApproved') is True and a.get('reviewCommit')==REVIEW,'exact cumulative release authorized')
    require(b['assets']==NEW and a['rollback']=={'sealedStageCommit':BASE_COMMIT,'assets':BASE},'exact cumulative and rollback assets')
    require(re.fullmatch('[a-f0-9]{40}',b['sourceCommit']) and isinstance(b['browserRun'],int),'sealed workflow identity')
    rows=log.read_text().splitlines()
    if phase=='preflight':
        if 'SWRLZ_ENGINE_LIVE_RUNTIME_OK '+NEW[JS]['sha256']+' '+JS in rows:verify_live(rows,NEW)
        else:verify_live(rows,BASE)
    elif phase=='readback':
        actual=[x for x in rows if x.startswith('SWRLZ_ENGINE_RUNTIME_ASSET_OK ')]
        require(len(actual)==8 and set(actual)=={'SWRLZ_ENGINE_RUNTIME_ASSET_OK '+v['sha256']+' '+k for k,v in NEW.items()},'publisher must read back each exact eight live assets')
        require('SWRLZ_ENGINE_RUNTIME_DEPLOY_OK '+b['sourceCommit'] in rows or 'SWRLZ_ENGINE_RUNTIME_DEPLOY_OK already-current' in rows,'actual publisher source commit')
    elif phase=='postcheck':
        verify_live(rows,NEW);print('SWRLZ_ENGINE_CUMULATIVE_EXACT_EIGHT_LIVE_VERIFIED')
    elif phase=='rollback':verify_live(rows,BASE)
    else:raise ValueError(phase)
    print('PASS CUMULATIVE promotion '+phase)
def main():
    p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--public',type=Path);p.add_argument('--menu',type=Path);p.add_argument('--live',type=Path);p.add_argument('--seal',action='store_true');p.add_argument('--manifest',type=Path);p.add_argument('--phase',choices=['preflight','readback','postcheck','rollback']);p.add_argument('--log',type=Path);a=p.parse_args()
    if a.phase:promotion(a.manifest,a.phase,a.log)
    elif a.seal:seal(a.candidate,a.baseline,a.public,a.menu,a.live)
    else:verify_candidate(a.candidate,a.baseline,a.public,a.menu);print('PASS cumulative native/public exact stage gates (read-only)')
if __name__=='__main__':main()
