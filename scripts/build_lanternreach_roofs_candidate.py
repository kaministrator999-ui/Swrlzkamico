"""Build additive roster-only SE626 from an exact, verified SE625 staged overlay."""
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
 assert m['lanternreachRoster']['revision']=='SE625' and not m.get('qaOnly') and 'lanternreachRoofs' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
 assert m['assets']['modeler.html']['sha256']=='e64b8d849a6f5e087635746618ad90dbcf9913191f3a6cc223943203006cfaf4'
 assert m['assets'][MODULE]['sha256']=='7620b3b59e5d4f3c667733fb46d560f091afdc5a3c30733ebb85589208bfd1a6'
 out.mkdir()
 subprocess.run(['python',str(Path(__file__).with_name('patch_lanternreach_roofs.py')),str(src/'overlay'),str(out/'overlay')],check=True)
 prior=dict(m['assets'])
 m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
 assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE626 roster candidate QA pending']}
 m['qaOnly']=True
 m['lanternreachRoofs']={'revision':'SE626','requires':'SE625 exact previously staged overlay','baseline':prior,'candidate':m['assets'],'scope':'Fresh roster defaults to B11 clay roofs R2, explicit B09 fallback. Solo Nyx R11 or Aeloria R34; v1-v5 unchanged; no combat/NPC addition.','pin':{'name':'Act-I-Lanternreach-B11-Clay-Roofs-R2.zip','size':37072319,'sha256':'c7bee8172fc0a0c817fd06cf05448c681066ed286858d85d5498163a97c02a97','mapSize':104239537,'mapSha256':'aeedcd2c45312ff3ce5ba49c4dc416f80db6159889e4596438fa9a790ddad977','member':'Act-I-Lanternreach-B11.json','collisionHash':'990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715'},'visualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 print('SE626 roster-only candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
