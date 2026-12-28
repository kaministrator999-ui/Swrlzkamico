#!/usr/bin/env python3
"""Render-only addendum on the exact held R13 arena composition."""
import pathlib,sys,hashlib,shutil
src,out=map(pathlib.Path,sys.argv[1:3])
assert not out.exists() and '.deploy' not in out.resolve().parts and not out.resolve().is_relative_to(src.resolve())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src/'swrlz-engine-v11.552.js')=='824cb8eb0596154edea7112b95636cc26db6923341bab5d9170f4498d38a155d'
assert sha(src/'index.html')==sha(src/'modeler.html')=='4cbb6caebd06e53fd70c885711411d28d576d7ae370e426376e0bf2e3e326382'
shutil.copytree(src,out)
p=out/'swrlz-engine-v11.552.js';s=p.read_text();anchor='const EF_ACT1_ARENA_ZONE=Object.freeze('
assert s.count(anchor)==1
helper=(pathlib.Path(__file__).parent/'act1-route'/'ability_vfx_r14.js').read_text()
s=s.replace(anchor,helper+'\n'+anchor)
# Keep the translucent arc rim at the authored radius; sparks can fade outside
# the character silhouette but never enlarge a hit radius.
a=s.index('function efAct1ArcVfx(');b=s.index('function efAct1FirstFxColoredTube',a)
v=s[a:b];v=v.replace("g.scale.set(1+t*.10,1,1+t*.10);","g.scale.set(1,1,1);").replace("rr=r*(.73+.20*q.v)+t*(.25+.65*q.w)","rr=Math.min(r*.985,r*(.67+.20*q.v)+t*(.12+.23*q.w))").replace("g.name=ripple?'Void ripple · mastery':'Void Crescent · paired blade wakes'","g.name=(ripple?'R14 · mastery ripple · ':'R14 · paired blade wakes · ')+cast.skill.label")
s=s[:a]+v+s[b:];p.write_text(s)
print('R14 runtime',sha(p))
