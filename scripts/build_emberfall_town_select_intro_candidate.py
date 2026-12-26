"""Build SE632 exact original town-square selector/one-shot menu introductions."""
import argparse,hashlib,json,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js';FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text());prior=dict(m['assets']);assert not m.get('qaOnly') and m['emberfallOwnerStage']['revision']=='SE631' and 'emberfallTownSelectIntro' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'] and set(prior)==FIXED and all(rec(src/'overlay'/k)==v for k,v in prior.items()); assert prior==m['emberfallOwnerStage']['candidate']
    assert prior[MODULE]['sha256']=='cb14e92b2e3ab989f47b31bb3b24b43f9bc5de8d4b655497bae1179dacdf4f1a';assert prior['modeler.html']['sha256']=='0038a6bed757020efb7d7594131318263189bf2e2ca62d616444fcd474f9a2ef'
    out.mkdir();patch=Path(__file__).with_name('patch_emberfall_town_select_intro.py');layout=Path(__file__).with_name('patch_emberfall_fullscreen_select.py');subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'layout-input')],check=True);subprocess.run(['python',str(layout),str(out/'layout-input'),str(out/'overlay')],check=True);shutil.rmtree(out/'layout-input')
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED};assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes();assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED;assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE632 town select and class intro QA pending']};m['qaOnly']=True
    m['emberfallTownSelectIntro']={'revision':'SE632','requires':'Exact staged SE631 original owner gate','baseline':prior,'candidate':m['assets'],'patch':rec(patch),'layout':rec(layout),'scope':'Optional actual owner-private town square R02 for selection only, original Hollow Sun title unchanged, two bounded stage visuals retained in one authorized menu session, full-screen actual 3D world with compact transparent left rail, portrait hero framed right and warm plaza light. Exact corrected menu-only Nyx idle paired with pinned R02 Nyx and Aeloria intros on explicit selection only, smooth one-shot to compatible idle, cache and independent abort, reduced-motion corrected neutral without intro fetch, native importer unchanged. No private bytes/IDs, no game assets overwritten, B13 civic and progression unchanged.','userVisualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('SE632 candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
