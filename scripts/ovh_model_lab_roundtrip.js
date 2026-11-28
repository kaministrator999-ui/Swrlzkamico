/* SWRLZ_ASSET_LAB_QA_ONLY: executes the existing native File importer and JSON exporter in the sandboxed candidate browser. Never publish this instrumented module. */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 const se577OriginalInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
 const se577OriginalOpen=se552Open;
 let se577Result=null,se577Started=false,se577Panel=null;
 const se577Wait=ms=>new Promise(r=>setTimeout(r,ms));
 const se577Assert=(v,m)=>{if(!v)throw Error('Asset lab: '+m)};
 const se577Equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const v=se577OriginalInspect();
  if(se577Panel)se577Panel.style.display=!document.getElementById('se552UVHost')&&v.labels>0?'flex':'none';
  return {...v,labels:se577Result?v.labels:0,assetLabQA:se577Result};
 }});
 const se577Files=__ASSET_LAB_FILES__;
 async function se577NativeImport(raw,tag){
  const f=new File([JSON.stringify(raw)],tag+'.model.json',{type:'application/json'});
  await importJSON(f);
  const actual=model(),expect=raw.model;
  se577Assert(actual?.parts?.length===expect.parts.length,tag+' part count '+actual?.parts?.length+'; status '+(document.getElementById('modelAtelierStatus')?.textContent||'unknown'));
  for(const p of expect.parts){
   const got=actual.parts.find(x=>x.id===p.id);se577Assert(got,tag+' missing '+p.id);
   for(const key of ['kind','position','rotation','scale','color','material','topologyMesh','uvPaintPNG','skinning']){
    if(Object.hasOwn(p,key))se577Assert(se577Equal(got[key],p[key]),tag+' lost '+p.id+'.'+key);
   }
  }
  for(const key of ['rigging','poseFrames','poseNeutral']){
   se577Assert(se577Equal(actual[key],expect[key]),tag+' lost '+key);
  }
  const list=document.getElementById('modelAtelierParts');se577Assert(list,'native part selector absent');list.value='sentinel-shell';list.dispatchEvent(new Event('change',{bubbles:true}));
  let mesh=null,paint=null;
  for(let i=0;i<100;i++){
   const target=se551Target();if(target?.part?.id==='sentinel-shell')mesh=target.mesh;
   paint=(mesh?.userData?.se455OriginalMaterial||mesh?.material)?.map;
   if(paint?.image?.width===64&&paint?.image?.height===64&&paint.image.complete!==false)break;
   await se577Wait(50);
  }
  const src=expect.parts[0],geo=mesh?.geometry;
  se577Assert(geo&&mesh.isSkinnedMesh,tag+' native SkinnedMesh missing');
  const p=geo.getAttribute('position'),uv=geo.getAttribute('uv'),si=geo.getAttribute('skinIndex'),sw=geo.getAttribute('skinWeight');
  se577Assert(p?.count===src.topologyMesh.positions.length/3&&uv?.count===p.count,tag+' live attribute counts');
  se577Assert(si?.count===p.count&&sw?.count===p.count,tag+' live skin counts');
  for(let i=0;i<p.count;i++){
   for(let k=0;k<3;k++)se577Assert(Math.abs(p.array[i*3+k]-src.topologyMesh.positions[i*3+k])<1e-5,tag+' GPU position');
   for(let k=0;k<2;k++)se577Assert(Math.abs(uv.array[i*2+k]-src.topologyMesh.uvs[i*2+k])<1e-6,tag+' GPU UV');
   for(let k=0;k<4;k++){
    se577Assert(si.array[i*4+k]===src.skinning.indices[i*4+k],tag+' GPU joint');
    se577Assert(Math.abs(sw.array[i*4+k]-src.skinning.weights[i*4+k])<1e-5,tag+' GPU weight');
   }
  }
  se577Assert(geo.index&&se577Equal(Array.from(geo.index.array),src.topologyMesh.indices),tag+' GPU index buffer');
  se577Assert(paint?.image?.width===64&&paint?.image?.height===64,tag+' live painted texture');
  se577Assert(mesh.skeleton?.bones?.length===3,tag+' live bone hierarchy');
  return {vertices:p.count,triangles:geo.index.count/3,parts:actual.parts.length,bones:mesh.skeleton.bones.length,texture:[64,64]};
 }
 async function se577NativeExport(){
  const original=URL.createObjectURL;let captured=null;
  URL.createObjectURL=function(blob){if(blob instanceof Blob&&blob.type.includes('json'))captured=blob;return original.call(this,blob)};
  try{exportJSON();se577Assert(captured,'native exporter emitted no JSON blob');return JSON.parse(await captured.text())}
  finally{URL.createObjectURL=original}
 }
 function se577Render(label,canvas,offset){
  const W=480,H=400,view=new THREE.WebGLRenderTarget(W,H);view.texture.colorSpace=THREE.SRGBColorSpace;
  const prev=renderer.getRenderTarget(),pix=new Uint8Array(W*H*4);
  const sheet=canvas.getContext('2d'),cell=document.createElement('canvas');cell.width=W;cell.height=H;const ctx=cell.getContext('2d');
  try{
   for(let k=0;k<3;k++){
    const a=[0,Math.PI/2,Math.PI][k],cam=new THREE.OrthographicCamera(-1.6,1.6,1.35,-1.35,.01,30);
    cam.position.set(7*Math.sin(a),1.1,7*Math.cos(a));cam.lookAt(0,1.1,0);cam.updateProjectionMatrix();
    renderer.setRenderTarget(view);let nativeScene=se551Target()?.mesh;while(nativeScene?.parent)nativeScene=nativeScene.parent;se577Assert(nativeScene?.isScene,'native scene unavailable');renderer.render(nativeScene,cam);renderer.readRenderTargetPixels(view,0,0,W,H,pix);
    const data=ctx.createImageData(W,H);for(let y=0;y<H;y++)data.data.set(pix.subarray((H-1-y)*W*4,(H-y)*W*4),y*W*4);
    ctx.putImageData(data,0,0);sheet.drawImage(cell,k*W,offset*H);
    sheet.fillStyle='#101827';sheet.fillRect(k*W,offset*H,W,32);sheet.fillStyle='#ffffff';sheet.font='18px system-ui';sheet.fillText(label+' / '+['front','side','rear'][k],k*W+12,offset*H+23);
   }
  }finally{renderer.setRenderTarget(prev);view.dispose()}
 }
 async function se577Run(){
  const saved=structuredClone(model()),cam=renderer.domElement;
  const originalOrbit=JSON.stringify(orbit),originalCamera=camera;
  const canvas=document.createElement('canvas');canvas.width=1440;canvas.height=800;
  try{
   const first=await se577NativeImport(se577Files[0],'revision-one');se577Render('Revision 1',canvas,0);
   const exported=await se577NativeExport();se577Assert(exported.schema==='swyrl-model-atelier-v1','native export schema');
   await se577NativeImport(exported,'round-trip-one');
   const second=await se577NativeImport(se577Files[1],'revision-two');se577Render('Revision 2',canvas,1);
   const exported2=await se577NativeExport();
   await se577NativeImport(exported2,'round-trip-two');
   se577Assert(renderer.domElement===cam&&camera===originalCamera,'renderer or camera replaced');
   se577Assert(JSON.stringify(orbit)===originalOrbit,'orbit changed');
   se577Result={ok:true,first,second,roundTrips:2,rendererReused:true,orbitPreserved:true,source:'independent native model JSON files',format:'swyrl-model-atelier-v1'};
   se577Panel=document.createElement('div');Object.assign(se577Panel.style,{position:'fixed',inset:'0',zIndex:'2147483000',display:'none',alignItems:'center',justifyContent:'center',background:'#111827',pointerEvents:'none'});Object.assign(canvas.style,{maxWidth:'100%',maxHeight:'100%',objectFit:'contain'});se577Panel.append(canvas);document.body.append(se577Panel);
  }catch(e){se577Result={ok:false,error:String(e).slice(0,600)}}
  finally{
   try{
    await importJSON(new File([JSON.stringify({schema:'swyrl-model-atelier-v1',model:saved})],'restore.model.json',{type:'application/json'}));
    const list=document.getElementById('modelAtelierParts');if(list&&saved.parts[0]){list.value=saved.parts[0].id;list.dispatchEvent(new Event('change',{bubbles:true}))}
    se577OriginalOpen();
   }catch(e){se577Result={ok:false,error:'restore: '+String(e).slice(0,500),prior:se577Result}}
  }
 }
 se552Open=function(){if(se577Started)return se577OriginalOpen();se577Started=true;se577Run()};
}
