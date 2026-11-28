
/* SE558_QA_ONLY: never ship this instrumented module. */
if(new URLSearchParams(location.search).get('serverqa')==='1'){
 let se558QAPass=null,se558QARunning=false;
 const originalInspect=window.SWYRL_ENGINE_UV_NUMBERING.inspect;
 window.SWYRL_ENGINE_UV_NUMBERING=Object.freeze({inspect:()=>{
  const value=originalInspect();
  return {...value,labels:se558QAPass?.ok?value.labels:0,functionalQA:se558QAPass};
 }});
 const qaAssert=(v,msg)=>{if(!v)throw Error('SE558 functional QA: '+msg);};
 const pause=ms=>new Promise(r=>setTimeout(r,ms));
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
 async function qaRun(host){
  const first=se551Target();qaAssert(first?.part?.topologyMesh,'starter not selected');
  const id=first.part.id, original=JSON.parse(JSON.stringify(first.part)), core=(await se555Imports()).core;
  const find=()=>model().parts.find(p=>p.id===id);
  const originalPartList=JSON.stringify(model().parts);
  const reselect=()=>{select(id);};
  const paint=document.createElement('canvas');paint.width=paint.height=512;
  const ctx=paint.getContext('2d'),img=ctx.createImageData(512,512);
  for(let y=0;y<512;y++)for(let x=0;x<512;x++){
   const i=(y*512+x)*4;img.data[i]=Math.floor(x/2);img.data[i+1]=Math.floor(y/2);img.data[i+2]=Math.floor((x+y)/4);img.data[i+3]=255;
  }
  ctx.putImageData(img,0,0);
  // A disposable fixture with deliberately under-packed existing UVs and known paint.
  checkpoint();
  first.part.topologyMesh.uvs=original.topologyMesh.uvs.map(x=>.06+x*.75);
  first.part.uvPaintPNG=paint.toDataURL('image/png');first.part.uvPaintOffset=[.125,.0625];
  // The fixture uses real native materials, not a Solid/diagnostic view clone.
  first.part.uvPaintSourceW=512;first.part.uvPaintSourceH=512;
  first.part.uvPaintSourceBytes=Math.floor(first.part.uvPaintPNG.split(',')[1].length*3/4)-(first.part.uvPaintPNG.endsWith('==')?2:first.part.uvPaintPNG.endsWith('=')?1:0);
  first.part.uvPaintMaxSize=0;
  atelierViewColors=true;atelierViewTextures=true;atelierViewMaterialOverrides.clear();
  qaAssert(window.SWYRL_ENGINE_VIEW_READABILITY_455.choose('shaded'),'Cannot enter Material view');
  signalEdited();reselect();
  const before=JSON.parse(JSON.stringify(find())), beforeList=JSON.stringify(model().parts);
  const expected=core.optimizeAnatomicalUV559(before.topologyMesh);
  qaAssert(expected.changed,'fixture must have measurable optimization');
  await pause(150);
  let result=null,confirmations=0;
  const originalOptimize=se557Optimize;
  const invoke=async(all,accept)=>{
   const b=host.querySelector('[data-se559-layout]');
   qaAssert(b&&!b.disabled,'optimization button missing');
   result=null;
   se557Optimize=function(...args){result=originalOptimize(...args);return result;};
   try{
    b.click();qaAssert(result,'button did not invoke optimizer');
    const status=host.querySelector('[data-se560-status]');
    qaAssert(status?.textContent.includes('Preparing'),'Visible preparing status missing');
    const prompt=host.querySelector('[data-se560-confirm]');
    for(let n=0;n<200&&prompt.hidden;n++){
     if(!b.disabled)throw Error('Optimizer exited without confirmation: '+status.textContent);
     await pause(50);
    }
    qaAssert(!prompt.hidden&&prompt.querySelector('[data-se560-prompt]').textContent.includes('Apply AI anatomical layout'),'In-panel confirmation missing: '+status.textContent);
    qaAssert(b.disabled,'Duplicate action not blocked');
    confirmations++;
    prompt.querySelector(accept?'[data-se560-apply]':'[data-se560-cancel]').click();
    const ok=await result;
    qaAssert(prompt.hidden&&!b.disabled,'Confirmation controls did not reset');
    qaAssert(status.textContent.includes(accept?'Applied anatomical layout':'Cancelled'),'Visible result missing: '+status.textContent);
    return ok;
   }finally{se557Optimize=originalOptimize;}
  };
  const state=()=>find();
  const verifyGeometry=(p)=>{
   qaAssert(same(p.topologyMesh.positions,before.topologyMesh.positions),'geometry positions changed');
   qaAssert(same(p.topologyMesh.indices,before.topologyMesh.indices),'geometry indices changed');
   const selected=se551Target(),uv=selected?.mesh?.geometry?.getAttribute('uv');
   qaAssert(uv&&uv.count*2===p.topologyMesh.uvs.length,'render UV count mismatch');
   for(let i=0;i<uv.count;i++)qaAssert(Math.abs(uv.getX(i)-p.topologyMesh.uvs[2*i])<1e-6&&Math.abs(uv.getY(i)-p.topologyMesh.uvs[2*i+1])<1e-6,'render UV buffer differs');
  };
  qaAssert(await invoke(false,false)===false,'cancel unexpectedly applied');
  qaAssert(JSON.stringify(model().parts)===beforeList&&confirmations===1,'cancel mutated model or skipped confirmation');
  qaAssert(await invoke(false,true)===true,'selected optimize failed');
  const after=JSON.parse(JSON.stringify(state()));
  qaAssert(!same(after.topologyMesh.uvs,before.topologyMesh.uvs),'UVs not changed');
  qaAssert(same(after.topologyMesh.uvs,expected.uvs),'applied UVs differ from numerical candidate');
  qaAssert(after.uvPaintPNG!==before.uvPaintPNG&&same(after.uvPaintOffset,[0,0]),'paint rebake or offset missing');
  reselect();verifyGeometry(after);
  // Independently sample the saved rebaked PNG at actual triangle interior pixels.
  const baked=new Image();baked.src=after.uvPaintPNG;await baked.decode();
  qaAssert(baked.width===512&&baked.height===512,'paint resolution changed');
  const target=document.createElement('canvas');target.width=target.height=512;
  const dc=target.getContext('2d');dc.drawImage(baked,0,0);
  const pixels=dc.getImageData(0,0,512,512).data;
  const uv0=before.topologyMesh.uvs,uv1=after.topologyMesh.uvs,ix=before.topologyMesh.indices;
  const area=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const wrap=v=>v-Math.floor(v);
  let samples=0,maxError=0;
  for(let k=0;k<ix.length;k+=3){
   const ids=ix.slice(k,k+3),t=ids.map(i=>[uv1[2*i]*512,(1-uv1[2*i+1])*512]);
   const x=Math.floor((t[0][0]+t[1][0]+t[2][0])/3),y=Math.floor((t[0][1]+t[1][1]+t[2][1])/3),q=[x+.5,y+.5];
   if(x<0||x>=512||y<0||y>=512)continue;
   const a=area(...t);if(Math.abs(a)<2)continue;
   const w=[area(t[1],t[2],q)/a,area(t[2],t[0],q)/a,area(t[0],t[1],q)/a];
   if(Math.min(...w)<.15)continue;
   const u=wrap(ids.reduce((s,i,j)=>s+uv0[i*2]*w[j],.125)),v=wrap(ids.reduce((s,i,j)=>s+uv0[i*2+1]*w[j],.0625));
   const sx=Math.min(511,Math.floor(u*512)),sy=Math.min(511,Math.floor((1-v)*512));
   const src=(sy*512+sx)*4,dst=(y*512+x)*4;
   for(let c=0;c<4;c++)maxError=Math.max(maxError,Math.abs(img.data[src+c]-pixels[dst+c]));
   samples++;
  }
  qaAssert(samples>=100&&maxError<=2,'paint surface sample mismatch: '+samples+' samples, max '+maxError);
  // Check the actual Three.js material after native model rebuild.
  let map;
  for(let n=0;n<30;n++){map=se551Target()?.mesh?.material?.map;if(map?.image?.width===512)break;await pause(100);}
  const actual=se551Target()?.mesh;
  const describeMap=m=>({width:m?.image?.width||null,height:m?.image?.height||null,offset:m?.offset?.toArray?.()||null,source:m?.image?.src?.slice(0,30)||null});
  qaAssert(map?.image?.width===512&&map.offset.x===0&&map.offset.y===0,'render texture not restored: '+JSON.stringify({view:atelierViewModeFor(state()),flags:atelierViewFlagsFor(state()),active:describeMap(map),original:describeMap(actual?.userData?.se455OriginalMaterial?.map),paintBytes:state().uvPaintPNG?.length,sourceWidth:state().uvPaintSourceW}));
  const gpu=document.createElement('canvas');gpu.width=gpu.height=512;const gc=gpu.getContext('2d');gc.drawImage(map.image,0,0);
  const actualPixels=gc.getImageData(0,0,512,512).data;
  qaAssert(actualPixels.every((v,i)=>v===pixels[i]),'rebuilt Three.js texture pixels differ from saved rebake');
  host.querySelector('[data-se551="undo"]').click();reselect();
  qaAssert(JSON.stringify(model().parts)===beforeList,'Undo did not restore exact UV and painted PNG');
  verifyGeometry(state());
  host.querySelector('[data-se551="redo"]').click();reselect();
  qaAssert(same(state(),after),'Redo did not restore applied UV and paint');
  host.querySelector('[data-se551="undo"]').click();reselect();
  // Undo from the original fixture, then use real starter UVs and real paint.
  host.querySelector('[data-se551="undo"]').click();reselect();
  qaAssert(JSON.stringify(model().parts)===originalPartList,'Fixture failed to restore starter');
  const actualExpected=core.optimizeAnatomicalUV559(state().topologyMesh);
  qaAssert(await invoke(false,true)===true,'Real starter anatomical apply failed');
  qaAssert(same(state().topologyMesh.uvs,actualExpected.uvs),'Real starter layout differs from audited output');
  const boxes=actualExpected.report.boxes;
  for(const id of [1,4])qaAssert(Math.abs(boxes[id].x+boxes[id].w/2-.5)<1e-8,'Face/chest centerline mismatch');
  qaAssert(Math.abs((boxes[21].x+boxes[22].x+boxes[22].w)/2-.5)<1e-8,'Leg centerline mismatch');
  qaAssert(Object.values(actualExpected.report.alignment).every(a=>a>.99999),'Upright orientation mismatch');
  const legend=host.querySelector('[data-se559-legend]');legend.open=true;
  const choices=legend.querySelectorAll('[data-se559-island]');qaAssert(choices.length===22,'Legend missing island IDs');
  choices[3].click();qaAssert(se551Selection?.ids?.length>0,'Legend failed to select island');
  se551Selection=null;
  // Verify the actual export canvas and produced PNG; suppress only the download action.
  const exportButton=host.querySelector('[data-se559-export]'),overlayButton=host.querySelector('[data-se563-overlay]');
  qaAssert(exportButton&&overlayButton,'Both export controls must exist');
  const originalBlob=HTMLCanvasElement.prototype.toBlob,originalClick=HTMLAnchorElement.prototype.click;
  let exportReceipt;
  try{
   const names=[];
   HTMLAnchorElement.prototype.click=function(){
    if(['se-ai-paint-guide-4096.png','se-ai-uv-overlay-4096.png'].includes(this.download)){names.push(this.download);return;}
    return originalClick.call(this);
   };
   const capture=(button,transparent)=>new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(Error('Export callback timeout')),12000);
    HTMLCanvasElement.prototype.toBlob=function(cb,type,...args){
     if(this.width!==4096||this.height!==4096)return originalBlob.call(this,cb,type,...args);
     const c=this.getContext('2d'),center=boxes[1],px=Math.round((center.x+center.w*.5)*4096),py=Math.round((1-center.y-center.h*.5)*4096);
     const inside=Array.from(c.getImageData(px,py,1,1).data),blank=Array.from(c.getImageData(0,0,1,1).data);
     const rgba=c.getImageData(0,0,4096,4096).data;
     let dark=0;
     // Count fully opaque dark outline pixels, rather than the background.
     for(let k=0;k<rgba.length;k+=4)if(rgba[k]<40&&rgba[k+1]<40&&rgba[k+2]<60&&rgba[k+3]===255)dark++;
     originalBlob.call(this,async blob=>{
      try{
       qaAssert(blob?.type==='image/png','Export failed');
       const data=new Uint8Array(await blob.arrayBuffer()),dv=new DataView(data.buffer);
       qaAssert(dv.getUint32(16)===4096&&dv.getUint32(20)===4096,'PNG resolution mismatch');
       qaAssert(transparent?inside[3]===0&&blank[3]===0:inside.every(x=>x===255)&&blank.every(x=>x===255),'Paint guide background/interior invalid');
       qaAssert(dark>30000,'Export outlines too faint or missing: '+dark);
       cb(blob);clearTimeout(timer);resolve({width:4096,height:4096,bytes:blob.size,darkPixels:dark});
      }catch(e){clearTimeout(timer);reject(e);}
     },type,...args);
    };
    button.click();
   });
   const white=await capture(exportButton,false),overlay=await capture(overlayButton,true);
   qaAssert(names.join(',')==='se-ai-paint-guide-4096.png,se-ai-uv-overlay-4096.png','Export filenames incorrect');
   qaAssert(white.darkPixels===overlay.darkPixels,'Export outlines differ between modes');
   exportReceipt={...white,whiteBackground:true,transparentInterior:true,overlayBytes:overlay.bytes,matchingOutlines:true};
  }finally{HTMLCanvasElement.prototype.toBlob=originalBlob;HTMLAnchorElement.prototype.click=originalClick;}
  // Leave only the disposable local starter with the new layout for the server screenshots.
  legend.open=false;se356UVPreviewSchedule();
  // Exercise the clean preview and texture-only modes with the actual editor controls.
  const geometryBeforePreview=JSON.stringify(model().parts);
  host.querySelector('[data-se561-preview="guide"]').click();
  qaAssert(window.SWYRL_ENGINE_UV_VISUAL_REVIEW.inspect().preview==='guide','Guide preview mode did not activate');
  const guideCanvas=host.querySelector('#se356UVCanvas'),gc2=guideCanvas.getContext('2d');
  // Sample unoccupied interior pixels, not the rounded canvas corner or
  // anti-aliased boundary. Wait for a stable rendered frame, not fixed sleep.
  const blankUV=[],clearance=4/guideCanvas.width;
  // Compute samples outside audited chart bounding boxes, including a four
  // pixel safety margin. This remains valid for different packing scales.
  for(let row=1;row<10;row++)for(let col=1;col<10;col++){
   const u=col/10,v=row/10;
   if(Object.values(boxes).every(b=>u<b.x-clearance||u>b.x+b.w+clearance||v<b.y-clearance||v>b.y+b.h+clearance))blankUV.push([u,v]);
  }
  qaAssert(blankUV.length>=4,'Insufficient known blank guide sample locations');
  const readGuide=()=>blankUV.map(([u,v])=>Array.from(gc2.getImageData(Math.floor(u*guideCanvas.width),Math.floor((1-v)*guideCanvas.height),1,1).data));
  const matches=ps=>ps.every(p=>Math.abs(p[0]-248)<=2&&Math.abs(p[1]-250)<=2&&Math.abs(p[2]-252)<=2&&p[3]===255);
  let stable=0,pixelsRead=[];
  for(let n=0;n<50&&stable<3;n++){
   await new Promise(r=>requestAnimationFrame(r));
   pixelsRead=readGuide();stable=matches(pixelsRead)?stable+1:0;
  }
  qaAssert(stable>=3,'Guide preview background not stable: '+JSON.stringify(pixelsRead));
  const guidePixels=gc2.getImageData(0,0,guideCanvas.width,guideCanvas.height).data;
  let dark=0,white=0;
  for(let k=0;k<guidePixels.length;k+=4){if(guidePixels[k]<150&&guidePixels[k+1]<150&&guidePixels[k+2]<150)dark++;if(guidePixels[k]>=246&&guidePixels[k+1]>=248&&guidePixels[k+2]>=250)white++;}
  qaAssert(dark>=100&&white>guideCanvas.width*guideCanvas.height*.85,'Guide outlines/background coverage invalid: '+JSON.stringify({dark,white}));
  host.querySelector('[data-se561-preview="texture"]').click();
  qaAssert(window.SWYRL_ENGINE_UV_VISUAL_REVIEW.inspect().preview==='texture','Texture-only mode did not activate');
  // Verify actual displayed paint rather than just the selected preview flag.
  const painted=state(),expectedImg=new Image();expectedImg.src=painted.uvPaintPNG;await expectedImg.decode();
  const expectedCanvas=document.createElement('canvas');expectedCanvas.width=expectedCanvas.height=guideCanvas.width;
  const exp=expectedCanvas.getContext('2d'),side=expectedCanvas.width;
  exp.drawImage(expectedImg,0,0,side,side);
  const ref=exp.getImageData(0,0,side,side).data,locations=[];
  for(let y=12;y<side-12;y+=23)for(let x=12;x<side-12;x+=23){
   const k=(y*side+x)*4;
   if(ref[k+3]===255&&Math.abs(ref[k]-248)+Math.abs(ref[k+1]-250)+Math.abs(ref[k+2]-252)>20)locations.push(k);
  }
  qaAssert(locations.length>=20,'Insufficient opaque painted texture samples');
  let textureError=Infinity;
  for(let n=0;n<50;n++){
   await new Promise(r=>requestAnimationFrame(r));
   const shown=gc2.getImageData(0,0,side,side).data;
   textureError=locations.reduce((max,k)=>Math.max(max,Math.abs(shown[k]-ref[k]),Math.abs(shown[k+1]-ref[k+1]),Math.abs(shown[k+2]-ref[k+2])),0);
   if(textureError<=2)break;
  }
  qaAssert(textureError<=2,'Texture-only canvas differs from actual painted PNG: '+textureError);
  host.querySelector('[data-se561-preview="editor"]').click();await pause(120);
  qaAssert(JSON.stringify(model().parts)===geometryBeforePreview,'Display mode mutated saved model');
  qaAssert(se561FrameReference(),'Reference framing failed: '+JSON.stringify(se561FrameReceipt));
  qaAssert(se561FrameReceipt.clearancePx>=-2,'Reference model still clipped by controls');
  se561DeclutterLabels();
  const review=window.SWYRL_ENGINE_UV_VISUAL_REVIEW.inspect();
  qaAssert(review.visibleLabels>=1&&review.visibleLabels<=review.totalLabels&&review.totalLabels===22,'Label visibility mismatch');

  await pause(100);
  host.querySelector('[data-se551="fit"]').click();await pause(100);
  const canvas=host.querySelector('#se356UVCanvas'),cv=canvas.getBoundingClientRect(),vp=canvas.parentElement.getBoundingClientRect();
  const centerError=Math.abs((cv.left+cv.right-vp.left-vp.right)/2);
  qaAssert(centerError<=3&&cv.width<=vp.width+1&&cv.bottom<=host.getBoundingClientRect().bottom+1,'atlas fit/centering failed');
  if(innerWidth<=700&&innerHeight>=700)qaAssert(cv.width>=Math.min(340,innerWidth*.83),'Mobile atlas too small: '+cv.width);
  se561SetPreview('guide');
  return {ok:true,cancel:true,apply:true,undo:true,redo:true,anatomicalLayout:true,visualReview:true,guideStableFrames:stable,guideDarkPixels:dark,guideBlankSamples:blankUV.length,texturePreviewSamples:locations.length,texturePreviewMaxError:textureError,referenceClearancePx:se561FrameReceipt.clearancePx,visibleLabels:review.visibleLabels,visibleConfirmation:true,visibleProgress:true,visibleResult:true,geometryPreserved:true,paintSamples:samples,maxPaintChannelError:maxError,renderTexture:true,restoredOriginal:true,centerErrorPx:centerError,atlasSizePx:cv.width,exportReceipt,coverage:actualExpected.report.packing.candidateTriangleArea,legendCount:choices.length};
 }
 const open=se552Open;
 se552Open=function(){
  open();if(se558QARunning)return;
  const host=se552Portal?.host;if(!host)return;se558QARunning=true;
  const report=document.createElement('span');report.style.cssText='font-weight:bold;color:#f6df91;padding:6px';report.textContent='QA running';host.children[0].append(report);
  const blocker=host.querySelector('[data-se556-model]');if(blocker)blocker.disabled=true;
  qaRun(host).then(r=>{se558QAPass=r;report.textContent='AI UV QA PASS · paint '+r.paintSamples+' samples · undo/redo · centered';report.style.color='#80e6b2';}).catch(e=>{se558QAPass={ok:false,error:String(e)};report.textContent=String(e);report.style.color='#ff8a8a';setTimeout(()=>{throw e},0);}).finally(()=>{if(blocker)blocker.disabled=false;se552ModelRegions(se551Target());se356UVPreviewSchedule();});
 };
}
/* SE558_QA_ONLY_END */
