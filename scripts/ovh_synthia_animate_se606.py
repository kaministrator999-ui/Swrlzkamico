#!/usr/bin/env python3
"""Build exact SE605 successor with localized model repair and native authority test."""
import hashlib,json,os,copy
from pathlib import Path
from synthia_thumb_thigh_se606 import refine
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 mp=T/'manifest.json';m=json.loads(mp.read_text());up=R/'manifest.json';u=json.loads(up.read_text())
 assert m['qaOnly'] and m['browserRun']==46336881121
 assert m['assets']['swrlz-engine-v11.552.js']['sha256']=='e6f8db3b36336bc1559ca4ebb471a38124ed5133209bf82a12d53a099a9c2845'
 assert m['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
 old=(R/'overlay'/S).read_bytes();assert sha(old)=='7ef96b93f7be51ada78e48b2f67cccc5db0355e6aaacf133ef5ac30bd35b161e'
 assert sha((R/'overlay'/P).read_bytes())=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 assert sha((R/'overlay'/G).read_bytes())=='d50958f0f5450ab06bb194d1fd9bc84fdbfce99904cf13d1c98942e23b549549'
 source=Path('authority-source')
 assert (source/'SYNTHIA-SE605.swyrl.json').read_bytes()==old
 scene=json.loads(old);report=refine(scene);prior=json.loads(old);a=scene['project']['modelAtelier'];b=prior['project']['modelAtelier']
 assert a['parts'][0]['uvPaintPNG']==b['parts'][0]['uvPaintPNG']
 for k in ('uvs','indices'):assert a['parts'][0]['topologyMesh'][k]==b['parts'][0]['topologyMesh'][k]
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode();(R/'overlay'/S).write_bytes(new)
 u['assets'][S].update(sha256=sha(new),bytes=len(new));u.update(candidate='se606-synthia-thumb-thigh-authority',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 clean=(source/'clean-runtime.js').read_bytes();assert sha(clean)=='bedc4de7ea938d5aa22f636c3e8c1f1312ddec1af3024c81aa34aa3e91dd54d4'
 s=clean.decode()
 def patch(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b,1)
 patch('if(p&&dist){p.rotation.set(0,0,-sign*.55*t.grip);dist.rotation.set(0,0,-sign*.48*t.grip)}','if(p&&dist){if(name==="thumb"){p.rotation.set(0,sign*.36*t.grip,sign*.36*t.grip);dist.rotation.set(0,sign*.31*t.grip,sign*.31*t.grip)}else{p.rotation.set(0,0,-sign*.55*t.grip);dist.rotation.set(0,0,-sign*.48*t.grip)}}')
 patch('<small>17 hierarchical bones \\xB7 four-influence mesh skinning. Save Project or JSON to keep poses and clip.</small>','<small id="se606RigSummary">Skeletal rig</small>')
 patch('se220RigJointUI();se220RigTimeLabel();se604RefreshControl();se605RefreshControl()}','se220RigJointUI();se220RigTimeLabel();se604RefreshControl();se605RefreshControl();const summary=document.getElementById("se606RigSummary");if(summary)summary.textContent=rig.bones.length+" hierarchical bones · four-influence skinning. Save Project or JSON to keep poses and clips."}')
 # Avoid a second full pose solve on every embodied animation frame. The native frame
 # already calls the authority layer when a clip is playing. The authority timer
 # still handles transitions, stale tracking and standalone emote/death playback.
 patch('s.authority.tick(now-s.last,now);s.last=now;\n se220RigPose(s.base);atelierHDDirty=true;','s.authority.tick(now-s.last,now);s.last=now;\n const current=s.authority.inspect().mode;if(!se220Playing||current!==old||current==="emote"||current==="death"){se220RigPose(s.base);atelierHDDirty=true;}')
 # Explicitly stop authored locomotion playback on entering a one-shot; restore
 # the base pose on return without saving the transient overrides.
 patch('if(result){se220RigPose(s.base);atelierHDDirty=true;se605RefreshControl()}','if(result){if(action==="emote"||action==="death")se220Playing=false;se220RigPose(s.base);atelierHDDirty=true;se605RefreshControl()}')
 clean=s.encode();out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 assert s.count(inner)==s.count(marker)==1
 s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se606.js').read_text()+'\n'+inner,1)
 s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se606.js').read_text()+'\n'+marker,1)
 path=T/'overlay/swrlz-engine-v11.552.js';path.write_text(s)
 m['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));m['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);m['requiredStarterAssets']=u['assets'];m['qaOnly']=True;m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native thumb, thigh and authority review']};m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(m,indent=2)+'\n')
 (out/'SYNTHIA-SE606.swyrl.json').write_bytes(new);(out/'animation-build.json').write_text(json.dumps(dict(report=report,scene=sha(new),clean=m['cleanGeometryRuntime'],fixture=m['assets']['swrlz-engine-v11.552.js']),indent=2))
 print('SE606_THUMB_THIGH_BUILD',json.dumps(report))
if __name__=='__main__':main()
