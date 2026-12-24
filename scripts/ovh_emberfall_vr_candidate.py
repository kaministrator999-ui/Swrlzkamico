"""Build Phase 1 from the current verified overlay, without unrelated transforms."""
import hashlib,json,sys,subprocess
from pathlib import Path
from build_lanternreach_candidate import integrate_emberfall_play_entry,once
R=Path(__file__).resolve().parents[1]/'.deploy/engine-runtime/payload'
def rec(raw):return {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def build(dest):
    m=json.loads((R/'manifest.json').read_text())
    assert not m.get('qaOnly') and m['browserReceipt']['realStarterCard']
    for rel,meta in m['assets'].items():
        raw=(R/'overlay'/rel).read_bytes()
        assert rec(raw)==meta,rel
        if rel=='swrlz-engine-v11.552.js':
            js=raw.decode()
            if 'se181XR.emberfallEntryOwned=true;beginPlay();' not in js:
                js=integrate_emberfall_play_entry(js)
            js=once(js,'if(se181XRActiveModel()){return window.SWYRL_ENGINE_MODEL_VR?.enter?.()||false}','if(currentProject?.kind!=="emberfall-arpg"&&se181XRActiveModel()){return window.SWYRL_ENGINE_MODEL_VR?.enter?.()||false}')
            js=once(js,'s.xrRig.lookAt(p.x,p.y+.5,p.z);','s.xrRig.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(desired,new THREE.Vector3(p.x,p.y+.5,p.z),new THREE.Vector3(0,1,0)));')
            js=once(js,'if(typeof ef194!=="undefined"&&ef194.session)ef194MoveCamera(true);se181XR.controllers=','if(typeof ef194!=="undefined"&&ef194.session){camera=perspectiveCamera;ef194MoveCamera(true)}se181XR.controllers=')
            raw=js.encode()
        elif rel in ('index.html','modeler.html'):
            html=raw.decode()
            if '<style id="se513WeightStudio">' in html:html=once(html,'<style id="se513WeightStudio">','<style id="se513WeightStudioCSS">')
            # Keep the view menu above the environment dock (3902).
            if 'position:absolute;top:92px;left:8px;z-index:2600;' in html:if 'position:absolute;top:92px;left:8px;z-index:2600;' in html:html=once(html,'position:absolute;top:92px;left:8px;z-index:2600;','position:absolute;top:92px;left:8px;z-index:3903;')
            raw=html.encode()
        p=dest/'overlay'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        m['assets'][rel]=rec(raw)
    assert (dest/'overlay/index.html').read_bytes()==(dest/'overlay/modeler.html').read_bytes()
    check=dest/'syntax-check.mjs'
    check.write_bytes((dest/'overlay/swrlz-engine-v11.552.js').read_bytes())
    try:subprocess.run(['node','--check',str(check)],check=True)
    finally:check.unlink(missing_ok=True)
    m.pop('capturePlan',None)
    m['qaOnly']=True
    m['browserReceipt']={'realStarterCard':False,'errors':['Browser verification pending']}
    m['emberfallVR']={'physicalHeadsetVerified':False,'releaseMode':'candidate'}
    (dest/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    assert not dest.exists() and not dest.is_relative_to(R.resolve())
    dest.mkdir(parents=True)
    build(dest)
