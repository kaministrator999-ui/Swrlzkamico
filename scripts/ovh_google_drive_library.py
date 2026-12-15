#!/usr/bin/env python3
"""Build a Drive UI overlay on the exact current OVH payload, without changing its sealed base."""
import hashlib,json,os,re,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.deploy/engine-runtime/payload'
def rec(raw):return {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def main():
    out=Path(sys.argv[1]);assert not out.exists()
    config={'clientId':os.environ.get('DRIVE_CLIENT_ID') or '26518643361-g95829pm1d2ilad29kdhomtj1qnhgput.apps.googleusercontent.com','developerKey':os.environ.get('DRIVE_PICKER_KEY',''),'appId':os.environ.get('DRIVE_APP_ID') or '26518643361'}
    assert re.fullmatch(r'[A-Za-z0-9_-]+\.apps\.googleusercontent\.com',config['clientId'])
    assert (not config['developerKey'] or re.fullmatch(r'[A-Za-z0-9_-]{11,200}',config['developerKey'])) and config['appId'].isdigit()
    assert config['clientId'].startswith(config['appId']+'-')
    m=json.loads((BASE/'manifest.json').read_text())
    assert not m.get('qaOnly') and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors']
    for rel,meta in m['assets'].items():assert rec((BASE/'overlay'/rel).read_bytes())==meta,rel
    runtime=(ROOT/'projects/swrlz-forge-moba/runtime/project_google_drive_candidate.js').read_text()
    assert '</script' not in runtime.lower()
    module=(BASE/'overlay/swrlz-engine-v11.552.js').read_text()
    for anchor in ('SWYRL_ENGINE_MODEL_FORGE_NATIVE','SWYRL_ENGINE_MODEL_FORGE_RENDER','SWYRL_ENGINE_MY_PROJECTS_UPDATE_489','se170-pane-mine'):
        assert anchor in module or anchor in (BASE/'overlay/modeler.html').read_text(),anchor
    shutil.copytree(BASE,out)
    baseline={}
    for rel in ('index.html','modeler.html'):
        p=out/'overlay'/rel
        old=p.read_bytes();baseline[rel]=rec(old);html=old.decode()
        assert html.count('</body>')==1
        if 'id="seDriveProvider"' in html:
            assert html.count('<script id="seDriveProvider">')==1
            start=html.index('<script id="seDriveProvider">');end=html.index('</script>',start)+len('</script>')
            assert 'window.SWYRL_ENGINE_DRIVE_CONFIG' in html[start:end]
            html=html[:start]+html[end:].lstrip('\n')
        assert 'id="seDriveProvider"' not in html
        injection='<script id="seDriveProvider">\nwindow.SWYRL_ENGINE_DRIVE_CONFIG=Object.freeze('+json.dumps(config,separators=(',',':'))+');\n'+runtime+'\n</script>\n'
        new=html.replace('</body>',injection+'</body>').encode()
        p.write_bytes(new);m['assets'][rel]=rec(new)
    m['qaOnly']=True
    m['priorBrowserReceipt']=m['browserReceipt']
    m['browserReceipt']={'realStarterCard':False,'errors':['Drive overlay smoke pending']}
    m['driveLibrary']={'schema':'swrlz-drive-library-v1','baseline':baseline,'candidate':{k:m['assets'][k] for k in baseline},'visualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('DRIVE_OVERLAY_BUILT')
if __name__=='__main__':main()
