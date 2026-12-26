#!/usr/bin/env python3
"""Construct isolated SE634 B13+civic candidate from exact sealed SE633; no deploy."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
JS='69c3b7557d0252090cf08ae8c041c3ffbeed632b2616d90582095c3f3493d811'
HTML='591262523d03e943bafef56b70e06bd0b11bec3bacc834d8b5b59d0e5d830d90'
def rec(p):
 d=p.read_bytes();return {'bytes':len(d),'sha256':hashlib.sha256(d).hexdigest()}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 b=json.loads((src/'manifest.json').read_text())
 assert b.get('qaOnly') is False and b['lanternreachLandscapePlay']['revision']=='SE633' and b['emberfallTownSelectIntro']['revision']=='SE632'
 assert b['browserReceipt']['realStarterCard'] and not b['browserReceipt']['errors'] and 'lanternreachBridge' not in b and 'lanternreachCivic' not in b
 subprocess.run([sys.executable,str(HERE/'build_lanternreach_combined_diagnostic.py'),'--source',str(src),'--output',str(out),'--expected-js',JS,'--expected-html',HTML],check=True)
 r=json.loads((out/'manifest.json').read_text());assert r['baseline']==b['assets'] and r['staticAndVMTestsPassed']
 b['priorBrowserReceipt']=b['browserReceipt'];b['browserReceipt']={'realStarterCard':False,'errors':['Combined B13 and civic browser QA pending']}
 b['qaOnly']=True;b['assets']=r['assets']
 assert b['assets']['swrlz-engine-v11.552.js']['sha256']=='cf7d8aecdc736fe8f4cadeb4db3a3a32c753a3f2bd5c5deb75271035bc901621'
 assert b['assets']['modeler.html']['sha256']=='74fd85bd4841aefbbb73b27aa3bd1bb215625395503babb1fcf114bbc08b1be5' and b['assets']['index.html']==b['assets']['modeler.html']
 common={'revision':'SE634','baseline':r['baseline'],'candidate':r['assets'],'visualApproval':False}
 b['lanternreachBridge']={**common,'scope':'Default exact B13 R2 solo Nyx/Aeloria, earlier B11/B09 fallback, v12/v13 only, old v1-v7 unchanged. No B13 civic.','pin':{'name':'Act-I-Lanternreach-B13-Cohesive-Bridge-R2.zip','size':37397236,'sha256':'b075f9b2974eb17fb6034c25add28846c8bbdac308b60898334ac7b036d4eae6','mapSize':105182435,'mapSha256':'04ee70fa5d139804c4af88f3e280a4168b6a74cf47d6df50bae3680a9b0241d4','collisionHash':'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715','parts':1200,'triangles':876004,'textureGroups':103},'patch':rec(HERE/'patch_lanternreach_bridge_civic_menu.py')}
 b['lanternreachCivic']={**common,'scope':'Explicit B09/B11 optional resident only, references v8-v11, exact R06 placement, conversation and proximity, no progression/combat.','pin':{'name':'Rellan-Pike-R06-Civic-Idle.swyrl.json','size':19797187,'sha256':'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da','bones':19,'triangles':67597,'clips':3},'patch':rec(HERE/'patch_lanternreach_civic_replay.py')}
 (out/'manifest.json').write_text(json.dumps(b,indent=2)+'\n')
 print('SE634 candidate only',json.dumps(b['assets']))
if __name__=='__main__':main()
