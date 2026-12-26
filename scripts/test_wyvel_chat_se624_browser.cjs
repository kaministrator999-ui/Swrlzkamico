'use strict';
const fs=require('fs'),path=require('node:path'),assert=require('node:assert/strict');
const crypto=require('node:crypto');
const {chromium}=require('playwright');
const d=path.resolve(process.argv[3]),stage=path.resolve(process.argv[2],'overlay'),origin='https://swrlz-engine.duckdns.org';
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN||chromium.executablePath(),headless:true,args:['--no-sandbox','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader']});
const all=[];fs.mkdirSync(d,{recursive:true});
try{
for(const mode of ['after'])for(const type of ['mobile','desktop']){
 const html=fs.readFileSync(stage+'/modeler.html'),js=fs.readFileSync(fs.existsSync(stage+'/swrlz-engine-v11.552.js')?stage+'/swrlz-engine-v11.552.js':stage+'/engine.js'),mobile=type==='mobile'; const sourceHashes={html:crypto.createHash('sha256').update(html).digest('hex'),js:crypto.createHash('sha256').update(js).digest('hex')};
 const ctx=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1280,height:800},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1,reducedMotion:'reduce'});
 const p=await ctx.newPage(),errors=[],failures=[];p.on('pageerror',e=>{errors.push(String(e));console.log('PAGE ERROR',String(e))});p.on('requestfailed',r=>failures.push(r.url().split('?')[0]));
 await p.route('**/*',async r=>{const q=r.request(),u=new URL(q.url());if(u.origin===origin&&u.pathname==='/modeler.html')return r.fulfill({body:html,contentType:'text/html'});if(u.origin===origin&&u.pathname.endsWith('/swrlz-engine-v11.552.js'))return r.fulfill({body:js,contentType:'application/javascript'});if(q.resourceType()==='document')return r.fulfill({body:'<!doctype html><html></html>',contentType:'text/html'});return r.fulfill({status:404,body:''})});
 try{
 console.log(mode,type,'starting');await p.goto(origin+'/modeler.html',{waitUntil:'domcontentloaded',timeout:120000});
 await p.waitForFunction(()=>window.SWYRL_ENGINE_WHEELY_562?.inspect?.().mounted,null,{timeout:120000});
 await p.waitForFunction(()=>document.querySelector('#se476ContinueLocal')?.getClientRects().length||document.querySelector('#se476OfflineContinue')?.getClientRects().length||document.getElementById('se476StartupGate')?.hidden);
 if(!await p.locator('#se476StartupGate').evaluate(e=>e.hidden)){const b=await p.locator('#se476ContinueLocal').isVisible()?p.locator('#se476ContinueLocal'):p.locator('#se476OfflineContinue');await b.click()}
 await p.waitForFunction(()=>document.getElementById('se476StartupGate')?.hidden&&document.querySelector('#modelAtelierFrameSelected')?.getClientRects().length&&document.querySelector('#seChatToggle')?.getClientRects().length);
 const geom=()=>p.evaluate(()=>{const box=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height,count:document.querySelectorAll(s).length}};return{viewport:[innerWidth,innerHeight],rail:box('.atelier-viewport-controls'),chat:box('#seChatToggle'),frame:box('#modelAtelierFrameSelected'),tools:box('#seModelWheelLaunch'),orbit:box('[data-se430-orientation]'),crown:box('#swWheelyLaunch'),mode:window.SWYRL_ENGINE_WHEELY_562.inspect()}});
 const hit=async sel=>{const loc=p.locator(sel);await loc.waitFor({state:'visible'});const b=await loc.boundingBox(),x=b.x+b.width/2,y=b.y+b.height/2;assert(await loc.evaluate((e,q)=>e.contains(document.elementFromPoint(q.x,q.y)),{x,y}));if(mobile)await p.touchscreen.tap(x,y);else await p.mouse.click(x,y)};
 const snap=async tag=>{const g=await geom();console.log(mode,type,tag,JSON.stringify(g));await p.screenshot({path:d+'/'+mode+'-'+type+'-'+tag+'.png',timeout:90000});return g};
 const first=await snap('start');assert.equal(first.chat.count,1);assert.equal(first.tools.count,1);assert.equal(first.crown.count,1);
 const overlap=(a,b)=>Math.max(0,Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y));
 if(mode==='after'&&mobile){assert.equal(overlap(first.chat,first.rail),0);assert.equal(overlap(first.chat,first.orbit),0);assert.equal(overlap(first.chat,first.tools),0);assert(first.rail.y-first.chat.y-first.chat.h>=6)}
 if(mode==='after'){
 await p.evaluate(()=>window.addEventListener('click',e=>{if(e.target?.closest('#modelAtelierFrameSelected'))window.__chatFrameClicked=true},{capture:true}));
 await hit('#modelAtelierFrameSelected');await p.waitForFunction(()=>window.__chatFrameClicked===true);
 await p.waitForFunction(()=>document.body.textContent.includes('Select a mesh or component to frame.')||document.body.textContent.includes('Selected geometry framed.'));
 await hit('#seChatToggle');await p.waitForFunction(()=>document.getElementById('seChatToggle').getAttribute('aria-expanded')==='true'&&document.getElementById('seChatAccountPanel').classList.contains('se180-chat-visible'));
 await p.screenshot({path:d+'/'+mode+'-'+type+'-chat-open.png',timeout:90000});
 await hit('#seChatClose');await p.waitForFunction(()=>document.getElementById('seChatToggle').getAttribute('aria-expanded')==='false'&&document.getElementById('seChatAccountPanel').hidden);
 console.log('native frame status and Chat open close pass');
 }
 let landscape=null;if(mobile){await p.setViewportSize({width:844,height:390});await p.waitForTimeout(400);landscape=await snap('landscape');assert.equal(overlap(landscape.chat,landscape.frame),0);}
 assert.equal(errors.length,0);assert.equal(failures.length,0);
 all.push({mode,type,sourceHashes,first,landscape,errors,failures});fs.writeFileSync(d+'/receipt.json',JSON.stringify(all,null,2));
 }finally{await ctx.close()}
}
const after=all.find(r=>r.mode==='after'&&r.type==='desktop');const close=(a,b)=>{assert(Math.abs(a.x+a.w-b.x-b.w)<=2,'right edge changed');for(const k of ['y','h','count'])assert(Math.abs(a[k]-b[k])<=2,`${k}: ${a[k]} != ${b[k]}`);assert(a.w>=44,'Chat hitbox too small');};close(after.first.chat,{x:1186.90625,y:734,w:81.09375,h:48,count:1});
close(all.find(r=>r.mode==='after'&&r.type==='mobile').landscape.chat,{x:742.09375,y:238.484375,w:89.90625,h:67.515625,count:1});
console.log('PASS')
}finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})
