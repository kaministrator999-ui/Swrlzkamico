
import assert from 'node:assert/strict';
import fs from 'node:fs';
const dock=fs.readFileSync('projects/swrlz-forge-moba/runtime/shared_editor_workstations_v11_251.js','utf8');
const settings=fs.readFileSync('projects/swrlz-forge-moba/runtime/engine_wisp_boot_atelier_v11_185.js','utf8');
const css=fs.readFileSync('projects/swrlz-forge-moba/runtime/studio_editor_layout_v11_320.css','utf8');
const m=dock.match(/state\[k\]\.rightCollapsed=([\s\S]*?);/);
assert(m);
const restore=new Function('r','k','state','innerWidth','return ('+m[1]+')');
for(const [width,mode,kind,saved,expected] of [
 [412,'auto','model',{},true],[2560,'auto','model',{},false],
 [412,'auto','model',{rightCollapsed:false},false],
 [2560,'auto','model',{rightCollapsed:true},true],
 [412,'desktop','model',{},false],[2560,'compact','model',{},true],
 [412,'auto','materials',{},false],
 [412,'auto','model',{rightCollapsed:'bad'},true]
])assert.equal(restore(saved,kind,{mode},width),expected);
assert(settings.includes('const defaultOpen=false;'));
assert(css.includes('SE581_COMPACT_NAVIGATION'));
assert(css.includes('[data-se187-tab],[data-se225-tab]'));
console.log('SE581 source checks passed: fresh and saved dock preferences');
const vr=fs.readFileSync('projects/swrlz-forge-moba/runtime/model_vr_entry_v11_340.js','utf8');
const refresh=vr.slice(vr.indexOf(' function refresh(){'),vr.indexOf(' function mount(){'));
const readout=new Function('state','button','status','window','se181XRLabel',refresh+';refresh();');
function statusFor(state){
 const button={setAttribute(){}},status={dataset:{}};
 readout(state,button,status,{SWYRL_ENGINE_MODEL_VR:{read:()=>state}},()=>{});
 return {button,status};
}
let a=statusFor({supported:false,error:'Model VR needs an immersive WebXR browser, such as Meta Quest Browser.'});
assert.equal(a.button.disabled,true);
assert.equal(a.status.textContent,'VR: headset required');
assert.equal(a.status.dataset.error,'false');
a=statusFor({supported:true,error:'Session failed'});
assert.equal(a.status.textContent,'Session failed');
assert.equal(a.status.dataset.error,'true');
a=statusFor({supported:true,busy:true});
assert.equal(a.button.disabled,true);
assert(css.includes('SE582_UI_READABILITY'));
assert(css.includes('button[data-se551="rotateLeft"]'));
console.log('SE582 capability notice and UV transform selector source checks passed');
