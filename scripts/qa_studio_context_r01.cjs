'use strict';
// Real Chromium with exact review bundle and broker; account API is network-isolated fixture.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),crypto=require('crypto');
const conf=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const ENGINE='https://swrlz-engine.duckdns.org',CHAT='https://swrlz-chat.duckdns.org:8443';
const out=conf.output;fs.mkdirSync(out,{recursive:true});
const pair='1'.repeat(32),token='sfe1_'+'a'.repeat(43),user={id:'google:review-fixture',displayName:'QA Existing Google Account'};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const specs=(conf.assets||[]).map(x=>{const bytes=fs.readFileSync(x.file);assert.equal(sha(bytes),x.sha256);return {...x,bytes}});
const mime=p=>p.endsWith('.html')?'text/html':p.endsWith('.js')||p.endsWith('.mjs')?'text/javascript':p.endsWith('.json')?'application/json':p.endsWith('.png')?'image/png':'application/octet-stream';
(async()=>{
const b=await chromium.launch({headless:true,executablePath:conf.chromium||'/usr/bin/chromium',args:['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--disable-background-networking']});
try{
 for(const mode of conf.mode?[conf.mode]:['mobile-account','desktop-context']){
  const mobile=mode.startsWith('mobile'),viewport=mobile?{width:412,height:915}:{width:1280,height:800},ctx=await b.newContext({viewport,screen:viewport,hasTouch:mobile,isMobile:mobile,deviceScaleFactor:1,serviceWorkers:'block',reducedMotion:'reduce'});
  const errors=[],state={binding:null,approved:false,exchanged:false,pairs:0,googleCalls:0,authenticatedReads:0,cloudReads:0,mediaReads:[],revoked:false};
  ctx.on('page',p=>p.on('pageerror',e=>{errors.push(String(e));console.log('PAGEERROR',String(e))}));
  await ctx.route('**/*',async r=>{
   const req=r.request(),u=new URL(req.url()),p=u.pathname,body=()=>req.postDataJSON();
   const respond=(v,status=200,headers={})=>r.fulfill({status,json:v,headers:{'Cache-Control':'no-store',...headers}});
   if(u.origin===ENGINE){const rel=p.slice(1)||'index.html';const f=path.resolve(conf.overlay,rel);if(f.startsWith(path.resolve(conf.overlay)+path.sep)&&fs.existsSync(f)&&fs.statSync(f).isFile())return r.fulfill({path:f,contentType:mime(f),headers:{'Cache-Control':'no-store'}});return r.fulfill({status:404});}
   if(u.origin===CHAT){
    if(p==='/')return r.fulfill({contentType:'text/html',body:'<!doctype html><html><body><script src="/forge/embed-client.js"></script></body></html>'});
    if(p==='/forge/embed-client.js')return r.fulfill({path:conf.broker,contentType:'text/javascript'});
    if(p==='/forge/login')return r.fulfill({path:conf.popup,contentType:'text/html'});
    if(p==='/api/forge/embed/pair'&&req.method()==='POST'){
     const v=body();assert.equal(v.parentOrigin,ENGINE);assert.equal(v.challenge.length,43);state.binding={parentOrigin:v.parentOrigin,hostId:v.hostId,channelId:v.channelId};state.challenge=v.challenge;state.expiry=Date.now()/1000+300;state.pairs++;return respond({pairId:pair,loginUrl:'/forge/login?pairId='+pair,...state.binding,expiresAt:state.expiry});
    }
    if(p==='/api/forge/embed/pair/'+pair)return respond({pairId:pair,...state.binding,approved:state.approved,expiresAt:state.expiry});
    if(p==='/api/forge/embed/pair/approve'){
     const v=body();assert.equal(req.headers().origin,CHAT);assert.equal(v.pairId,pair);for(const k of Object.keys(state.binding))assert.equal(v[k],state.binding[k]);state.approved=true;return respond({approved:true});
    }
    if(p==='/api/forge/embed/pair/exchange'){
     const v=body();assert(state.approved&&!state.exchanged);assert.equal(v.pairId,pair);assert.equal(crypto.createHash('sha256').update(v.verifier).digest('base64url'),state.challenge);for(const k of ['hostId','channelId'])assert.equal(v[k],state.binding[k]);state.exchanged=true;return respond({token,user,...state.binding,expiresAt:Date.now()/1000+3600});
    }
    if(p==='/api/account/me'){
     if(req.frame().url().startsWith(CHAT+'/forge/login')&&!req.headers()['x-swrlz-forge-session']){state.authenticatedReads++;return respond({user,durable:true});}
     if(req.headers()['x-swrlz-forge-session']==='Bearer '+token&&state.exchanged&&!state.revoked)return respond({user,durable:true});
     return respond({detail:'ACCOUNT_SESSION_INVALID'},401);
    }
    if(p==='/api/account/google'){state.googleCalls++;return respond({detail:'No real authentication used'},403)}
    if(p==='/api/account/status')return respond({googleClientId:'',durable:true});
    if(p==='/api/forge/projects'){
     assert.equal(req.headers()['x-swrlz-forge-session'],'Bearer '+token);state.cloudReads++;
     return respond({projects:[{id:'f'.repeat(32),name:'QA Account Project',revision:1}]});
    }
    if(p==='/api/forge/embed/logout'){state.revoked=true;return respond({ok:true})}
    return respond({});
   }
   if(u.origin==='https://www.googleapis.com'&&p.startsWith('/drive/v3/files')){
    const hdr={'access-control-allow-origin':'*','access-control-allow-headers':'authorization,content-type','access-control-allow-methods':'GET,OPTIONS'};
    if(req.method()==='OPTIONS')return r.fulfill({status:204,headers:hdr});
    const id=p.split('/').at(-1),meta=x=>({id:x.id,name:x.name,mimeType:x.mimeType,size:String(x.bytes.length),version:'1',sha256Checksum:x.sha256,trashed:false,parents:[],capabilities:{canDownload:true}});
    if(id==='files'){const n=u.searchParams.get('q')?.match(/name = '([^']+)'/)?.[1];return respond({files:specs.filter(x=>!n||x.name===n).map(meta)},200,hdr);}
    const x=specs.find(x=>x.id===id);if(!x)return respond({},404,hdr);
    if(u.searchParams.get('alt')==='media'){state.mediaReads.push(x.name);return r.fulfill({path:x.file,contentType:x.mimeType,headers:hdr});}
    return respond(meta(x),200,hdr);
   }
   return r.fulfill({status:404});
  });
  const p=await ctx.newPage();p.setDefaultTimeout(90000);
  await p.addInitScript(()=>{localStorage.setItem('swyrl.engine.performance.v1',JSON.stringify({preset:'custom',renderScale:.75,shadows:false,shadowSize:512,maxFps:30}));sessionStorage.setItem('swrlz.drive.tab-session.v1:26518643361-g95829pm1d2ilad29kdhomtj1qnhgput.apps.googleusercontent.com',JSON.stringify({token:'local-isolated-fixture-not-a-real-credential',expires:Date.now()+3600000,fullRead:true,canSave:false}));});
  p.on('dialog',d=>void d.accept());await p.goto(ENGINE+'/index.html',{waitUntil:'domcontentloaded',timeout:90000});
  await p.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect().account==='guest',null,{timeout:90000});
  assert.equal(await p.locator('#se476SignIn').innerText(),'Connect Google account');
  assert.match(await p.locator('#se476AccountLabel').innerText(),/Account link not active/);
  assert.match(await p.locator('#se476AccountHelp').innerText(),/Drive authorization is separate/);
  assert.equal(state.pairs,0);
  assert.equal(await p.evaluate(()=>window.SWYRL_ENGINE_STARTUP_ACCOUNT_476.connected()),false);
  // Forged page-level DOM event cannot assert a signed-in account.
  await p.evaluate(()=>dispatchEvent(new CustomEvent('swrlz:account-assets',{detail:{authenticated:true,user:{name:'forged'}}})));
  assert.equal(await p.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().account),'guest');
  console.log(mode,'GUEST_READY');
  if(mobile){
   await p.screenshot({path:path.join(out,'startup-unlinked.png')});
   const popwait=ctx.waitForEvent('page');await p.locator('#se476SignIn').tap();const pop=await popwait;
   await pop.waitForURL(CHAT+'/forge/login?pairId='+pair);await pop.waitForFunction(()=>!document.querySelector('#connect').disabled);
   assert.match(await pop.locator('#account').innerText(),/QA Existing Google Account/);
   await pop.locator('#connect').click();await p.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().account==='connected');
   await p.waitForFunction(()=>Array.from(document.querySelector('#se476Projects').options).some(o=>o.text.includes('QA Account Project')));
   assert.equal(await p.locator('#se476SignIn').isVisible(),false);
   assert.equal(state.pairs,1);assert.equal(state.googleCalls,0);assert(state.approved&&state.exchanged&&state.authenticatedReads===1&&state.cloudReads>=1);
   await p.screenshot({path:path.join(out,'startup-account-connected.png')});
   const stale=state.pairs;await p.evaluate(()=>{dispatchEvent(new Event('focus'));dispatchEvent(new CustomEvent('swrlz:account-assets',{detail:{authenticated:false}}))});
   assert.equal(await p.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().account),'connected');assert.equal(state.pairs,stale);
   console.log('ACCOUNT_REUSED_NO_GOOGLE_CREDENTIAL_PROMPT',JSON.stringify({pairs:state.pairs,googleCalls:state.googleCalls,authenticatedReads:state.authenticatedReads,cloudReads:state.cloudReads}));
   // Logout through actual broker and server fixture; Google Drive remains a separate authorization.
   const frame=p.frameLocator('#seChatFrame');await frame.locator('body').evaluate(async()=>{await fetch('/api/account/logout',{method:'POST'})});
   await p.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().account==='guest');
   assert.equal(await p.locator('#se476SignIn').isVisible(),true);
   assert.equal(await p.locator('#se476Projects option').count(),1);assert(state.revoked);
   console.log('ACCOUNT_LOGOUT_PRESERVED');
  }
  await p.locator('#se476ContinueLocal').click();await p.waitForFunction(()=>document.getElementById('se476StartupGate').hidden&&document.documentElement.classList.contains('se127-editor-ready'));
  if(await p.locator('#seReleaseNotesDialog[open]').count())await p.locator('#seReleaseNotesClose').click();
  // Real canonical Dragon Den native file; no project names are spoofed.
  await p.locator('#fileInput').setInputFiles(conf.dragonDen);
  await p.waitForFunction(()=>window.SWYRL_ENGINE_AGENT?.inspectScene?.().project.name==='Dragon Den — Embervault Atelier');
  await p.waitForFunction(()=>document.getElementById('ef628LaunchMenu').disabled);
  const menu=async()=>p.evaluate(()=>window.SWYRL_ENGINE_GAME_MENU_CONTEXT.inspect());
  assert.equal((await menu()).available,false);assert.equal((await menu()).kind,null);assert.match(await p.locator('#ef628LaunchMenu').getAttribute('title'),/no game menu/);
  let original=await p.evaluate(()=>{const d=window.SWYRL_ENGINE_AGENT.inspectScene();return [d.project.name,d.project.kind,d.scene.actors.length]});
  await p.locator('#ef628LaunchMenu').evaluate(b=>b.click());
  assert(!(await p.evaluate(()=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().open)));
  assert.deepEqual(await p.evaluate(()=>{const d=window.SWYRL_ENGINE_AGENT.inspectScene();return [d.project.name,d.project.kind,d.scene.actors.length]}),original);
  await p.screenshot({path:path.join(out,mode+'-dragon-den.png')});console.log(mode,'DRAGON_DEN_NO_WRONG_MENU',JSON.stringify({original,menu:await menu()}));
  if(!mobile){
   // Existing generic menu level route, selected explicitly from starter library.
   await p.locator('#projectBtn').click();await p.evaluate(()=>document.getElementById('se236StarterTab-games').click());
   const sheep=p.locator('button[data-project-template="sheep-tag-meadow"]');await sheep.waitFor({state:'visible'});await sheep.click();
   await p.waitForFunction(()=>!document.getElementById('projectHub').classList.contains('show')&&window.SWYRL_ENGINE_GAME_MENU_CONTEXT.inspect().kind==='native-level');
   assert.equal(await p.locator('#ef628LaunchMenu').isEnabled(),true);
   const levelMenu=await menu();await p.locator('#ef628LaunchMenu').click();
   await p.waitForFunction(()=>window.SWYRL_ENGINE_LEVELS.status().playingMenu===true||!!document.getElementById('st141RuntimeMenu'));
   assert(!(await p.evaluate(()=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().open)));assert(await p.locator('#st141RuntimeMenu').isVisible());
   await p.screenshot({path:path.join(out,'native-game-menu.png')});
   await p.locator('#se145ExitEditor').click();await p.waitForFunction(()=>!document.getElementById('st141RuntimeMenu'));
   console.log('NATIVE_PROJECT_MENU',JSON.stringify(levelMenu));
   if(specs.length){
    // The explicit Emberfall starter card remains the initial game entry.
    await p.locator('#projectBtn').click();await p.evaluate(()=>{document.getElementById('se170-tab-mine').click();});
    await p.locator('#seDriveTab-drive').waitFor({state:'attached'});await p.evaluate(()=>document.getElementById('seDriveTab-drive').click());await p.waitForTimeout(700);
    await p.evaluate(()=>{document.getElementById('se170-tab-starter').click();document.getElementById('se236StarterTab-games')?.click()});await p.locator('#ef628HubMenu').click();
    await p.locator('#ef628SinglePlayer').click();if(!await p.locator('#ef628Creation').isVisible())await p.locator('#ef628NewCharacter').click();
    await p.locator('label.ef628-class:has(input[value=nyx])').click();await p.locator('#ef628Name').fill('QA Nyx');await p.locator('#ef628Create').click();await p.locator('#ef628StartGame').click();
    await p.waitForFunction(()=>window.SWYRL_ENGINE_EMBERFALL?.status?.()?.active||document.getElementById('ef628MenuStatus')?.textContent.match(/Could not (start|load)/),null,{timeout:240000});
    assert(await p.evaluate(()=>window.SWYRL_ENGINE_EMBERFALL.status().active));console.log('ACTUAL_NYX_NATIVE_PLAY');
    // Return via actual game menu, then close to the same project editor.
    await p.locator('#ef628ReturnMenu').click();await p.waitForFunction(()=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().screen==='select');
    await p.locator('#ef628Exit').click();await p.waitForFunction(()=>!document.getElementById('ef628GameMenu').open);
    assert.equal((await menu()).kind,'registered');assert(await p.locator('#ef628LaunchMenu').isEnabled());
    const snap=await p.evaluate(()=>{const d=window.SWYRL_ENGINE_AGENT.inspectScene();return [d.project.name,d.project.kind,d.scene.actors.length,d.project.arpg.characterProfile?.name]});
    await p.locator('#ef628LaunchMenu').click();await p.waitForFunction(()=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().open);
    await p.locator('#ef628SinglePlayer').click();await p.waitForFunction(()=>window.SWYRL_ENGINE_EMBERFALL_MENU.inspect().screen==='select');
    assert.match(await p.locator('#ef628Profiles').innerText(),/QA Nyx/);
    await p.screenshot({path:path.join(out,'lanternreach-context-menu.png')});
    await p.locator('#ef628Exit').click();
    assert.deepEqual(await p.evaluate(()=>{const d=window.SWYRL_ENGINE_AGENT.inspectScene();return [d.project.name,d.project.kind,d.scene.actors.length,d.project.arpg.characterProfile?.name]}),snap);
    console.log('NATIVE_LANTERNREACH_ACTIVE_MENU_PRESERVED',JSON.stringify({snap,menu:await menu(),mediaReads:state.mediaReads}));
   }
  }
  assert.deepEqual(errors,[]);fs.writeFileSync(path.join(out,mode+'-receipt.json'),JSON.stringify({mode,state:{...state,binding:undefined,challenge:undefined},errors},null,2));console.log('PASS',mode);await ctx.close();
 }
}finally{await b.close()}
})().catch(x=>{console.error(x.stack);process.exit(1)});
