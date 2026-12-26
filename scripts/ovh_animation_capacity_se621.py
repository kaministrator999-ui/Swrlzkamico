#!/usr/bin/env python3
"""SE621 review-only candidate, exact-anchor changes on the verified OVH overlay."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.deploy/engine-runtime/payload'
MODULE = 'swrlz-engine-v11.552.js'
CLIPS = 128
KEYS = 1024
DRIVE_BYTES = 200 * 1024 * 1024

def rec(b):
    return {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b)}

def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Unexpected anchor: ' + old[:120])
    return source.replace(old, new, 1)

def patch_module(s):
    changes = [
        # Strict import gates remain full-library; interactive checks are selected-clip only.
        ('function se489ClothRigValidate(r){', 'function se489ClothRigValidate(r,activeOnly=false){'),
        ('timeline.length<=32&&timeline.every', 'timeline.length<=1024&&timeline.every'),
        ('Object.keys(r.clips).length>8||', 'Object.keys(r.clips).length>128||'),
        ('for(const[name,c]of Object.entries(r.clips)){if(!/^[a-z][a-z0-9_-]{1,29}$/.test(name)', 'for(const[name,c]of Object.entries(r.clips)){if(activeOnly&&name!==r.activeClip)continue;if(!/^[a-z][a-z0-9_-]{1,29}$/.test(name)'),
        ('function se220RigAvailable(){const r=se220Rig();return!!r&&se220RigValidate(r)}',
         '/* SE621: only the active animation is evaluated; import still validates every clip. */\nfunction se220RigAvailable(){const r=se220Rig();return!!r&&(r.schema==="swyrl-cloth-skin-v1"?se489ClothRigValidate(r,true):se220RigValidate(r))}'),
        ('rig.timeline.length>32)return false;', 'rig.timeline.length>1024)return false;'),
        ('if(exist<0&&rig.timeline.length>=32){status2("Maximum 32 keyframes.",true);return}',
         'if(exist<0&&rig.timeline.length>=1024){status2("Maximum 1,024 keyframes.",true);return}'),
        ('if(index<0&&timeline.length>=32)return{ok:false,reason:"Maximum 32 keys"}', 'if(index<0&&timeline.length>=1024)return{ok:false,reason:"Maximum 1,024 keys"}'),
        ('if(index2<0&&next2.length>=32)throw Error("HAND_KEY_LIMIT");', 'if(index2<0&&next2.length>=1024)throw Error("HAND_KEY_LIMIT");'),
        ("if(keys.length>32)throw Error('Native timeline supports at most 32 keys.');", "if(keys.length>1024)throw Error('Native timeline supports at most 1,024 keys.');"),
        ("if(!existing&&Object.keys(r.clips).length>=8)throw Error('This rig has 8 clips. Name an existing clip to explicitly replace it, or save a separate model copy first.');",
         "if(!existing&&Object.keys(r.clips).length>=128)throw Error('This rig has 128 clips. Name an existing clip to explicitly replace it, or save a separate model copy first.');"),
        # UI supports dense native timelines without rounding them down to prototype resolution.
        ('times.filter(v=>v<se220Time-.005).at(-1)', 'times.filter(v=>v<se220Time-.000001).at(-1)'),
        ('times.find(v=>v>se220Time+.005)', 'times.find(v=>v>se220Time+.000001)'),

        ('id="modelAtelierRigTime" type="range" min="0" max="1.5" step=".05"', 'id="modelAtelierRigTime" type="range" min="0" max="1.5" step="any"'),
        ('at=+se220Time.toFixed(2);const exist=rig.timeline.findIndex(k=>Math.abs(k.time-at)<.02);',
         'at=+se220Time.toFixed(5);const exist=rig.timeline.findIndex(k=>Math.abs(k.time-at)<.0001);'),
        ('const t=+se220Time.toFixed(2),timeline=r.timeline||[];const index=timeline.findIndex(x=>Math.abs(x.time-t)<.02);',
         'const t=+se220Time.toFixed(5),timeline=r.timeline||[];const index=timeline.findIndex(x=>Math.abs(x.time-t)<.0001);'),
        ('index2=next2.findIndex(k=>Math.abs(k.time-op.time)<.02);', 'index2=next2.findIndex(k=>Math.abs(k.time-op.time)<.0001);'),
        ('const rig=se220Rig(),i=rig.timeline.findIndex(k=>Math.abs(k.time-se220Time)<.025);',
         'const rig=se220Rig(),i=rig.timeline.reduce((best,k,j)=>Math.abs(k.time-se220Time)<.025&&(best<0||Math.abs(k.time-se220Time)<Math.abs(rig.timeline[best].time-se220Time))?j:best,-1);'),
        ('if(se220PoseHistory.length>30)se220PoseHistory.shift()', 'while(se220PoseHistory.length>1&&(se220PoseHistory.length>30||se220PoseHistory.reduce((n,x)=>n+x.length,0)>4*1024*1024))se220PoseHistory.shift()'),
        # Avoid scanning the bank/timeline each frame, and don't format 1024 key labels each frame.
        ('function se220RigPose(pose){if(!se220Bones||!se220RigAvailable())return;',
         'function se220RigPose(pose,validatedPlayback=false){if(!se220Bones||(!validatedPlayback&&!se220RigAvailable()))return;'),
        ('function se220RigTouched(message){se521Journal.touched("",message);',
         'function se220RigTouched(message){se621Playback=null;se521Journal.touched("",message);'),
        ('function se220RigTimeLabel(){const readout=se220R("TimeValue");if(readout)readout.textContent=se220Time.toFixed(2)+" s / "+(se220Rig()?.duration||0).toFixed(2)+" s";const keys2=se220R("KeyList");if(keys2)keys2.textContent=(se220Rig()?.timeline||[]).map(k=>k.time.toFixed(2)).join(" · ")+" s"}',
         'function se621TimeReadout(){const readout=se220R("TimeValue");if(readout)readout.textContent=se220Time.toFixed(4)+" s / "+(se220Rig()?.duration||0).toFixed(2)+" s"}function se220RigTimeLabel(){se621TimeReadout();const keys2=se220R("KeyList"),keys=se220Rig()?.timeline||[];if(keys2)keys2.textContent=keys.length>64?keys.length+" keys · use playhead / previous / next":keys.map(k=>k.time.toFixed(4)).join(" · ")+" s"}'),
        ('function se220RigFrame(){if(!se220Playing||!se220RigAvailable()||!se220Skeleton)return;const r=se220Rig(),elapsed=(performance.now()-se220PlayBegin)/1e3;',
         'let se621Playback=null;function se220RigFrame(){if(!se220Playing||!se220Skeleton){se621Playback=null;return}const r=se220Rig();if(!r){se621Playback=null;se220Playing=false;return}if(!se621Playback||se621Playback.r!==r||se621Playback.timeline!==r.timeline||se621Playback.clip!==r.activeClip||se621Playback.begin!==se220PlayBegin||se621Playback.duration!==r.duration){if(!se220RigAvailable()){se220Playing=false;se621Playback=null;return}se621Playback={r,timeline:r.timeline,clip:r.activeClip,begin:se220PlayBegin,duration:r.duration}}const elapsed=(performance.now()-se220PlayBegin)/1e3;'),
        ('se220RigPose(se220RigInterpolate(r,se220Time));if(se220R("Time"))se220R("Time").value=String(se220Time);se220RigTimeLabel()}',
         'se220RigPose(se220RigInterpolate(r,se220Time),true);if(se220R("Time"))se220R("Time").value=String(se220Time);se621TimeReadout()}'),
        ('function se220RigClose(){if(sePoseLab)sePoseLab.close();se220Playing=false;',
         'function se220RigClose(){if(sePoseLab)sePoseLab.close();se621Playback=null;se220Playing=false;'),
        ('let hi=1;while(hi<keys2.length-1&&keys2[hi].time<t)hi++;',
         'let lo=1,hi=keys2.length-1;while(lo<hi){const mid=(lo+hi)>>>1;if(keys2[mid].time<t)lo=mid+1;else hi=mid}'),
        # Pose Lab lists metadata only; compute a pose when the user picks it.
        ("{id:'@'+id+':start',label:c.label+' · first key',pose:c.timeline[0].pose},{id:'@'+id+':mid',label:c.label+' · middle',pose:M.sample(bones,c.timeline,c.duration/2)}",
         "{id:'@'+id+':start',label:c.label+' · first key',get pose(){return c.timeline[0].pose}},{id:'@'+id+':mid',label:c.label+' · middle',get pose(){return M.sample(bones,c.timeline,c.duration/2)}}"),
        ('if(!validDraft(data)||!window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate(data))return{ok:false,reason:"Native model validation rejected the source."};',
         'if(!validDraft(data)||!window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate(data)||(data.rigging?.schema==="swyrl-cloth-skin-v1"&&window.SWYRL_ENGINE_CLOTH_RIG_489?.validate(data.rigging)!==true))return{ok:false,reason:"Native model validation rejected the source."};'),
        # Explicit clip selection validates the requested timeline before replacing the working copy.
        ('function se489SelectClip(name){const rig=se220Rig();if(!se489IsClothRig()||!Object.hasOwn(rig.clips,name))return;se489SaveCurrentClip();se220Playing=false;rig.activeClip=name;const clip=rig.clips[name];',
         'function se489SelectClip(name){const rig=se220Rig();if(!se489IsClothRig()||!Object.hasOwn(rig.clips,name)||name===rig.activeClip)return;const clip=rig.clips[name];if(!se489ClothRigValidate({...rig,activeClip:name,duration:clip.duration,loop:clip.loop,timeline:clip.timeline},true)){status2("Selected clip is invalid.",true);return}se489SaveCurrentClip();se621Playback=null;se220Playing=false;rig.activeClip=name;'),
        ('se220RigRefresh();se220RigTouched("Selected "+clip.label+" animation. Edit bones or timeline; save your project when ready.")',
         'se220RigRefresh();se489PriorRigTouched("Selected "+clip.label+" animation. Edit bones or timeline; save your project when ready.")'),
        # The game actor uses the same authored bank and needs the same bounded, selected-clip work.
        ("let active='',elapsed=0;\n function animate(name,dt){", "let active='',elapsed=0,activeFrames=null;\n function animate(name,dt){"),
        ("if(!frames.every(f=>Number.isFinite(f.time)&&f.pose&&typeof f.pose==='object'))return false;\n  if(active!==name){active=name;elapsed=0;}", "if(active!==name||activeFrames!==frames){if(frames.length>1024||!frames.every((f,i)=>Number.isFinite(f.time)&&f.pose&&typeof f.pose==='object'&&(i===0||f.time>frames[i-1].time)))return false;active=name;activeFrames=frames;elapsed=0;}"),
        ("let right=frames.findIndex(f=>f.time>=time);if(right<0)right=frames.length-1;", "let low=0,right=frames.length-1;while(low<right){const mid=(low+right)>>>1;if(frames[mid].time<time)low=mid+1;else right=mid;}"),
        ("revision:'SE620'", "revision:'SE621'"),
        ("badge.textContent='SE620 · '", "badge.textContent='SE621 · '"),
    ]
    for old,new in changes:
        s=replace(s,old,new)
    return s

def patch_drive(s):
    # This is the standalone transport factory embedded in both native entry pages.
    changes = [
        ('const LIMIT=32*1024*1024;', 'const LIMIT=200*1024*1024;'),
        ('Only authorized native JSON files up to 32 MiB can be opened.', 'Only authorized native JSON files up to 200 MiB can be opened.'),
        ('Model exceeds 32 MiB.', 'Model exceeds 200 MiB.'),
        ("""const reader=response.body.getReader(),chunks=[];let total=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>LIMIT)throw Error('Drive file exceeds 32 MiB.');chunks.push(value);onProgress({phase:'download',loaded:total,total:Number(before.size)});}}
  catch(e){await reader.cancel().catch(()=>{});throw e;}
  finally{reader.releaseLock();}
  const bytes=new Uint8Array(total);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length;}""",
         """const declared=Number(before.size),bytes=new Uint8Array(declared),reader=response.body.getReader();let total=0;
  try{for(;;){const {done,value}=await reader.read();if(done)break;if(total+value.byteLength>declared)throw Error('Drive file exceeds its declared size or 200 MiB.');bytes.set(value,total);total+=value.byteLength;onProgress({phase:'download',loaded:total,total:declared});}}
  catch(e){await reader.cancel().catch(()=>{});throw e;}
  finally{reader.releaseLock();}"""),
        # Token may expire or reconnect during streamed content; the second metadata request still verifies access.
        ("if(before.version!==after.version||before.size!==after.size||total!==Number(before.size))", "if(before.version!==after.version||before.size!==after.size||before.sha256Checksum!==after.sha256Checksum||total!==Number(before.size))"),
    ]
    for old,new in changes:
        s=replace(s,old,new)
    return s

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--source',type=Path,default=BASE)
    args=parser.parse_args()
    source=args.source.resolve();out=args.output.resolve()
    assert source!=out and not out.exists()
    m=json.loads((source/'manifest.json').read_text())
    assert not m.get('qaOnly') and m['browserReceipt']['realStarterCard'] and not m['browserReceipt']['errors'], 'need current verified baseline'
    for name,meta in m['assets'].items():
        assert rec((source/'overlay'/name).read_bytes())==meta,name
    shutil.copytree(source,out)
    baseline={}
    for name,patch in [(MODULE,patch_module),('index.html',patch_drive),('modeler.html',patch_drive)]:
        p=out/'overlay'/name;raw=p.read_bytes();baseline[name]=rec(raw)
        p.write_bytes(patch(raw.decode('utf-8')).encode('utf-8'))
        m['assets'][name]=rec(p.read_bytes())
    assert (out/'overlay/index.html').read_bytes()==(out/'overlay/modeler.html').read_bytes()
    assert (out/'overlay/index.html').read_bytes().count(b'<script type="module" src="./swrlz-engine-v11.552.js"></script>')==1
    subprocess.run(['node','--check',str(out/'overlay'/MODULE)],check=True)
    m['priorBrowserReceipt']=m['browserReceipt']
    m['browserReceipt']={'realStarterCard':False,'errors':['SE621 animation capacity browser QA pending']}
    m['qaOnly']=True
    m['animationCapacity']={'schema':'swrlz-animation-capacity-v1','revision':'SE621','maxClips':CLIPS,'maxKeysPerClip':KEYS,'driveMaxBytes':DRIVE_BYTES,'animationLoading':'selected-clip-evaluation','baseline':baseline,'candidate':{k:m['assets'][k] for k in baseline},'visualApproval':False}
    (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
    print('SE621 REVIEW CANDIDATE',json.dumps(m['animationCapacity'],indent=2))

if __name__=='__main__':
    main()
