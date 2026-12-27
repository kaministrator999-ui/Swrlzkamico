#!/usr/bin/env python3
"""Verified gated B16 R04 geometry/material transformation; only marked native maps receive it."""

def metric_surface(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,(a[:150],s.count(a));s=s.replace(a,b)
 rep('const gothicQuality=options.arrivalTextureQuality===true&&options.mapQuality===true;',
 '''const gothicQuality=options.arrivalTextureQuality===true&&options.mapQuality===true;
  const metricSurface=gothicQuality&&document.metricSurfaceRevision?.schema==='swyrl-lanternreach-metric-surface-v1';
  if(metricSurface&&(document.metricSurfaceRevision.roadTileMeters!==2||Math.abs(document.metricSurfaceRevision.grassTileMeters-4/3)>1e-6||document.metricSurfaceRevision.textureResolution!==512))throw Error('Invalid metric terrain metadata');
  let metricWallCount=0;''')
 anchor="    shader.fragmentShader=shader.fragmentShader.replace('#include <normal_fragment_maps>',"
 assert s.count(anchor)>=1
 pos=s.index(anchor,s.index('function applyGroundDetail'))
 insert=r'''    if(metricSurface){
       // Exact physical world sampling including reflected apron and strip boundaries.
       // b15World is the world-position varying supplied by the existing Gothic shader.
       const grassSample='vec3 b16gA=texture2D(b09Earth,b15World.xz*0.75).rgb;\nvec3 b16gB=texture2D(b09Earth,vec2(b15World.z,-b15World.x)*0.75+vec2(0.37,0.17)).rgb;\nfloat b16mix=0.12+0.09*sin(b15World.x*0.19+b15World.z*0.11);\nvec3 b09earth=mix(b16gA,b16gB,b16mix);';
       shader.fragmentShader=shader.fragmentShader.replace('vec2 b09uv=vMapUv*vec2(45.0,39.0);','vec2 b09uv=b15World.xz*0.5;');
       shader.fragmentShader=shader.fragmentShader.replace('vec3 b09earth=texture2D(b09Earth,b09uv).rgb;',grassSample);
       shader.fragmentShader=shader.fragmentShader.replace('vec3 b09macro=textureLod(map,vMapUv,3.0).rgb;','vec3 b09macro=textureLod(map,vMapUv,3.4).rgb;');
       shader.fragmentShader=shader.fragmentShader.replace(/vec3 b09roadColor=[^;]+;/,'vec3 b09roadColor=mix(b09macro,vec3(0.235,0.224,0.18),0.68)*clamp(b09r/0.19984,0.42,1.66);');
       shader.fragmentShader=shader.fragmentShader.replace(/vec3 b09earthColor=[^;]+;/,'vec3 b09earthColor=mix(b09macro,vec3(0.115,0.132,0.077),0.12)*mix(vec3(clamp(b09e/0.16387,0.56,1.52)),clamp(b09earth/vec3(0.13923,0.18221,0.05482),vec3(0.56),vec3(1.52)),0.42);');
       // Real material-space normal detail; macro tile retains only district pigment.
       shader.fragmentShader=shader.fragmentShader.replace(/float b09Height=[^;]+;/,'float b09Height=mix(b09e*0.009,b09r*0.026,b09mask)*(1.0-b09gold);');
       if(metric){
        shader.fragmentShader=shader.fragmentShader.replace(/float b14e=[^;]+;/,'float b14e=b09e;');
        shader.fragmentShader=shader.fragmentShader.replace('vec3 b14macro=textureLod(map,vMapUv,2.5).rgb;','vec3 b14macro=textureLod(map,vMapUv,3.7).rgb;');
        shader.fragmentShader=shader.fragmentShader.replace(/vec3 b14paveColor=[^;]+;/,'vec3 b14paveColor=mix(b14macro,vec3(0.235,0.224,0.18),0.36)*clamp(b14r/0.19984,0.42,1.66);');
        shader.fragmentShader=shader.fragmentShader.replace(/vec3 b14earthColor=[^;]+;/,'vec3 b14earthColor=mix(b14macro,vec3(0.115,0.132,0.077),0.12)*mix(vec3(clamp(b14e/0.16387,0.56,1.52)),clamp(b09earth/vec3(0.13923,0.18221,0.05482),vec3(0.56),vec3(1.52)),0.42);');
        shader.fragmentShader=shader.fragmentShader.replace(/float b14districtHeight=[^;]+;/,'float b14districtHeight=mix(b14e*0.009,b14r*0.026,b14pave)*(1.0-b14motif);');
       }
     }
 '''
 s=s[:pos]+insert+s[pos:]
 rep("material.customProgramCacheKey=()=>metric?(strip?'B14-town-district-strip-v1':motif?'B14-town-district-motif-v1':'B14-town-district-v1'):(strip?'B14-ground-source-strip-v3':'B09-ground-detail-review-v1');",
 """material.customProgramCacheKey=()=>(metric?(strip?'B14-town-district-strip-v1':motif?'B14-town-district-motif-v1':'B14-town-district-v1'):(strip?'B14-ground-source-strip-v3':'B09-ground-detail-review-v1'))+(metricSurface?'-B16-world-metric-r4':'');""")
 rep('function surface(m,group,painted,groundMetric=false,groundStrip=false){','function surface(m,group,painted,groundMetric=false,groundStrip=false,metricWall=false){')
 old="vec3 b15Tex=texture2D(b15Surface,b15UV*b15Scale).rgb;"
 new=r"""'+(metricWall?'vec3 b16FN=normalize(cross(dFdx(b15World),dFdy(b15World)));\nfloat b16Vertical=1.0-smoothstep(0.28,0.66,abs(b16FN.y));\nvec2 b16T=normalize(vec2(-b16FN.z,b16FN.x)+vec2(1e-7,0.0)); if(b16T.x<0.0||(abs(b16T.x)<0.001&&b16T.y<0.0))b16T=-b16T;\nvec2 b16WallUV=vec2(dot(b15World.xz,b16T),b15World.y); b15UV=mix(b15UV,b16WallUV,b16Vertical);\n'+(painted?'diffuseColor.rgb=mix(diffuseColor.rgb,textureLod(map,vMapUv,6.0).rgb,b16Vertical);\n':''):'')+'vec3 b15Tex=texture2D(b15Surface,b15UV*b15Scale).rgb;"""
 rep(old,new)
 rep("(group==='water'?'mix(0.56,1.48,b15Tex.r)':(painted||group==='ground')?'mix(0.78,1.24,b15Tex.r)':'mix(0.48,1.23,b15Tex.g)')",
 """(metricSurface&&group==='ground'?'1.0':metricWall?(painted?'mix(mix(0.78,1.24,b15Tex.r),mix(0.35,1.62,b15Tex.g),b16Vertical)':'mix(0.35,1.62,b15Tex.g)'):group==='water'?'mix(0.56,1.48,b15Tex.r)':(painted||group==='ground')?'mix(0.78,1.24,b15Tex.r)':'mix(0.48,1.23,b15Tex.g)')""")
 rep("((group==='stone'||group==='ground'||group==='roof')?'b15Tex.b*mix(0.40,0.22,b15Pave)':'b15Tex.b*0.06')",
 """(metricSurface&&group==='ground'?'0.0':(group==='stone'||group==='ground'||group==='roof')?'b15Tex.b*mix(0.40,0.22,b15Pave)':'b15Tex.b*0.06')""")
 rep("+(groundMetric?'metric':groundStrip?'strip':'none');m.needsUpdate=true;","+(groundMetric?'metric':groundStrip?'strip':'none')+(metricSurface?'-B16-world-metric-r4-'+(metricWall?'wall':'other'):'');m.needsUpdate=true;")
 rep("surface(m,g,j.painted,townMetrics.has(j.id),j.id.includes('scenery-apron'));",
 """const metricWall=metricSurface&&g==='stone'&&/wall shells|gate towers|parapets and lantern plinths/.test(j.name.toLowerCase());
    if(metricWall)metricWallCount++;
    surface(m,g,j.painted,townMetrics.has(j.id),j.id.includes('scenery-apron'),metricWall);""")
 rep("physicalLightPool:physicalLights.length,geometry,gateCutaway};","physicalLightPool:physicalLights.length,geometry,gateCutaway,metricSurface:metricSurface?{wallMeshes:metricWallCount,groundTileMeters:2,grassTileMeters:4/3,worldUV:true,facePlaneWalls:true,originalMotifsRetained:true}:null};")
 return s
