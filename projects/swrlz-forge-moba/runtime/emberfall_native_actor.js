// Native world projection. No additional renderer or animation loop.
function efNativeActorVisual(THREE, document) {
 if(document?.schema!=='swyrl-model-atelier-v1'||!Array.isArray(document.parts))throw Error('Invalid native model');
 const root=new THREE.Group(),rig=document.rigging, bones=new Map(),textures=new Map();
 const paintJobs=[];let disposed=false;
 let skeleton=null;
 try {
 if(rig){
  for(const spec of rig.bones){const bone=new THREE.Bone();bone.name=spec.id;bones.set(spec.id,bone);}
  for(const spec of rig.bones){const bone=bones.get(spec.id),parent=rig.bones.find(b=>b.id===spec.parent),origin=parent?.rest||[0,0,0];bone.position.set(...spec.rest.map((v,i)=>v-origin[i]));(parent?bones.get(parent.id):root).add(bone);}
 }
 for(const p of document.parts){
  if(p.kind!=='topologyMesh')throw Error('Unsupported native part '+p.id);
  const t=p.topologyMesh,g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(t.positions,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(t.uvs,2));g.setIndex(t.indices);g.computeVertexNormals();
  const m=new THREE.MeshStandardMaterial({color:p.color||'#ffffff',roughness:.85});
  if(typeof p.uvPaintPNG==='string'&&p.uvPaintPNG.startsWith('data:image/'))paintJobs.push({uri:p.uvPaintPNG,material:m});
  const skin=p.skinning;
  if(skin){if(!rig||skin.indices.length!==t.positions.length/3*4||skin.weights.length!==skin.indices.length)throw Error('Invalid skin '+p.id);g.setAttribute('skinIndex',new THREE.Uint16BufferAttribute(skin.indices,4));g.setAttribute('skinWeight',new THREE.Float32BufferAttribute(skin.weights,4));}
  const mesh=skin?new THREE.SkinnedMesh(g,m):new THREE.Mesh(g,m);
  mesh.name=p.name||p.id;mesh.userData.nativePartId=p.id;mesh.position.fromArray(p.position||[0,0,0]);mesh.rotation.set(...p.rotation||[0,0,0]);mesh.scale.fromArray(p.scale||[1,1,1]);root.add(mesh);
  if(skin){mesh.normalizeSkinWeights();mesh.frustumCulled=false;}
 }
 root.updateMatrixWorld(true);
 if(rig){skeleton=new THREE.Skeleton(rig.bones.map(b=>bones.get(b.id)));skeleton.calculateInverses();for(const mesh of root.children)if(mesh.isSkinnedMesh)mesh.bind(skeleton,mesh.matrixWorld.clone());}
 const pose=values=>{for(const [id,bone] of bones)bone.rotation.set(...(values?.[id]||[0,0,0]));root.updateMatrixWorld(true);skeleton?.update();};
 if(rig)pose(rig.pose);
 let active='',elapsed=0;
 function animate(name,dt){
  const clip=rig?.clips?.[name];if(!clip)return false;
  const frames=clip.timeline;if(!Array.isArray(frames)||!frames.length)return false;
  // Accept only explicit time/pose keyframes; fail visibly for unknown formats.
  if(!frames.every(f=>Number.isFinite(f.time)&&f.pose&&typeof f.pose==='object'))return false;
  if(active!==name){active=name;elapsed=0;}
  elapsed+=Math.max(0,dt);const duration=Number(clip.duration)||frames[frames.length-1].time;
  const time=duration>0?(clip.loop?elapsed%duration:Math.min(elapsed,duration)):0;
  let right=frames.findIndex(f=>f.time>=time);if(right<0)right=frames.length-1;
  const b=frames[right],a=frames[Math.max(0,right-1)],w=b.time>a.time?Math.max(0,Math.min(1,(time-a.time)/(b.time-a.time))):0;
  const qa=new THREE.Quaternion(),qb=new THREE.Quaternion(),ea=new THREE.Euler(),eb=new THREE.Euler();
  for(const [id,bone] of bones){ea.set(...(a.pose[id]||[0,0,0]));eb.set(...(b.pose[id]||[0,0,0]));qa.setFromEuler(ea);qb.setFromEuler(eb);bone.quaternion.copy(qa.slerp(qb,w));}
  root.updateMatrixWorld(true);skeleton?.update();return true;
 }
 async function loadTextures(budget=48*1024*1024){
 const groups=new Map();for(const j of paintJobs){if(!groups.has(j.uri))groups.set(j.uri,[]);groups.get(j.uri).push(j.material);}
 const cap=Math.min(2048,2**Math.floor(Math.log2(Math.sqrt(budget/(Math.max(1,groups.size)*6)))));
 if(cap<16)throw Error('Texture budget too small');
 let loaded=0,failed=0;
 for(const [uri,materials] of groups){
 if(disposed)break;
 let bitmap;
 try{
 const blob=await (await fetch(uri)).blob();
 bitmap=await createImageBitmap(blob,{resizeWidth:cap,resizeHeight:cap,resizeQuality:'high',imageOrientation:'flipY'});
 if(disposed){bitmap.close();break;}
 const texture=new THREE.Texture(bitmap);texture.flipY=false;texture.colorSpace=THREE.SRGBColorSpace;texture.needsUpdate=true;textures.set(uri,texture);
 for(const material of materials){material.map=texture;material.needsUpdate=true;}loaded++;
 }catch(e){bitmap?.close();failed++;}
 }
 return {loaded,failed,cap};
 }
 return {root,pose,animate,loadTextures,clips:rig?.clips||{},dispose};
 }catch(e){dispose();throw e;}
 function dispose(){disposed=true;root.removeFromParent();root.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});skeleton?.dispose();for(const t of textures.values()){t.dispose();t.image?.close?.();}textures.clear();}
}
