#!/usr/bin/env python3
"""Construct isolated SE633 B13+civic candidate from exact sealed SE632; no deploy."""
import argparse,hashlib,json,subprocess,sys,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
JS='baea5512060c539857cae05ee526912551c9f1d6be2526c753815c7eeb3bf695'
HTML='58fc3a526b3495a7bbbbe19b86e2a59a3a85d5f89efd14d40f6dbf509b1bfb24'
def rec(p):
 d=p.read_bytes();return {'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 b=json.loads((src/'manifest.json').read_text())
 assert b.get('qaOnly') is False and b['emberfallTownSelectIntro']['revision']=='SE632'
 assert b['browserReceipt']['realStarterCard'] and not b['browserReceipt']['errors'] and 'lanternreachBridge' not in b and 'lanternreachCivic' not in b
 subprocess.run([sys.executable,str(HERE/'build_lanternreach_combined_diagnostic.py'),'--source',str(src),'--output',str(out),'--expected-js',JS,'--expected-html',HTML],check=True)
 r=json.loads((out/'manifest.json').read_text());assert r['baseline']==b['assets'] and r['staticAndVMTestsPassed']
 before_hud=out/'overlay-before-hud'
 (out/'overlay').rename(before_hud)
 subprocess.run([sys.executable,str(HERE/'patch_lanternreach_portrait_hud.py'),str(before_hud),str(out/'overlay')],check=True)
 subprocess.run(['node','--check',str(out/'overlay/swrlz-engine-v11.552.js')],check=True)
 subprocess.run(['node',str(HERE/'test_lanternreach_portrait_hud.cjs')],check=True)
 result={k:rec(out/'overlay'/k) for k in r['assets']}
 assert result['swrlz-engine-v11.552.js']['sha256']=='f6b7851b32066e4496a1a97cc0a153ad6cc292841558760af3453fb3c7ad5482'
 assert result['modeler.html']['sha256']=='1859d69a6b2b33c2365d3cdfaa8279a077bb6f2dc009768022072b503eea1a20' and result['index.html']==result['modeler.html']
 assert all(result[k]==r['assets'][k] for k in result if k.startswith('assets/'))
 shutil.rmtree(before_hud)
 b['priorBrowserReceipt']=b['browserReceipt'];b['browserReceipt']={'realStarterCard':False,'errors':['Combined B13 and civic browser QA pending']}
 b['qaOnly']=True;b['assets']=result
 common={'revision':'SE633','baseline':r['baseline'],'candidate':result,'visualApproval':False}
 b['lanternreachBridge']={**common,'scope':'Default exact B13 R2 solo Nyx/Aeloria, earlier B11/B09 fallback, v12/v13 only, old v1-v7 unchanged. No B13 civic.','pin':{'name':'Act-I-Lanternreach-B13-Cohesive-Bridge-R2.zip','size':37397236,'sha256':'b075f9b2974eb17fb6034c25add28846c8bbdac308b60898334ac7b036d4eae6','mapSize':105182435,'mapSha256':'04ee70fa5d139804c4af88f3e280a4168b6a74cf47d6df50bae3680a9b0241d4','collisionHash':'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715','parts':1200,'triangles':876004,'textureGroups':103},'patch':rec(HERE/'patch_lanternreach_bridge_civic_menu.py')}
 b['lanternreachCivic']={**common,'scope':'Explicit B09/B11 optional resident only, references v8-v11, exact R06 placement, conversation and proximity, no progression/combat.','pin':{'name':'Rellan-Pike-R06-Civic-Idle.swyrl.json','size':19797187,'sha256':'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da','bones':19,'triangles':67597,'clips':3},'patch':rec(HERE/'patch_lanternreach_civic_replay.py')}
 b['lanternreachPortraitHud']={**common,'scope':'Menu-launched standalone exploration portrait HUD only; existing camera, joystick input, generic editor and XR behavior preserved. Exact private integrated browser proof pending.','patch':rec(HERE/'patch_lanternreach_portrait_hud.py'),'css':rec(HERE/'lanternreach_portrait_hud.css'),'js':rec(HERE/'lanternreach_portrait_hud.js')}
 (out/'manifest.json').write_text(json.dumps(b,indent=2)+'\n')
 print('SE633 candidate only',json.dumps(b['assets']))
if __name__=='__main__':main()

