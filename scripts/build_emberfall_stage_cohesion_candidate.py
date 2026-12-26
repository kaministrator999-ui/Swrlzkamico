"""Build an exact visual-only SE635 menu environment candidate from sealed SE633."""
import argparse,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];JS='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',JS,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
 b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def bounds(s,a,b):
 i=s.index(a);j=s.index(b,i+len(a));return i,j
def outside(s,a,b):
 i,j=bounds(s,a,b);return s[:i],s[j:]
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.source.resolve();out=a.output.resolve();assert src!=out and not out.exists()
 m=json.loads((src/'manifest.json').read_text());prior=dict(m['assets'])
 assert not m.get('qaOnly') and m['lanternreachLandscapePlay']['revision']=='SE633' and 'emberfallStageCohesion' not in m
 assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'] and set(prior)==FIXED and all(rec(src/'overlay'/k)==v for k,v in prior.items())
 assert prior[JS]['sha256']=='69c3b7557d0252090cf08ae8c041c3ffbeed632b2616d90582095c3f3493d811' and prior['modeler.html']['sha256']=='591262523d03e943bafef56b70e06bd0b11bec3bacc834d8b5b59d0e5d830d90'
 out.mkdir();patch=Path(__file__).with_name('patch_emberfall_stage_cohesion.py');subprocess.run(['python',str(patch),str(src/'overlay'),str(out/'overlay')],check=True)
 m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
 assert m['assets'][JS]['sha256']=='6bb66bb2ef87638ca3c62b7484fd0a728e9999429a61176db5462e78d2581e18' and m['assets']['modeler.html']['sha256']=='e0eaac4fcb5cde2fb926ee615d0e255525558ad8aa19eb88f657f72c3955675b'
 assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes() and set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
 assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
 s=(src/'overlay'/JS).read_text();t=(out/'overlay'/JS).read_text()
 assert outside(s,'function ef630CreateMenuVisual','function ef628')==outside(t,'function ef630CreateMenuVisual','function ef628')
 h=(src/'overlay/modeler.html').read_text();k=(out/'overlay/modeler.html').read_text()
 assert outside(h,'},loadMenuStage:','},loadMenuHeroIntro:')==outside(k,'},loadMenuStage:','},loadMenuHeroIntro:')
 # Original camera and animation path, hero cache/loader, all menu controls and
 # gameplay remain byte-identical outside the precise stage/lighting change.
 i,j=bounds(s,'function ef630CreateMenuVisual','function ef628');u,v=bounds(t,'function ef630CreateMenuVisual','function ef628');ss=s[i:j];tt=t[u:v]
 for a,b in [('function resize()','function sky('),('function installScene(which)','function draw(')]:
  i,j=bounds(ss,a,b);u,v=bounds(tt,a,b);assert ss[i:j]==tt[u:v],a
 assert ss[ss.index('function select(key,description'):]==tt[tt.index('function select(key,description'):]
 m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['SE635 stage cohesion QA pending']};m['qaOnly']=True
 m['emberfallStageCohesion']={'revision':'SE635','requires':'Exact sealed SE633','baseline':prior,'candidate':m['assets'],'patch':rec(patch),'scope':'Private native R02 Hollow Sun weathered sanctuary and R03 lived-in Lanternreach square; prior exact stage pins retained on missing preferred assets only. Original portal, hero, menu controls, camera, gameplay and HUD unchanged; no B13/B14 or civic. Original owner asset bytes and private IDs excluded.','userVisualApproval':False}
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('SE635 exact stage cohesion candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
