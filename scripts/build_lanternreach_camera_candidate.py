"""Compose the isolated centered camera into the exact sealed SE628 runtime, never deploy."""
import argparse, hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
BASE_JS='4d8cef1f169eae2364637587080a46296c0c5056315ba44da674dd8c35581cf2'
BASE_HTML='a3eaa6164388b3973a558c61dbac1a28d19de3955eca4c24b528f9debd6ac91a'
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    src=a.source.resolve();out=a.output.resolve()
    assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text())
    assert m['emberfallMainMenu']['revision']=='SE628' and m['lanternreachSkybox']['revision']=='SE628' and not m.get('qaOnly') and 'lanternreachPlayCamera' not in m
    assert m['sourceCommit']=='50c680f2fec0e46470d2aac3d5398b7d6d072070'
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
    assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
    assert m['assets'][MODULE]['sha256']==BASE_JS and all(m['assets'][k]['sha256']==BASE_HTML for k in ('modeler.html','index.html'))
    prior=dict(m['assets']);out.mkdir()
    subprocess.run(['python',str(Path(__file__).with_name('patch_lanternreach_play_camera.py')),str(src/'overlay'),str(out/'overlay')],check=True)
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
    assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
    assert {k for k in FIXED if m['assets'][k]!=prior[k]}=={MODULE}
    before=(src/'overlay'/MODULE).read_text();after=(out/'overlay'/MODULE).read_text()
    def xr_branch(s):
        start=s.index('function ef194MoveCamera(immediate=false){')
        return s[start:s.index('\n ef194ReleaseCameraRig(s);',start)]
    assert xr_branch(before)==xr_branch(after)
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['Camera candidate QA pending']}
    m['qaOnly']=True
    m['lanternreachPlayCamera']={'revision':'SE629','requires':'SE628 exact sealed runtime','baseline':prior,'candidate':m['assets'],'patch':rec(Path(__file__).with_name('patch_lanternreach_play_camera.py')),'source':rec(Path(__file__).with_name('lanternreach_play_camera.js')),'scope':'Non-XR Lanternreach Play only: 49.28-degree elevated camera, torso-centered aim, responsive portrait fit, unchanged azimuth and existing wheel zoom; editor and XR branches unchanged. No authored asset or collision changes.','userVisualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('SE629 camera candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
