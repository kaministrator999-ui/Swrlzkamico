"""Build SE631 actual owner-stage optional art pass from verified SE630."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text());prior=dict(m['assets']);assert not m.get('qaOnly') and m['emberfallAnimatedMenu']['revision']=='SE630' and 'emberfallOwnerStage' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'] and set(prior)==FIXED and all(rec(src/'overlay'/k)==v for k,v in prior.items())
    assert prior==m['emberfallAnimatedMenu']['candidate'];assert prior[MODULE]['sha256']=='123c73705ee3d8e6d3d910aeac7452dd53531f358c8052cd1ca6db1e11614daa';assert prior['modeler.html']['sha256']=='e22156bdee369690d3b1a93cffd65c969f33ed060eaff5ba961ae24eed10755e'
    out.mkdir();patch=Path(__file__).with_name('patch_emberfall_owner_stage.py');subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED};assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes();assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED;assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE631 owner stage QA pending']};m['qaOnly']=True
    m['emberfallOwnerStage']={'revision':'SE631','requires':'Exact staged SE630 animated menu','baseline':prior,'candidate':m['assets'],'patch':rec(patch),'scope':'Optional exact original owner-private Hollow Sun stage art; one native static visual retained across title and select, validated Drive pin, six bounded textures, portrait-first composition with native hero anchor, animated portal FX, original disconnected fallback, independent cancellation/disposal, no hero cache or game changes. No public private asset contents/IDs, no town/NPC/combat/progression changes.','userVisualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('SE631 candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
