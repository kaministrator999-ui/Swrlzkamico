"""Build the visual menu only from exact verified staged SE629."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');parser.add_argument('--output',type=Path,required=True);a=parser.parse_args();src=a.source.resolve();out=a.output.resolve()
    assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text())
    assert not m.get('qaOnly') and m['lanternreachPlayCamera']['revision']=='SE629' and 'emberfallAnimatedMenu' not in m
    assert m['emberfallMainMenu']['revision']=='SE628' and m['lanternreachSkybox']['revision']=='SE628'
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
    assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
    prior=dict(m['assets'])
    assert prior==m['lanternreachPlayCamera']['candidate']
    assert prior[MODULE]['sha256']=='e08696f300cd3e2fa4856047cd0dde37691254f31dbef55c5a0fa207cbbdaa8e'
    assert prior['modeler.html']['sha256']=='a3eaa6164388b3973a558c61dbac1a28d19de3955eca4c24b528f9debd6ac91a'
    out.mkdir()
    patch=Path(__file__).with_name('patch_emberfall_menu_visual.py');source=Path(__file__).with_name('emberfall_menu_scene.js')
    subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
    assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
    assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
    assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE630 visual candidate QA pending']}
    m['qaOnly']=True
    m['emberfallAnimatedMenu']={'revision':'SE630','requires':'SE629 exact staged camera runtime','baseline':prior,'candidate':m['assets'],'source':rec(source),'patch':rec(patch),'scope':'Original animated low-cost 3D title shrine, floating menu face with fixed input target, live exact authorized Nyx R11/Aeloria R34 authored idle previews in an isolated renderer, bounded 48 MiB raw-byte menu session cache and abort/disposal on change, close and launch. Existing profile schema, B11/B09 starter paths, centered camera, sky, editor and prior saves preserved. No new town or NPC assets, combat or progression.','userVisualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('SE630 visual candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
