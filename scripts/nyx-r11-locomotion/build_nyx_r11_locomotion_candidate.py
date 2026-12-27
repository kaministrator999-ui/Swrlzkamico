#!/usr/bin/env python3
"""Build the held candidate from only the sealed, unchanged baseline file.

Writes a new runtime file; never changes production manifests or the input.
"""
import argparse, hashlib, pathlib, subprocess, tempfile
BASE='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
CANDIDATE='5ea2300014fe5bf705d3f112224bc4a8559531f6c88b6b26ba019a13bf85a602'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser()
p.add_argument('--baseline',required=True,type=pathlib.Path)
p.add_argument('--output',required=True,type=pathlib.Path)
p.add_argument('--patch',default=pathlib.Path(__file__).with_name('nyx-r11-locomotion.patch'),type=pathlib.Path)
a=p.parse_args()
assert a.baseline.resolve()!=a.output.resolve(),'Refuse to overwrite sealed baseline'
assert not a.output.exists(),'Refuse to overwrite existing output'
assert sha(a.baseline)==BASE,'Unexpected baseline runtime'
with tempfile.TemporaryDirectory() as tmp:
 out=pathlib.Path(tmp)/'candidate.js'
 subprocess.run(['patch','--silent','--batch','--forward','--fuzz=0','--output',str(out),str(a.baseline.resolve()),str(a.patch.resolve())],check=True)
 assert sha(out)==CANDIDATE,'Candidate bytes differ from tested build'
 subprocess.run(['node','--check',str(out)],check=True)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(out.read_bytes())
assert sha(a.baseline)==BASE,'Baseline modified'
print('PASS',CANDIDATE)
