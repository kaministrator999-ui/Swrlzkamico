/* Restricted local GLB→editable native adapter prototype.
 * Handles one embedded indexed triangular primitive with one skin, one base-color texture,
 * and joint rotation/time channels. Explicitly rejects structural cases not supported by §E.
 * Extra normals/PBR maps remain in the source GLB, not represented by the native renderer.
 */
async function glbEditablePrototype(file){
  const ab=await file.arrayBuffer(),dv=new DataView(ab);
  const fail=m=>{throw Error("GLB prototype: "+m)};
  if(ab.byteLength<28||dv.getUint32(0,true)!==0x46546c67||dv.getUint32(4,true)!==2||dv.getUint32(8,true)!==ab.byteLength)fail('not a valid GLB 2.0');
  const jl=dv.getUint32(12,true),bo=20+jl,bl=dv.getUint32(bo,true);
  if(dv.getUint32(16,true)!==0x4e4f534a||dv.getUint32(bo+4,true)!==0x004e4942||bo+8+bl!==ab.byteLength)fail('invalid chunks');
  const g=JSON.parse(new TextDecoder().decode(new Uint8Array(ab,20,jl))),base=bo+8;
  if(g.buffers?.length!==1||g.buffers[0].uri||g.extensionsRequired?.length||g.meshes?.length!==1||g.skins?.length!==1||g.meshes[0].primitives?.length!==1)fail('requires one embedded mesh, primitive and skin');
  const pr=g.meshes[0].primitives[0],a=pr.attributes;
  if(pr.mode!==undefined&&pr.mode!==4||pr.targets?.length)fail('requires non-morph triangles');
  function get(n,t){
    const ac=g.accessors[n],bv=g.bufferViews[ac?.bufferView];
    if(!ac||!bv||ac.type!==t||ac.sparse||ac.normalized||bv.buffer!==0||bv.byteStride)fail('unsupported accessor '+n);
    const C={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[ac.componentType],sz={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[t];
    if(!C)fail('unsupported component type');
    const off=(bv.byteOffset||0)+(ac.byteOffset||0),len=ac.count*sz;
    if(!Number.isSafeInteger(len)||len<1||off<0||off+len*C.BYTES_PER_ELEMENT>bl||(ac.byteOffset||0)+len*C.BYTES_PER_ELEMENT>bv.byteLength)fail('accessor outside BIN');
    return new C(ab,base+off,len);
  }
  const pos=Array.from(get(a.POSITION,'VEC3')),idx=Array.from(get(pr.indices,'SCALAR')),uv=Array.from(get(a.TEXCOORD_0,'VEC2')),ji=Array.from(get(a.JOINTS_0,'VEC4')),wt=Array.from(get(a.WEIGHTS_0,'VEC4'));
  for(let i=1;i<uv.length;i+=2)uv[i]=1-uv[i];
  const skin=g.skins[0],nodes=g.nodes,parents=new Map();
  for(const [i,n]of nodes.entries())for(const c of n.children||[])parents.set(c,i);
  const jointSet=new Set(skin.joints),names=new Set(),rest=new Map();
  function world(i){
    if(rest.has(i))return rest.get(i);
    const n=nodes[i],pa=parents.get(i),p=pa===undefined?{q:new THREE.Quaternion(),v:new THREE.Vector3()}:world(pa);
    if(n.matrix||n.scale?.some(v=>Math.abs(v-1)>1e-5))fail('matrix/non-unit scale unsupported');
    const local=new THREE.Quaternion(...(n.rotation||[0,0,0,1])).normalize();
    const out={q:p.q.clone().multiply(local),v:new THREE.Vector3(...(n.translation||[0,0,0])).applyQuaternion(p.q).add(p.v),local,parent:p.q};
    rest.set(i,out);return out
  }
  const bones=skin.joints.map(i=>{let n=nodes[i];if(typeof n.name!=='string'||!n.name||names.has(n.name))fail('joint names must be unique');names.add(n.name);let p=parents.get(i);return {id:n.name,parent:jointSet.has(p)?nodes[p].name:null,label:n.name,rest:world(i).v.toArray().map(v=>Math.abs(v)<1e-7?0:v)}});
  const clipDoc={};const basePose=Object.fromEntries(bones.map(b=>[b.id,[0,0,0]]));
  for(const anim of g.animations||[]){
    if(!anim.name||clipDoc[anim.name])fail('invalid animation name');
    let t0=Infinity,t1=-Infinity;const tracks=new Map(),times=new Set();
    for(const ch of anim.channels){
      if(!jointSet.has(ch.target.node))fail('animation targets non-joint');
      const samp=anim.samplers[ch.sampler],t=get(samp.input,'SCALAR'),kind=ch.target.path,key=ch.target.node+':'+kind;
      const val=get(samp.output,kind==='rotation'?'VEC4':'VEC3');
      if(!['rotation','translation','scale'].includes(kind)||!['LINEAR','STEP',undefined].includes(samp.interpolation)||val.length!==t.length*(kind==='rotation'?4:3)||tracks.has(key))fail('unsupported animation track');
      t0=Math.min(t0,t[0]);t1=Math.max(t1,t[t.length-1]);for(const n of t)times.add(n);
      if(kind!=='rotation'){
        const expected=kind==='translation'?(nodes[ch.target.node].translation||[0,0,0]):(nodes[ch.target.node].scale||[1,1,1]);
        for(let i=0;i<val.length;i++)if(Math.abs(val[i]-expected[i%3])>2e-5)fail('animated translation/scale not supported');
      }else tracks.set(key,{t,val,interp:samp.interpolation||'LINEAR'});
    }
    function rotation(track,time){
      const {t,val,interp}=track;let k=0;while(k+1<t.length&&t[k+1]<=time+1e-7)k++;
      const q=new THREE.Quaternion(...val.slice(k*4,k*4+4)).normalize();
      if(k+1<t.length&&interp==='LINEAR'){const u=Math.max(0,Math.min(1,(time-t[k])/(t[k+1]-t[k])));q.slerp(new THREE.Quaternion(...val.slice(k*4+4,k*4+8)).normalize(),u)}
      return q
    }
    const timeline=[...times].sort((a,b)=>a-b).map(t=>{const pose={};for(const i of skin.joints){
      const b=world(i),track=tracks.get(i+':rotation');
      if(!track){pose[nodes[i].name]=[0,0,0];continue}
      const q=b.parent.clone().multiply(rotation(track,t)).multiply(b.local.clone().invert()).multiply(b.parent.clone().invert()).normalize();
      const e=new THREE.Euler().setFromQuaternion(q,'XYZ');pose[nodes[i].name]=[e.x,e.y,e.z].map(v=>Math.abs(v)<1e-6?0:v)
    }
    return {time:t-t0,pose}
    });
    clipDoc[anim.name]={id:anim.name,label:anim.name,duration:t1-t0,loop:true,timeline}
  }
  const texture=g.textures[g.materials[pr.material]?.pbrMetallicRoughness?.baseColorTexture?.index],im=g.images[texture?.source],bv=g.bufferViews[im?.bufferView];
  if(!bv||im.uri||!['image/jpeg','image/png'].includes(im.mimeType))fail('requires embedded PNG or JPEG base color');
  const blob=new Blob([new Uint8Array(ab,base+(bv.byteOffset||0),bv.byteLength)],{type:im.mimeType});
  const uri=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=reject;r.readAsDataURL(blob)});
  const bitmap=await createImageBitmap(blob),w=bitmap.width,h=bitmap.height;bitmap.close();
  const active=clipDoc.idle_main?'idle_main':Object.keys(clipDoc)[0];if(!active)fail('requires animation');
  const id='glb-imported-actor',name=g.meshes[0].name||file.name;
  const part={id,name,kind:'topologyMesh',group:'GLB import prototype',position:[0,0,0],rotation:[0,0,0],scale:[1,1,1],color:'#ffffff',material:'matte',topologyMesh:{positions:pos,indices:idx,uvs:uv},skinning:{schema:'swyrl-explicit-skin-v1',indices:ji,weights:wt},uvPaintPNG:uri,uvPaintSourceW:w,uvPaintSourceH:h,uvPaintSourceBytes:blob.size,uvPaintMaxSize:Math.max(w,h)};
  const rigging={schema:'swyrl-cloth-skin-v1',algorithm:'linear-blend-4',targetPartId:id,bones,envelopes:bones.map(b=>({bone:b.id,center:b.rest,radii:[.1,.14,.1],strength:.9})),clips:clipDoc,activeClip:active,duration:clipDoc[active].duration,loop:true,timeline:clipDoc[active].timeline,pose:clipDoc[active].timeline[0].pose,poseLibrary:[]};
  return {schema:'swyrl-model-atelier-v1',name,parts:[part],meshGroups:[],references:[],referenceLayout:{x:12,y:12,open:false,collapsed:false,active:null},poseActive:'neutral',poseNeutral:{poses:[{id,position:[0,0,0],rotation:[0,0,0],scale:[1,1,1]}]},poseFrames:[],rigging};
}
