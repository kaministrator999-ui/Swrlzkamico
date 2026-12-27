'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const {chromium}=require('playwright');
const overlay=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]),origin='https://swrlz-engine.duckdns.org';
const html=fs.readFileSync(path.join(overlay,'modeler.html')),js=fs.readFileSync(path.join(overlay,'swrlz-engine-v11.552.js'));
fs.mkdirSync(out,{recursive:true});
const sha=v=>crypto.createHash('sha256').update(v).digest('hex');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE||chromium.executablePath(),args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-rasterization']});
 const context=await browser.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,hasTouch:true,isMobile:true,reducedMotion:'reduce',serviceWorkers:'block'});
 const page=await context.newPage(),errors=[],requests=[],states=[];
 page.on('pageerror',e=>{errors.push(String(e));console.log('PAGE_ERROR',String(e))});
 await page.route('**/*',async r=>{
   const u=new URL(r.request().url());requests.push([u.origin,u.pathname]);
   if(u.origin===origin){
    if(['/','/modeler.html','/index.html'].includes(u.pathname))return r.fulfill({status:200,body:html,contentType:'text/html'});
    if(u.pathname.endsWith('/swrlz-engine-v11.552.js'))return r.fulfill({status:200,body:js,contentType:'text/javascript'});
    const rel=u.pathname.replace(/^\//,'');
    if(['assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs'].includes(rel)&&fs.existsSync(path.join(overlay,rel)))return r.fulfill({status:200,body:fs.readFileSync(path.join(overlay,rel)),contentType:'text/javascript'});
    if(u.pathname==='/favicon.ico')return r.fulfill({status:204,body:''});
   }
   if(r.request().resourceType()==='document')return r.fulfill({status:200,body:'<html><body></body></html>',contentType:'text/html'});
   return r.fulfill({status:404,body:'',contentType:'text/plain'});
 });
 const wait=(fn,arg)=>page.waitForFunction(fn,arg,{timeout:90000});
 const pointer=async loc=>{
   await loc.waitFor({state:'visible',timeout:60000});await loc.scrollIntoViewIfNeeded();
   const b=await loc.boundingBox();assert(b&&b.width>=30&&b.height>=30,JSON.stringify(b));
   const x=b.x+b.width/2,y=b.y+b.height/2;
   assert(await loc.evaluate((e,{x,y})=>{const h=document.elementFromPoint(x,y);return h===e||e.contains(h)},{x,y}),"Obstructed control "+await loc.getAttribute('id'));
   await page.mouse.click(x,y);
 };
 const inspect=()=>page.evaluate(()=>window.SWYRL_ENGINE_WHEELY_562.inspect());
 const shoot=async name=>{await page.screenshot({path:path.join(out,name+'.png'),animations:'disabled',timeout:90000});console.log('CAPTURED',name)};
 const open=async()=>{
   await pointer(page.locator('#swWheelyLaunch'));await wait(()=>document.querySelector('#swWheely')?.classList.contains('sw-open'));await wait(()=>document.querySelector('#swWheely').dataset.seStudioView==='directory');
 };
 const select=async(id)=>{
   await open();const b=page.locator('#swWheely [data-studio-id="'+id+'"]');await pointer(b);
   await wait(id=>window.SWYRL_ENGINE_WHEELY_562.inspect().studio===id,id);
   const s=await inspect();assert.equal(s.studio,id);console.log('STUDIO',id,JSON.stringify(s));
   return s;
 };
 try{
  await page.goto(origin+'/modeler.html',{waitUntil:'domcontentloaded',timeout:120000});
  await wait(()=>window.SWYRL_ENGINE_WHEELY_562?.inspect?.().mounted===true);
  await wait(()=>document.querySelector('#se476ContinueLocal')?.getClientRects().length||document.querySelector('#se476OfflineContinue')?.getClientRects().length||document.getElementById('se476StartupGate')?.hidden);
  if(!await page.locator('#se476StartupGate').evaluate(e=>e.hidden)){const b=await page.locator('#se476ContinueLocal').isVisible()?page.locator('#se476ContinueLocal'):page.locator('#se476OfflineContinue');await b.click({timeout:60000})}
  await wait(()=>document.getElementById('se476StartupGate')?.hidden&&document.querySelector('#swWheelyLaunch')?.getClientRects().length);
  await select('modeler');await page.waitForTimeout(800);
  const fixture=path.resolve(process.argv[4]),asset=JSON.parse(fs.readFileSync(fixture,'utf8'));
  const before=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect());
  await page.locator('#modelAtelierImportFile').setInputFiles(fixture);
  await wait(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518?.available()||document.querySelector('#modelAtelierStatus')?.textContent.includes('Import rejected'));
  console.log('IMPORT_STATUS',await page.locator('#modelAtelierStatus').textContent());assert(await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518?.available()));
  const rigState=()=>page.evaluate(()=>{const a=window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518,r=a.rig();return {schema:r.schema,bones:r.bones.length,clips:Object.keys(r.clips),activeClip:r.activeClip,joint:a.joint,playing:a.playing,poseLibrary:r.poseLibrary?.map(x=>x.label)||[],pose:r.pose}});
  const imported=await rigState(),after=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect());
  assert.equal(imported.bones,asset.rigging.bones.length);assert.deepEqual(imported.clips,Object.keys(asset.rigging.clips));assert.equal(imported.activeClip,asset.rigging.activeClip);assert(after.distance<before.distance,JSON.stringify({before:before.distance,after:after.distance}));
  console.log('IMPORTED',JSON.stringify({bones:imported.bones,clips:imported.clips,beforeDistance:before.distance,afterDistance:after.distance,target:after.target}));
  await shoot('model-import-framed');
  await select('rig');assert.equal((await rigState()).bones,imported.bones);
  await select('pose');await wait(()=>document.querySelector('#sePoseLab [data-pl=joint]')?.getClientRects().length);
  const joint=asset.rigging.bones.find(b=>b.id==='head')?.id||asset.rigging.bones[8].id;
  await page.locator('#sePoseLab [data-pl=joint]').selectOption(joint);await wait(j=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.joint===j,joint);
  const initialRotation=await page.locator('#sePoseLab [data-pl=x]').inputValue();
  await page.locator('#sePoseLab [data-pl=x]').press('ArrowRight');
  assert.notEqual(await page.locator('#sePoseLab [data-pl=x]').inputValue(),initialRotation);
  const poseName='R03 local QA pose';
  await page.locator('#sePoseLab [data-pl=name]').fill(poseName);
  await page.locator('#sePoseLab [data-pl=save]').click();
  await wait(n=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.rig().poseLibrary?.some(x=>x.label===n),poseName);
  await shoot('pose-save');
  await select('animate');assert.equal((await rigState()).joint,joint);assert.equal((await rigState()).activeClip,imported.activeClip);
  await pointer(page.locator('#seStudioToolLaunch'));await wait(()=>!document.querySelector('#seStudioToolWheel').hidden);
  assert(await page.locator('#seStudioToolWheel [aria-label="Play clip"]').isEnabled());
  await pointer(page.locator('#seStudioToolWheel [aria-label="Play clip"]'));await wait(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.playing);
  await pointer(page.locator('#seStudioToolLaunch'));await wait(()=>!document.querySelector('#seStudioToolWheel').hidden);
  await pointer(page.locator('#seStudioToolWheel [aria-label="Stop clip"]'));await wait(()=>!window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.playing);
  await select('pose');await wait(()=>document.querySelector('#sePoseLab [data-pl=joint]')?.getClientRects().length);
  assert.equal(await page.locator('#sePoseLab [data-pl=joint]').inputValue(),joint);
  assert((await rigState()).poseLibrary.includes(poseName));
  const result=await rigState();assert.deepEqual(result.clips,imported.clips);assert.equal(result.bones,imported.bones);
  await select('modeler');assert.equal((await rigState()).joint,joint);
  await shoot('model-return');
  // An invalid direct native file must reject without altering any already-loaded
  // model, rig, clips, pose library, or current view.
  const beforeBad=await rigState(),camBeforeBad=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect());
  await page.locator('#modelAtelierImportFile').setInputFiles({name:'invalid-native.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({schema:'swyrl-model-atelier-v1',parts:'not-an-array'}))});
  await wait(()=>document.querySelector('#modelAtelierStatus')?.textContent.includes('Import rejected'));
  assert.deepEqual(await rigState(),beforeBad);
  const camAfterBad=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect());assert.equal(camAfterBad.distance,camBeforeBad.distance);
  console.log('INVALID_DIRECT_REJECTED',await page.locator('#modelAtelierStatus').textContent());
  // Existing wrapped native export is generated by the actual legacy file action.
  // Download and read the file, not internal JS state. Re-import into the modeler
  // through the same native file input. This proves durable file round-trip; it is
  // not a Drive/cloud save or a fresh application process.
  const exportPromise=page.waitForEvent('download',{timeout:90000});
  await page.locator('#modelAtelierExport').evaluate(e=>e.click());
  const downloaded=await exportPromise,savePath=path.join(out,'local-native-roundtrip.json');await downloaded.saveAs(savePath);
  const saved=JSON.parse(fs.readFileSync(savePath,'utf8')),savedRig=saved.model?.rigging;
  assert.equal(saved.schema,'swyrl-model-atelier-v1');assert(savedRig?.poseLibrary?.some(p=>p.label===poseName));assert.equal(savedRig.bones.length,asset.rigging.bones.length);
  // Clear the status before re-import to ensure we witness new success.
  await page.locator('#modelAtelierImportFile').setInputFiles(savePath);
  await wait(()=>document.querySelector('#modelAtelierStatus')?.textContent.includes('Validated model, poses'));
  const reopened=await rigState();assert(reopened.poseLibrary.includes(poseName));assert.deepEqual(reopened.clips,imported.clips);assert.equal(reopened.activeClip,imported.activeClip);
  console.log('WRAPPED_ROUNDTRIP_OK',JSON.stringify({bytes:fs.statSync(savePath).size,bones:reopened.bones,clips:reopened.clips.length,savedPose:poseName}));
  fs.unlinkSync(savePath); // private source stays local, no need to duplicate it in evidence

  assert.deepEqual(errors,[]);
  const receipt={result:'PASS',runtime:sha(js),html:sha(html),fixture:{sha256:sha(fs.readFileSync(fixture)),bytes:fs.statSync(fixture).size,bones:imported.bones,clips:imported.clips},camera:{before:before.distance,after:after.distance,target:after.target},nativeActions:['Import direct JSON','Select joint in Pose Lab','Save named pose','Play clip','Stop clip','Return to Model Studio','Reject invalid direct native JSON without mutating loaded rig','Export native wrapper and re-import saved pose'],joint,poseName,activeClip:result.activeClip,pageErrors:errors,scope:'isolated local browser, private native fixture not uploaded, no production or credentials'};
  fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify(receipt,null,2));console.log('PASS_R03',JSON.stringify(receipt));
 }finally{await context.close();await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
