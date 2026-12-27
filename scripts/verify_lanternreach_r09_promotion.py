#!/usr/bin/env python3
"""Compare fixed publisher receipts with the exact held R09 release; no service or credential access."""
import argparse,json,re
from pathlib import Path
from verify_and_stage_lanternreach_r09 import BASE,NEW,verify_live,require
from ovh_engine_publish import RUNTIME_CONTROLLERS,RUNTIME_CORE
def check_manifest(path):
    m=json.loads(path.read_text())
    require(m.get('qaOnly') is False and m.get('vrInventoryR09',{}).get('deploymentApproved') is True,'R09 not sealed')
    require(m['assets']==NEW,'R09 promotion must be the exact eight approved assets')
    require(re.fullmatch('[a-f0-9]{40}',m['sourceCommit']) and isinstance(m['browserRun'],int),'sealed stage identity')
    return m
def current(rows,expected):
    require('SWRLZ_ENGINE_GATE_OK' in rows and 'SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1' in rows,'actual eight-file root gate capability required')
    return all('SWRLZ_ENGINE_LIVE_RUNTIME_OK '+expected[k]['sha256']+' '+k in rows for k in RUNTIME_CORE)
def check_optional(rows,allow_missing):
    for k,r in RUNTIME_CONTROLLERS.items():
        match='SWRLZ_ENGINE_CONTROLLER_MATCH '+r['sha256']+' '+k
        missing='SWRLZ_ENGINE_CONTROLLER_MISSING '+k
        require(match in rows or (allow_missing and missing in rows),'controller live readback differs: '+k)
    require(not any(x.startswith('SWRLZ_ENGINE_CONTROLLER_MISMATCH ') for x in rows),'unknown live controller bytes')
def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--phase',choices=['preflight','readback','postcheck','rollback'],required=True);p.add_argument('--log',type=Path,required=True);a=p.parse_args()
    m=check_manifest(a.manifest);rows=a.log.read_text().splitlines()
    if a.phase=='preflight':
        if current(rows,NEW):check_optional(rows,False)
        else:verify_live(a.log)
    elif a.phase=='readback':
        exact={'SWRLZ_ENGINE_RUNTIME_ASSET_OK '+v['sha256']+' '+k for k,v in NEW.items()}
        actual=[r for r in rows if r.startswith('SWRLZ_ENGINE_RUNTIME_ASSET_OK ')]
        require(len(actual)==8 and set(actual)==exact,'publisher did not verify each of exactly eight live static assets')
        require('SWRLZ_ENGINE_RUNTIME_DEPLOY_OK '+m['sourceCommit'] in rows or 'SWRLZ_ENGINE_RUNTIME_DEPLOY_OK already-current' in rows,'publisher source commit differs from sealed stage')
    elif a.phase=='postcheck':
        require(current(rows,NEW),'live exact core runtime differs after deployment');check_optional(rows,False)
        print('SWRLZ_ENGINE_R09_EXACT_EIGHT_LIVE_VERIFIED')
    else:verify_live(a.log)
    print('PASS R09 promotion '+a.phase)
if __name__=='__main__':main()
