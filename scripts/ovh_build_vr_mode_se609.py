#!/usr/bin/env python3
"""Build SE609 candidate from the exact released engine; no production writes."""
import hashlib
import json
from pathlib import Path

ROOT=Path(".deploy/engine-runtime/payload")
RUNTIME="swrlz-engine-v11.552.js"
BASE="880f898c628a60248adfc2f59834d797651abbd1396b1d415b0420526cb9d08e"
SCENE="scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json"

def sha(data):return hashlib.sha256(data).hexdigest()

def integrate(s):
 def patch(a,b):
  nonlocal s
  count=s.count(a)
  if count!=1:raise AssertionError(("SE609 anchor",a[:160],count))
  s=s.replace(a,b,1)
 source=Path("scripts/ovh_vr_mode_se609.js").read_text()
 patch("/* SE607_GAME_AVATAR: native Game Engine avatar, independent of Model Atelier state. */",source+"\n/* SE607_GAME_AVATAR: native Game Engine avatar, independent of Model Atelier state. */")
 patch("function se181XRLabel(){","function se609BaseXRLabel(){")
 patch("async function se181XREnter(){",'''function se181XRLabel(){se609BaseXRLabel();if(typeof se609VR!=="undefined"&&se609VR)se609RefreshLabel()}
async function se181XREnter(intent="edit"){
 if(!se181XR.busy&&!se181XR.session){
  if(intent==="play"&&(!se607IsProject()||se181XRActiveModel())){se181XRNote("VR Play adapter is currently available for Synthia game starters. Other games retain their existing Play path.",true);return false}
  se609VR.mode=intent==="play"?"play":"edit";se609VR.calibrated=false;se609VR.latched=false;
 }
''')
 patch("function se181XRRelease(){","function se181XRRelease(){se609Reset();")
 patch("function se192Select(record){","function se192Select(record){\n if(se609IsPlay()&&se607IsProject()){if(se609ExitOnly(record))void se181XRExit();return;}")
 patch("function se181XRSelect(record){","function se181XRSelect(record){\n if(se609IsPlay()&&se607IsProject()){if(se609ExitOnly(record))void se181XRExit();return;}")
 patch("if(!se607IsProject()||!se181XR.session||!renderer.xr.isPresenting)return false;","if(!se609IsPlay()||!se607IsProject()||!se181XR.session||!renderer.xr.isPresenting)return false;")
 patch("const ref=renderer.xr.getReferenceSpace();if(!ref)return true;","let ref=renderer.xr.getReferenceSpace();if(!ref)return true;")
 patch("s.session=se181XR.session;\n }","s.session=se181XR.session;se609VR.calibrated=false;se609VR.latched=false;\n }")
 patch("const inputs=Array.from(s.session.inputSources||[]),now=performance.now()/1000;\n let sample=se607ReadFrame(frame,ref,se607WorldMatrix(),inputs,avatar.gripBasis),speed=0;",
 '''const inputs=Array.from(s.session.inputSources||[]),now=performance.now()/1000;
 se609Calibrate(frame,ref);ref=renderer.xr.getReferenceSpace();
 let sample=se607ReadFrame(frame,ref,se607WorldMatrix(),inputs,avatar.gripBasis),speed=0;
 if(avatar.inspect().mode==="embodied"&&avatar.inspect().calibrated&&sample.head){
  const delta=se609TurnDelta(se609VR,se609Stick(inputs,"right").x,dt);
  if(delta&&se609Turn(frame,ref,delta)){avatar.turnBody(delta);ref=renderer.xr.getReferenceSpace();sample=se607ReadFrame(frame,ref,se607WorldMatrix(),inputs,avatar.gripBasis)}
 }''')
 patch('const input=se192Stick(se192InputRecord("left"));const magnitude=', 'const input=se609Stick(inputs,"left");const magnitude=')
 patch('const move=f.multiplyScalar(-input.y).addScaledVector(right,input.x).multiplyScalar(2.6*dt);se192MoveBy(move.x,0,move.z);',
 '''const move=f.multiplyScalar(-input.y).addScaledVector(right,input.x).multiplyScalar(2.6*Math.max(0,Math.min(.055,dt)));
   const inverse=se607WorldMatrix().invert(),zero=new THREE.Vector3().applyMatrix4(inverse);
   move.applyMatrix4(inverse).sub(zero);se192MoveBy(move.x,move.y,move.z);''')
 patch("se192PanelsVisible(false);return true;\n}\nfunction se607DesktopFrame", "se609HideEditor();return true;\n}\nfunction se607DesktopFrame")
 patch("function tick(dt,now,speed=0){",'''function turnBody(delta){if(!Number.isFinite(delta)||!calibrated)return false;root.rotation.y+=delta;root.updateMatrixWorld(true);return true}
 function tick(dt,now,speed=0){''')
 patch("root,mesh,bones,skeleton,rig,enter,sample,tick,action,exit,dispose,setHeadVisible,gripBasis,inspect:", "root,mesh,bones,skeleton,rig,enter,sample,tick,action,exit,dispose,setHeadVisible,gripBasis,turnBody,inspect:")
 patch("hand.quaternion.copy(lower.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(desired));","se609ApplyWrist(lower,hand,desired);")
 patch("let authority=null,calibrated=false,walkTime=0,lastClip=\"idle\",lastHead=null,headVisible=true;", "let authority=null,calibrated=false,walkTime=0,lastClip=\"idle\",lastHead=null,headVisible=true;const reachDiagnostics={};")
 patch('for(const side of ["pos","neg"])if(tracking?.arms?.[side])se607Core().solveArm(bones,side,tracking.arms[side]);',
 '''for(const side of ["pos","neg"]){
  if(tracking?.arms?.[side])reachDiagnostics[side]=se607Core().solveArm(bones,side,tracking.arms[side]);
  else delete reachDiagnostics[side];
 }''')
 patch("calibrated,headVisible,trackedHead:", "calibrated,headVisible,bodyYaw:root.rotation.y,reach:structuredClone(reachDiagnostics),trackedHead:")
 patch('const primary=["projectBtn","playBtn","stopBtn","se181EnterVR"];','const primary=["projectBtn","playBtn","stopBtn","se181EnterVR","se609PlayVR"];')
 patch('function se198Editor(){return!!se181XR.session','function se198Editor(){return!se609IsPlay()&&!!se181XR.session')
 patch('se192Select=function(record){const hit=se210PanelHit(record);','se192Select=function(record){if(se609IsPlay()&&se607IsProject()){if(se609ExitOnly(record))void se181XRExit();return}const hit=se210PanelHit(record);')
 patch('const onSelect=()=>{if(se181XR.session&&renderer.xr.isPresenting)se192Select(record)};','const onSelect=()=>{if(se181XR.session&&renderer.xr.isPresenting){if(se609IsPlay()&&se607IsProject()){if(se609ExitOnly(record))void se181XRExit();return}se192Select(record)}};')
 patch('for(const r of se181XR.controllers)if(r.ray)r.ray.visible=!se308Active;','for(const r of se181XR.controllers)if(r.ray)r.ray.visible=!se308Active&&!se609IsPlay();')
 patch('if(!navigator.xr||typeof navigator.xr.requestSession!=="function"){se181XRNote("Open in Meta Quest Browser with an XR-capable headset.",true);return false}', 'if(!navigator.xr||typeof navigator.xr.requestSession!=="function"){se609Reset();se181XRNote("Open in Meta Quest Browser with an XR-capable headset.",true);return false}')
 return s

