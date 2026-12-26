#!/usr/bin/env python3
"""Build the additive SE623 candidate from exact staged SE622; no network or stage action."""
import argparse,hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
PIN={'name': 'Act-I-Lanternreach-B09-Southgate-Materials-R2.zip', 'size': 35992768, 'sha256': '0afb866f80c3e328f620472be0632f9d77799e23a64119ca49eb100de853dd95', 'mapSize': 102905552, 'mapSha256': 'b920a741a19abaf2702d5bad664b5cc0da8da94d3d8006c91b6ad2cc28e234d9', 'member': 'Act-I-Lanternreach-B09.json'}
FIXED={'index.html','modeler.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def once(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
def rec(data):return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload')
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();src=a.source.resolve();out=a.output.resolve()
    assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text())
    assert m.get('lanternreachGuardian',{}).get('revision')=='SE622' and not m.get('qaOnly') and 'lanternreachB09' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
    assert set(m['assets'])==FIXED
    for k,v in m['assets'].items():assert rec((src/'overlay'/k).read_bytes())==v,k
    assert (src/'overlay/index.html').read_bytes()==(src/'overlay/modeler.html').read_bytes()
    shutil.copytree(src,out)
    target=out/'overlay'
    with tempfile.TemporaryDirectory(prefix='b09-source-') as tmp:
        scratch=Path(tmp);shader=scratch/'native-preview.js';built=scratch/'overlay'
        subprocess.run(['python',str(Path(__file__).with_name('patch_b09_native_shader.py')),str(src/'overlay'/MODULE),str(shader)],check=True)
        subprocess.run(['python',str(Path(__file__).with_name('patch_b09_runtime.py')),str(src/'overlay'),str(built),str(shader)],check=True)
        engine=(built/MODULE).read_text()
        engine=once(engine,"revision:'SE622'","revision:'SE623'")
        engine=once(engine,"badge.textContent='SE622 · '","badge.textContent='SE623 · '")
        (target/MODULE).write_text(engine)
        shutil.copyfile(built/'modeler.html',target/'modeler.html')
    # Independent reviewed presentation patch: exact anchors only; no private asset data.
    subprocess.run(['python',str(Path(__file__).with_name('patch_wyvel_se623.py')),str(target/'modeler.html'),str(target/'index.html')],check=True)
    shutil.copyfile(target/'index.html',target/'modeler.html')
    prior=dict(m['assets']);m['assets']={k:rec((target/k).read_bytes()) for k in FIXED}
    assert (target/'index.html').read_bytes()==(target/'modeler.html').read_bytes()
    assert set(p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file())==FIXED
    subprocess.run(['node','--check',str(target/MODULE)],check=True)
    m['priorBrowserReceipt']=m['browserReceipt']
    m['browserReceipt']={'realStarterCard':False,'errors':['SE623 source candidate QA pending']}
    m['qaOnly']=True;m['lanternreachB09']={'revision':'SE623','requires':'SE622 exact previously staged overlay','mapPin':PIN,'baseline':prior,'candidate':m['assets'],'textureBudgetMiB':96,'visualApproval':False,'wyvelPresentation':True,'scope':'additive B09 materials and playable-character preview, plus §wyvel presentation'}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('SE623 review candidate',json.dumps(m['lanternreachB09'],indent=2))
if __name__=='__main__':main()
