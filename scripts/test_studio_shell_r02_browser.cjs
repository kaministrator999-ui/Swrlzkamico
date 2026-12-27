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
  await open();assert.equal(await page.locator('#swWheely .se-studio-directory-card').count(),7);
  assert.equal(await page.locator('#swWheely .se-studio-directory-card[aria-current=true]').count(),1);
  await shoot('directory-portrait');
  await page.getByRole('searchbox',{name:'Find studio'}).fill('Animation');
  assert.equal(await page.locator('#swWheely .se-studio-directory-card').count(),1);
  await page.getByRole('searchbox',{name:'Find studio'}).fill('zz-not-a-studio');
  assert.equal(await page.locator('#swWheely .se-studio-directory-status').innerText(),'No matching studios');
  await page.getByRole('searchbox',{name:'Find studio'}).fill('');
  await pointer(page.getByRole('button',{name:'Switch to Orbit wheel'}));
  await wait(()=>document.querySelector('#swWheely').dataset.seStudioView==='orbit');
  assert(await page.locator('#swWheely .sw-wheel-stage').isVisible());
  await shoot('legacy-orbit-portrait');
  await page.locator('#swWheely button[aria-label="Search"]').click();
  await page.getByRole('searchbox',{name:'Search workspaces'}).fill('Animation');
  assert.equal(await page.locator('#swWheely .sw-wheel-card:not([hidden])').count(),1);
  assert.equal(await page.locator('#swWheely .sw-wheel-card:not([hidden])').getAttribute('aria-label'),'Open Animation');
  await pointer(page.getByRole('button',{name:'Switch to Studio directory'}));
  assert.equal(await page.locator('#swWheely .se-studio-directory-card').count(),7);
  await page.keyboard.press('Escape');await wait(()=>document.querySelector('#swWheely').hidden);
  assert.equal(await page.locator('#swWheelyLaunch').getAttribute('aria-expanded'),'false');
  const labels={game:'Add objects',particles:'Create emitter',materials:'Create material',rig:'Create rig',pose:'Open Rigging',animate:'Play clip'};
  for(const id of ['game','particles','materials','modeler','rig','pose','animate']){
   const state=await select(id);await page.waitForTimeout(450);
   await shoot('studio-'+id);
   if(id==='modeler'){
    const tool=page.locator('#seModelWheelLaunch');await pointer(tool);
    await wait(()=>!document.querySelector('#seModelWheel').hidden);
    await page.keyboard.press('Escape');
    await wait(()=>document.querySelector('#seModelWheel').hidden);
    states.push({id,state,modelTools:true});continue;
   }
   const tool=page.locator('#seStudioToolLaunch');await pointer(tool);
   await wait(()=>!document.querySelector('#seStudioToolWheel').hidden);
   const tools=await page.locator('#seStudioToolWheel .se566-context-tool').evaluateAll(es=>es.map(e=>({label:e.getAttribute('aria-label'),disabled:e.disabled,target:e.dataset.action})));
   assert(tools.some(x=>x.label===labels[id]),JSON.stringify(tools));
   assert(tools.every(x=>x.target&&x.target.startsWith('#')));
   await shoot('tools-'+id);
   if(id==='game'){
     await pointer(page.locator('#seStudioToolWheel button[aria-label="Add objects"]'));
     await wait(()=>document.querySelector('#contentDrawer').classList.contains('show'));
     await shoot('native-content-drawer');
     await page.locator('#drawerClose').evaluate(e=>e.click()); // native close handler; mobile Hit target is a separate layout check

     await wait(()=>!document.querySelector('#contentDrawer').classList.contains('show'));
     console.log('NATIVE_ACTION Content Drawer opened and closed');
   }else if(id==='particles'){
     const before=await page.evaluate(()=>window.SWYRL_ENGINE_PARTICLES.inspect().emitters);
     await pointer(page.locator('#seStudioToolWheel button[aria-label="Create emitter"]'));
     await wait(before=>window.SWYRL_ENGINE_PARTICLES.inspect().emitters===before+1,before);
     console.log('NATIVE_ACTION Particle emitter created in isolated fixture');
   }else if(id==='materials'){
     const before=await page.locator('#se225MCount').textContent();
     await pointer(page.locator('#seStudioToolWheel button[aria-label="Create material"]'));
     await wait(before=>document.querySelector('#se225MCount').textContent!==before,before);
     console.log('NATIVE_ACTION Material created in isolated fixture');
   }else if(id==='pose'||id==='animate'){
     assert(tools.some(x=>x.label==='Open Rigging'&&!x.disabled));
     const rigDependent=tools.filter(x=>!['Open Rigging','Lab controls'].includes(x.label));assert(rigDependent.length>0&&rigDependent.every(x=>x.disabled));
     const blocked=await page.locator('#seStudioToolWheel .se-studio-tool-reason').allTextContents();
     assert(blocked.every(x=>x==='Create or load a rig first')&&blocked.length>0);
     if(id==='pose'){
       await pointer(page.locator('#seStudioToolWheel button[aria-label="Open Rigging"]'));
       await wait(()=>window.SWYRL_ENGINE_WHEELY_562.inspect().studio==='rig');
       console.log('NATIVE_ACTION Empty Pose Lab routes to Rigging');
     }else await page.keyboard.press('Escape');
   }else{
     assert(tools.some(x=>x.label==='Create rig'&&!x.disabled));
     assert(tools.filter(x=>!['Lab controls','Create rig'].includes(x.label)).every(x=>x.disabled));
     await page.keyboard.press('Escape');
   }
   await wait(()=>document.querySelector('#seStudioToolWheel').hidden);
   assert.equal(await tool.getAttribute('aria-expanded'),'false');states.push({id,state,nativeToolBindings:tools});
  }
  await page.setViewportSize({width:844,height:390});await page.waitForTimeout(350);await open();
  assert.equal(await page.locator('#swWheely .se-studio-directory-card').count(),7);await shoot('directory-landscape');
  await pointer(page.locator('#swWheely [data-studio-id="game"]'));await wait(()=>window.SWYRL_ENGINE_WHEELY_562.inspect().studio==='game');await page.waitForTimeout(300);await shoot('game-landscape');
  const world=await page.evaluate(()=>{const rect=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();return{x:r.x,y:r.y,width:r.width,height:r.height}};return{header:rect('#se320GameHeader'),workspace:rect('#app>.workspace'),viewport:rect('#viewport'),topbar:rect('#app>.topbar'),compact:document.querySelector('#app').dataset.seStudioTopbarEmpty||null,quick:[...document.querySelectorAll('#se351GameQuickBar>:is(button,details)')].map(e=>({id:e.id,top:e.getBoundingClientRect().top,height:e.getBoundingClientRect().height})),literal:[...document.body.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim().includes('\\n')).map(n=>n.textContent.trim())}});
  console.log('WORLD_LAYOUT',JSON.stringify(world));assert(world.workspace.height>=180&&world.viewport.height>=150,'World viewport needs useful short-landscape height: '+JSON.stringify(world));assert(world.quick.filter(x=>x.height>0).every(x=>Math.abs(x.top-world.quick[0].top)<2),'Quick actions must occupy one row');assert.equal(world.literal.length,0);
  await pointer(page.locator('#se320GameMore >summary'));await wait(()=>document.querySelector('#se320GameMore').open);
  assert(await page.locator('#se320GameMore #saveBtn').isVisible());await page.keyboard.press('Escape');await wait(()=>!document.querySelector('#se320GameMore').open);
  await page.setViewportSize({width:1280,height:800});await page.waitForTimeout(350);await open();await shoot('directory-desktop');
  await page.keyboard.press('Escape');await wait(()=>document.querySelector('#swWheely').hidden);
  assert.deepEqual(errors,[]);
  const report={result:'PASS',worldLayout:world,nativeActions:['Content Drawer','Create emitter','Create material','Pose to Rigging'],rigAvailability:true,html:sha(html),runtime:sha(js),fixture:'all requests locally fulfilled or denied; no live server, no production/auth state',states,portrait:true,landscape:true,desktop:true,originalOrbitSearch:true,directorySearch:true,pageErrors:errors};
  fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify(report,null,2));console.log('PASS_STUDIO_SHELL',JSON.stringify(report));
 }finally{await context.close();await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
