// Native world projection. No additional renderer or animation loop.
function efNativeActorVisual(THREE, document) {
 if(document?.schema!=='swyrl-model-atelier-v1'||!Array.isArray(document.parts))throw Error('Invalid native model');
 const root=new THREE.Group(),rig=document.rigging, bones=new Map(),textures=new Map();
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
  // Texture loading is deliberately deferred until a bounded texture provider is attached.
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
 return {root,pose,clips:rig?.clips||{},dispose};
 }catch(e){dispose();throw e;}
 function dispose(){root.removeFromParent();root.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});skeleton?.dispose();for(const t of textures.values())t.dispose();}
}
