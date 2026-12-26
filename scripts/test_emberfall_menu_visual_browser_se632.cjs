'use strict';
const fs=require('fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),{chromium}=require('playwright');
const root=path.resolve(process.argv[2],'overlay'),out=path.resolve(process.argv[3]),origin='https://swrlz-engine.duckdns.org';
const files=Object.fromEntries(['index.html','modeler.html','swrlz-engine-v11.552.js'].map(k=>[k,fs.readFileSync(path.join(root,k))]));
const hashes=Object.fromEntries(Object.entries(files).map(([k,v])=>[k,crypto.createHash('sha256').update(v).digest('hex')]));
(async()=>{
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_BIN||chromium.executablePath(),args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-rasterization']});
 const results=[];
 try{for(const mobile of [true,false]){
  const width=mobile?412:1200,height=mobile?915:900,reduced=!mobile,context=await browser.newContext({viewport:{width,height},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,serviceWorkers:'block',reducedMotion:reduced?'reduce':'no-preference'}),p=await context.newPage(),errors=[],shaderErrors=[];
  p.on('pageerror',e=>{errors.push(String(e));console.log('PAGE ERROR',String(e))});p.on('console',m=>{if(/shader error|VALIDATE_STATUS|program error|WebGLProgram: Shader Error/i.test(m.text())){shaderErrors.push(m.text());console.log('SHADER',m.text().slice(0,1000))}});
  p.on('dialog',d=>void d.accept());
  await p.addInitScript(()=>{try{localStorage.setItem('swyrl.engine.performance.v1',JSON.stringify({preset:'custom',renderScale:.5,shadows:false,shadowSize:512,maxFps:30}))}catch{}});
  await p.route('**/*',r=>{const u=new URL(r.request().url()),name=u.pathname.replace(/^\/+/, '');if(u.origin===origin&&files[name])return r.fulfill({body:files[name],contentType:name.endsWith('.html')?'text/html':'application/javascript'});if(r.request().resourceType()==='document')return r.fulfill({body:'<!doctype html><html></html>',contentType:'text/html'});return r.fulfill({status:404})});
  const wait=async fn=>p.waitForFunction(fn,null,{timeout:120000,polling:250});
  const state=()=>p.evaluate(()=>window.SWYRL_ENGINE_EMBERFALL_MENU?.inspect?.().visual);
  await p.goto(origin+(mobile?'/modeler.html':'/index.html'),{waitUntil:'domcontentloaded',timeout:120000});
  await wait(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&document.getElementById('se476StartupGate'));
  await wait(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished||document.getElementById('se476ContinueLocal')?.getClientRects().length>0);
  if(!await p.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished))await p.locator('#se476ContinueLocal').click();
  await wait(()=>document.getElementById('se476StartupGate')?.hidden===true&&document.documentElement.classList.contains('se127-editor-ready'));
  if(await p.locator('#seReleaseNotesDialog[open]').count())await p.locator('#seReleaseNotesClose').click();
  if(mobile){await p.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-starter').click();document.getElementById('se236StarterTab-games')?.click()})}
  const launch=p.locator(mobile?'#ef628HubMenu':'#ef628LaunchMenu');await launch.scrollIntoViewIfNeeded();await (mobile?launch.tap():launch.click());
  await wait(()=>{const v=window.SWYRL_ENGINE_EMBERFALL_MENU?.inspect?.().visual;return v?.active&&v.context&&v.mode==='main'&&v.render.triangles>100});
  const first=await state();
  assert(first.created===1&&first.render.triangles<60000&&first.render.calls<400);
  if(reduced){assert(!first.loop);await p.waitForTimeout(450);const second=await state();assert(!second.loop&&second.frames-first.frames<=3)}
  else{assert(first.loop);await p.waitForFunction(n=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().visual.frames>n,first.frames,{timeout:30000});}
  const main=await state();await p.screenshot({path:path.join(out,mobile?'animated-title-mobile.png':'animated-title-desktop.png'),timeout:120000});
  const single=p.locator('#ef628SinglePlayer');const b=await single.boundingBox();assert(b.width>=44&&b.height>=44&&b.x>=0&&b.x+b.width<=width+1);
  await single.click();await wait(()=>{const v=window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().visual;return v.mode==='select'&&v.context&&v.render.triangles>100&&document.getElementById('ef630PreviewStatus').textContent.includes('Connect your authorized Drive')});
  const sel=await state();const layout=await p.evaluate(()=>{const dialog=document.getElementById('ef628GameMenu'),host=document.getElementById('ef630HeroScene'),canvas=host.querySelector('canvas'),rail=document.getElementById('ef628Select'),start=document.getElementById('ef628StartGame'),overlay=document.getElementById('ef630HeroPreview'),frame=dialog.querySelector('.ef628-frame');const box=e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}};return{direct:host.parentElement===dialog,canvas:box(canvas),host:box(host),rail:box(rail),start:box(start),overlayBorder:getComputedStyle(overlay).borderTopWidth,frameBorder:getComputedStyle(frame).borderTopWidth,position:getComputedStyle(host).position,viewport:{width:innerWidth,height:innerHeight}}});assert(layout.direct&&layout.position==='fixed',JSON.stringify(layout));for(const box of [layout.host,layout.canvas])assert(Math.abs(box.x)<=1&&Math.abs(box.y)<=1&&box.width>=layout.viewport.width-1&&box.height>=layout.viewport.height-1,JSON.stringify(layout));assert(layout.rail.x<=1&&layout.rail.width<=layout.viewport.width*.48&&layout.rail.height>0,JSON.stringify(layout));assert(layout.start.height>=44&&layout.start.x>=layout.rail.x-1&&layout.start.x+layout.start.width<=layout.rail.x+layout.rail.width+1,JSON.stringify(layout));assert.equal(layout.overlayBorder,'0px');assert.equal(layout.frameBorder,'0px');assert.equal(sel.ready,false);assert.equal(sel.hero,null);assert.equal(sel.created,1);assert.equal(sel.cache.bytes,0);assert(reduced?!sel.loop:sel.loop);
  await p.screenshot({path:path.join(out,mobile?'select-fallback-mobile.png':'select-fallback-desktop.png'),timeout:120000});
  await p.locator('#ef628Name').fill('Demo');await p.locator('#ef628Create').click();assert(await p.locator('#ef628StartGame').isEnabled());assert.equal(await p.locator('#ef628Profiles .ef628-row').count(),1);
  await p.locator('#ef628Exit').click({timeout:120000,noWaitAfter:true});
  await wait(()=>{const v=window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().visual;return !v.active&&!v.context&&!v.loop&&!v.loading&&v.cache.bytes===0});
  const closed=await state();assert(closed.created===closed.disposed);await p.waitForTimeout(500);assert.equal((await state()).frames,closed.frames);
  assert.deepEqual(errors,[]);assert.deepEqual(shaderErrors,[]);
  results.push({mobile,reduced,hashes,animated:!reduced,reducedMotionHonored:reduced,main,selection:sel,layout,fullWorldCanvas:true,closed,noOrphanFrames:true,disconnectedFallback:true,profileCreationRetained:true,errors,shaderErrors});await context.close();
 }
 fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify(results,null,2));console.log('PASS animated title geometry, mobile layout, reduced motion, disconnected native preview fallback, profile create and cleanup');
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
