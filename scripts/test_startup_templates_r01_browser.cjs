/* Isolated actual Chromium regression for startup template R01. No account, remote project or private asset access.
 * Usage: CHROMIUM_BIN=/tmp/chromium node scripts/test_startup_templates_r01_browser.cjs qa/startup-r01/overlay qa/startup-r01/evidence
 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const crypto = require('node:crypto');
const { chromium } = require('playwright');

const overlay = path.resolve(process.argv[2] || 'qa/startup-r01/overlay');
const evidence = path.resolve(process.argv[3] || 'qa/startup-r01/evidence');
const timeout = 90000;
const fixture = 'startup-r01-safe-fixture';
const results = [];
const stages=[];
function stage(name){stages.push(name);console.log('[startup R01]',name);fs.writeFileSync(path.join(evidence,'stages.json'),JSON.stringify(stages,null,2));}
const errors = [];
const hashes = {};
const intercepted={canonicalStatic:0,loopbackStatic:0,blocked:0,websocketBlocked:0,paths:{}};
const staticAllowlist=new Set(['index.html','modeler.html','swrlz-engine-v11.552.js','assets/uv-unwrapper/uv_atlas_core_v11_555.mjs','assets/uv-unwrapper/uv_lscm_core_v11_555.mjs']);
function allowedPath(pathname){const normalized=pathname==='/'?'index.html':pathname.slice(1);return staticAllowlist.has(normalized)?normalized:null;}
const mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.png':'image/png','.svg':'image/svg+xml','.json':'application/json','.wasm':'application/wasm'};
fs.mkdirSync(evidence,{recursive:true});
for(const file of fs.readdirSync(overlay).filter(f=>f.endsWith('.html')||f.endsWith('.js'))) hashes[file]=crypto.createHash('sha256').update(fs.readFileSync(path.join(overlay,file))).digest('hex');
assert.equal(hashes['index.html'],hashes['modeler.html']);
const server=http.createServer((req,res)=>{
  let filename;
  try {const approved=allowedPath(new URL(req.url,'http://127.0.0.1').pathname);if(!approved){res.writeHead(404);return res.end();}filename=path.resolve(overlay,approved);}catch{res.writeHead(400);return res.end();}
  if(filename===overlay)filename=path.join(overlay,'index.html');
  if(!filename.startsWith(overlay+path.sep)||!fs.existsSync(filename)||!fs.statSync(filename).isFile()){res.writeHead(404);return res.end();}
  const real=fs.realpathSync(filename);if(!real.startsWith(fs.realpathSync(overlay)+path.sep)){res.writeHead(403);return res.end();}
  res.writeHead(200,{'Content-Type':mime[path.extname(filename)]||'application/octet-stream','Cache-Control':'no-store'});
  fs.createReadStream(filename).pipe(res);
});
const wait=(p,fn,arg)=>p.waitForFunction(fn,arg,{timeout});
const snapshot=(p,name)=>p.screenshot({path:path.join(evidence,name+'.png'),animations:'disabled'});
async function run(){
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const origin='http://127.0.0.1:'+server.address().port;
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||(fs.existsSync('/tmp/chromium')?'/tmp/chromium':undefined),headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-rasterization']});
  let activePage=null;
  try{
    async function fresh(viewport,mobile=false,nativeHost=false){
      const context=await browser.newContext({viewport,isMobile:mobile,hasTouch:mobile,serviceWorkers:'block'});
      // The real local project library is intentionally mounted only on the
      // engine's canonical origin. For the native saved-project test, emulate
      // that document origin using wholly intercepted local static files.
      // Never issue a production request; no cookie/account/Drive fixture data.
      const pageOrigin=nativeHost?'https://swrlz-engine.duckdns.org':origin;
      await context.route('**/*',async r=>{
        const req=r.request(),url=new URL(req.url());
        const approved=allowedPath(url.pathname);
        if(url.origin!==pageOrigin||req.method()!=='GET'||!approved){intercepted.blocked++;return r.fulfill({status:404,body:''});}
        if(!nativeHost){intercepted.loopbackStatic++;return r.continue();}
        const filename=path.resolve(overlay,approved);
        if(!filename.startsWith(overlay+path.sep)||!fs.existsSync(filename)||!fs.statSync(filename).isFile())return r.fulfill({status:404,body:''});
        const real=fs.realpathSync(filename);
        if(!real.startsWith(fs.realpathSync(overlay)+path.sep))return r.fulfill({status:403,body:''});
        intercepted.canonicalStatic++;intercepted.paths[approved]=(intercepted.paths[approved]||0)+1;
        return r.fulfill({status:200,path:real,contentType:mime[path.extname(filename)]||'application/octet-stream'});
      });
      if(typeof context.routeWebSocket!=='function')throw Error('Playwright routeWebSocket is required to isolate all network access');
      await context.routeWebSocket('**/*',ws=>{intercepted.websocketBlocked++;ws.close();});
      const p=await context.newPage();activePage=p;p.on('pageerror',e=>errors.push(e.message));p.on('dialog',d=>d.accept());
      p.setDefaultTimeout(timeout);
      await p.goto(pageOrigin+'/index.html',{waitUntil:'domcontentloaded',timeout});
      await wait(p,()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready&&!document.getElementById('se476StartupGate')?.hidden&&!document.getElementById('seStartupBrowseStarters')?.disabled);
      await p.locator('#seStartupBrowseStarters').waitFor({state:'visible'});
      // Native splash is pointer-events:none; hit testing alone can pass while
      // it is still visually covering the welcome. Observe the real CSS fade.
      await wait(p,()=>{const splash=document.getElementById('se185Init');if(!splash)return true;const style=getComputedStyle(splash);return style.visibility==='hidden'||style.display==='none'||Number(style.opacity)<=0.001;});
      await p.locator('#seStartupBrowseStarters').click({trial:true,timeout});
      return {context,p};
    }
    const pref=p=>p.evaluate(()=>JSON.stringify(window.SWYRL_ENGINE_SAVED_DEFAULT?.read?.()??null));
    async function choose(p,id,tab){
      const before=await pref(p);
      await p.locator('#'+id).click();
      await wait(p,()=>document.getElementById('se476StartupGate')?.hidden&&document.getElementById('projectHub')?.classList.contains('show'));
      await wait(p,t=>document.getElementById(t)?.getAttribute('aria-selected')==='true',tab);
      assert.equal(await pref(p),before,'explicit browse must not save a default');
    }
    const desktop=await fresh({width:1280,height:800});
    let p=desktop.p;
    assert.equal(await p.locator('#se476Projects').count(),1);
    assert.equal(await p.locator('#se476SignIn').count(),1);
    assert.equal(await p.locator('#se476Remember').count(),1);
    await snapshot(p,'startup-desktop');stage('desktop welcome visible');
    await choose(p,'seStartupBrowseStarters','se170-tab-starter');stage('desktop starter tab open');
    const search=p.locator('#seStartupTemplateSearch');
    await search.waitFor({state:'visible'});
    await search.fill('zz-no-match-r01');
    await wait(p,()=>document.getElementById('seStartupTemplateStatus')?.textContent.includes('No matching'));
    await p.locator('#seStartupClearSearch').click();
    await p.locator('#se236StarterTab-models').click();
    await search.fill('new model project');
    await p.locator('button[data-project-template="blank-model"]').waitFor({state:'visible'});
    await p.locator('button[data-project-template="wolf-model"]').waitFor({state:'hidden'});
    assert.equal(await p.locator('button[data-project-template="wolf-model"]').count(),1,'search cannot remove native card');
    await p.locator('#seStartupClearSearch').click();
    await p.locator('button[data-project-template="wolf-model"]').waitFor({state:'visible'});
    await snapshot(p,'starter-catalog-models');
    await p.locator('button[data-project-template="blank-model"]').click();
    await wait(p,()=>!document.getElementById('projectHub')?.classList.contains('show')&&window.SWYRL_ENGINE_WORKSPACES?.active?.()==='modeler');
    results.push('desktop startup, native starter category, search/empty/clear, native model project open');
    await desktop.context.close();
    const mobile=await fresh({width:390,height:844},true,true);p=mobile.p;
    await snapshot(p,'startup-mobile');stage('mobile welcome visible');
    await choose(p,'seStartupBrowseSaved','se170-tab-mine');stage('mobile saved tab open');
    await p.locator('#se184LocalCards').waitFor({state:'attached'});await p.locator('#se529Refresh').waitFor({state:'visible'});stage('native saved library attached in fully intercepted canonical-origin context');
    // Create a safe local fixture from the actual clean native workspace, then
    // exercise the real refresh/list/load controls. Never touch production IDB.
    await p.evaluate(async(id)=>{
      const data=structuredClone(window.SWYRL_ENGINE_AGENT.inspectScene());
      if(!data?.project||!Array.isArray(data.scene?.actors))throw Error('Native scene fixture unavailable');
      data.project.instanceId=id;data.project.name='Startup R01 safe fixture';data.project.projectName='Startup R01 safe fixture';
      const record={id,name:'Startup R01 safe fixture',starterId:'blank-scene',updatedAt:new Date().toISOString(),data};
      const db=await new Promise((resolve,reject)=>{const req=indexedDB.open('swyrl-engine-projects-v1',2);req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);req.onblocked=()=>reject(Error('Safe local fixture DB blocked'));req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains('projects'))req.result.createObjectStore('projects',{keyPath:'id'});if(!req.result.objectStoreNames.contains('metadata'))req.result.createObjectStore('metadata',{keyPath:'id'});}});
      try{await new Promise((resolve,reject)=>{const tx=db.transaction(['projects','metadata'],'readwrite');tx.objectStore('projects').put(record);const {data,...metadata}=record;tx.objectStore('metadata').put(metadata);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);});}finally{db.close();}
    },fixture);stage('safe local native fixture stored');
    const localTab=p.locator('#seDriveTab-local');if(await localTab.isVisible())await localTab.click();
    // Use the visible native library commands, not hidden legacy list tools.
    await p.locator('#se529Refresh').click();stage('native visible refresh clicked');
    const card=p.locator('#se184LocalCards article[data-project-id="'+fixture+'"]');
    await card.waitFor({state:'visible'});stage('local fixture visible');
    await snapshot(p,'my-projects');
    await card.getByRole('button',{name:'Open project',exact:true}).click();stage('local fixture open clicked');
    await wait(p,id=>window.SWYRL_ENGINE_STARTUP_476?.readLast?.()?.id===id&&!document.getElementById('projectHub')?.classList.contains('show'),fixture);
    results.push('mobile startup, native My Projects route, native local fixture refresh and reopen');
    await mobile.context.close();
    assert.deepEqual(errors,[],'uncaught page errors');
  } catch(error){if(activePage&&!activePage.isClosed()){try{await snapshot(activePage,'failure');const diagnostic=await activePage.evaluate(()=>({startup:window.SWYRL_ENGINE_STARTUP_476?.inspect?.(),hub:document.getElementById('projectHub')?.classList.contains('show'),selected:document.getElementById('se170-tab-mine')?.getAttribute('aria-selected'),storage:document.getElementById('se170-pane-mine')?.dataset.seDriveTab,refreshDisabled:document.getElementById('se529Refresh')?.disabled,localListCount:document.getElementById('se175LocalProjectList')?.options.length,cards:document.getElementById('se184LocalCards')?.children.length,localStatus:document.getElementById('se175LocalStatus')?.textContent}));fs.writeFileSync(path.join(evidence,'diagnostic.json'),JSON.stringify(diagnostic,null,2));}catch{}}throw error;} finally {await browser.close();}
}
run().then(()=>{const receipt={passed:true,hashes,results,errors,intercepted,stages};fs.writeFileSync(path.join(evidence,'receipt.json'),JSON.stringify(receipt,null,2));console.log(JSON.stringify(receipt));}).catch(e=>{const receipt={passed:false,hashes,results,errors,intercepted,stages,failure:e.stack};fs.writeFileSync(path.join(evidence,'receipt.json'),JSON.stringify(receipt,null,2));console.error(e);process.exitCode=1;}).finally(()=>server.close());
