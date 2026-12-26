'use strict';
const assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),vm=require('vm');
const src=fs.readFileSync(path.join(__dirname,'lanternreach_play_camera.js'),'utf8');
const ctx=vm.createContext({window:{}});
vm.runInContext(src,ctx);
const almost=(a,b,t=1e-9)=>assert(Math.abs(a-b)<t, a+' != '+b);
function sample(aspect,zoom=1){
 const frame=JSON.parse(JSON.stringify(ctx.efLanternreachCameraFrame(aspect,zoom)));
 const horizontal=Math.hypot(frame.x,frame.z),rise=frame.y-frame.aimHeight,distance=Math.hypot(horizontal,rise),pitch=Math.atan2(rise,horizontal);
 const scale=1/Math.tan(frame.fov*Math.PI/360);
 const py=y=>{const rel=y-frame.aimHeight;return rel*Math.cos(pitch)*scale/(distance-rel*Math.sin(pitch));};
 return {frame,distance,pitch:pitch*180/Math.PI,referenceSpan:(py(1.8)-py(0))/2,focusWidth:2*distance/scale*aspect};
}
const desktop=sample(16/9),portrait=sample(412/915),landscape=sample(915/412);
assert(desktop.pitch>47&&desktop.pitch<52);
assert(desktop.distance>15&&desktop.distance<17);
assert(desktop.referenceSpan>.09&&desktop.referenceSpan<.11);
assert(portrait.referenceSpan>.07&&portrait.referenceSpan<.09);
assert(portrait.focusWidth>=7&&portrait.focusWidth<7.5);
almost(desktop.frame.x/desktop.frame.z,.77);
almost(portrait.frame.x/portrait.frame.z,.77);
almost(landscape.distance,desktop.distance);
almost(sample(16/9,.73).distance,desktop.distance*.73);
almost(sample(16/9,1.55).distance,desktop.distance*1.55);
assert(sample(.25).frame.portraitFit<=1.65);
almost(sample(NaN).distance,desktop.distance);
console.log(JSON.stringify({desktop,portrait,landscape},null,2));
console.log('PASS fixed ARPG framing, unchanged azimuth, portrait fit, zoom');
