#!/usr/bin/env python3
"""Additive source-only Aeloria movement gate, exact SE623 prerequisite."""
import argparse,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js';FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
PIN={'name':'Aeloria-Emberdrake-R34-Locomotion.swyrl.json','size':30886843,'sha256':'33ebee638376f42dd0d522d505284384cfb446a8ce24dbc02e82d623b3fd7026','bones':37,'triangles':374664,'clips':6}
def rec(data):return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
 assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text());assert m['lanternreachB09']['revision']=='SE623' and not m.get('qaOnly') and 'aeloriaMovement' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
 assert set(m['assets'])==FIXED
 for k,v in m['assets'].items():assert rec((src/'overlay'/k).read_bytes())==v,k
 assert m['assets']['modeler.html']['sha256']=='96685e075e3b30979541ec3f1d4de93eb68b658615e1eb23355fb5effc95d26f'
 assert m['assets'][MODULE]['sha256']=='30eb7b5b1e078c5da1ffa306dd6a51703925b77cddae89e6923db18a3f6c2034'
 shutil.copytree(src,out);target=out/'overlay'
 with tempfile.TemporaryDirectory() as tmp:
  built=Path(tmp)/'overlay';subprocess.run(['python',str(Path(__file__).with_name('patch_aeloria_movement.py')),str(src/'overlay'),str(built)],check=True)
  e=(built/MODULE).read_text();e=once(e,"revision:'SE623'","revision:'SE624'");e=once(e,"badge.textContent='SE623 · '","badge.textContent='SE624 · '");(target/MODULE).write_text(e)
  shutil.copyfile(built/'modeler.html',target/'modeler.html');shutil.copyfile(built/'modeler.html',target/'index.html')
 subprocess.run(['python',str(Path(__file__).with_name('patch_wyvel_chat_se624.py')),str(target/'modeler.html'),str(target/'index.html')],check=True)
 shutil.copyfile(target/'index.html',target/'modeler.html')
 prior=dict(m['assets']);m['assets']={k:rec((target/k).read_bytes()) for k in FIXED};assert (target/'index.html').read_bytes()==(target/'modeler.html').read_bytes();assert set(p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file())==FIXED
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE624 candidate QA pending']};m['qaOnly']=True
 m['aeloriaMovement']={'revision':'SE624','requires':'SE623 exact previously staged overlay','pin':PIN,'baseline':prior,'candidate':m['assets'],'scope':'additive movement-only Aeloria R34 preview option; B09 existing starters unchanged','walkSpeed':.7172131147540984,'runSpeed':1.757105943152455,'visualApproval':False,'wyvelChatClearance':True}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');subprocess.run(['node','--check',str(target/MODULE)],check=True);print('SE624 candidate',json.dumps(m['aeloriaMovement'],indent=2))
if __name__=='__main__':main()
