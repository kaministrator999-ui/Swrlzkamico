#!/usr/bin/env python3
import pathlib,hashlib,subprocess,tempfile,re,sys
source=pathlib.Path(sys.argv[1]);patch=pathlib.Path(sys.argv[2]);expected=sys.argv[3:]
s=source.read_text()
with tempfile.TemporaryDirectory() as tmp:
 p=pathlib.Path(tmp)/'candidate.js';subprocess.run(['python',str(patch),str(source),str(p),*expected],check=True)
 n=p.read_text();subprocess.run(['node','--check',str(p)],check=True)
 a=s.index('function efNativeActorVisual(');b=s.index('// Authored collision companion',a)
 x=n.index('function efNativeActorVisual(');y=n.index('// Authored collision companion',x)
 assert s[:a]==n[:x], 'pre-native source changed'
 oldtail=s[b:];newtail=n[y:]
 # Changes confined to native actor texture loading and two exact B14 callsite blocks.
 newtail=newtail.replace('mapQuality:materialPass,arrivalTextureQuality:bridgePass,detailTextureUris','mapQuality:materialPass,detailTextureUris')
 newtail=newtail.replace('const townBudget=(bridgePass?120:96)*1024*1024;\n const townTextures=await town.loadTextures(townBudget);\n if(bridgePass&&(townTextures.loaded!==103||townTextures.failed||townTextures.detailMaps!==2||townTextures.arrivalStrips!==2||townTextures.groupBudget>townBudget))','const townTextures=await town.loadTextures(96*1024*1024);\n if(bridgePass&&(townTextures.loaded!==103||townTextures.failed||townTextures.detailMaps!==2||townTextures.groupBudget>96*1024*1024))')
 assert oldtail==newtail,'outside target texture code changed'
 assert 'const arrivalQuality=options.arrivalTextureQuality===true&&options.mapQuality===true' in n
 assert 'const stripW=512,stripH=2048,detailSize=arrivalQuality?512:256;' in n
 assert 'textures.set(uri+\'#arrival-source-strip\',st)' in n and 'stripBitmap?.close()' in n
 assert 'THREE.ClampToEdgeWrapping' in n and 'B14-ground-source-strip-v3' in n
 assert 'if(w!==2048||h!==2048||jobs.some(j=>j.offset.some(v=>v!==0)))throw Error' in n
 assert 'float b14rg=(b09base.r-b09base.g)/max(b09base.r,0.001)' in n
 assert 'smoothstep(0.36,0.43,b14rg)' in n
 assert 'arrivalMetricParts!==4' in n
 assert 'B14 arrival metric UV mismatch' in n
 assert 'float b14walk=(1.0-smoothstep(4.0,4.55,b14roadX))*(1.0-smoothstep(24.0,28.0,b14roadZ));' in n
 assert 'townTextures.arrivalStrips!==2||townTextures.groupBudget>townBudget' in n
 print('PASS_SOURCE_CONTRACT',hashlib.sha256(p.read_bytes()).hexdigest())
