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
  const fixture=path.resolve(process.argv[4]);await page.locator('#modelAtelierImportFile').setInputFiles(fixture);
  await wait(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518?.available());
  const measure=()=>page.evaluate(()=>{const rect=(s)=>{const el=document.querySelector(s);if(!el)return null;const b=el.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,bottom:b.bottom,right:b.right,visible:!!el.getClientRects().length&&getComputedStyle(el).display!=='none',display:getComputedStyle(el).display,parent:el.parentElement?.className};};return {viewport:rect('#modelAtelierViewport'),canvas:rect('#modelAtelierViewport canvas'),pose:rect('#sePoseLab'),rig:rect('#modelAtelierRigStudio'),controls:rect('.atelier-viewport-controls'),scene:rect('.atelier-scene'),aspect:window.SWYRL_ENGINE_MODEL_CAMERA.inspect().aspect};});
  const full=await measure();console.log('FULL',JSON.stringify(full));await select('pose');
  await wait(()=>document.querySelector('#sePoseLab')?.getClientRects().length);await page.waitForTimeout(300);const pose=await measure();console.log('POSE',JSON.stringify(pose));await shoot('pose-dock');
  await page.locator('#sePoseLab [data-pl=joint]').selectOption('head');assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.joint),'head');
  const canvas=page.locator('#modelAtelierViewport canvas');const b=await canvas.boundingBox();const p1=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect().position);
  const x=b.x+b.width*.7,y=b.y+b.height*.55;await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+25,y+8,{steps:4});await page.mouse.up();await page.waitForTimeout(300);
  const p2=await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_CAMERA.inspect().position);assert.notDeepEqual(p1,p2);
  await page.locator('#sePoseLab [data-pl=close]').click();await wait(()=>!document.querySelector('#sePoseLab'));await page.waitForTimeout(300);const restored=await measure();console.log('RESTORED',JSON.stringify(restored));
  await select('rig');await page.locator('#seLabControls').click();await wait(()=>document.querySelector('#modelAtelierRigStudio')?.getClientRects().length);await page.waitForTimeout(300);const rig=await measure();console.log('RIG',JSON.stringify(rig));await shoot('rig-dock');
  await select('animate');await page.locator('#seLabControls').click();await wait(()=>document.querySelector('#modelAtelierRigStudio')?.getClientRects().length);await page.waitForTimeout(300);const anim=await measure();console.log('ANIM',JSON.stringify(anim));await shoot('animation-dock');
  assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_RIG_ACCESS_518.joint),'head');
  assert.deepEqual(errors,[]);
  const nonOverlap=(v,p)=>v&&p&&v.height>=180&&v.bottom<=p.y+2;
  assert(nonOverlap(pose.viewport,pose.pose)&&nonOverlap(rig.viewport,rig.rig)&&nonOverlap(anim.viewport,anim.rig),JSON.stringify({pose,rig,anim}));
  assert(restored.viewport.height>pose.viewport.height);
  const receipt={result:'PASS',full,pose,restored,rig,anim,html:sha(html),runtime:sha(js),isolated:true,pageErrors:errors};fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify(receipt,null,2));console.log('PASS_R04',JSON.stringify(receipt));
 }finally{await context.close();await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
