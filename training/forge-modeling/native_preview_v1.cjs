'use strict';
// Native §E preview capture, for a dedicated disposable Model Studio browser only.
// The caller must boot a local source-pinned engine in a fresh, unauthenticated context.
// This module does not open a live project, publish an artifact or grant edit permissions.
const {createHash}=require('node:crypto');
const fs=require('node:fs/promises');
const path=require('node:path');
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const MAX=128*1024*1024;
function parseCandidate(raw){
 if(!Buffer.isBuffer(raw)||raw.length>MAX)throw Error('Native source budget exceeded');
 const doc=JSON.parse(raw.toString('utf8'));
 if(doc?.schema!=='swyrl-model-atelier-v1'||'model' in doc||!Array.isArray(doc.parts)||!doc.parts.length)throw Error('Expected native model at root');
 const ids=doc.parts.map(p=>p?.id);
 if(ids.some(id=>typeof id!=='string'||!id)||new Set(ids).size!==ids.length)throw Error('Invalid or duplicate part IDs');
 return {doc,ids:ids.sort(),sha256:hash(raw)};
}
async function captureNativePreview(page,raw,out,{isolatedScratch=false}={}){
 if(!isolatedScratch)throw Error('A disposable scratch session is required');
 const {doc,ids,sha256}=parseCandidate(raw);
 await fs.mkdir(out,{recursive:false});
 // The native engine owns part validation and rendering; no parallel mesh implementation.
 const installed=await page.evaluate(doc=>{
  const ws=window.SWYRL_ENGINE_WORKSPACES,render=window.SWYRL_ENGINE_MODEL_FORGE_RENDER;
  if(!ws?.modelerActive?.()||typeof ws.scratchModel!=='function'||!ws.scratchModel()||
     typeof ws.loadStandaloneModel!=='function'||typeof render?.validate!=='function')throw Error('Native scratch renderer unavailable');
  // Native snapshot is authoritative; this job requires the blank scratch fixture.
  const current=window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.snapshot?.();
  if(!current||current.document?.parts?.length!==0||ws.scratchModel()?.parts?.length!==0)throw Error('Scratch fixture must be empty');
  if(!render.validate(doc))throw Error('Native renderer rejected model');
  if(!ws.loadStandaloneModel(doc))throw Error('Native loader rejected model');
  return {build:window.SWRLZ_FORGE_BUILD?.version||null,ids:render.ids().sort()};
 },doc);
 if(!installed.build||JSON.stringify(installed.ids)!==JSON.stringify(ids))throw Error('Rendered part IDs or build mismatch');
 const views=[];
 for(const [name,preset] of [['front','front'],['side','right'],['rear','back'],['three-quarter','three']]){
  await page.evaluate(preset=>{
   const cam=window.SWYRL_ENGINE_MODEL_CAMERA,view=window.SWYRL_ENGINE_MODEL_VIEW;
   if(!cam?.inspect?.()?.ready||!view?.available&&!view?.inspect?.()?.available)throw Error('Native camera unavailable');
   if(!view.setMode('shaded'))throw Error('Native shading rejected');
   if(typeof cam.setView!=='function'||!cam.setView(preset))throw Error('Native camera rejected '+preset);
   if(typeof cam.frame!=='function'||!cam.frame('all',true))throw Error('Native framing failed');
  },preset);
  await page.waitForFunction(preset=>window.SWYRL_ENGINE_MODEL_CAMERA?.inspect?.()?.view===preset,preset);
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  const canvas=page.locator('#modelAtelierPanel canvas:visible');
  if(await canvas.count()!==1)throw Error('Native viewport canvas ambiguous');
  const image=await canvas.screenshot({type:'png',timeout:25000});
  if(image.length<100||image[0]!==137||image.toString('ascii',1,4)!=='PNG')throw Error('No PNG viewport evidence');
  const file=name+'.png';await fs.writeFile(path.join(out,file),image);
  views.push({view:name,file,sha256:hash(image)});
 }
 const receipt={schema:'swrlz-native-preview-v1',renderer:'§E',candidateSha256:sha256,build:installed.build,partIds:ids,views,visualReview:'pending',activeProjectApply:'not_run'};
 await fs.writeFile(path.join(out,'receipt.json'),JSON.stringify(receipt,null,2));
 return receipt;
}
module.exports={parseCandidate,captureNativePreview};
