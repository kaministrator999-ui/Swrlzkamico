'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const engine='https://swrlz-engine.duckdns.org',chat='https://swrlz-chat.duckdns.org:8443';
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.glb':'model/gltf-binary'};
exports.verify=async function(browser,root,out){
 const configs=[{name:'phone',width:412,height:915,isMobile:true,hasTouch:true},{name:'android-desktop-site',width:980,height:1680,isMobile:false,hasTouch:true},{name:'desktop',width:1440,height:900,isMobile:false,hasTouch:false},{name:'quest-browser-window',width:1280,height:720,isMobile:false,hasTouch:false}];
 const receipts=[];
 for(const cfg of configs){
  const page=await browser.newPage({viewport:{width:cfg.width,height:cfg.height},isMobile:cfg.isMobile,hasTouch:cfg.hasTouch,serviceWorkers:'block',reducedMotion:cfg.name==='android-desktop-site'?'no-preference':'reduce'});
  const errors=[],requests=[];page.on('pageerror',e=>errors.push(String(e)));page.on('dialog',d=>void d.accept());
  try{
   await page.route(u=>u.origin===engine,async route=>{
    const rel=decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/, '')||'index.html';
    const f=path.resolve(root,rel);
    if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile())return route.fulfill({status:404,body:'Not found'});
    return route.fulfill({status:200,body:fs.readFileSync(f),contentType:mime[path.extname(f)]||'application/octet-stream'});
   });
   // Synthetic destination; no real identity or credentials.
   await page.route(u=>u.origin===chat,route=>{requests.push(route.request().url());return route.fulfill({status:200,contentType:'text/html',body:'<!doctype html><title>Isolated §C browser fixture</title><p>Chat destination fixture</p>'});});
   await page.goto(engine+'/modeler.html?se562qa=1',{waitUntil:'domcontentloaded',timeout:90000});
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&document.getElementById('seChatFrame')&&window.SWYRL_ENGINE_WHEELY_562?.inspect().mounted,null,{timeout:90000});
   if(await page.locator('#se476StartupGate').isVisible())await page.locator('#se476ContinueLocal').click({timeout:15000});
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished,null,{timeout:45000});
   if(await page.locator('#seReleaseNotesDialog[open]').count())await page.locator('#seReleaseNotesClose').click();
   const launch=page.locator('#swWheelyLaunch'),toggle=page.locator('#seChatToggle'),panel=page.locator('#seChatAccountPanel'),wheel=page.locator('#swWheely');
   const activate=async locator=>cfg.hasTouch?locator.tap({timeout:15000}):locator.click({timeout:15000});
   const openWheel=async()=>{
    await activate(launch);
    await page.waitForFunction(()=>{const w=document.getElementById('swWheely');return w&&!w.hidden&&!w.inert&&w.classList.contains('sw-open')},null,{timeout:15000});
    assert.equal(await launch.getAttribute('aria-expanded'),'true');
   };
   const hit=async locator=>assert(await locator.evaluate(b=>{const r=b.getBoundingClientRect();return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))}),'Launcher center is intercepted by another layer');
   const layout=async local=>{
    const state=await page.evaluate(localId=>{
     const top=document.getElementById('swWheelyLaunch'),host=top?.parentElement,context=document.getElementById(localId),chat=document.getElementById('seChatToggle');
     const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};
     const shown=e=>!!(e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none');
     return {parent:host?.id,position:getComputedStyle(top).position,top:rect(top),host:rect(host),local:rect(context),chat:rect(chat),visibleLocal:['seModelWheelLaunch','seStudioToolLaunch'].filter(id=>shown(document.getElementById(id))),globalCount:document.querySelectorAll('#swWheelyLaunch').length,dragged:top.hasAttribute('data-se565-positioned'),touchLayout:document.documentElement.hasAttribute('data-se567-touch-layout'),coarse:matchMedia('(any-pointer:coarse)').matches};
    },await local.getAttribute('id'));
    const overlap=(a,b)=>a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;
    assert.equal(state.globalCount,1);assert.equal(state.position,'absolute');assert(!state.dragged,'Global launcher inherited floating state');
    assert(['seModelWheelCrown','seGlobalWheelCrown'].includes(state.parent));assert(state.top.w>=44&&state.top.h>=44,'Global launcher collapsed');
    assert(Math.abs(state.top.x+state.top.w/2-state.host.x-state.host.w/2)<3,'Global § is not centered on crown');
    assert(Math.abs(state.top.y-state.host.y)<12,'Global § is outside crown top');
    assert.deepEqual(state.visibleLocal,[await local.getAttribute('id')]);assert(!overlap(state.top,state.local)&&!overlap(state.top,state.chat)&&!overlap(state.local,state.chat),'Launcher bounds overlap');
    await hit(launch);await hit(local);await hit(toggle);return state;
   };
   await launch.waitFor({state:'visible'});await toggle.waitFor({state:'visible'});
   const crown=page.locator('#seModelWheelLaunch'),modelWheel=page.locator('#seModelWheel');
   await crown.waitFor({state:'visible',timeout:30000});await hit(crown);
   await page.waitForFunction(()=>document.getElementById('swWheelyLaunch')?.parentElement?.id==='seModelWheelCrown');
   const top=await launch.boundingBox();assert(top.y<120,'Global navigation is not in the top crown');await layout(crown);
   const moduleUrl=await page.evaluate(()=>[...document.scripts].filter(s=>s.type==='module'&&s.getAttribute('src')==='./swrlz-engine-v11.552.js').map(s=>s.src));
   assert.deepEqual(moduleUrl,[engine+'/swrlz-engine-v11.552.js'],'OVH publisher canonical module contract must be preserved');
   assert.deepEqual(await page.evaluate(()=>window.SWYRL_ENGINE_WHEELY_562.inspect().navigation),['game','modeler','rig','pose','animate','particles','materials']);
   assert.equal(await page.locator('#seModelWheelCrown').count(),1);
   await page.screenshot({path:path.join(out,'se565-'+cfg.name+'-crown.png')});
   await activate(crown);await modelWheel.waitFor({state:'visible'});
   await activate(modelWheel.locator('[data-family="Meshes"]'));
   assert.equal(await modelWheel.locator('[data-primitive]').count(),4,'Four direct primitive tools missing');
   await page.screenshot({path:path.join(out,'se565-'+cfg.name+'-model-wheel.png')});
   await activate(modelWheel.locator('[data-primitive="box"]'));await modelWheel.waitFor({state:'hidden'});
   assert(await page.evaluate(()=>window.SWYRL_ENGINE_MODEL_WORKSHOP.inspect().selection.triangleCount>0),'Native primitive not created');
   // Primitive creation can reflow the header. Measure immediately before the gesture,
   // not against the startup layout before opening the modeling wheel.
   const beforeDrag=await layout(crown);
   assert.equal(beforeDrag.touchLayout,cfg.hasTouch,'Initial touch layout capability does not match browser configuration');
   const original=await crown.boundingBox();
   // Real pointer/touch input, never dispatchEvent or force-click.
   if(cfg.hasTouch){
    const box=original,x=box.x+box.width/2,y=box.y+box.height/2;
    const cdp=await page.context().newCDPSession(page);
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+25,y:y+25}]});
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    assert.equal(await crown.getAttribute('aria-expanded'),'false','Dragging launcher must not open it');
    await cdp.detach();
   }else{
    const x=original.x+original.width/2,y=original.y+original.height/2;
    await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+100,y-100,{steps:8});await page.mouse.up();
   }
   const moved=await crown.boundingBox();
   assert(Math.hypot(moved.x-original.x,moved.y-original.y)>12,'Floating § did not drag');
   assert.equal(await crown.getAttribute('aria-expanded'),'false','Dragging must not open the local tool wheel');
   const afterDrag=await layout(crown);
   const movement={before:beforeDrag,after:afterDrag};
   console.log('SE567_LAUNCHER_DRAG_GEOMETRY',cfg.name,JSON.stringify(movement));
   assert.equal(afterDrag.parent,beforeDrag.parent,'Global launcher changed crown during local drag');
   assert.equal(afterDrag.touchLayout,beforeDrag.touchLayout,'Touch layout capability changed during gesture');
   for(const key of ['x','y','w','h']){
    assert(Math.abs(afterDrag.top[key]-beforeDrag.top[key])<3,'Global launcher geometry changed: '+JSON.stringify(movement));
    assert(Math.abs(afterDrag.chat[key]-beforeDrag.chat[key])<3,'Chat launcher geometry changed: '+JSON.stringify(movement));
   }
   assert(Math.abs(afterDrag.top.x-beforeDrag.top.x)<3&&Math.abs(afterDrag.top.y-beforeDrag.top.y)<3,'Global navigation moved during local drag: '+JSON.stringify(movement));
   assert(Math.abs((afterDrag.top.x-afterDrag.host.x)-(beforeDrag.top.x-beforeDrag.host.x))<3&&Math.abs((afterDrag.top.y-afterDrag.host.y)-(beforeDrag.top.y-beforeDrag.host.y))<3,'Global launcher moved relative to its crown: '+JSON.stringify(movement));
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-launchers.png')});
   await activate(toggle);await panel.waitFor({state:'visible'});
   await page.waitForFunction(o=>document.getElementById('seChatFrame').src.startsWith(o+'/?forgeEmbed=1'),chat);
   assert(requests.some(u=>u.startsWith(chat+'/?forgeEmbed=1')),'No exact OVH Chat iframe request');
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-chat.png')});
   await activate(page.locator('#seChatClose'));await panel.waitFor({state:'hidden'});
   await openWheel();
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-wheel.png')});
   await activate(wheel.getByRole('button',{name:'§C Chat',exact:true}));await panel.waitFor({state:'visible'});
   await activate(page.locator('#seChatClose'));await panel.waitFor({state:'hidden'});
   await openWheel();await activate(wheel.getByRole('button',{name:'Open Game Engine',exact:true}));
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STUDIOS.active()==='game');
   await page.waitForFunction(()=>document.getElementById('swWheelyLaunch')?.parentElement?.id==='seGlobalWheelCrown');
   const local=page.locator('#seStudioToolLaunch'),localWheel=page.locator('#seStudioToolWheel');await local.waitFor({state:'visible'});await layout(local);await activate(local);await localWheel.waitFor({state:'visible'});assert(await localWheel.getByRole('button',{name:'Add objects',exact:true}).isEnabled(),'World builder contextual action missing');await page.screenshot({path:path.join(out,'se566-'+cfg.name+'-world-tools.png')});await activate(localWheel.getByRole('button',{name:'Close active studio tools'}));
   await openWheel();await activate(wheel.getByRole('button',{name:'Open Modeling',exact:true}));
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STUDIOS.active()==='modeler');
   await wheel.waitFor({state:'hidden'});
   await crown.waitFor({state:'visible'});await hit(crown);
   await page.waitForFunction(()=>document.getElementById('swWheelyLaunch')?.parentElement?.id==='seModelWheelCrown');
   await layout(crown);
   const afterSwitch=await crown.boundingBox();
   assert(Math.abs(afterSwitch.x-moved.x)<3&&Math.abs(afterSwitch.y-moved.y)<3,'Model studio launcher position was not restored');
   if(process.env.SWRLZ_DRIVE_QA==='1'&&cfg.name==='phone'){
    await openWheel();await activate(wheel.getByRole('button',{name:'Open Rigging',exact:true}));
    await page.waitForFunction(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496?.mode()==='rig');
    await local.waitFor({state:'visible'});
    if(await page.locator('#se496CreateRig').isVisible())await activate(page.locator('#se496CreateRig'));
    await page.waitForFunction(()=>window.SWYRL_ENGINE_RIG_STUDIO?.status()?.available);
    await page.waitForFunction(()=>document.getElementById('swWheelyLaunch')?.parentElement?.id==='seModelWheelCrown');
    const labControls=page.locator('#seLabControls'),nativeRig=page.locator('#modelAtelierRigStudio');
    await labControls.waitFor({state:'visible'});await nativeRig.waitFor({state:'hidden'});await layout(local);
    await page.screenshot({path:path.join(out,'rigging-lab.png')});
    await activate(labControls);await nativeRig.waitFor({state:'visible'});await activate(labControls);await nativeRig.waitFor({state:'hidden'});
    await openWheel();await activate(wheel.getByRole('button',{name:'Open Animation',exact:true}));
    await page.waitForFunction(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496?.mode()==='animate');await nativeRig.waitFor({state:'hidden'});
    await page.screenshot({path:path.join(out,'animation-lab.png')});
    await activate(labControls);await nativeRig.waitFor({state:'visible'});await activate(labControls);await nativeRig.waitFor({state:'hidden'});
    await activate(local);await localWheel.waitFor({state:'visible'});
    await activate(localWheel.getByRole('button',{name:'Pose Lab',exact:true}));
    const lab=page.locator('#sePoseLab');await lab.waitFor({state:'visible'});
    assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496.mode()),'pose');await nativeRig.waitFor({state:'hidden'});
    const control=k=>lab.locator('[data-pl="'+k+'"]');
    await control('joint').selectOption({index:1});await control('x').evaluate(e=>{e.value='20';e.dispatchEvent(new Event('change',{bubbles:true}));});
    await control('name').fill('QA ready');await activate(control('save'));
    assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_POSE_LAB.inspect().poses),1);
    const selected=await control('pose').inputValue();
    await control('from').selectOption(selected);await control('to').selectOption('@neutral');
    const before=await page.evaluate(()=>window.SWYRL_ENGINE_POSE_LAB.inspect().keys);
    await control('scrub').evaluate(e=>{e.value='50';e.dispatchEvent(new Event('input',{bubbles:true}));});
    assert(await page.evaluate(()=>window.SWYRL_ENGINE_POSE_LAB.inspect().preview));
    assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_POSE_LAB.inspect().keys),before);
    await activate(control('stop'));
    await control('clip').fill('QA transition');await activate(control('bakeAB'));
    const state=await page.evaluate(()=>window.SWYRL_ENGINE_POSE_LAB.inspect());
    assert.equal(state.activeClip,'qa_transition');assert.equal(state.keys,6);
    await page.screenshot({path:path.join(out,'pose-lab.png')});
    await activate(control('close'));await lab.waitFor({state:'hidden'});
    await page.screenshot({path:path.join(out,'pose-lab-clean.png')});
    await openWheel();await activate(wheel.getByRole('button',{name:'Open Pose Lab',exact:true}));await lab.waitFor({state:'visible'});
    await openWheel();await activate(wheel.getByRole('button',{name:'Open Modeling',exact:true}));await lab.waitFor({state:'hidden'});
    await page.waitForFunction(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496.mode()==='model');
    console.log('POSE_LAB_NATIVE_SWIVEL_PASS');
   }
   assert.equal(errors.length,0,errors.join('\n'));
   receipts.push({viewport:cfg.name,input:cfg.hasTouch?'real-touch':'mouse',launcherHitTest:true,chatMount:true,exactOrigin:true,wheel:true,modelingCrown:true,modelWheelPrimitive:true,draggableLauncher:true,fixedGlobalCrown:true,centeredNonOverlappingLaunchers:true,canonicalPublisherModule:true,stableTouchLayout:true,contextualWorldTools:true,gameAndModeling:true,accountAuthentication:'not tested: isolated destination fixture'});
  }catch(e){
   const diag=await page.evaluate(()=>({input:window.SWYRL_ENGINE_LAUNCHER_INPUT_564?.inspect(),wheel:{hidden:document.getElementById('swWheely')?.hidden,inert:document.getElementById('swWheely')?.inert,classes:document.getElementById('swWheely')?.className,expanded:document.getElementById('swWheelyLaunch')?.getAttribute('aria-expanded'),cards:[...document.querySelectorAll('#swWheely .sw-wheel-card')].map(b=>({name:b.getAttribute('aria-label'),hidden:b.hidden}))},chat:document.getElementById('seChatToggle')?.getAttribute('aria-expanded')})).catch(()=>null);
   console.error('SE564_NAVIGATION_FAILURE',cfg.name,JSON.stringify(diag));
   fs.writeFileSync(path.join(out,'se564-'+cfg.name+'-diagnostic.json'),JSON.stringify(diag,null,2));
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-failure.png'),timeout:5000}).catch(()=>{});throw e}
  finally{await page.close()}
 }
 fs.writeFileSync(path.join(out,'se562-navigation-receipt.json'),JSON.stringify(receipts,null,2));
 console.log('SE562_OVH_NAVIGATION_BROWSER_PASS',JSON.stringify(receipts));
};
