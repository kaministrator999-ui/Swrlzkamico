#!/usr/bin/env python3
"""SE604: natural opposing arm swing; separate transient controller arm pose layer."""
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
 assert not rt['qaOnly'] and rt['assets']['swrlz-engine-v11.552.js']['sha256']=='6482a400328fa5eb7a9a821ce0ae7bcf1ccb6ffb0aae1525a0ff76c5f2426732'
 assert rt['assets']['modeler.html']['sha256']=='a43ff209b9ec34eb60a7f7c109d1d876d60fbf6e70de7ed122fdae177677ab76'
 old={k:(R/'overlay'/k).read_bytes() for k in (S,P,G)}
 assert sha(old[S])=='3d0b201d4719e6f9a33d00be6e5765c363ff3d614419dc1bba06ebd741abffa7'
 assert sha(old[P])=='10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8'
 scene=json.loads(old[S]);prior=json.loads(old[S]);r=scene['project']['modelAtelier']['rigging'];assert len(r['bones'])==44
 for key in ('idle','walk','run'):
  for fr in r['clips'][key]['timeline']:
   for side,sg in [('pos',1),('neg',-1)]:
    v=fr['pose']['upper_arm_'+side];v[2]=-sg*(1.42 if key!='run' else 1.34);v[0]*=-1
    fr['pose']['forearm_'+side]=[0,-sg*{'idle':.12,'walk':.20,'run':.72}[key],0]
 check=copy.deepcopy(scene)
 for key in ('idle','walk','run'):check['project']['modelAtelier']['rigging']['clips'][key]=prior['project']['modelAtelier']['rigging']['clips'][key]
 assert check==prior
 new=(json.dumps(scene,ensure_ascii=False,separators=(',',':'))+'\n').encode();(R/'overlay'/S).write_bytes(new)
 u['assets']={k:dict(baselineGitBlobSha1=blob(old[k]),sha256=sha(new if k==S else old[k]),bytes=len(new if k==S else old[k])) for k in old};u.pop('unchangedAssets',None)
 u.update(candidate='se604-synthia-locomotion-and-arm-ik',candidateCommit=os.environ['GITHUB_SHA'],browserRun=int(os.environ['GITHUB_RUN_ID']));up.write_text(json.dumps(u,indent=2)+'\n')
 path=T/'overlay/swrlz-engine-v11.552.js';data=path.read_bytes();assert sha(data)==rt['assets']['swrlz-engine-v11.552.js']['sha256'];s=data.decode()
 anchor='}se220Skeleton?.bones[0]?.updateMatrixWorld(true);se220Skeleton?.update()}function se220RigRemember'
 assert s.count(anchor)==1
 s=s.replace(anchor,'}se604ApplyOverlay(pose);se220Skeleton?.bones[0]?.updateMatrixWorld(true);se220Skeleton?.update()}function se220RigRemember',1)
 anchor='se220RigJointUI();se220RigTimeLabel()}function se220RigTimeLabel'
 assert s.count(anchor)==1
 s=s.replace(anchor,'const armZ=se220R("Z");if(armZ){const wide=rig.targetPartId==="clean-topology-humanoid-base";armZ.min=wide?"-1.6":"-1.4";armZ.max=wide?"1.6":"1.4"}se220RigJointUI();se220RigTimeLabel();se604RefreshControl()}function se220RigTimeLabel',1)
 anchor='function se220RigClose(){se220Playing=false;';assert s.count(anchor)==1
 s=s.replace(anchor,'function se220RigClose(){se604State=null;se220Playing=false;',1)
 inner='function atelierViewRebuild(){';marker='window.SWYRL_ENGINE_UV_VISUAL_REVIEW=Object.freeze('
 assert s.count(inner)==s.count(marker)==1
 s=s.replace(inner,Path('scripts/ovh_synthia_arm_ik_se604.js').read_text()+'\n'+inner,1)
 clean=s.encode();out=Path('geometry-evidence');out.mkdir(exist_ok=True);(out/'clean-runtime.js').write_bytes(clean)
 s=s.replace(inner,Path('scripts/ovh_synthia_animation_fixture_inner_se604.js').read_text()+'\n'+inner,1)
 s=s.replace(marker,Path('scripts/ovh_synthia_animation_fixture_se604.js').read_text()+'\n'+marker,1)
 path.write_text(s);rt['cleanGeometryRuntime']=dict(sha256=sha(clean),bytes=len(clean));rt['assets']['swrlz-engine-v11.552.js']=dict(sha256=sha(path.read_bytes()),bytes=path.stat().st_size);rt['requiredStarterAssets']=u['assets'];rt['qaOnly']=True;rt['browserReceipt']={'realStarterCard':False,'errors':['Awaiting native locomotion and arm IK review']};rt['sourceCommit']=os.environ['GITHUB_SHA'];rt['browserRun']=int(os.environ['GITHUB_RUN_ID']);mp.write_text(json.dumps(rt,indent=2)+'\n')
 (out/'SYNTHIA-SE604.swyrl.json').write_bytes(new);(out/'animation-build.json').write_text(json.dumps(dict(scene=sha(new),clean=rt['cleanGeometryRuntime'],fixture=rt['assets']['swrlz-engine-v11.552.js'],unchangedRigWeights=True,armAngle=1.42,runArmAngle=1.34),indent=2))
 print('SE604_LOCOMOTION_IK_BUILD',sha(new),sha(clean))
if __name__=='__main__':main()
