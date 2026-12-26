"""Build an unsealed review-only four-bubble hero panel candidate from exact SE635."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    data=p.read_bytes();return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
def region(s,a,b):
    i=s.index(a);return s[i:s.index(b,i)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text());prior=dict(m['assets']);assert not m.get('qaOnly') and m['emberfallStageCohesion']['revision']=='SE635' and 'lanternreachHeroPanels' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'] and set(prior)==FIXED and all(rec(src/'overlay'/k)==v for k,v in prior.items())
    assert prior[MODULE]['sha256']=='6bb66bb2ef87638ca3c62b7484fd0a728e9999429a61176db5462e78d2581e18' and prior['modeler.html']['sha256']=='e0eaac4fcb5cde2fb926ee615d0e255525558ad8aa19eb88f657f72c3955675b'
    out.mkdir();patch=Path(__file__).with_name('patch_lanternreach_hero_panels.py');subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
    assert m['assets'][MODULE]['sha256']=='3713f0841456d6566ae6733e805c68690b585c7eb8bf13baa881a2c8b687f943' and m['assets']['index.html']['sha256']=='d4e5998d95ad1476d5b315c2e3c2d08fad4448a3a690092c6c6c552de6d2e3eb'
    assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes() and set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
    assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    s=(src/'overlay'/MODULE).read_text();t=(out/'overlay'/MODULE).read_text()
    for start,end in [('const EF_LANTERNREACH_CAMERA','function ef194PointerPoint'),('function ef194StickInput','function ef194InstallStick'),('function ef630CreateMenuVisual','(function ef628GameMenu')]:
        assert region(s,start,end)==region(t,start,end),start
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['Hero panels review-only QA pending']};m['qaOnly']=True
    m['lanternreachHeroPanels']={'revision':'R01-review-only','requires':'Exact sealed SE635','baseline':prior,'candidate':m['assets'],'patch':rec(patch),'module':rec(patch.with_name('lanternreach_hero_panels.js')),'style':rec(patch.with_name('lanternreach_hero_panels.css')),'scope':'Handheld exploration four independent bubble panels, upper-left stats, lower-left equipped, upper-right skills, lower-right empty jigsaw layout preview with actual native item count. No equipment, skill progression, combat values or placement claims. Side growth/split, central game view, keyboard and touch isolation. No stage or deploy.'}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('Hero panels review candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
