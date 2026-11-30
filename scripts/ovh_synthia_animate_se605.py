#!/usr/bin/env python3
"""SE605: natural opposing arm swing; separate transient controller arm pose layer."""
import copy,hashlib,json,os
from pathlib import Path
R=Path('.deploy/engine-uv/payload');T=Path('.deploy/engine-runtime/payload')
S='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json'
P='assets/models/clean-topology-humanoid-v11-554-uv-test.png'
G='assets/models/clean-topology-humanoid-v11-554-uv-guide-2048.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def main():
 mp=T/'manifest.json';rt=json.loads(mp.read_text());up=R/'manifest.json';u=json.loads(up.read_text())
 assert not rt['qaOnly'] and rt['assets']['swrlz-engine-v11.552.js']['sha256']=='355da88ca50077440887bdb2deac08f936f36f4c7700459a0175deb1e5053589'
 assert rt['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='bacfd269bb83f38cc47505c19b4ef70dd21dc9c6294c86c0006dbbe6c60327e1'
 assert sha(old[P])=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 scene=json.loads(old[S]);prior=json.loads(old[S]);r=scene['project']['modelAtelier']['rigging'];assert len(r['bones'])==44
 # Two explicit full-body one-shots. Death is a shutdown pose, not a physics ragdoll.
 import math
 def pose(clip,k=0):return copy.deepcopy(r['clips'][clip]['timeline'][k]['pose'])
 dance=[]
 for i in range(9):
  t=i/8;v=pose('guard');wave=math.sin(t*2*math.pi);raise_arm=math.sin(math.pi*t)**2
  v['head']=[-.04,.24*wave,.08*wave];v['chest']=[.02,.10*wave,0]
  for side,sg in [('pos',1),('neg',-1)]:
   v['upper_arm_'+side]=[-.12,-sg*.20,-sg*(.76-.26*raise_arm*(1+sg*.4*wave))]
   v['forearm_'+side]=[0,-sg*(.55+.20*raise_arm),0]
  dance.append(dict(time=round(t*1.6,6),pose=v))
 shutdown=[]
 for i in range(7):
  t=i/6;v=pose('guard');v['head']=[.38*t,0,.12*t];v['spine']=[.06+.15*t,0,0]
  for side,sg in [('pos',1),('neg',-1)]:
   v['upper_arm_'+side]=[0,0,-sg*(.76+.62*t)];v['forearm_'+side]=[0,-sg*(.65-.48*t),0]
  shutdown.append(dict(time=round(t*1.8,6),pose=v))
 r['clips']['dance']=dict(label='Synthia · Dance emote',duration=1.6,loop=False,timeline=dance)
 r['clips']['death']=dict(label='Synthia · Shutdown / death',duration=1.8,loop=False,timeline=shutdown)
 check=copy.deepcopy(scene)
 for key in ('dance','death'):del check['project']['modelAtelier']['rigging']['clips'][key]
 assert check==prior
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode();(R/'overlay'/S).write_bytes(new)
 u['assets']={k:dict(baselineGitBlobSha1=blob(old[k]),sha256=sha(new if k==S else old[k]),bytes=len(new if k==S else old[k])) for k in old};u.pop('unchangedAssets',None)
 u.update(candidate='se605-synthia-avatar-authority',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 path=T/'overlay/swrlz-engine-v11.552.js';data=path.read_bytes();assert sha(data)==rt['assets']['swrlz-engine-v11.552.js']['sha256'];s=data.decode()
 def patch(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b,1)
 patch('function se220RigPose(pose){if(!se220Bones||!se220RigAvailable())return;','function se220RigPose(pose){if(!se220Bones||!se220RigAvailable())return;pose=se605ResolvePose(pose);')
 patch('}se604ApplyOverlay(pose);se220Skeleton','}if(!se605ApplyAuthority())se604ApplyOverlay(pose);se220Skeleton')
 patch('se220RigJointUI();se220RigTimeLabel();se604RefreshControl()}','se220RigJointUI();se220RigTimeLabel();se604RefreshControl();se605RefreshControl()}')
 patch('function se220RigClose(){se604State=null;','function se220RigClose(){se605Close();se604State=null;')
 patch('se220RigFrame();se222SheepPreviewFrame();','se220RigFrame();se605Tick();se222SheepPreviewFrame();')
 patch('function se604SetTargets(targets,mode="controller"){','function se604SetTargets(targets,mode="controller"){if(se605Active())return false;')
 patch(':"17 hierarchical bones \\xB7 four-influence mesh skinning. Save Project or JSON to keep poses and clip."',' :String(se220Rig()?.bones?.length||0)+" hierarchical bones · four-influence mesh skinning. Save Project or JSON to keep poses and clip."')
 inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 assert s.count(inner)==s.count(marker)==1
 s=s.replace(inner,Path('scripts/ovh_avatar_authority_se605.js').read_text()+'\\n'+inner,1)
 clean=s.encode();out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se605.js').read_text()+'\n'+inner,1)
 s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se605.js').read_text()+'\n'+marker,1)
 path.write_text(s);rt['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);rt['requiredStarterAssets']=u['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native VR authority review']};rt['sourceCommit']=os.environ['GITHUB_SHA'];rt['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(rt,indent=2)+'\n')
 (out/'SYNTHIA-SE605.swyrl.json').write_bytes(new);(out/'animation-build.json').write_text(json.dumps(dict(scene=sha(new),clean=rt['cleanGeometryRuntime'],fixture=rt['assets']['swrlz-engine-v11.552.js'],unchangedRigWeights=True,fullBodyClips=['dance','death']),indent=2))
 print('SE605_AUTHORITY_BUILD',sha(new),sha(clean))
if __name__=='__main__':main()
