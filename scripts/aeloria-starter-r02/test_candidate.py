import hashlib,subprocess,tempfile,re
from pathlib import Path
root=Path(__file__).resolve().parents[2];src=root/'.deploy/engine-runtime/payload/overlay';script=Path(__file__).with_name('build_candidate.py');module='swrlz-engine-v11.552.js'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(src/module);assert before=='c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9'
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)/'candidate';subprocess.run(['python',str(script),'--overlay',str(src),'--output',str(out)],check=True)
 assert sha(out/module)=='f6a7466280b9faa38e15423542ce810a7db43a9cde4eabe4bd6e0d25562ee664'
 assert sha(src/module)==before
 a=(src/module).read_text();b=(out/module).read_text()
 old_pin=next(x for x in a.splitlines() if "['aeloria-b14-starter','aeloria-b14'" in x).strip().rstrip(',')
 assert old_pin in b and "['aeloria-b14-starter-r02','aeloria-b14','aeloria','b14','starter-aeloria-r02',28" in b
 assert 'sprint_regal_staff' in b and 'target:3.65' in b
 assert (out/'index.html').read_bytes()==(out/'modeler.html').read_bytes()
 assert 'starter-aeloria-r02' in (out/'index.html').read_text()
 assert all(sha(x)==sha(out/x.relative_to(src)) for x in src.rglob('*') if x.is_file() and x.name not in [module,'index.html','modeler.html'])
 subprocess.run(['node','--check',str(out/module)],check=True)
print('PASS deterministic source-only Aeloria R02; archived v27 unchanged.')
