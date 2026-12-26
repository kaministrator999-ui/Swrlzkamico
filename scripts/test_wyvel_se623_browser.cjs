'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const base=path.resolve(process.argv[2],'overlay'),out=path.resolve(process.argv[3]),origin='https://swrlz-engine.duckdns.org';
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE||chromium.executablePath(),args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-rasterization']});
 const all=[];
 try{
 for(const mode of ['after']){
   const cand=base;
   const html=fs.readFileSync(path.join(cand,'modeler.html'));
   const js=fs.readFileSync(path.join(cand,'swrlz-engine-v11.552.js'));
   const context=await browser.newContext({viewport:{width:390,height:844}, deviceScaleFactor:1,hasTouch:true,isMobile:true,reducedMotion:'reduce'});
   const page=await context.newPage(); const errors=[],failures=[];
   page.on('pageerror',e=>{errors.push(String(e));console.log(mode,'PAGEERR',String(e))});
   page.on('requestfailed',req=>failures.push(req.url().split('?')[0]));
   await page.route('**/*',async r=>{
     const req=r.request(),u=new URL(req.url());
     if(u.origin===origin){
       if(u.pathname==='/'||u.pathname==='/modeler.html'||u.pathname==='/index.html')return r.fulfill({status:200,body:html,contentType:'text/html'});
       if(u.pathname.endsWith('/swrlz-engine-v11.552.js'))return r.fulfill({status:200,body:js,contentType:'application/javascript'});
       if(u.pathname==='/favicon.ico')return r.fulfill({status:204,body:''});
       if(req.resourceType()==='document')return r.fulfill({status:200,body:'<html><body></body></html>',contentType:'text/html'});
       return r.fulfill({status:404,body:'',contentType:'text/plain'});
     }
     if(req.resourceType()==='document')return r.fulfill({status:200,body:'<html><body></body></html>',contentType:'text/html'});
     return r.fulfill({status:404,body:'',contentType:'text/plain'});
   });
   try{
     console.log(mode,'navigating');
     await page.goto(origin+'/modeler.html',{waitUntil:'domcontentloaded',timeout:120000});
     await page.waitForFunction(()=>window.SWYRL_ENGINE_WHEELY_562?.inspect?.().mounted===true,{timeout:150000});
     console.log(mode,'mounted');
     await page.waitForFunction(()=>document.querySelector('#se476ContinueLocal')?.getClientRects().length||document.querySelector('#se476OfflineContinue')?.getClientRects().length||document.getElementById('se476StartupGate')?.hidden,{timeout:120000});
     if(!await page.locator('#se476StartupGate').evaluate(el=>el.hidden)){
       const btn=await page.locator('#se476ContinueLocal').isVisible()?page.locator('#se476ContinueLocal'):page.locator('#se476OfflineContinue');
       await btn.click({timeout:120000});
     }
     console.log(mode,'clicked local');
     await page.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden&&document.querySelector('#swWheelyLaunch')?.getClientRects().length,{timeout:120000});
     const launch=page.locator('#swWheelyLaunch');
     const pointerClick=async locator=>{
       await locator.waitFor({state:'visible',timeout:60000});
       const b=await locator.boundingBox(); assert(b&&b.width>0&&b.height>0);
       const x=b.x+b.width/2,y=b.y+b.height/2;
       const hit=await locator.evaluate((e,xy)=>{const hit=document.elementFromPoint(xy.x,xy.y);return hit===e||e.contains(hit);},{x,y});
       assert(hit,'Physical pointer target obstructed: '+await locator.getAttribute('id'));
       await page.mouse.click(x,y);
     };
     const inspect=()=>page.evaluate(()=>window.SWYRL_ENGINE_WHEELY_562.inspect());
     const getUI=()=>page.evaluate(()=>{
       const box=id=>{let e=document.querySelector(id);if(!e)return null;let r=e.getBoundingClientRect();let z=getComputedStyle(e);return {x:r.x,y:r.y,width:r.width,height:r.height,visible:!!r.width&&z.visibility!=='hidden',label:e.getAttribute('aria-label'),title:e.title,badge:getComputedStyle(e,'::after').content,position:z.position}};
       return {viewport:[innerWidth,innerHeight],launch:box('#swWheelyLaunch'),local:box('#seStudioToolLaunch'),modelLocal:box('#seModelWheelLaunch'),wheel:box('#swWheely'),h:box('.se-wyvel-caption'),searchBox:box('.sw-wheel-search'),close:box('.sw-wheel-core'),rail:box('.atelier-viewport-controls'),zoomIn:box('#modelAtelierZoomIn')};
     });
     const start=await inspect(),beforeOpen=await getUI(); 
     console.log(mode,'start',JSON.stringify({start,beforeOpen}));
     assert(beforeOpen.launch.width>=44&&beforeOpen.launch.height>=44);
     if(mode==='after'){assert.equal(beforeOpen.launch.badge,'"§wyvel"');assert(beforeOpen.modelLocal.y+beforeOpen.modelLocal.height<=beforeOpen.rail.y-6,JSON.stringify(beforeOpen));}
     await page.screenshot({path:path.join(out,mode+'-crown.png'),timeout:90000,animations:'disabled'});
     let drag=null;
     if(mode==='after'){
       const modelTool=page.locator('#seModelWheelLaunch');await pointerClick(modelTool);
       await page.waitForFunction(()=>!document.querySelector('#seModelWheel').hidden,{timeout:60000});
       await pointerClick(page.locator('#seModelWheel button[aria-label="Close Modeling §wyvel tools"]'));
       await page.waitForFunction(()=>document.querySelector('#seModelWheel').hidden,{timeout:60000});
       const a=await modelTool.boundingBox();
       await page.mouse.move(a.x+a.width/2,a.y+a.height/2);await page.mouse.down();
       await page.mouse.move(100,510,{steps:8});await page.mouse.up();
       await page.waitForTimeout(300);
       const b=await modelTool.boundingBox();
       assert.equal(await modelTool.getAttribute('data-se565-positioned'),'true');
       assert(Math.abs(b.x-(100-a.width/2))<=2&&Math.abs(b.y-(510-a.height/2))<=2,JSON.stringify(b));
       drag={before:a,after:b,positioned:true};
       await pointerClick(modelTool); await page.waitForFunction(()=>!document.querySelector('#seModelWheel').hidden,{timeout:60000});
       await pointerClick(page.locator('#seModelWheel button[aria-label="Close Modeling §wyvel tools"]'));
     }

     await pointerClick(launch);
     await page.waitForFunction(()=>document.querySelector('#swWheely')?.classList.contains('sw-open'),{timeout:60000});
     const w=await getUI();console.log(mode,'wheel',JSON.stringify(w));
     assert.equal(w.wheel.visible,true);
     if(mode==='after'){assert.equal(w.wheel.label,'§wyvel editor navigation');assert(w.h.visible);}
     await page.screenshot({path:path.join(out,mode+'-portrait.png'),timeout:90000,animations:'disabled'});
     await page.setViewportSize({width:844,height:390});
     await page.waitForTimeout(250);
     const landscape=await getUI(); console.log(mode,'landscape',JSON.stringify(landscape));
     await page.screenshot({path:path.join(out,mode+'-landscape.png'),timeout:90000,animations:'disabled'});
     await page.setViewportSize({width:390,height:844});
     await page.locator('#swWheely button[aria-label="Search"]').click({timeout:60000});
     await page.getByRole('searchbox',{name:'Search workspaces'}).fill('Animation');
     const count=await page.locator('#swWheely .sw-wheel-card:not([hidden])').count();
     assert.equal(count,1);assert.equal(await page.locator('#swWheely .sw-wheel-card:not([hidden])').getAttribute('aria-label'),'Open Animation');
     const searched=await getUI();if(mode==='after')assert.equal(searched.h.visible,false);
     await page.locator('#swWheely .sw-wheel-card:not([hidden])').click();
     await page.waitForFunction(()=>window.SWYRL_ENGINE_WHEELY_562.inspect().studio==='animate',{timeout:60000});
     const anim=await inspect(); console.log(mode,'animated',JSON.stringify(anim));
     const local=page.locator('#seStudioToolLaunch');
     await pointerClick(local);
     await page.waitForFunction(()=>!document.querySelector('#seStudioToolWheel').hidden,{timeout:60000});
     const toolLabels=await page.locator('#seStudioToolWheel .se566-context-tool').evaluateAll(els=>els.map(e=>e.getAttribute('aria-label')));
     assert(toolLabels.includes('Lab controls'));assert(toolLabels.includes('Play clip'));
     await page.keyboard.press('Escape'); await page.waitForFunction(()=>document.querySelector('#seStudioToolWheel').hidden,{timeout:60000});
     assert.equal(await local.getAttribute('aria-expanded'),'false');
     await page.screenshot({path:path.join(out,mode+'-animation.png'),timeout:90000,animations:'disabled'});
     assert.equal(errors.length,0,JSON.stringify(errors));
     assert.equal(failures.length,0,JSON.stringify(failures));
     all.push({mode,start,beforeOpen,w,landscape,searched,anim,toolLabels,drag,errors,requestFailures:failures,realEntry:true});
     fs.writeFileSync(path.join(out,'receipt-'+mode+'.json'),JSON.stringify(all.at(-1),null,2));
   }finally{await context.close()}
 }
 }finally{await browser.close()}
 console.log('PASS',JSON.stringify(all.map(a=>({mode:a.mode,errors:a.errors,toolLabels:a.toolLabels}))));
})().catch(e=>{console.error(e.stack);process.exitCode=1});
