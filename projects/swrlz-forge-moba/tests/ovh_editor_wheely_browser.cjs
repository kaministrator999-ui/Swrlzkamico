'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const engine='https://swrlz-engine.duckdns.org',chat='https://swrlz-chat.duckdns.org:8443';
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.glb':'model/gltf-binary'};
exports.verify=async function(browser,root,out){
 const configs=[{name:'phone',width:412,height:915,isMobile:true,hasTouch:true},{name:'desktop',width:1440,height:900,isMobile:false,hasTouch:false},{name:'quest-browser-window',width:1280,height:720,isMobile:false,hasTouch:false}];
 const receipts=[];
 for(const cfg of configs){
  const page=await browser.newPage({viewport:{width:cfg.width,height:cfg.height},isMobile:cfg.isMobile,hasTouch:cfg.hasTouch,serviceWorkers:'block',reducedMotion:'reduce'});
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
   await launch.waitFor({state:'visible'});await toggle.waitFor({state:'visible'});
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-launchers.png')});
   await toggle.click();await panel.waitFor({state:'visible'});
   await page.waitForFunction(o=>document.getElementById('seChatFrame').src.startsWith(o+'/?forgeEmbed=1'),chat);
   assert(requests.some(u=>u.startsWith(chat+'/?forgeEmbed=1')),'No exact OVH Chat iframe request');
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-chat.png')});
   await page.locator('#seChatClose').click();await panel.waitFor({state:'hidden'});
   await launch.click();await wheel.waitFor({state:'visible'});
   await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-wheel.png')});
   await wheel.getByRole('button',{name:'§C Chat',exact:true}).click();await panel.waitFor({state:'visible'});
   await page.locator('#seChatClose').click();await panel.waitFor({state:'hidden'});
   await launch.click();await wheel.getByRole('button',{name:'Open Game Engine',exact:true}).click();
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STUDIOS.active()==='game');
   await launch.click();await wheel.getByRole('button',{name:'Open Modeling',exact:true}).click();
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STUDIOS.active()==='modeler');
   assert.equal(errors.length,0,errors.join('\n'));
   receipts.push({viewport:cfg.name,chatMount:true,exactOrigin:true,wheel:true,gameAndModeling:true,accountAuthentication:'not tested: isolated destination fixture'});
  }catch(e){await page.screenshot({path:path.join(out,'se562-'+cfg.name+'-failure.png'),timeout:5000}).catch(()=>{});throw e}
  finally{await page.close()}
 }
 fs.writeFileSync(path.join(out,'se562-navigation-receipt.json'),JSON.stringify(receipts,null,2));
 console.log('SE562_OVH_NAVIGATION_BROWSER_PASS',JSON.stringify(receipts));
};
