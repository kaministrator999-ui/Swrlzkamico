#!/usr/bin/env python3
"""Operator-only exact B14 source color-mask comparison. Input is authorized ZIP; no asset export."""
import sys,zipfile,json,base64,hashlib,io
import numpy as np
from PIL import Image
p=sys.argv[1]; assert hashlib.sha256(open(p,'rb').read()).hexdigest()=='7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0'
with zipfile.ZipFile(p) as z: d=json.loads(z.read('Act-I-Lanternreach-B14-R03.json'))
part=next(p for p in d['parts'] if p['id']=='lanternreach-b04-ground-08')
im=Image.open(io.BytesIO(base64.b64decode(part['uvPaintPNG'].split(',',1)[1]))).convert('RGB')
assert im.size==(2048,2048)
crop=np.asarray(im.crop((1792,0,2048,512))).astype(float)/255
linear=lambda x: np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def sm(l,h,x):
 t=np.clip((x-l)/(h-l),0,1);return t*t*(3-2*t)
results={}
for name,img in [('neutral roadway sample',crop[165:350,80:220]),('predominantly heraldry sample',crop[:120,75:]),('low-saturation earth/paving sample',crop[420:510,0:100])]:
 r,g,b=linear(img).reshape(-1,3).T
 rg=(r-g)/np.maximum(r,.001);rb=(r-b)/np.maximum(r,.001)
 old=np.maximum(sm(.12,.22,r-b)*sm(.27,.42,r),sm(.055,.105,r-g)*sm(.09,.16,r-b))
 new=np.maximum(sm(.36,.43,rg)*sm(.4,.52,rb),sm(.28,.35,rg)*sm(.58,.7,rb)*sm(.23,.4,r))
 results[name]={'pixels':len(r),'old_fraction_over_half':round(float(np.mean(old>.5)),4),'new_fraction_over_half':round(float(np.mean(new>.5)),4),'old_mean':round(float(np.mean(old)),4),'new_mean':round(float(np.mean(new)),4)}
print(json.dumps(results,indent=2))
assert results['neutral roadway sample']['new_fraction_over_half']<.02
assert results['predominantly heraldry sample']['new_fraction_over_half']>.9
