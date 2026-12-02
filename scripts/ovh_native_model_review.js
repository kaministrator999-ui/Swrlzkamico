/* Native model visual review, QA only. Never include in a production bundle.
 * Call with an already-authorized, hash-verified native Model Atelier JSON file.
 * Uses the actual §E importer, mesh scene and WebGL renderer, not a second renderer.
 */
async function seNativeModelReview(raw, landmarks={}) {
 const need=(v,m)=>{if(!v)throw Error('Native model review: '+m)};
 const expected=raw?.model??raw?.project?.modelAtelier;
 need(expected?.schema==='swyrl-model-atelier-v1'&&Array.isArray(expected.parts)&&expected.parts.length>0,'invalid model envelope');
 const saved=structuredClone(model()), priorTarget=renderer.getRenderTarget();
 const W=1024,H=1024, rt=new THREE.WebGLRenderTarget(W,H);
 rt.texture.colorSpace=THREE.SRGBColorSpace;
 const captures=[],pix=new Uint8Array(W*H*4);
 const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;
 const ctx=canvas.getContext('2d');let actual, scene, bounds=new THREE.Box3();
 const pause=ms=>new Promise(r=>setTimeout(r,ms));
 try {
  await importJSON(new File([JSON.stringify({schema:'swyrl-model-atelier-v1',model:expected})],'native-review.model.json',{type:'application/json'}));
  actual=model();need(actual.parts.length===expected.parts.length,'part count mismatch');
  const byId=new Map(actual.parts.map(p=>[p.id,p]));
  const ids=new Set();let vertices=0,triangles=0;
  for(const p of expected.parts){
   need(!ids.has(p.id),'duplicate ID '+p.id);ids.add(p.id);
   const got=byId.get(p.id),t=p.topologyMesh;
   need(got&&p.kind==='topologyMesh'&&t?.positions?.length%3===0&&t?.indices?.length%3===0,'invalid topology '+p.id);
   for(const k of ['kind','position','rotation','scale','topologyMesh'])
    need(JSON.stringify(got[k])===JSON.stringify(p[k]),'import changed '+p.id+'.'+k);
   need(t.positions.every(Number.isFinite)&&t.indices.every(i=>Number.isInteger(i)&&i>=0&&i<t.positions.length/3),'invalid indices or coordinates '+p.id);
   vertices+=t.positions.length/3;triangles+=t.indices.length/3;
  }
  const selector=document.getElementById('modelAtelierParts');need(selector,'native selector unavailable');
  selector.value=expected.parts[0].id;selector.dispatchEvent(new Event('change',{bubbles:true}));
  let mesh;
  for(let i=0;i<120;i++){const target=se551Target();if(target?.part?.id===expected.parts[0].id&&target.mesh?.isMesh){mesh=target.mesh;break}await pause(100)}
  need(mesh,'native mesh missing');scene=mesh;while(scene.parent)scene=scene.parent;
  need(scene.isScene,'native scene unavailable');
  const meshes=[];
  for(const p of expected.parts){
   selector.value=p.id;selector.dispatchEvent(new Event('change',{bubbles:true}));
   let node;
   for(let i=0;i<60;i++){const target=se551Target();if(target?.part?.id===p.id&&target.mesh?.isMesh){node=target.mesh;break}await pause(50)}
   need(node,'native mesh absent '+p.id);node.updateWorldMatrix(true,false);
   const g=node.geometry,t=p.topologyMesh,a=g.getAttribute('position');
   need(a?.count===t.positions.length/3&&g.index?.count===t.indices.length,'live mesh count mismatch '+p.id);
   for(let i=0;i<a.array.length;i++)need(Math.abs(a.array[i]-t.positions[i])<1e-5,'live vertex mismatch '+p.id);
   for(let i=0;i<g.index.count;i++)need(g.index.array[i]===t.indices[i],'live index mismatch '+p.id);
   g.computeBoundingBox();bounds.union(g.boundingBox.clone().applyMatrix4(node.matrixWorld));meshes.push(node);
  }
  need(!bounds.isEmpty(),'empty bounds');
  const center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3()),span=Math.max(size.x,size.y,size.z);
  need(Number.isFinite(span)&&span>0,'invalid bounds');
  function render(name,target,extent,az,el,wire=false){
   need(extent>0&&target.every(Number.isFinite),'invalid camera');
   const cam=new THREE.OrthographicCamera(-extent/2,extent/2,extent/2,-extent/2,.01,span*30+10);
   const c=new THREE.Vector3(...target),d=span*4;
   cam.position.copy(c).add(new THREE.Vector3(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)).multiplyScalar(d));
   cam.lookAt(c);cam.updateProjectionMatrix();
   const materials=[...new Set(meshes.flatMap(m=>Array.isArray(m.material)?m.material:[m.material]))].filter(Boolean);
   const states=materials.map(m=>m.wireframe);
   try{
    if(wire)materials.forEach(m=>{m.wireframe=true});
    renderer.setRenderTarget(rt);renderer.render(scene,cam);renderer.readRenderTargetPixels(rt,0,0,W,H,pix);
    const im=ctx.createImageData(W,H);for(let y=0;y<H;y++)im.data.set(pix.subarray((H-1-y)*W*4,(H-y)*W*4),y*W*4);
    ctx.putImageData(im,0,0);captures.push({name,png:canvas.toDataURL('image/png'),width:W,height:H});
   }finally{materials.forEach((m,i)=>{m.wireframe=states[i]});renderer.setRenderTarget(priorTarget)}
  }
  const c=center.toArray(),extent=span*1.18;
  for(const [name,a,e] of [['front',0,0],['front-three-quarter',Math.PI/4,.12],['right',Math.PI/2,0],['rear-three-quarter',Math.PI*3/4,.12],['rear',Math.PI,0],['left',-Math.PI/2,0],['elevated',Math.PI/5,.5]])render(name,c,extent,a,e);
  render('wireframe',c,extent,Math.PI/5,.12,true);
  for(const [name,region] of Object.entries(landmarks)){
   need(/^[a-z0-9-]{1,40}$/.test(name)&&Array.isArray(region.center)&&region.center.length===3&&Number.isFinite(region.extent)&&region.extent>0,'invalid landmark');
   render(name,region.center,region.extent,region.azimuth??0,region.elevation??0);
  }
  return {ok:true,parts:expected.parts.length,vertices,triangles,bounds:{min:bounds.min.toArray(),max:bounds.max.toArray()},captures};
 }finally{
  renderer.setRenderTarget(priorTarget);rt.dispose();
  await importJSON(new File([JSON.stringify({schema:'swyrl-model-atelier-v1',model:saved})],'restore.model.json',{type:'application/json'}));
 }
}
