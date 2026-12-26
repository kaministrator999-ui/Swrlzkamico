"""Build additive opt-in civic interaction SE627 from exact staged SE626."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
 data=p.read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text())
 assert m['lanternreachRoofs']['revision']=='SE626' and not m.get('qaOnly') and 'lanternreachCivic' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
 assert m['assets']['modeler.html']['sha256']=='9d3a24607ef69a5bfc9fb2e718af0bfa7c6991e8e1daedda9a1be351072c384a'
 assert m['assets'][MODULE]['sha256']=='399b6113ef14e2830f4e1098a331ed17e1a7654418494f67bcc5d039959af91b'
 out.mkdir()
 subprocess.run(['python',str(Path(__file__).with_name('patch_lanternreach_civic.py')),str(src/'overlay'),str(out/'overlay')],check=True)
 prior=dict(m['assets']);m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE627 civic candidate QA pending']}
 m['qaOnly']=True
 m['lanternreachCivic']={'revision':'SE627','requires':'SE626 exact previously staged overlay','baseline':prior,'candidate':m['assets'],'scope':'Opt-in single civic resident on either solo hero and B09/B11; authored position, R06 idle, proximity-only conversation. Prior v1-v7 saved projects unchanged. No new quest progression or combat.','pin':{'name':'Rellan-Pike-R06-Civic-Idle.swyrl.json','size':19797187,'sha256':'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da','bones':19,'triangles':67597,'clips':3},'visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 print('SE627 civic candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
