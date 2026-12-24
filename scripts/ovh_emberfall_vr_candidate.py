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
            # The sealed baseline already contains the physically verified VR entry.
            assert 'if(currentProject?.kind!=="emberfall-arpg"&&se181XRActiveModel())' in js
            js=once(js,'se191XR.framebufferScale=currentProject?.kind==="sheep-tag"?.72:.8;', 'se191XR.framebufferScale=currentProject?.kind==="emberfall-arpg"?1:currentProject?.kind==="sheep-tag"?.72:.8;')
            js=once(js,'const wanted={off:0,low:.25,medium:.5,high:1}[se380Prefs.foveation];','const wanted=currentProject?.kind==="emberfall-arpg"?.25:{off:0,low:.25,medium:.5,high:1}[se380Prefs.foveation];')
            js=once(js,'s.xrRig.add(perspectiveCamera);', '''s.xrRig.add(perspectiveCamera);
   s.xrTextureRestore=new Map();
   const maxAniso=Math.min(4,renderer.capabilities.getMaxAnisotropy());
   scene.traverse(o=>{if(!o.isMesh)return;for(const m of (Array.isArray(o.material)?o.material:[o.material])){const t=m?.map;if(t?.isTexture&&t.generateMipmaps&&t.anisotropy<maxAniso&&!s.xrTextureRestore.has(t)){s.xrTextureRestore.set(t,t.anisotropy);t.anisotropy=maxAniso;t.needsUpdate=true;}}});
  ''')
            js=once(js,'s.xrRig.remove(perspectiveCamera);','for(const [t,a] of (s.xrTextureRestore||[])){t.anisotropy=a;t.needsUpdate=true;}s.xrTextureRestore=null;s.xrRig.remove(perspectiveCamera);')
            js=once(js,'perspectiveCamera.position.set(0,0,0);\n  perspectiveCamera.quaternion.identity();','''const frame=renderer.xr.getFrame?.(),space=renderer.xr.getReferenceSpace?.();
  const pose=frame&&space?frame.getViewerPose(space):null;
  if(pose&&!s.xrRestPose){
   const q=pose.transform.orientation,v=pose.transform.position;
   s.xrRestPose={space,q:new THREE.Quaternion(q.x,q.y,q.z,q.w),p:new THREE.Vector3(v.x,v.y,v.z)};
  }
  if(pose&&s.xrRestPose?.space!==space)s.xrRestPose=null;
  if(s.xrRestPose){
   s.xrRig.quaternion.multiply(s.xrRestPose.q.clone().invert());
   s.xrRig.position.sub(s.xrRestPose.p.clone().applyQuaternion(s.xrRig.quaternion));
  }
  perspectiveCamera.position.set(0,0,0);
  perspectiveCamera.quaternion.identity();''')
            raw=js.encode()
        elif rel in ('index.html','modeler.html'):
            html=raw.decode()
            if '<style id="se513WeightStudio">' in html:html=once(html,'<style id="se513WeightStudio">','<style id="se513WeightStudioCSS">')
            # Keep the view menu above the environment dock (3902).
            if 'position:absolute;top:92px;left:8px;z-index:2600;' in html:html=once(html,'position:absolute;top:92px;left:8px;z-index:2600;','position:absolute;top:92px;left:8px;z-index:3903;')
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
