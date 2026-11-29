/* SWRLZ_SE601_RIG_QA_ONLY */
if(new URLSearchParams(location.search).get("serverqa")==="1"){
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const require=(v,m)=>{if(!v)throw Error("SE601 native rig: "+m)};
 async function run(){
  const api=window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518,rig=api?.rig(),part=api?.part("clean-topology-humanoid-base");
  require(api?.available()&&rig?.bones.length===40&&api.skeleton?.bones.length===40,"native armature not bound");
  const mesh=api.root.children.find(x=>x.userData?.atelierId===part.id&&x.isSkinnedMesh);
  require(mesh?.skeleton===api.skeleton,"actual GPU skinned mesh missing");
  const g=mesh.geometry,p=g.getAttribute("position"),uv=g.getAttribute("uv"),ix=g.getAttribute("skinIndex"),w=g.getAttribute("skinWeight"),src=part.topologyMesh;
  require(p.count===8880&&ix.count===p.count&&w.count===p.count,"skin attribute dimensions");
  const source=JSON.stringify(src),weights=JSON.stringify(part.skinning),initial=JSON.stringify(rig.pose);
  let maxWeightError=0;
  for(let i=0;i<p.count;i++){
   let sum=0;
   for(let k=0;k<4;k++){const a=ix.getComponent(i,k),b=w.getComponent(i,k);require(a===part.skinning.indices[i*4+k]&&Math.abs(b-part.skinning.weights[i*4+k])<1e-6,"skin differs from authored weights");sum+=b}
   maxWeightError=Math.max(maxWeightError,Math.abs(sum-1));
   require(Math.abs(p.getX(i)-src.positions[i*3])<1e-5&&Math.abs(p.getY(i)-src.positions[i*3+1])<1e-5&&Math.abs(p.getZ(i)-src.positions[i*3+2])<1e-5,"bind geometry changed");
   require(Math.abs(uv.getX(i)-src.uvs[i*2])<1e-6&&Math.abs(uv.getY(i)-src.uvs[i*2+1])<1e-6,"UV changed");
  }
  const seam=new Map;
  for(let i=0;i<p.count;i++){const key=[p.getX(i),p.getY(i),p.getZ(i)].join(",");if(!seam.has(key))seam.set(key,[]);seam.get(key).push(i)}
  const duplicate=[...seam.values()].filter(x=>x.length>1);
  require(duplicate.length===1115,"coincident seam count");
  const button=document.querySelector('#se496ModeTabs [data-studio="rig"]');require(button,"Rigging tab missing");button.click();await wait(250);
  const joint=api.element("Joint"),studio=api.element("Studio");
  require(joint?.options.length===40&&!studio?.hidden&&document.querySelector('#se496ModeTabs [data-studio="rig"]')?.getAttribute("aria-pressed")==="true","native Rigging Lab did not open");
  function positions(){api.root.updateMatrixWorld(true);api.skeleton.update();return Array.from({length:p.count},(_,i)=>mesh.applyBoneTransform(i,new THREE.Vector3().fromBufferAttribute(p,i)))}
  const rest=positions();
  require(rest.every((v,i)=>v.distanceTo(new THREE.Vector3().fromBufferAttribute(p,i))<1e-5),"rest bind not neutral");
  const shots=[],metrics=[];
  async function capture(label){
   await wait(100);
   atelierHDDirty=true;renderer2.render(world,camera2);
   const c=renderer2.domElement,copy=document.createElement("canvas");copy.width=c.width;copy.height=c.height;const ctx=copy.getContext("2d");ctx.drawImage(c,0,0);
   const d=ctx.getImageData(0,0,c.width,c.height).data;let colored=0;for(let i=0;i<d.length;i+=4)if(d[i]>85&&d[i+1]>55&&d[i]>d[i+1]*1.12&&d[i+1]>d[i+2]*1.35)colored++;
   require(colored>=50,"blank or untextured native rig viewport");
   shots.push({label,image:copy.toDataURL("image/png")});
  }
  function change(id,axis,value){
   joint.value=id;joint.dispatchEvent(new Event("change",{bubbles:true}));const slider=api.element(axis);require(slider&&!slider.disabled,"native joint slider unavailable");slider.dispatchEvent(new Event("pointerdown",{bubbles:true}));slider.value=String(value);slider.dispatchEvent(new Event("input",{bubbles:true}));slider.dispatchEvent(new Event("change",{bubbles:true}));require(Math.abs(api.bones[id].rotation[axis.toLowerCase()]-value)<.011,"bone did not rotate through native control: "+id);
  }
  function reset(){api.element("Time").value="0";api.element("Time").dispatchEvent(new Event("input",{bubbles:true}));require(positions().every((v,i)=>v.distanceTo(rest[i])<1e-5),"rest reset failed")}
  function measure(label,filter){
   const now=positions();let max=0,moved=0,other=0;
   for(let i=0;i<now.length;i++){const d=now[i].distanceTo(rest[i]);require(Number.isFinite(d),"nonfinite deformed vertex");if(filter(rest[i])){max=Math.max(max,d);if(d>.005)moved++}else other=Math.max(other,d)}
   let seamError=0;for(const group of duplicate)for(const i of group)seamError=Math.max(seamError,now[i].distanceTo(now[group[0]]));
   require(seamError<1e-5&&moved>10&&max>.03,"no meaningful skin movement or seam split: "+label);
   let minArea=Infinity,maxArea=0;
   for(let i=0;i<src.indices.length;i+=3){const [a,b,c]=src.indices.slice(i,i+3);const area=(q)=>q[b].clone().sub(q[a]).cross(q[c].clone().sub(q[a])).length();const base=area(rest),posed=area(now);if(base>1e-9){minArea=Math.min(minArea,posed/base);maxArea=Math.max(maxArea,posed/base)}}
   require(minArea>.08&&maxArea<8,"collapsed/stretching triangles: "+label+" "+minArea+"/"+maxArea);
   metrics.push({label,moved,max,other,seamError,minArea,maxArea});
  }
  await capture("RIGGING LAB · REST / JOINTS");
  change("upper_arm_pos","Z",-.56);change("forearm_pos","Y",-.72);measure("positive arm",v=>v.x>.4&&v.y>3.2);await capture("NATIVE SHOULDER + ELBOW ROTATION");reset();
  change("thigh_neg","X",-.36);change("shin_neg","X",.82);measure("negative leg",v=>v.x<0&&v.y<2.3);await capture("NATIVE HIP + KNEE ROTATION");reset();
  change("spine","Y",.24);change("head","Y",.38);measure("spine and head",v=>v.y>2.55);await capture("NATIVE SPINE + HEAD ROTATION");reset();
  for(const digit of ["thumb","index","middle","ring","pinky"]){change(digit+"_prox_pos","Z",-.42);change(digit+"_dist_pos","Z",-.36)}
  measure("positive grip",v=>v.x>2.25);await capture("NATIVE FINGER GRIP");reset();
  const anim=document.querySelector('#se496ModeTabs [data-studio="animate"]');anim.click();await wait(120);require(anim.getAttribute("aria-pressed")==="true","Animation Lab did not open");
  api.element("Time").value="1";api.element("Time").dispatchEvent(new Event("input",{bubbles:true}));measure("animation clip",v=>v.y>3.1);await capture("ANIMATION LAB · CLIP AT 1 SECOND");reset();
  document.querySelector('#se496ModeTabs [data-studio="model"]').click();await wait(120);
  require(JSON.stringify(part.topologyMesh)===source&&JSON.stringify(part.skinning)===weights&&JSON.stringify(rig.pose)===initial,"source or rest pose changed");
  return {receipt:{ok:true,bones:40,vertices:p.count,seamGroups:duplicate.length,maxWeightError,metrics,sourceUnchanged:true,nativeControls:true,animationLab:true,restReset:true},shots};
 }
 window.SWYRL_ENGINE_SYNTHIA_RIG_QA=Object.freeze({run});
}
