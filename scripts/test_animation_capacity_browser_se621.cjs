'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {modelFixture}=require('./test_animation_capacity_se621.cjs');
const root=path.resolve(process.argv[2],'overlay'),out=path.resolve(process.argv[3]);
const starterRoot=path.resolve(process.argv[4]||'.deploy/engine-uv/payload/overlay');
const manifest=JSON.parse(fs.readFileSync(path.resolve(process.argv[2],'manifest.json'),'utf8'));
const origin='https://swrlz-engine.duckdns.org';
const source=Buffer.from(JSON.stringify(modelFixture())), bytes=Buffer.concat([source,Buffer.alloc(Math.max(0,34*1024*1024-source.length),32)]);
const id='fixture_capacity_model';
const fixture={id,name:'Capacity fixture 128 clips.json',mimeType:'application/json',size:String(bytes.length),version:'1',sha256Checksum:crypto.createHash('sha256').update(bytes).digest('hex')};
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml'};
(async()=>{
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||chromium.executablePath(),args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
 const context=await browser.newContext({viewport:{width:412,height:915},isMobile:true,hasTouch:true,deviceScaleFactor:1,serviceWorkers:'block',reducedMotion:'reduce'});
 const page=await context.newPage(),errors=[],served=[];
 page.on('pageerror',e=>{errors.push(String(e.stack||e));console.log('PAGE ERROR',String(e).slice(0,500))});
 page.on('dialog',d=>void d.accept());
 page.on('requestfailed',r=>{if(r.url().startsWith('https://www.googleapis.com/drive/'))console.log('DRIVE_FIXTURE_REQUEST_FAILED',r.method(),r.url(),r.failure()?.errorText)});
 await context.route('**/*',route=>route.abort('blockedbyclient'));
 await context.route(url=>url.origin===origin,async route=>{
   const name=decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/,'')||'index.html';
   let f=path.resolve(root,name);
   if(!f.startsWith(root+path.sep))return route.fulfill({status:404,body:'Not in candidate'});
   if(!fs.existsSync(f)&&Object.hasOwn(manifest.requiredStarterAssets,name)){f=path.resolve(starterRoot,name);assert.equal(crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex'),manifest.requiredStarterAssets[name].sha256)}
   if(!fs.existsSync(f)||!fs.statSync(f).isFile())return route.fulfill({status:404,body:'Not in candidate'});
   served.push(name);return route.fulfill({status:200,body:fs.readFileSync(f),contentType:mime[path.extname(f)]||'application/octet-stream'});
 });
 await context.route('https://accounts.google.com/gsi/client',route=>route.fulfill({contentType:'text/javascript',body:"window.google={accounts:{oauth2:{initTokenClient:o=>({requestAccessToken:()=>o.callback({access_token:'fixture-only',expires_in:3600,scope:o.scope})}),hasGrantedAllScopes:(r,s)=>r.scope.split(' ').includes(s)}}}"}));
 let reads=0,metadata=0;
 await context.route(u=>u.origin==='https://www.googleapis.com'&&(u.pathname==='/drive/v3/files'||u.pathname.startsWith('/drive/v3/files/')),async route=>{
   const u=new URL(route.request().url()),headers={'access-control-allow-origin':origin,'access-control-allow-headers':'authorization,content-type','access-control-allow-methods':'GET,OPTIONS'};
   console.log('DRIVE_FIXTURE_ROUTE',route.request().method(),u.pathname,u.searchParams.get('alt')||'meta/list');
   if(route.request().method()==='OPTIONS')return route.fulfill({status:204,headers});
   assert.equal(route.request().headers().authorization,'Bearer fixture-only');
   if(u.pathname.endsWith('/'+id)){if(u.searchParams.get('alt')==='media'){reads++;return route.fulfill({status:200,contentType:'application/json',body:bytes,headers})}metadata++;return route.fulfill({json:fixture,headers})}
   return route.fulfill({json:{files:[fixture,{...fixture,id:'too_large',name:'Oversize.json',size:String(200*1024*1024+1)}]},headers});
 });
 try{
   await page.goto(origin+'/modeler.html',{waitUntil:'domcontentloaded',timeout:90000});
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&document.getElementById('se476StartupGate'),null,{timeout:90000});
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished||document.getElementById('se476ContinueLocal')?.getClientRects().length>0,null,{timeout:45000});
   if(!await page.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished))await page.locator('#se476ContinueLocal').click({timeout:20000});
   await page.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden===true&&document.documentElement.classList.contains('se127-editor-ready'),null,{timeout:45000});
   if(await page.locator('#seReleaseNotesDialog[open]').count())await page.locator('#seReleaseNotesClose').click();
   console.log('BROWSER BOOT',await page.evaluate(()=>({workspace:window.SWYRL_ENGINE_WORKSPACES?.inspect?.(),build:window.SWRLZ_FORGE_BUILD?.version})));
   if(!await page.evaluate(()=>!!window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.identity?.())){
     await page.locator('.se187-new-model:visible').first().click({timeout:20000});
   }
   await page.waitForFunction(()=>window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.identity?.()&&window.SWYRL_ENGINE_WORKSPACES?.modelerActive?.(),null,{timeout:20000});
   await page.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-mine').click()});
   await page.locator('#seDriveTab-drive').click();
   await page.waitForFunction(()=>document.getElementById('seDriveConnect')&&!document.getElementById('seDriveConnect').disabled);
   await page.locator('#seDriveConnect').click();
   await page.locator('[data-drive-open="'+id+'"]').waitFor({timeout:20000});
   assert.equal(await page.locator('[data-drive-open="too_large"]').count(),0);
   await page.screenshot({path:path.join(out,'project-library-large-model.png')});
   console.log('DRIVE CATALOG PASS',bytes.length);
   const opened=performance.now();
   await page.locator('[data-drive-open="'+id+'"]').click();
   await page.waitForFunction(()=>document.getElementById('seDriveStatus')?.dataset.state==='error'||(!document.getElementById('projectHub').classList.contains('show')&&window.SWYRL_ENGINE_CLOTH_RIG_489?.status?.()?.keyframes===1024),null,{timeout:120000});
   assert.equal(await page.evaluate(()=>document.getElementById('seDriveStatus')?.dataset.state),'neutral',await page.locator('#seDriveStatus').textContent());
   console.log('DRIVE OPEN PASS',{reads,metadata,elapsedMs:Math.round(performance.now()-opened)});
   assert.equal(reads,1);assert(metadata>=2);
   // Native Animation lab rather than an isolated fake preview.
   // Same native studio transition invoked by the menu; compact viewport may hide some navigation entries.
   assert(await page.evaluate(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496.set('animate')));
   await page.waitForFunction(()=>window.SWYRL_ENGINE_MINI_STUDIOS_496.mode()==='animate');
   const lab=page.locator('#seLabControls'),select=page.locator('#se489ClothClip');
   await lab.waitFor({state:'visible'});
   if(!await select.isVisible())await lab.click();
   await select.waitFor({state:'visible',timeout:15000});
   await page.waitForFunction(()=>document.getElementById('se489ClothClip')?.options.length===128);
   const status=await page.evaluate(()=>window.SWYRL_ENGINE_CLOTH_RIG_489.status());
   assert.equal(status.keyframes,1024);
   // Select last clip via the visible native control, then use the actual Play button.
   await select.selectOption('clip_127');
   await page.waitForFunction(()=>window.SWYRL_ENGINE_CLOTH_RIG_489.status().clip==='clip_127');
   await page.locator('#modelAtelierRigPlay').click();
   await page.waitForFunction(()=>window.SWYRL_ENGINE_RIG_STUDIO.status().playing===true);
   await page.waitForTimeout(750);
   const time=await page.locator('#modelAtelierRigTimeValue').textContent();
   assert.notEqual(time,'0.0000 s / 2.00 s');
   await page.screenshot({path:path.join(out,'animation-playback-last-clip.png')});
   await page.locator('#modelAtelierRigStop').click();
   assert.equal(await page.evaluate(()=>window.SWYRL_ENGINE_RIG_STUDIO.status().playing),false);
   assert.equal(errors.filter(e=>/ReferenceError|TypeError|SyntaxError|RangeError/.test(e)).length,0,errors.join('\n'));
   console.log('SE621 BROWSER PROJECT LIBRARY / ACTIVE CLIP PLAYBACK PASS',time);
   // Actual original Starter Card is independently opened; never reuse an earlier release receipt.
   await page.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-starter').click();document.getElementById('se236StarterTab-models').click()});
   const card=page.locator('#se236StarterModels button[data-project-template="clean-topology-humanoid"]');
   await card.waitFor({state:'visible',timeout:20000});await card.scrollIntoViewIfNeeded();
   await page.screenshot({path:path.join(out,'starter-library.png')});
   const scenePath='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json';
   const responsePromise=page.waitForResponse(r=>r.url().startsWith(origin+'/'+scenePath)&&r.status()===200,{timeout:30000});
   await card.click({timeout:20000});const response=await responsePromise;
   const hash=crypto.createHash('sha256').update(await response.body()).digest('hex');
   assert.equal(hash,manifest.requiredStarterAssets[scenePath].sha256);
   await page.waitForFunction(()=>window.SWYRL_ENGINE_CLEAN_TOPOLOGY?.status?.().active===true&&!window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().busy&&!document.getElementById('projectHub').classList.contains('show'),null,{timeout:45000});
   await page.screenshot({path:path.join(out,'native-starter.png')});
   assert.deepEqual(errors,[]);
   const hashes=Object.fromEntries(['modeler.html','swrlz-engine-v11.552.js'].map(f=>{assert(served.includes(f));return [f,crypto.createHash('sha256').update(fs.readFileSync(path.join(root,f))).digest('hex')]}));
   fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify({checked:'SE621 candidate, Chromium mobile viewport + fake Drive; no account or production change',origin,bytes:bytes.length,reads,metadata,clips:128,keys:1024,selected:'clip_127',playbackTime:time,errors,served:hashes,realStarterCard:true,hash,accountIntegrationVerified:false},null,2));
   console.log('SE621 REAL STARTER SMOKE PASS',hash);
 }catch(e){
   console.log('DIAG',await page.evaluate(()=>({url:location.href,title:document.title,body:document.body?.innerText?.slice(0,1500),startup:window.SWYRL_ENGINE_STARTUP_476?.inspect?.(),rig:window.SWYRL_ENGINE_CLOTH_RIG_489?.status?.(),drive:document.getElementById('seDriveStatus')?.textContent,workspace:window.SWYRL_ENGINE_WORKSPACES?.inspect?.()})).catch(()=>null));
   await page.screenshot({path:path.join(out,'failure.png'),timeout:5000}).catch(()=>{});throw e;
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
