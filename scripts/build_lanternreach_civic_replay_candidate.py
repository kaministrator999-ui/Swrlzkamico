"""Build isolated civic review candidate from exact sealed SE629 runtime. No production actions."""
import argparse,hashlib,json,subprocess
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
 assert m['lanternreachPlayCamera']['revision']=='SE629' and m['emberfallMainMenu']['revision']=='SE628' and m['lanternreachSkybox']['revision']=='SE628'
 assert not m.get('qaOnly') and 'lanternreachCivic' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
 assert m['assets']['modeler.html']['sha256']=='a3eaa6164388b3973a558c61dbac1a28d19de3955eca4c24b528f9debd6ac91a'
 assert m['assets'][MODULE]['sha256']=='e08696f300cd3e2fa4856047cd0dde37691254f31dbef55c5a0fa207cbbdaa8e'
 out.mkdir()
 subprocess.run(['python',str(Path(__file__).with_name('patch_lanternreach_civic_replay.py')),str(src/'overlay'),str(out/'overlay')],check=True)
 prior=dict(m['assets']);m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['Civic replay candidate QA pending']}
 m['qaOnly']=True
 m['lanternreachCivic']={'revision':'SE629-civic-review','requires':'SE629 exact previously staged overlay','baseline':prior,'candidate':m['assets'],'scope':'Opt-in menu/editor civic resident on both original solo heroes and B09/B11. Roster profile schema unchanged, sky/camera retained. New strict refs v8–v11, prior v1–v7 unchanged. No B13 civic, combat or quest progression. Candidate only.','pin':{'name':'Rellan-Pike-R06-Civic-Idle.swyrl.json','size':19797187,'sha256':'9e4d2fbb5e3866482ec628bdb2bed1f53daf402d74df63487b80e80e109ab5da','bones':19,'triangles':67597,'clips':3},'visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 print('SE629 civic replay candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
