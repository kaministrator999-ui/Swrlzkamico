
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
