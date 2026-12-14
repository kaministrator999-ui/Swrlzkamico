'use strict';
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
const origin='https://40.160.61.231';
const out=process.argv[3]||'extrude-qa';fs.mkdirSync(out,{recursive:true});
(async()=>{const browser=await chromium.launch({args:['--no-sandbox','--enable-unsafe-swiftshader']});let failed=false;
try{for(const cfg of [{name:'phone',width:412,height:915,isMobile:true,hasTouch:true},{name:'desktop',width:1440,height:900,isMobile:false,hasTouch:false},{name:'phone-desktop-site',width:980,height:780,isMobile:true,hasTouch:true}]){
const page=await browser.newPage({viewport:{width:cfg.width,height:cfg.height},isMobile:cfg.isMobile,hasTouch:cfg.hasTouch,serviceWorkers:'block'});
const errors=[],report={cfg,checks:[],errors};page.on('pageerror',e=>errors.push(String(e)));page.on('dialog',d=>d.accept());
const shot=async n=>page.screenshot({path:out+'/'+cfg.name+'-'+n+'.png',timeout:10000});
const check=(n,v)=>{assert(v,n);report.checks.push(n);console.log(cfg.name,n)};
const inspect=()=>page.evaluate(()=>window.SWYRL_ENGINE_MODEL_WORKSHOP.inspect());
const click=async s=>page.locator(s).click({timeout:12000});
try{
const path=require('node:path'),root=path.resolve(process.argv[2]||'dist/engine-runtime');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.glb':'model/gltf-binary'};
await page.route(u=>u.origin===origin,async route=>{
  const rel=decodeURIComponent(new URL(route.request().url()).pathname).split('/').filter(Boolean).join('/')||'index.html';
  const f=path.resolve(root,rel);
  if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile())return route.fulfill({status:404,body:'Not found'});
  return route.fulfill({status:200,body:fs.readFileSync(f),contentType:mime[path.extname(f)]||'application/octet-stream'});
});
report.target='exact release candidate on routed production origin; not an authenticated live session';
await page.goto(origin+'/modeler.html?extrudeqa='+Date.now(),{waitUntil:'domcontentloaded',timeout:45000});
await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.ready,null,{timeout:40000});
if(await page.locator('#se476StartupGate').isVisible())await click('#se476ContinueLocal');
await page.waitForFunction(()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.()?.finished&&window.SWYRL_ENGINE_PROGRESSIVE_RAIL_475?.inspect?.()?.mounted,null,{timeout:30000});
if(await page.locator('#seReleaseNotesDialog[open]').count())await click('#seReleaseNotesClose');
check('native runtime boot',await page.evaluate(()=>!!window.SWYRL_ENGINE_MODEL_WORKSHOP));
// Keep the original native-rail regression coverage via the crown's Studio controls.
await click('#seModelWheelLaunch');
await click('#seModelWheel [data-family="Studio"]');
await page.locator('#seModelWheel .se-wheel-tool').filter({hasText:/^Studio controls$/}).click({timeout:12000});
check('native studio controls accessible from crown',await page.locator('#modelAtelierPanel .atelier-head').getAttribute('data-se-wheel-studio-open')==='true');
const meshes=page.locator('#modelAtelierToolRail > button').filter({hasText:/^Meshes$/}).first();
let prior=(await inspect()).selection.partId;
for(const [kind,name] of [['sphere','Sphere'],['cylinder','Cylinder'],['cone','Cone'],['box','Cube']]){
 await meshes.click({timeout:12000});
 const card=page.locator('#se561PrimitiveGrid button[data-se561-primitive="'+kind+'"]');
 await card.waitFor({state:'visible',timeout:12000});
 if(kind==='sphere'){
  check('four illustrated primitive cards',await page.locator('#se561PrimitiveGrid button svg').count()===4);
  await shot('meshes-create-menu');
 }
 check('visible '+name+' label',(await card.innerText()).trim()===name);
 await card.click({timeout:12000});
 await page.waitForFunction(old=>{const s=window.SWYRL_ENGINE_MODEL_WORKSHOP.inspect().selection;return !!s.partId&&s.partId!==old&&s.mode==='mesh'&&s.triangleCount>0},prior,{timeout:12000});
 const selected=(await inspect()).selection;
 check('created '+name+' through two-click UI',selected.name.startsWith(name)&&selected.partId!==prior);
 prior=selected.partId;
 check('primitive menu closes after creation',await page.locator('#se474ToolFlyout').isHidden());
 await shot('created-'+kind);
}
await page.locator('#modelAtelierToolRail > button').filter({hasText:/^Sculpt$/}).first().click({timeout:12000});await shot('sculpt-menu');
const hit=await page.locator('#se474ToolFlyout button[data-se474-value="Extrude"]').evaluate(el=>{const r=el.getBoundingClientRect(),p=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return {clickable:el.contains(p),hit:p?.outerHTML.slice(0,200),layer:getComputedStyle(el.closest('#se474ToolFlyout')).zIndex,scene:getComputedStyle(document.querySelector('.atelier-scene')).zIndex}});report.menuHit=hit;console.log(cfg.name,'menu hit',JSON.stringify(hit));check('Extrude button owns pointer target',hit.clickable);
await click('#se474ToolFlyout button[data-se474-value="Extrude"]');await shot('extrude-selection');
await click('button[data-se474-value="face"]');check('face mode via real tool menu',(await inspect()).selection.mode==='face');
if(await page.locator('#se480MakeEditable').isVisible())await click('#se480MakeEditable');
if((await inspect()).selection.mode!=='face')await click('button[data-se474-value="face"]');
const seeded=await page.evaluate(()=>{const api=window.SWYRL_ENGINE_MODEL_WORKSHOP,s=api.inspect();return api.selectRegion(0,s.selection.partId)});check('native face-region fixture selected',seeded?.ok);
const region=page.locator('#se477SelectionShapes button[data-se474-value="region"]');if(await region.isVisible())await region.click();
const amount=page.locator('#se451AmountNumber');
await amount.waitFor({state:'visible',timeout:12000});
await amount.fill('0.5');await page.waitForFunction(()=>window.SWYRL_ENGINE_MODEL_WORKSHOP.inspect().preview.active,null,{timeout:12000});
const details=page.locator('details').filter({has:page.locator('#modelAtelierWorkshopExtrudeU')});if(!(await details.evaluate(el=>el.open)))await details.locator('summary').click();
await shot('cap-menu');
const input=async (id,value)=>{const loc=page.locator('#modelAtelierWorkshopExtrude'+id);await loc.fill(String(value));await loc.dispatchEvent('change');await page.waitForTimeout(150);check('cap control '+id,await page.locator('#se559CapStatus').innerText().then(t=>/updated/i.test(t)));};
for(const [id,value] of [['Scale',.6],['Left',.9],['Right',1.1],['U',1.2],['V',.8],['Segments',4],['Curve',2],['X',.02],['Y',.02],['Z',.02],['TiltX',3],['TiltY',3],['TiltZ',5]])await input(id,value);
await shot('modified-preview');const before=(await inspect()).preview;
await amount.fill('0.7');await page.waitForTimeout(300);check('depth retains cap fields',await page.locator('#modelAtelierWorkshopExtrudeScale').inputValue()==='0.6'&&(await inspect()).preview.active);
await page.locator('#modelAtelierWorkshopExtrudeSegments').fill('0');await page.locator('#modelAtelierWorkshopExtrudeSegments').dispatchEvent('change');await page.waitForTimeout(200);check('invalid segments block Apply',await page.locator('#se451Apply').isDisabled());await shot('invalid');
await click('#se559ResetCap');check('reset restores scale',await page.locator('#modelAtelierWorkshopExtrudeScale').inputValue()==='1');
check('reset restores segment count',await page.locator('#modelAtelierWorkshopExtrudeSegments').inputValue()==='1');
await input('Scale',.5);await input('Segments',3);await shot('taper-final');
await click('#se451Apply');check('Apply commits preview',!(await inspect()).preview.active);await shot('applied');
await amount.fill('0.4');await page.waitForFunction(()=>window.SWYRL_ENGINE_MODEL_WORKSHOP.inspect().preview.active,null,{timeout:12000});
await click('#se451Cancel');check('Cancel clears preview',!(await inspect()).preview.active);
check('no browser runtime errors',errors.length===0);
report.previewStats=before.stats;
}catch(e){failed=true;report.failure=String(e.stack||e);console.error(cfg.name,report.failure);await shot('failure').catch(()=>{});}
finally{fs.writeFileSync(out+'/'+cfg.name+'.json',JSON.stringify(report,null,2));await page.close();}
}}finally{await browser.close();}if(failed)process.exitCode=1;})().catch(e=>{console.error(e);process.exitCode=1;});
