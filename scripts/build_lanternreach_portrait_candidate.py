"""Build exact standalone portrait exploration candidate from sealed SE632."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def region(s,a,b):
    i=s.index(a);return s[i:s.index(b,i)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text());prior=dict(m['assets'])
    assert not m.get('qaOnly') and m['emberfallTownSelectIntro']['revision']=='SE632' and 'lanternreachPortraitPlay' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'] and set(prior)==FIXED and all(rec(src/'overlay'/k)==v for k,v in prior.items())
    assert prior[MODULE]['sha256']=='baea5512060c539857cae05ee526912551c9f1d6be2526c753815c7eeb3bf695' and prior['modeler.html']['sha256']=='58fc3a526b3495a7bbbbe19b86e2a59a3a85d5f89efd14d40f6dbf509b1bfb24'
    out.mkdir();patch=Path(__file__).with_name('patch_lanternreach_portrait_hud.py');subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
    assert m['assets'][MODULE]['sha256']=='e83b0327e0ce15883c5383128b24cc5dd311403732aed0c7570f07489708f0a0' and m['assets']['index.html']['sha256']=='9a68148570a1ac26a0b91d96300a5e001ff81687c500758998349a5ed91f12a5'
    assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes() and set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
    assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    s=(src/'overlay'/MODULE).read_text();t=(out/'overlay'/MODULE).read_text()
    for a,b in [('const EF_LANTERNREACH_CAMERA','function ef194PointerPoint'),('function ef194StickInput','function ef194InstallStick'),('function ef630CreateMenuVisual','(function ef628GameMenu')]:
        assert region(s,a,b)==region(t,a,b),a
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE633 portrait exploration QA pending']};m['qaOnly']=True
    m['lanternreachPortraitPlay']={'revision':'SE633','requires':'Exact sealed SE632','baseline':prior,'candidate':m['assets'],'patch':rec(patch),'module':rec(patch.with_name('lanternreach_portrait_hud.js')),'style':rec(patch.with_name('lanternreach_portrait_hud.css')),'scope':'Standalone menu-launched Lanternreach exploration presentation only. Truthful compact hero identity, genuine clamped camera zoom, thumb controls and safe areas. Existing camera, XR, normalized movement and native menu preview factory byte-identical; remove generic transient companion visual only while standalone exploration active. No B13/civic or progression changes.','userVisualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('SE633 standalone portrait candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
