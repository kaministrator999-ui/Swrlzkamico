"""Build additive roster-only SE625 from an exact, verified SE624 staged overlay."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
 data=p.read_bytes()
 return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text())
 assert m['aeloriaMovement']['revision']=='SE624' and not m.get('qaOnly') and 'lanternreachRoster' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
 assert m['assets']['modeler.html']['sha256']=='20a176f51e629b264cb8a7c69776ded5213bda22c578c3e33f0690f0f991d594'
 assert m['assets'][MODULE]['sha256']=='a3ae5bec48b544ab1b7544ce5ebe051676262d51f7b5490ba0f7bf71e2ca7208'
 out.mkdir()
 subprocess.run(['python',str(Path(__file__).with_name('patch_lanternreach_roster.py')),str(src/'overlay'),str(out/'overlay')],check=True)
 prior=dict(m['assets'])
 m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE625 roster candidate QA pending']}
 m['qaOnly']=True
 m['lanternreachRoster']={'revision':'SE625','requires':'SE624 exact previously staged overlay','baseline':prior,'candidate':m['assets'],'scope':'Choose either Nyx R11 or Aeloria R34 in fresh solo B09 exploration; all prior starters and saved schemas retained. No new combat or NPC assignment.','visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 print('SE625 roster-only candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
