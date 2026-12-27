'use strict';
const fs=require('fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto'),{chromium}=require('playwright');
const root=path.resolve(process.argv[2],'overlay'),out=path.resolve(process.argv[3]),origin='https://swrlz-engine.duckdns.org';
const files=Object.fromEntries(['index.html','modeler.html','swrlz-engine-v11.552.js'].map(k=>[k,fs.readFileSync(path.join(root,k))]));
const hashes=Object.fromEntries(Object.entries(files).map(([k,v])=>[k,crypto.createHash('sha256').update(v).digest('hex')]));
const key='swyrl.emberfall.character-roster.v1';
(async()=>{fs.mkdirSync(out,{recursive:true});const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_BIN||chromium.executablePath(),args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-rasterization']});const results=[];
try{for(const mobile of [true,false]){
 const width=mobile?412:1200,height=mobile?915:900,context=await browser.newContext({viewport:{width,height},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,serviceWorkers:'block',reducedMotion:'reduce'}),p=await context.newPage(),errors=[],dialogs=[];
 await p.addInitScript(()=>{try{localStorage.setItem('swyrl.engine.performance.v1',JSON.stringify({preset:'custom',renderScale:.5,shadows:false,shadowSize:512,maxFps:30}))}catch{}});p.on('pageerror',e=>errors.push(String(e)));p.on('dialog',d=>{dialogs.push(d.message());void d.accept()});
 await p.route('**/*',r=>{const u=new URL(r.request().url()),name=u.pathname.replace(/^\/+/, '');if(u.origin===origin&&files[name])return r.fulfill({body:files[name],contentType:name.endsWith('.html')?'text/html':'application/javascript'});if(r.request().resourceType()==='document')return r.fulfill({body:'<!doctype html><html></html>',contentType:'text/html'});return r.fulfill({status:404});});
 const ready=async()=>{
  await p.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&document.getElementById('se476StartupGate'),null,{timeout:120000});
  await p.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished||document.getElementById('se476ContinueLocal')?.getClientRects().length>0);
  if(!await p.evaluate(()=>window.SWYRL_ENGINE_STARTUP_476.inspect().finished))await p.locator('#se476ContinueLocal').click();
  await p.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden===true&&document.documentElement.classList.contains('se127-editor-ready'));
  if(await p.locator('#seReleaseNotesDialog[open]').count())await p.locator('#seReleaseNotesClose').click();
 };
 console.log('START',mobile?'mobile':'desktop');await p.goto(origin+(mobile?'/modeler.html':'/index.html'),{waitUntil:'domcontentloaded',timeout:120000});await ready();
 const hub=async()=>{await p.evaluate(()=>{document.getElementById('projectHub').classList.add('show');document.getElementById('se170-tab-starter').click();document.getElementById('se236StarterTab-games')?.click()});await p.locator('#ef628HubMenu').waitFor({state:'visible'})};
 assert(await p.locator('#ef628LaunchMenu').isDisabled());assert.equal(await p.evaluate(()=>window.SWYRL_ENGINE_GAME_MENU_CONTEXT.inspect().available),false);await hub();
 const launch=p.locator('#ef628HubMenu');await launch.scrollIntoViewIfNeeded();assert(await launch.isVisible());
 await (mobile?launch.tap():launch.click());
 const menu=p.locator('#ef628GameMenu');assert(await menu.isVisible());assert.equal(await menu.locator('#ef628SinglePlayer').isVisible(),true);assert.equal(await menu.locator('#ef628StartGame').isVisible(),false);assert.equal(await menu.locator('#ef628Create').isVisible(),false);
 const firstBox=await menu.boundingBox();assert(firstBox.width<=width+1&&firstBox.height<=height+1);
 await p.waitForTimeout(400);await p.screenshot({path:path.join(out,mobile?'main-mobile.png':'main-desktop.png'),timeout:120000}).catch(e=>console.warn('Optional main screenshot',String(e)));
 const single=menu.locator('#ef628SinglePlayer');await single.click();assert(await menu.locator('#ef628StartGame').isDisabled());assert(await menu.locator('#ef628Profiles').innerText().then(t=>t.includes('No characters')));
 async function create(hero,name){if(!await menu.locator('#ef628Creation').isVisible())await menu.locator('#ef628NewCharacter').click();await menu.locator('label.ef628-class:has(input[value='+hero+'])').click();await menu.locator('#ef628Name').fill(name);await menu.locator('#ef628Create').click()}
 await create('nyx','Moonstep');assert.equal(await menu.locator('.ef628-row').count(),1);assert.equal(await menu.locator('.ef628-row[aria-pressed=true] b').innerText(),'Moonstep');assert(await menu.locator('#ef628StartGame').isEnabled());
 await create('aeloria','Moonstep');assert.equal(await menu.locator('.ef628-row').count(),1);assert.match(await menu.locator('#ef628MenuStatus').innerText(),/already exists/);
 await create('aeloria','<script>');assert.equal(await menu.locator('.ef628-row').count(),1);assert.match(await menu.locator('#ef628MenuStatus').innerText(),/Enter a name/);
 await create('aeloria','Ember Crown');assert.equal(await menu.locator('.ef628-row').count(),2);assert.equal(await menu.locator('.ef628-row[aria-pressed=true] b').innerText(),'Ember Crown');
 assert(await menu.locator('#ef628B14').isChecked());assert.equal(await menu.locator('#ef628Civic').count(),0);
 await menu.locator('.ef628-row').first().click();assert.equal(await menu.locator('.ef628-row[aria-pressed=true] b').innerText(),'Moonstep');
 // The selected hero changes the entire preview and control layout. Wait for
 // post-selection layout to settle, not an arbitrarily timed one-frame measure.
 await p.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))});
 const interactive=()=>menu.locator('button:visible,input:visible');
 const readLayout=async()=>await interactive().evaluateAll(nodes=>nodes.map(n=>{const r=n.getBoundingClientRect(),s=getComputedStyle(n);return {id:n.id||n.outerHTML.slice(0,180),tag:n.tagName,x:r.x,width:r.width,height:r.height,minHeight:s.minHeight,cssHeight:s.height,transform:s.transform}}));
 const fits=rows=>rows.length>0&&rows.every(r=>r.x>=-1&&r.x+r.width<=width+1&&(r.tag!=='BUTTON'||(Math.round(r.height*1000)/1000>=44&&parseFloat(r.minHeight)>=44)));
 let layout=await readLayout();const deadline=Date.now()+3000;
 while(!fits(layout)&&Date.now()<deadline){await p.waitForTimeout(100);layout=await readLayout()}
 assert(fits(layout),'Visible controls must fit viewport and have >=44 CSS px button height (including computed min-height): '+JSON.stringify(layout));
 console.log('CONTROL LAYOUT',mobile?'mobile':'desktop',JSON.stringify(layout));
 await menu.locator('#ef628StartGame').scrollIntoViewIfNeeded();
 await p.screenshot({path:path.join(out,mobile?'select-mobile.png':'select-desktop.png'),fullPage:false,timeout:120000}).catch(e=>console.warn('Optional select screenshot',String(e)));
 console.log('CREATED TWO',mobile);const stored=await p.evaluate(k=>JSON.parse(localStorage.getItem(k)),key);assert.equal(stored.profiles.length,2);assert.equal(stored.profiles.find(v=>v.id===stored.selected).hero,'nyx');
 await menu.locator('#ef628Back').click();assert(await single.isVisible());await menu.locator('#ef628Exit').click();assert(!(await menu.isVisible()));
 console.log('RELOAD',mobile);await p.reload({waitUntil:'domcontentloaded',timeout:120000});await ready();assert(await p.locator('#ef628LaunchMenu').isDisabled());await hub();
 await p.locator('#ef628HubMenu').click();await single.click();
 assert.equal(await menu.locator('.ef628-row').count(),2);assert.equal(await menu.locator('.ef628-row[aria-pressed=true] b').innerText(),'Moonstep');assert.equal(await menu.locator('#ef628Civic').count(),0);
 // Public CI has no owner Drive media. Check that failure is safe and the
 // old editor and roster remain available. Private QA proves true game start.
 const before=await p.evaluate(()=>window.SWRLZ_FORGE_AGENT?.inspectScene?.()?.project?.name??null);
 const b14Roster=await p.evaluate(k=>localStorage.getItem(k),key);await menu.locator('#ef628StartGame').click();await p.waitForFunction(()=>document.getElementById('ef628MenuStatus')?.textContent.includes('Could not load the required level-one gear or town.'),null,{timeout:90000});assert(await menu.locator('#ef628B14').isChecked());assert.equal(await menu.locator('#ef628Civic').count(),0);assert.equal(await p.evaluate(k=>localStorage.getItem(k),key),b14Roster);
 if(mobile)await menu.locator('#ef628B11').check();else {await menu.locator('.ef628-row').last().click();await menu.locator('#ef628B09').check();}
 assert(await menu.locator(mobile?'#ef628B11':'#ef628B09').isChecked());
 const rosterBefore=await p.evaluate(k=>localStorage.getItem(k),key);assert.equal(await p.evaluate(k=>localStorage.getItem(k),key),rosterBefore);console.log('START FALLBACK DISCONNECTED',mobile);await menu.locator('#ef628StartGame').click();
 await p.waitForFunction(()=>document.getElementById('ef628MenuStatus')?.textContent.includes('Could not load the required level-one gear or town.'),null,{timeout:90000});
 assert(await menu.isVisible());assert(await menu.locator('#ef628StartGame').isEnabled());assert(await menu.locator(mobile?'#ef628B11':'#ef628B09').isChecked());assert.equal(await p.evaluate(k=>localStorage.getItem(k),key),rosterBefore);assert.equal(await menu.locator('.ef628-row').count(),2);
 assert.equal(await p.evaluate(()=>window.SWYRL_ENGINE_EMBERFALL?.status?.()?.lanternreach??null),null);
 assert.equal(await p.evaluate(()=>window.SWRLZ_FORGE_AGENT?.inspectScene?.()?.project?.name??null),before);
 await menu.locator('#ef628Exit').click();
 await hub();
 for(const old of ['emberfall-lanternreach','emberfall-lanternreach-guardian','emberfall-lanternreach-southgate-b09','emberfall-lanternreach-aeloria-movement-b09'])assert.equal(await p.locator('button[data-project-template="'+old+'"]').count(),1);
 assert.equal(await p.locator('#ef625HeroRoster button[data-lanternreach-hero]').count(),2);assert.equal(await p.locator('#ef627IncludeCivic').count(),0);assert(await p.locator('#ef625HeroRoster input[value=b14]').isChecked());
 // Corrupt local storage must never be overwritten by create actions.
 await p.evaluate(k=>localStorage.setItem(k,'{bad'),key);
 await p.locator('#ef628HubMenu').click();await single.click();assert(await menu.locator('#ef628Create').isDisabled());assert.match(await menu.locator('#ef628MenuStatus').innerText(),/could not be read/);assert.equal(await p.evaluate(k=>localStorage.getItem(k),key),'{bad');
 assert.deepEqual(errors,[]);
 results.push({mobile,hashes,activeGenericDisabled:true,explicitStarterMenu:true,mainSinglePlayer:true,createdTwo:true,duplicateRejected:true,invalidNameRejected:true,reloadSelection:true,disconnectedSafeFailure:true,priorEditorIntact:true,oldCards:4,corruptStoragePreserved:true,explicitEarlierFallback:true,profileStorageUntouched:true,heldCivicAbsent:true,defaultB14:true,b14DisconnectedSafeFailure:true,errors});
 await context.close();
}
fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify(results,null,2));console.log('PASS responsive Emberfall main menu, two profile creation/selection, reload persistence, disconnected safety');
}finally{await browser.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1});

