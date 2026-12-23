// Native world projection, independent of Model Studio selection and document state.
function lrNativeActor(THREE,document,{character=false}={}){
 const root=new THREE.Group(),rig=character?document.rigging:null,meshes=[],bones=new Map();
 root.name=document.name;
 for(const p of document.parts){
  const t=p.topologyMesh;if(!t)throw Error('Unsupported native geometry: '+p.id);
  const g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.Float32BufferAttribute(t.positions,3));
  g.setAttribute('uv',new THREE.Float32BufferAttribute(t.uvs,2));
  g.setIndex(t.indices);g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();
  const material=new THREE.MeshStandardMaterial({color:p.color||'#ffffff',roughness:.85});
  let mesh;
  if(rig&&p.id===rig.targetPartId){
   const skin=p.skinning;if(!skin||skin.indices.length!==g.attributes.position.count*4||skin.weights.length!==skin.indices.length)throw Error('Invalid authored skin.');
   g.setAttribute('skinIndex',new THREE.Uint16BufferAttribute(skin.indices,4));g.setAttribute('skinWeight',new THREE.Float32BufferAttribute(skin.weights,4));
   mesh=new THREE.SkinnedMesh(g,material);mesh.normalizeSkinWeights();mesh.frustumCulled=false;
  }else mesh=new THREE.Mesh(g,material);
  mesh.name=p.name||p.id;mesh.userData.nativePartId=p.id;
  mesh.position.fromArray(p.position);mesh.rotation.set(...p.rotation);mesh.scale.fromArray(p.scale);root.add(mesh);meshes.push(mesh);
 }
 let skeleton=null;
 if(rig){
  for(const spec of rig.bones){const bone=new THREE.Bone();bone.name=spec.id;bones.set(spec.id,bone);}
  for(const spec of rig.bones){const bone=bones.get(spec.id),parent=rig.bones.find(b=>b.id===spec.parent),origin=parent?parent.rest:[0,0,0];bone.position.set(...spec.rest.map((v,i)=>v-origin[i]));(parent?bones.get(parent.id):root).add(bone);}
  root.updateMatrixWorld(true);skeleton=new THREE.Skeleton(rig.bones.map(b=>bones.get(b.id)));skeleton.calculateInverses();
  for(const mesh of meshes)if(mesh.isSkinnedMesh)mesh.bind(skeleton,mesh.matrixWorld.clone());
 }
 let clipId='',elapsed=0,blend=0,previous=new Map();
 function animate(id,dt){
  if(!rig)return;const clip=rig.clips[id];if(!clip||!clip.timeline?.length)return;
  if(id!==clipId){previous=new Map([...bones].map(([k,b])=>[k,[b.rotation.x,b.rotation.y,b.rotation.z]]));clipId=id;elapsed=0;blend=0;}
  elapsed+=dt;blend=Math.min(1,blend+dt/.18);
  const time=clip.loop?elapsed%clip.duration:Math.min(elapsed,clip.duration),keys=clip.timeline;
  let hi=keys.findIndex(k=>k.time>=time);if(hi<0)hi=keys.length-1;const a=keys[Math.max(0,hi-1)],b=keys[hi],u=a===b?0:Math.max(0,Math.min(1,(time-a.time)/(b.time-a.time))),v=u*u*(3-2*u);
  for(const [key,bone] of bones){const x=a.pose[key]||[0,0,0],y=b.pose[key]||[0,0,0],old=previous.get(key)||x;bone.rotation.set(...x.map((n,i)=>old[i]+(n+(y[i]-n)*v-old[i])*blend));}
 }
 return {root,meshes,animate,dispose(){root.removeFromParent();for(const mesh of meshes){mesh.geometry.dispose();mesh.material.dispose();}skeleton?.dispose();}};
}
