'use strict';
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
async function read(p){return p.evaluate(()=>{
 const rect=(sel)=>{const e=document.querySelector(sel);if(!e||!e.getClientRects().length)return null;const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}};
 const cam=window.SWYRL_ENGINE_LANTERNREACH_CAMERA.status();
 const status=window.SWYRL_ENGINE_EMBERFALL.status();
 return {cam,animation:status.lanternreach?.hero?.animation??null,mode:status.lanternreach?.movement?.mode??null,active:document.querySelector('#ef194Hud')?.dataset.ef634Standalone==='true',
 viewport:[innerWidth,innerHeight],top:rect('#ef194Hud .ef194-top'),bars:rect('#ef194Hud .ef194-bars'),stick:rect('#ef194MoveStick'),overview:rect('#ef194Hud .ef194-overview'),menu:rect('#ef628ReturnMenu'),zoomOut:rect('#ef634ZoomOut'),zoomIn:rect('#ef634ZoomIn'),drawer:rect('#contentDrawer'),actions:rect('#ef194Hud .ef194-actions'),talk:rect('#ef627Talk'),dialogue:rect('#ef627Dialogue')};
});}
const overlaps=(a,b)=>a&&b&&a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
function check(r,opts={}){
 assert(r.active);assert(r.cam.active);assert(Math.abs(r.cam.centerNDC[0])<1e-5&&Math.abs(r.cam.centerNDC[1])<1e-5,JSON.stringify(r.cam));
 assert.deepEqual(r.cam.viewport,r.viewport);assert.equal(r.cam.fov,42);
 assert(!r.bars&&!r.overview&&!r.actions&&!r.drawer,JSON.stringify(r));assert(r.top&&r.top.w*r.top.h<13000);
 assert(r.stick&&r.stick.w>=104&&r.stick.h>=104);assert(r.menu&&r.menu.h>=48-1);
 if(!r.talk&&!r.dialogue){assert(r.zoomOut&&r.zoomIn&&r.zoomOut.w>=48-1&&r.zoomIn.h>=48-1);}
 const controls=[r.top,r.stick,r.menu,r.zoomOut,r.zoomIn,r.talk,r.dialogue].filter(Boolean);
 for(let i=0;i<controls.length;i++){const a=controls[i];assert(a.x>=0&&a.y>=0&&a.x+a.w<=r.viewport[0]+1&&a.y+a.h<=r.viewport[1]+1,JSON.stringify(a));for(let j=i+1;j<controls.length;j++)assert(!overlaps(a,controls[j]),JSON.stringify([a,controls[j]]));}
 if(opts.mobile&&r.viewport[0]<r.viewport[1]&&r.viewport[0]>=400)assert(r.stick.w>=120);
 return r;
}
const positionChanged=(a,b)=>Math.hypot(a.cam.hero[0]-b.cam.hero[0],a.cam.hero[2]-b.cam.hero[2]);
async function exercisePortraitHud(page,context,out,{mobile,exerciseMovement=true,resize=true}={}){
 fs.mkdirSync(out,{recursive:true}); await page.waitForFunction(()=>window.SWYRL_ENGINE_LANTERNREACH_CAMERA?.status()?.active&&document.querySelector('#ef194Hud')?.dataset.ef634Standalone==='true',{},{timeout:120000});
 let start=check(await read(page),{mobile});
 await page.screenshot({path:path.join(out,'hud-gameplay-spawn.png'),timeout:120000});
 const receipts={start};
 if(start.zoomIn){
 const click=sel=>mobile?page.locator(sel).tap():page.locator(sel).click();
 await click('#ef634ZoomIn');let near=check(await read(page),{mobile});assert(near.cam.distance<start.cam.distance);assert(near.cam.referenceBodySpan>start.cam.referenceBodySpan);
 await click('#ef634ZoomOut');let far=check(await read(page),{mobile});assert(far.cam.distance>near.cam.distance);receipts.near=near;receipts.far=far;
 }
 if(exerciseMovement){
 let c=await context.newCDPSession(page),s=await read(page),x=s.stick.x+s.stick.w/2,y=s.stick.y+s.stick.h/2;
 if(mobile){
  const send=(type,points)=>c.send('Input.dispatchTouchEvent',{type,touchPoints:points.map(([x,y])=>({x,y,id:1}))});
  await send('touchStart',[[x,y]]);await send('touchMove',[[x,y-s.stick.w*.15]]);await page.waitForTimeout(900);
  let walk=check(await read(page),{mobile});await send('touchMove',[[x,y-s.stick.w*.32]]);await page.waitForTimeout(900);let run=check(await read(page),{mobile});await send('touchEnd',[]);await page.waitForTimeout(800);let idle=check(await read(page),{mobile});
  assert(positionChanged(s,run)>.02,'touch joystick must move the hero along a traversable spawn route');receipts.walk=walk;receipts.run=run;receipts.idle=idle;
 }else{await page.keyboard.down('w');await page.waitForTimeout(1000);await page.keyboard.up('w');let moved=check(await read(page),{mobile});assert(positionChanged(s,moved)>.02);receipts.keyboard=moved;}
 await c.detach();
 }
 if(mobile&&resize){
 const [w,h]=start.viewport;await page.setViewportSize({width:h,height:w});await page.waitForTimeout(500);receipts.landscape=check(await read(page),{mobile:false});await page.setViewportSize({width:w,height:h});await page.waitForTimeout(500);receipts.portraitAgain=check(await read(page),{mobile:true});
 }
 fs.writeFileSync(path.join(out,'portrait-hud-private-receipt.json'),JSON.stringify(receipts,null,2));return receipts;
}
async function verifyOrdinaryEditor(page){const r=await read(page);assert(!r.active&&!r.zoomIn&&!r.zoomOut);assert(r.bars&&r.overview);return r;}
module.exports={exercisePortraitHud,verifyOrdinaryEditor,read,check};
