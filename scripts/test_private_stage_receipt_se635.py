import json,sys
from pathlib import Path
m=json.loads(Path(sys.argv[1]).read_text());p=json.loads(Path(sys.argv[2]).read_text())
assert m['qaOnly'] and m['emberfallStageCohesion']['revision']=='SE635' and p['passed'] and p['assets']==m['assets']
assert set(p['profiles'])=={'landscape','portrait','fallback'}
for key,x in p['profiles'].items():
 assert x['passed'] and x['fullWorldCanvas'] and x['minimumControlHeight']>=44 and x['oneMediaEach'] and x['nyxCorrectedMenuIdle'] and x['aeloriaAuthoredIdle'] and x['allCachesCleared'] and x['noAnimationLoopAfterClose'] and x['noGameplayLoad'] and not x['pageErrors'] and not x['shaderErrors']
 assert x['stageCreated']==x['stageDisposed']==2 and x['rendererCreated']==x['rendererDisposed']==1 and x['heroCreated']==x['heroDisposed']==2 and x['textureFailures']==0 and x['combinedTextureBytes']<=36*1024*1024
 assert x['viewport']==({'width':412,'height':915} if key=='portrait' else {'width':915,'height':412})
 assert x['aeloriaExplicitIntroThenIdle']==(key=='landscape') and x['reducedMotionNoIntroFetch']==(key!='landscape')
 if key=='fallback':
  assert (x['titleRevision'],x['titleParts'],x['titleTriangles'],x['titleTextureGroups'])==('R01-menu',51,33018,6)
  assert (x['townRevision'],x['townParts'],x['townTriangles'],x['townTextureGroups'])==('R02',99,34158,15)
 else:
  assert (x['titleRevision'],x['titleParts'],x['titleTriangles'],x['titleTextureGroups'])==('R02-weathered-courtyard',76,58947,8)
  assert (x['townRevision'],x['townParts'],x['townTriangles'],x['townTextureGroups'])==('R03-lived-in-square',106,38360,15)
print('PASS exact owner-native revised menu environment, old pin fallback and reduced-motion receipts')
