'use strict';
// Exercise the actual delivered module in Chromium, not a standalone syntax check.
// Candidate uses the real production origin with packaged files routed locally.
// Public mode uses the real HF deployment with no response substitution.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright');
const origin=process.env.SWRLZ_TEST_ORIGIN||'https://40.160.61.231';
const crypto=require('node:crypto');
const root=path.resolve(process.argv[2]||'dist/swrlz-forge-moba');
const live=false;
// The original credentialed Chat host deliberately mounts only on the two HF origins.
// OVH currently supports the explicit native local workspace path, not HF account auth.
const accountOrigin=new Set(['https://kamiloki-swrlz-forge-moba.static.hf.space','https://kamiloki-swrlz-forge-moba.hf.space']).has(origin);
const output=path.resolve(process.argv[3]);
fs.mkdirSync(output,{recursive:true});
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.glb':'model/gltf-binary'};
(async()=>{
 const browser=await chromium.launch({headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader']});
 try{
  const context=await browser.newContext({viewport:{width:412,height:915},isMobile:true,hasTouch:true,deviceScaleFactor:2,serviceWorkers:'block'});
  const page=await context.newPage();
  try{
  const errors=[];
  page.on('pageerror',e=>{errors.push(String(e.stack||e));console.log('BROWSER_PAGEERROR',String(e.stack||e).slice(0,1200));});
  const served=[];
  page.on('requestfailed',r=>console.log('SWRLZ_REQUEST_FAILED',r.url(),r.failure()?.errorText));
  page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log('SWRLZ_BROWSER_CONSOLE',m.type(),m.text().slice(0,500));});
  page.on('response',r=>{if(r.status()>=400)console.log('SWRLZ_HTTP_ERROR',r.status(),r.url());});
  if(!live)await context.route(r=>r.origin===origin,async route=>{
   const name=decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/,'')||'index.html';
   const file=path.resolve(root,name);
   if(!file.startsWith(root+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile())return route.fulfill({status:404,body:'Not found'});
   served.push(name);
   return route.fulfill({status:200,body:fs.readFileSync(file),contentType:mime[path.extname(file)]||'application/octet-stream'});
  });
  const driveQA=process.env.SWRLZ_DRIVE_QA==='1';
  const moduleResponse=driveQA?page.waitForResponse(r=>r.url()===origin+'/swrlz-engine-v11.552.js'&&r.status()===200,{timeout:90000}):null;
  const nav=await page.goto(origin+'/modeler.html?bootcheck='+Date.now(),{waitUntil:'domcontentloaded',timeout:90000});
  assert.equal(nav.status(),200,'Expected routed engine entry document');
  assert.equal(crypto.createHash('sha256').update(await nav.body()).digest('hex'),crypto.createHash('sha256').update(fs.readFileSync(path.join(root,'modeler.html'))).digest('hex'),'Entry document differs from tested package');
  const delivered=driveQA?{'modeler.html':crypto.createHash('sha256').update(await nav.body()).digest('hex'),'swrlz-engine-v11.552.js':crypto.createHash('sha256').update(await (await moduleResponse).body()).digest('hex')}:null;
  if(driveQA)assert.equal(delivered['swrlz-engine-v11.552.js'],crypto.createHash('sha256').update(fs.readFileSync(path.join(root,'swrlz-engine-v11.552.js'))).digest('hex'));
  console.log('SWRLZ_OVH_ROUTE_ENTRY_OK',origin,served);
  await page.waitForFunction(()=>!!window.SWRLZ_FORGE_BUILD?.version &&
    !!window.SWYRL_ENGINE_UV_UNWRAP && !!window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready &&
    (document.getElementById('se476StartupGate')!==null),null,{timeout:90000});
  if(accountOrigin)await page.waitForFunction(()=>!!document.getElementById('seChatFrame')?.getAttribute('src'),null,{timeout:15000});
  assert.equal(errors.filter(x=>/se552Open|se555|ReferenceError|SyntaxError/.test(x)).length,0,errors.join('\n'));
  const info=await page.evaluate(()=>({version:window.SWRLZ_FORGE_BUILD.version,
   startup:window.SWYRL_ENGINE_STARTUP_476.inspect(),bridge:!!window.SWYRL_ENGINE_STARTUP_ACCOUNT_476,
   frame:document.getElementById('seChatFrame')?.src||null,uv:window.SWYRL_ENGINE_UV_UNWRAP.status(),
   signalLost:!document.getElementById('se476SignalLost').hidden}));
  assert(info.bridge,JSON.stringify(info));
  assert(await page.evaluate(()=>typeof window.SWYRL_ENGINE_MOUSE_DELTA_DIAGNOSTICS?.status==='function'),
    'Android captured-mouse origin guard is absent from delivered runtime');
  console.log('SE557_ANDROID_MOUSE_DELTA_DELIVERY_PRESENT');
  if(accountOrigin)assert(info.frame?.startsWith('https://kamiloki-swyrlz.hf.space/'),JSON.stringify(info));
  else assert.equal(info.frame,null,'Credentialed HF panel must not mount on unapproved OVH origin');
  assert(!info.signalLost,'False outage while account is initializing');
  if(live){
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_ACCOUNT_476?.ready?.()===true,null,{timeout:90000});
   const state=await page.evaluate(()=>({ready:window.SWYRL_ENGINE_STARTUP_ACCOUNT_476.ready(),account:window.SWYRL_ENGINE_STARTUP_476.inspect().account}));
   assert(state.ready,'Real cross-origin Chat bridge did not connect');
   console.log('SE555_LIVE_CHAT_BRIDGE_READY',JSON.stringify(state));
  }
  // No account bypass: exercise the existing explicit local-workspace action.
  if(await page.locator('#se476StartupGate').isVisible()){
   await page.locator('#se476ContinueLocal').click({timeout:15000});
  }
  if(!accountOrigin){
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished===true,null,{timeout:15000});
   assert.notEqual(await page.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().account),'connected','No authenticated account expected on OVH local path');
   console.log('SWRLZ_OVH_EXPLICIT_LOCAL_WORKSPACE_PASS');
  }
  await page.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden===true &&
    document.documentElement.classList.contains('se127-editor-ready'),null,{timeout:45000});
  assert.equal(errors.filter(x=>/se552Open|se555|ReferenceError|SyntaxError/.test(x)).length,0,errors.join('\n'));
  if(await page.locator('#seReleaseNotesDialog[open]').count())await page.locator('#seReleaseNotesClose').click();
  await page.evaluate(()=>{
   const hub=document.getElementById('projectHub');
   if(!hub)throw Error('Project library missing');
   hub.classList.add('show');
   const tab=document.getElementById('se236StarterTab-models');
   if(!tab)throw Error('Starter Models tab missing');
   tab.click();
  });
  const card=page.locator('#se236StarterModels button[data-project-template="clean-topology-humanoid"]');
  await card.waitFor({state:'visible',timeout:20000});
  await card.scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(output,'starter-library.png')});
  const scenePath='scenes/model-atelier-clean-topology-humanoid-v11-554.swyrl.json';
  page.on('dialog',d=>void d.accept());
  const responsePromise=page.waitForResponse(r=>r.url().startsWith(origin+'/'+scenePath)&&r.status()===200,{timeout:30000});
  await card.click({timeout:20000});
  const response=await responsePromise;
  const hash=crypto.createHash('sha256').update(await response.body()).digest('hex');
  assert.equal(hash,crypto.createHash('sha256').update(fs.readFileSync(path.join(root,scenePath))).digest('hex'));
  await page.waitForFunction(()=>window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().active===true&&!window.SWYRL_ENGINE_CLEAN_TOPOLOGY.status().busy&&!document.getElementById('projectHub').classList.contains('show'),null,{timeout:30000});
  await page.screenshot({path:path.join(output,'native-starter.png')});
  console.log('SWRLZ_ENGINE_REAL_STARTER_CARD_PASS',hash);
  if(driveQA){
   await page.evaluate(()=>document.getElementById('projectHub').classList.add('show'));
   await page.locator('#se170-tab-mine').click();
   await page.locator('#seDriveTab-local').waitFor({state:'visible'});
   assert(await page.locator('#seDriveProjects').isHidden(),'Drive panel must be separate');
   await page.locator('#seDriveTab-account').click();
   assert(await page.locator('#seDriveTab-account').getAttribute('aria-selected')==='true');
   await page.locator('#seDriveTab-local').click();
   await page.route('https://accounts.google.com/gsi/client',route=>route.fulfill({contentType:'text/javascript',body:"window.google={accounts:{oauth2:{initTokenClient:o=>({requestAccessToken:()=>o.callback({access_token:'fixture-only',expires_in:3600,scope:o.scope})}),hasGrantedAllScopes:(r,s)=>r.scope.split(' ').includes(s)}}}"}));
   await page.route('https://www.googleapis.com/drive/v3/files?*',async route=>{
    await new Promise(resolve=>setTimeout(resolve,350));
    assert.equal(route.request().headers().authorization,'Bearer fixture-only');
    return route.fulfill({json:{files:[{id:'qa_folder',name:'Characters',mimeType:'application/vnd.google-apps.folder'},{id:'qa_nested',name:'Nyxen',parents:['qa_folder'],mimeType:'application/vnd.google-apps.folder'},{id:'qa_model_1',name:'Nyxen fixture.json',parents:['qa_nested'],size:'21226638',version:'7',mimeType:'application/json'},{id:'qa_other',name:'Corvin fixture.json',parents:['qa_nested'],size:'524288',version:'3',mimeType:'application/json'},{id:'qa_pdf',name:'not a model.pdf',size:'1024',version:'1',mimeType:'application/pdf'}]}});
   });
   await page.locator('#seDriveTab-drive').click();
   await page.locator('#seDriveProjects').waitFor({state:'visible'});
   assert(await page.locator('#se529LibraryHero').isHidden(),'Native account controls must not clutter Drive');
   await page.waitForFunction(()=>!document.getElementById('seDriveConnect').disabled);
   assert.equal(await page.locator('#seDriveCards article').count(),0);
   await page.locator('#seDriveConnect').click();
   await page.locator('#seDriveLoading').waitFor({state:'visible'});
   assert.match(await page.locator('#seDriveLoadingLabel').innerText(),/Loading|Scanning/);
   await page.screenshot({path:path.join(output,'drive-loading.png')});
   await page.locator('[data-drive-folder="qa_folder"]').waitFor();
   await page.locator('#seDriveLoading').waitFor({state:'hidden'});
   assert.equal(await page.locator('#seDriveCards [data-drive-open]').count(),0);
   await page.locator('[data-drive-folder="qa_folder"] button').click();
   await page.locator('[data-drive-folder="qa_nested"] button').click();
   await page.waitForFunction(()=>document.querySelectorAll('#seDriveCards article').length===2);
   assert.match(await page.locator('#seDriveBreadcrumb').innerText(),/Characters.*Nyxen/s);
   assert(await page.locator('#seDriveChoose').isHidden(),'Discovery should not require Picker');
   assert.equal(await page.locator('#seDriveCards [data-drive-open]').count(),2);
   await page.locator('#seDriveSearch').fill('Nyxen');
   assert.equal(await page.locator('#seDriveCards article').count(),1);
   await page.locator('#seDriveSearch').fill('');
   assert(await page.evaluate(()=>!!window.SWYRL_ENGINE_MODEL_FORGE_NATIVE?.replace&&!!window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate&&!!window.SWYRL_ENGINE_MY_PROJECTS_UPDATE_489?.validateModel),'Native bridge missing');
   await page.screenshot({path:path.join(output,'drive-library.png')});
   await page.locator('#seDriveBreadcrumb button').first().click();
   assert.equal(await page.locator('[data-drive-folder="qa_folder"]').count(),1);
   await page.screenshot({path:path.join(output,'drive-folders.png')});
   await page.locator('#seDriveAll').click();
   assert.equal(await page.locator('#seDriveCards [data-drive-open]').count(),2);
   assert(await page.evaluate(()=>Object.keys(sessionStorage).some(k=>k.startsWith('swrlz.drive.tab-session.v1:'))));
   await page.locator('#seDriveDisconnect').click();
   assert.equal(await page.locator('#seDriveCards article').count(),0);
   assert(await page.evaluate(()=>!Object.keys(sessionStorage).some(k=>k.startsWith('swrlz.drive.tab-session.v1:'))));
   await page.locator('#se170-tab-starter').click();
   await page.evaluate(()=>document.getElementById('projectHub').classList.remove('show'));
   console.log('SWRLZ_DRIVE_LIBRARY_UI_PASS');
  }
  await page.locator('#se355UVEditorOpen').click({timeout:20000});
  await page.locator('[data-se551="expand"]').click({timeout:20000});
  await page.locator('#se552UVHost [data-se552-regions]').check({timeout:20000});
  try{
   await page.waitForFunction(()=>window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels>=1,null,{timeout:20000});
  }catch(e){
   console.log('SE556_OVERLAY_STATE',JSON.stringify(await page.evaluate(()=>({state:window.SWYRL_ENGINE_UV_NUMBERING.inspect(),info:document.getElementById('se356UVInfo')?.textContent,host:!!document.getElementById('se552UVHost'),checkbox:document.querySelector('[data-se552-regions]')?.checked}))));
   throw e;
  }
  const labels=await page.evaluate(()=>window.SWYRL_ENGINE_UV_NUMBERING.inspect());
  assert(labels.enabled&&labels.model&&labels.labels>=1,JSON.stringify(labels));
  await page.screenshot({path:path.join(output,'native-uv-numbered.png')});
  await page.locator('[data-se556-model]').uncheck();
  await page.waitForFunction(()=>window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels===0);
  await page.locator('[data-se556-model]').check();
  await page.locator('[data-se556-view]').click();
  await page.waitForFunction(()=>!document.getElementById('se552UVHost')&&window.SWYRL_ENGINE_UV_NUMBERING.inspect().labels>=1);
  assert.equal(errors.filter(x=>/ReferenceError|TypeError|SyntaxError/.test(x)).length,0,errors.join('\n'));
  await page.screenshot({path:path.join(output,'native-numbered-model.png')});
  await require('./ovh_editor_wheely_browser.cjs').verify(browser,root,output);
  if(driveQA){
   const rigLayout=await page.evaluate(()=>{const play=document.getElementById('modelAtelierRigPlay'),stop=document.getElementById('modelAtelierRigStop'),del=document.getElementById('modelAtelierRigDeleteKey'),save=document.getElementById('modelAtelierRigKey');return !!(play&&stop&&del&&save&&play.parentElement===stop.parentElement&&play.parentElement.dataset.seDriveRigPlayback==='1'&&del.parentElement.dataset.seDriveRigDelete==='1'&&save.parentElement.dataset.seDriveRigEdit==='1'&&play.parentElement.nextElementSibling===save.parentElement&&save.parentElement.nextElementSibling===del.parentElement);});
   assert(rigLayout,'Animation playback and destructive actions must be separate native rows');
   await page.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-mine').click();});
   await page.locator('#seDriveTab-drive').click();
   await page.waitForFunction(()=>!document.getElementById('seDriveConnect').disabled);
   await page.locator('#seDriveConnect').click();
   await page.locator('[data-drive-folder="qa_folder"]').waitFor();
   await page.reload({waitUntil:'domcontentloaded',timeout:90000});
   await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&document.getElementById('se476StartupGate'),null,{timeout:90000});
   if(await page.locator('#se476StartupGate').isVisible())await page.locator('#se476ContinueLocal').click();
   await page.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden===true&&document.documentElement.classList.contains('se127-editor-ready'),null,{timeout:45000});
   if(await page.locator('#seReleaseNotesDialog[open]').count())await page.locator('#seReleaseNotesClose').click();
   await page.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-mine').click();});
   await page.locator('#seDriveTab-drive').click();
   await page.locator('[data-drive-folder="qa_folder"]').waitFor({timeout:30000});
   assert(await page.locator('#seDriveConnect').isHidden(),'Unexpired tab session should survive reload');
   await page.screenshot({path:path.join(output,'drive-session-restored.png')});
   await page.locator('#seDriveDisconnect').click();
   assert(await page.evaluate(()=>!Object.keys(sessionStorage).some(k=>k.startsWith('swrlz.drive.tab-session.v1:'))));
   console.log('SWRLZ_DRIVE_RELOAD_AND_RIG_CONTROLS_PASS');
  }
  fs.writeFileSync(path.join(output,'receipt.json'),JSON.stringify({origin,hash,info,labels,errors,realStarterCard:true,accountMode:accountOrigin?'legacy-account-origin':'explicit-local-workspace',accountIntegrationVerified:false,...(driveQA?{driveLibraryUI:true,driveReload:true,rigControlSeparation:true,served:delivered}: {})},null,2));
  console.log('SE556_NUMBERED_MODEL_UV_BROWSER_PASS',JSON.stringify({live,labels}));
  console.log('SE555_DELIVERED_BROWSER_BOOT_PASS',JSON.stringify({live,info,errors:errors.slice(0,5)}));
  }catch(e){
   console.log('SWRLZ_STARTUP_DIAG',JSON.stringify(await page.evaluate(()=>({title:document.title,href:location.href,ready:document.readyState,build:!!window.SWRLZ_FORGE_BUILD,uv:!!window.SWYRL_ENGINE_UV_UNWRAP,startup:window.SWYRL_ENGINE_STARTUP_476?.inspect?.(),frame:document.getElementById('seChatFrame')?.getAttribute('src'),scripts:[...document.scripts].map(s=>s.src).filter(Boolean),body:document.body?.innerText?.slice(0,700)})).catch(()=>null)));
   await page.screenshot({path:path.join(output,'failure.png'),timeout:5000}).catch(()=>{});
   throw e;
  }
 }finally{await browser.close();}
})().catch(e=>{console.error('SE555_DELIVERED_BROWSER_BOOT_FAIL',e.stack||e);process.exitCode=1;});
