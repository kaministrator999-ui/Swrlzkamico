"""Build the menu from the exact staged engine. Never deploy or overwrite source."""
import argparse,hashlib,json,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODULE='swrlz-engine-v11.552.js'
FIXED={'modeler.html','index.html',MODULE,'assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'}
def rec(p):
    b=p.read_bytes();return {'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,default=ROOT/'.deploy/engine-runtime/payload');parser.add_argument('--output',type=Path,required=True);parser.add_argument('--with-sky',action='store_true');a=parser.parse_args();src=a.source.resolve();out=a.output.resolve()
    assert src!=out and not out.exists()
    m=json.loads((src/'manifest.json').read_text())
    assert m['lanternreachRoofs']['revision']=='SE626' and not m.get('qaOnly') and 'emberfallMainMenu' not in m
    assert m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
    assert set(m['assets'])==FIXED and all(rec(src/'overlay'/k)==v for k,v in m['assets'].items())
    prior=dict(m['assets'])
    if 'lanternreachCivic' in m:
        assert m['lanternreachCivic']['revision']=='SE627' and m['lanternreachCivic']['candidate']==prior
        requirement='SE627'
    else:
        assert m['assets']['modeler.html']['sha256']=='9d3a24607ef69a5bfc9fb2e718af0bfa7c6991e8e1daedda9a1be351072c384a'
        assert m['assets'][MODULE]['sha256']=='399b6113ef14e2830f4e1098a331ed17e1a7654418494f67bcc5d039959af91b'
        requirement='SE626'
    out.mkdir()
    subprocess.run(['python',str(Path(__file__).with_name('patch_emberfall_main_menu.py')),str(src/'overlay'),str(out/'overlay')],check=True)
    if a.with_sky:
        assert 'lanternreachSkybox' not in m
        sky=Path(__file__).with_name('patch_lanternreach_skybox.py')
        sky_source=Path(__file__).with_name('lanternreach_skybox.js')
        tmp=out/'with-sky'
        subprocess.run(['python',str(sky),str(out/'overlay'),str(tmp)],check=True)
        shutil.rmtree(out/'overlay');tmp.rename(out/'overlay')
        m['lanternreachSkybox']={'revision':'SE628','scope':'Original low-cost session-owned procedural dusk panorama only, no authored world asset change.','patch':rec(sky),'source':rec(sky_source),'visualApproval':False}
    m['assets']={k:rec(out/'overlay'/k) for k in FIXED}
    assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
    assert set(p.relative_to(out/'overlay').as_posix() for p in (out/'overlay').rglob('*') if p.is_file())==FIXED
    assert all(m['assets'][k]==prior[k] for k in FIXED if k.endswith('.mjs'))
    m['priorBrowserReceipt']=m['browserReceipt'];m['browserReceipt']={'realStarterCard':False,'errors':['Menu candidate QA pending']}
    m['qaOnly']=True
    m['emberfallMainMenu']={'revision':'SE628','requires':requirement+' exact previously staged overlay','baseline':prior,'candidate':m['assets'],'scope':'Separate game-facing main menu, local named Nyx/Aeloria profiles, direct native solo B11 or B09 play. All editor templates, saved native references, and prior release overlays retained. No progress persistence or new combat.','userVisualApproval':False}
    if a.with_sky:m['lanternreachSkybox']['candidateRuntime']=m['assets'][MODULE]
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('SE628 menu candidate',json.dumps(m['assets']))
if __name__=='__main__':main()
