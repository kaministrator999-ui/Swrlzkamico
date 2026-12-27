#!/usr/bin/env python3
"""Build held R02 from exact reconstructed R01. Do not overwrite source."""
import argparse,hashlib,pathlib,subprocess,tempfile
BASE='5ea2300014fe5bf705d3f112224bc4a8559531f6c88b6b26ba019a13bf85a602'
CANDIDATE='5ee14ed26ae9288f2d4052221d8212a2f882c1e194b922a898a0efc8cb7f80c2'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=pathlib.Path);p.add_argument('--output',required=True,type=pathlib.Path);p.add_argument('--patch',default=pathlib.Path(__file__).with_name('nyx-r11-locomotion-r02.patch'),type=pathlib.Path);a=p.parse_args()
assert a.baseline.resolve()!=a.output.resolve() and not a.output.exists()
assert sha(a.baseline)==BASE,'Unexpected R01 runtime'
with tempfile.TemporaryDirectory() as tmp:
 out=pathlib.Path(tmp)/'candidate.js'
 subprocess.run(['patch','--silent','--batch','--forward','--fuzz=0','--output',str(out),str(a.baseline.resolve()),str(a.patch.resolve())],check=True)
 assert sha(out)==CANDIDATE
 before=a.baseline.read_text();after=out.read_text()
 # Unrelated runtime bytes before actor adapter and after it (except the exact
 # Nyx-only distance cadence constants) must remain byte-for-byte invariant.
 marker='function efNativeActorVisual';tail='const efGuardianClips'
 assert before[:before.index(marker)]==after[:after.index(marker)]
 allowed=before[before.index(tail):].replace('speed:.84,target:1.02','speed:.863,target:1.02').replace('speed:2.34,target:2.8','speed:2.421,target:2.8').replace('speed:3.88,target:4.42','speed:3.981,target:4.42')
 assert allowed==after[after.index(tail):]
 assert "const nyxMotion=variant==='nyx-b14-starter';" in after
 assert 'if(!options.nyxMotion||Math.abs(pitch)+Math.abs(flex)<1e-7)return;' in after
 subprocess.run(['node','--check',str(out)],check=True)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(out.read_bytes())
assert sha(a.baseline)==BASE
print('PASS exact SHA and non-Nyx scope invariance',CANDIDATE)