def main():
 m=json.loads((ROOT/"manifest.json").read_text());raw=(ROOT/"overlay"/RUNTIME).read_bytes()
 assert m["qaOnly"] is False and sha(raw)==BASE==m["assets"][RUNTIME]["sha256"]
 assert len(raw)==m["assets"][RUNTIME]["bytes"]
 assert m["requiredStarterAssets"][SCENE]["sha256"]=="7ab6e4cc63cc54c284ea6df1e59ee6f60ee1a65103be5bd8f53836496f885e74"
 clean=integrate(raw.decode("utf8")).encode("utf8")
 out=Path("vr-evidence");out.mkdir(exist_ok=True)
 (out/"clean-runtime.js").write_bytes(clean)
 fixture=Path("scripts/ovh_vr_mode_fixture_se609.js")
 if fixture.is_file():
  anchor="window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze("
  s=clean.decode();assert s.count(anchor)==1
  prior=Path("scripts/ovh_synthia_arena_fixture_se608.js").read_text()
  point='a.exit();req(a.inspect().mode==="standard"&&a.inspect().headVisible,"exit did not restore standard state");'
  assert prior.count(point)==1
  prior=prior.replace(point,point+"\n  const vr609=se609Fixture(a);",1)
  point='orbit.target.set(0,.9,-2);camera.position.set(10,8,13);orbit.update();'
  assert prior.count(point)==1
  prior=prior.replace(point,'se609VisualPose(restored);',1)
  point="result={ok:true,nativeProjectLoaded:"
  assert prior.count(point)==1
  prior=prior.replace(point,"result={ok:true,vr609,nativeProjectLoaded:",1)
  # On software Chromium, avoid competing with the async native starter import.
  point='renderer.setPixelRatio(Math.min(originalRatio,960/Math.max(size.x,size.y)));'
  assert prior.count(point)==1
  prior=prior.replace(point, 'const originalCap=performancePrefs.maxFps;performancePrefs.maxFps=8;renderer.setPixelRatio(Math.min(originalRatio,640/Math.max(size.x,size.y)));',1)
  point='renderer.setPixelRatio(originalRatio);'
  assert prior.count(point)==1
  prior=prior.replace(point,'performancePrefs.maxFps=originalCap;renderer.setPixelRatio(originalRatio);',1)
  point='while(performance.now()-start<12000){const v=fn();if(v)return v;await wait(60)}throw Error(label+" timed out")'
  assert prior.count(point)==1
  prior=prior.replace(point,'for(;;){const v=fn();if(v)return v;if(performance.now()-start>=16000)throw Error(label+" timed out; "+JSON.stringify({game:window.SWYRL_ENGINE_SYNTHIA_GAME?.inspect(),arena:se608IsArena(),actors:actors.length,hub:document.getElementById("projectHub")?.classList.contains("show")}));await wait(60)}',1)
  # Preload the exact immutable starter document and reuse its decoded texture only
  # in the isolated fixture. Native card launch and serialization still execute.
  point='const api=window.SWYRL_ENGINE_UV_NUMBERING,original=api.inspect.bind(api);'
  assert prior.count(point)==1
  prior=prior.replace(point,point+'\n const qaLoad=se607LoadDocument;let qaDoc;se607LoadDocument=()=>qaDoc||(qaDoc=qaLoad().catch(e=>{qaDoc=null;throw e}));void se607LoadDocument().catch(()=>{});THREE.Cache.enabled=true;',1)
  point='await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));\n  ready=true;'
  assert prior.count(point)==1
  prior=prior.replace(point,'ready=true; // Native rendered-frame checks and receipt append already completed.',1)
  # The server always captures a failure screenshot. Put exact failure stage on it.
  point='result={ok:false,error:String(e)};console.error(e);'
  assert prior.count(point)==1
  prior=prior.replace(point,'result={ok:false,error:String(e)};se609FailureBanner(e);console.error(e);',1)
  (out/"fixture-runtime.js").write_text(s.replace(anchor,fixture.read_text()+"\n"+prior+"\n"+anchor,1))
 (out/"build.json").write_text(json.dumps({"baseline":BASE,"candidate":sha(clean),"bytes":len(clean),"scene":m["requiredStarterAssets"][SCENE],"productionChanged":False,"physicalHeadsetVerified":False},indent=2)+"\n")
 print("SE609_VR_SOURCE_BUILD",sha(clean))

if __name__=="__main__":main()
