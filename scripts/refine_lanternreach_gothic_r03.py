#!/usr/bin/env python3
"""Final gothic surface polish from the native R02 visual review."""
from pathlib import Path
import sys,hashlib
a,b=map(Path,sys.argv[1:]);raw=a.read_bytes();assert hashlib.sha256(raw).hexdigest()=='ea23a7b7d1b70b11514d805f5e042cf6a33bffb8924906480c73b6a717c2da03'
s=raw.decode()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:140],s.count(old))
 s=s.replace(old,new)
# Restore truly periodic grain and course patterns at 256px wrap boundaries.
rep('function noise(x,y,period,k){','function noise(x,y,period,k,periodY=period){')
rep('hash(mod(a,period),mod(b,period),k)','hash(mod(a,period),mod(b,periodY),k)')
rep('noise(u*64,v*4,64,k+3)','noise(u*64,v*4,64,k+3,4)')
rep('Math.min(mod(x,48),48-mod(x,48))','Math.min(mod(x,64),64-mod(x,64))')
rep('Math.floor(y/48),sx=mod(x+(row%2)*32,64),sy=mod(y,48),d=Math.min(sx,64-sx,sy,48-sy)','Math.floor(y/32),sx=mod(x+(row%2)*32,64),sy=mod(y,32),d=Math.min(sx,64-sx,sy,32-sy)')
rep('sy>44?.42','sy>29?.42')
# R02's olive color extended into curb-edge stone; now require actual native
# green chroma before shifting soil and keep it subdued.
rep('vec3 b15GroundTone=mix(vec3(0.84,1.10,0.73),b15Tone,b15Pave); float b15GroundFactor=mix(0.64,b15Factor,b15Pave);',
 'float b15Soil=(1.0-b15Pave)*smoothstep(-0.015,0.20,(diffuseColor.g-diffuseColor.r)/max(diffuseColor.g,0.001)); vec3 b15GroundTone=mix(b15Tone,vec3(0.90,0.97,0.80),b15Soil); float b15GroundFactor=mix(b15Factor,0.54,b15Soil);')
rep("m.emissive.set(j.color||'#ffc789');m.emissiveIntensity=.75;","m.emissive.set(j.painted?'#dcab70':j.color||'#ffc789');if(j.painted&&m.map)m.emissiveMap=m.map;m.emissiveIntensity=.62;")
rep("((painted||group==='ground')?'mix(0.78,1.24,b15Tex.r)':'mix(0.48,1.23,b15Tex.g)')","(group==='water'?'mix(0.56,1.48,b15Tex.r)':(painted||group==='ground')?'mix(0.78,1.24,b15Tex.r)':'mix(0.48,1.23,b15Tex.g)')")
rep('detailMaps:detailMaps?2:0,gothicReport,...','detailMaps:detailMaps?2:0,...(gothicReport?{gothicReport}:{}),...')
b.write_text(s);print(hashlib.sha256(b.read_bytes()).hexdigest())
