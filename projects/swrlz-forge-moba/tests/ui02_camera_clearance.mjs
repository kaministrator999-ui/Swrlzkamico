import assert from 'node:assert/strict';
import fs from 'node:fs';
const text=fs.readFileSync('projects/swrlz-forge-moba/runtime/model_studio_camera_v11_430.js','utf8');
const f=text.slice(text.indexOf(' function safeTop(){'),text.indexOf('\n function refresh(){'));
const rect={left:0,top:310,right:412,bottom:835,width:412,height:525};
const node=(left,top,right,bottom)=>({hidden:false,getBoundingClientRect:()=>({left,top,right,bottom,width:right-left,height:bottom-top})});
function at(nodes,stage={getBoundingClientRect:()=>rect}){
 const panel={querySelector:s=>nodes[s]||null};
 return new Function('stage','panel','$m',f+';return safeTop()')(stage,panel,()=>nodes.modes||null);
}
assert.equal(at({}),8);
assert.equal(at({'#modelAtelierPoseDeck':node(257,320,402,362)}),60);
assert.equal(at({'#se320ModelTransform':node(5,350,403,392),'#modelAtelierPoseDeck':node(257,320,402,362)}),90);
assert.equal(at({'#se320ModelTransform':node(5,350,200,392)}),8);
assert.equal(at({'#modelAtelierPoseDeck':node(257,320,402,362)},null),8);
const hidden=node(260,320,402,500);hidden.hidden=true;
assert.equal(at({'#modelAtelierPoseDeck':hidden}),8);
assert(text.includes('widget.hidden=!usable()||top+120>available-56'));
assert(text.includes("panel.addEventListener('toggle',()=>requestAnimationFrame(refresh),true)"));
assert(fs.readFileSync('projects/swrlz-forge-moba/runtime/model_atelier.js','utf8').includes('aria-label="Zoom in">+'));
console.log('UI02 camera avoidance and zoom label: six geometric cases passed');
