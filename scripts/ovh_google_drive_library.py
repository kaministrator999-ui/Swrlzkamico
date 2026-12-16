#!/usr/bin/env python3
"""Build a Drive UI overlay on the exact current OVH payload, without changing its sealed base."""
import hashlib,json,os,re,shutil,sys
from pathlib import Path
from ovh_model_lab_chrome import patch_module, patch_html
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
    # The v11.552 source is sealed. Apply this narrowly scoped native UI overlay to the exact delivered module.
    rel='swrlz-engine-v11.552.js'
    p=out/'overlay'/rel
    old_module=p.read_bytes();baseline[rel]=rec(old_module)
    original="  <div class=\"atelier-rig-actions\">\n   <button type=\"button\" id=\"modelAtelierRigKey\">Save key</button>\n   <button type=\"button\" id=\"modelAtelierRigDeleteKey\">Delete key</button>\n   <button type=\"button\" id=\"modelAtelierRigPlay\">▶ Play</button>\n   <button type=\"button\" id=\"modelAtelierRigStop\">■ Stop</button>\n  </div>\n  <button type=\"button\" id=\"modelAtelierRigUndo\" class=\"atelier-rig-undo\">Undo pose edit</button>"
    revised="  <div class=\"atelier-rig-actions\" data-se-drive-rig-playback=\"1\" style=\"display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px\">\n   <button type=\"button\" id=\"modelAtelierRigPlay\" style=\"min-height:44px\">▶ Play</button>\n   <button type=\"button\" id=\"modelAtelierRigStop\" style=\"min-height:44px\">■ Stop</button>\n  </div>\n  <div class=\"atelier-rig-actions\" data-se-drive-rig-edit=\"1\" style=\"display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:14px\">\n   <button type=\"button\" id=\"modelAtelierRigKey\" style=\"min-height:44px\">Save key</button>\n   <button type=\"button\" id=\"modelAtelierRigUndo\" class=\"atelier-rig-undo\" style=\"min-height:44px;margin:0\">Undo pose edit</button>\n  </div>\n  <div class=\"atelier-rig-actions\" data-se-drive-rig-delete=\"1\" style=\"display:grid;grid-template-columns:1fr;margin-top:12px;padding-top:10px;border-top:1px solid #596074\">\n   <button type=\"button\" id=\"modelAtelierRigDeleteKey\" style=\"min-height:44px;border-color:#a16c73;color:#ffc1bb\">Delete key</button>\n  </div>"
    source=old_module.decode()
    if revised not in source:
        assert source.count(original)==1,'native animation controls anchor changed'
        source=source.replace(original,revised,1)
    assert source.count(revised)==1
    pose=(ROOT/'projects/swrlz-forge-moba/runtime/model_pose_lab_v1.js').read_text()
    # Scope: native ModelAtelier closure, not a second renderer or a separate launcher.
    if '/* POSE_LAB_V1_END */' in source:
        start=source.index('/* Pose Lab v1 — inside native ModelAtelier closure.')
        end=source.index('/* POSE_LAB_V1_END */',start)+len('/* POSE_LAB_V1_END */')
        source=source[:start]+source[end:].lstrip('\n')
    anchor='function se220RigClose(){'
    assert source.count(anchor)==1
    source=source.replace(anchor,pose+'\n'+anchor,1)
    for old,new in [
        ('const active=se220RigAvailable();panelRig.hidden=!active;','const active=se220RigAvailable();sePoseLabSync(active);panelRig.hidden=!active;'),
        ('function se220RigClose(){se220Playing=false;','function se220RigClose(){if(sePoseLab)sePoseLab.close();se220Playing=false;'),
        ('["Show skeleton","#modelAtelierRigShowBones","◎"],["Open pose"','["Show skeleton","#modelAtelierRigShowBones","◎"],["Pose Lab","#sePoseLabOpen","◇"],["Open pose"'),
        ('["Stop clip","#modelAtelierRigStop","■"],["Loop"','["Stop clip","#modelAtelierRigStop","■"],["Pose Lab","#sePoseLabOpen","◇"],["Loop"'),
        ('animate:[["Save key","#modelAtelierRigKey","＋"],["Delete key","#modelAtelierRigDeleteKey","−"],["Play clip"','animate:[["Delete key","#modelAtelierRigDeleteKey","−"],["Save key","#modelAtelierRigKey","＋"],["Play clip"')
    ]:
        # The lab chrome prepends a controls action to the previously sealed animation order.
        if old.startswith('animate:') and 'animate:[["Lab controls","#seLabControls","⚙"],["Delete key"' in source:
            continue
        if new not in source:
            assert source.count(old)==1,old
            source=source.replace(old,new,1)
    source=patch_module(source)
    new_module=source.encode()
    p.write_bytes(new_module);m['assets'][rel]=rec(new_module)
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
        html=patch_html(html)
        new=html.replace('</body>',injection+'</body>').encode()
        p.write_bytes(new);m['assets'][rel]=rec(new)
    m['qaOnly']=True
    m['priorBrowserReceipt']=m['browserReceipt']
    m['browserReceipt']={'realStarterCard':False,'errors':['Drive overlay smoke pending']}
    m['driveLibrary']={'schema':'swrlz-drive-library-v1','baseline':baseline,'candidate':{k:m['assets'][k] for k in baseline},'visualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('DRIVE_OVERLAY_BUILT')
if __name__=='__main__':main()
