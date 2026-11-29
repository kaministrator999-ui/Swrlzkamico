#!/usr/bin/env python3
"""Extend exact SE601 rig with native clip library; improve shared animation playback UI."""
import hashlib,json,os,copy,subprocess
from pathlib import Path
from synthia_animation_clips_se602 import clips
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 mp=T/'manifest.json';m=json.loads(mp.read_text());up=R/'manifest.json';u=json.loads(up.read_text())
 assert m['qaOnly'] and m['assets']['swrlz-engine-v11.552.js']['sha256']=='4d4bc02f5b7201de7f76e6019eaf33b3497de895dd5353fc7d0a97c25ee42a76'
 assert m['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
 assert u['browserRun']==46316802091
 old=(R/'overlay'/S).read_bytes();assert sha(old)=='41049f4ff7a1e406cdf0a1093b6aacf4ea350754bcf218d553a9d73460ee4857'
 assert sha((R/'overlay'/P).read_bytes())=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 scene=json.loads(old);rig=scene['project']['modelAtelier']['rigging'];assert set(rig['clips'])=={'inspection'} and len(rig['bones'])==40
 rig['clips'].update(clips());check=copy.deepcopy(scene)
 for k in clips():del check['project']['modelAtelier']['rigging']['clips'][k]
 assert check==json.loads(old)
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode();(R/'overlay'/S).write_bytes(new)
 u['assets'][S].update(sha256=sha(new),bytes=len(new));u.update(candidate='se602-synthia-native-animation',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 clean=Path('rig-source/clean-runtime.js').read_bytes();assert sha(clean)=='a005cf0dc925d2e863f626968ac6994128ed2b54cbde753c0a761289f7bf64d1'
 s=clean.decode()
 changes=[
 ('select2.setAttribute("aria-label","Cloth animation clip")','select2.setAttribute("aria-label","Animation clip")'),
 ('hint.textContent="Weighted cloth rig: face, brows, speaking mouth, brim and flexible tip. Keyframes are editable using the controls below."','hint.textContent="Select an animation clip, scrub its timeline, or edit skeletal keyframes below."'),
 ('"11 hierarchical cloth bones \\xB7 computed four-influence skinning \\xB7 source mesh and UVs untouched."','String(se220Rig().bones.length)+" hierarchical bones · four-influence skinning · source mesh and UVs untouched."'),
 ('status2("Playing native weighted hand rig \\xB7 pose keyframes interpolate in the viewport.")','status2("Playing native weighted rig · pose keyframes interpolate in the viewport.")'),
 ('se220R("Stop").addEventListener("click",()=>{se220Playing=false;se220RigPose(se220Rig()?.pose);status2("Playback stopped. Joint sliders remain editable.")})','se220R("Stop").addEventListener("click",()=>{const r=se220Rig();if(se220Playing&&r)r.pose=se220RigInterpolate(r,se220Time);se220Playing=false;se220RigPose(r?.pose);se220RigJointUI();status2("Playback paused at current pose. Joint sliders remain editable.")})'),
 ('if(elapsed>=r.duration&&!r.loop){se220Playing=false;se220Time=r.duration}','if(elapsed>=r.duration&&!r.loop){se220Playing=false;se220Time=r.duration;r.pose=se220RigInterpolate(r,se220Time);se220RigJointUI()}')]
 for a,b in changes:
  assert s.count(a)==1,a;s=s.replace(a,b,1)
 clean=s.encode()
 out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 assert s.count(inner)==s.count(marker)==1
 s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se602.js').read_text()+'\n'+inner,1)
 s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se602.js').read_text()+'\n'+marker,1)
 path=T/'overlay/swrlz-engine-v11.552.js';path.write_text(s)
 m['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));m['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);m['requiredStarterAssets']=u['assets'];m['qaOnly']=True;m['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native animation review']};m['sourceCommit']=os.environ['GITHUB_SHA'];m['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(m,indent=2)+'\n')
 (out/'SYNTHIA-SE602.swyrl.json').write_bytes(new)
 (out/'animation-build.json').write_text(json.dumps(dict(scene=sha(new),clean=m['cleanGeometryRuntime'],fixture=m['assets']['swrlz-engine-v11.552.js'],clips={k:dict(duration=v['duration'],keys=len(v['timeline']),loop=v['loop']) for k,v in rig['clips'].items()}),indent=2))
 print('SE602_ANIMATION_BUILD',sha(new),sha(clean))
if __name__=='__main__':main()
