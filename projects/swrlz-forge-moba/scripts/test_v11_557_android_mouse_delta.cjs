'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const source=fs.readFileSync(path.join(root,'runtime/model_atelier_desktop_edit_v11_76.js'),'utf8')+
 'function atelierMeshToolbarRefresh(){\
 atelierMeshGizmoBuild();\
 atelierMeshToolbarPosition();\\n}\\nfunction atelierMeshPrimitiveDensityGeometry(){}\\n';
const py=[
 'import importlib.util,sys',
 "p='projects/swrlz-forge-moba/patches/v11_557_mouse_drag_origin_guard.py'",
 's=importlib.util.spec_from_file_location("v11557",p)',
 'm=importlib.util.module_from_spec(s);s.loader.exec_module(m)',
 'base=importlib.util.spec_from_file_location("v11556","projects/swrlz-forge-moba/patches/v11_556_android_bluetooth_gizmo_drag.py")',
 'previous=importlib.util.module_from_spec(base);base.loader.exec_module(previous)',
 'sys.stdout.write(m.apply(previous.apply(sys.stdin.read())))',
].join('\n');
const result=spawnSync('python3',['-c',py],{
 cwd:path.resolve(root,'..','..'),input:source,encoding:'utf8'
});
assert.equal(result.status,0,result.stderr);
const transformed=result.stdout;
assert.equal(transformed.split('SWYRL_ENGINE_MOUSE_DELTA_DIAGNOSTICS').length-1,1);
assert.equal(transformed.split('function atelierDesktopVirtual(e){').length-1,1);
const early=transformed.slice(transformed.indexOf('let atelierDesktopDrag='),
 transformed.indexOf('function atelierDesktopValidTransform('));
function env(ua,lockSupported=true){
 let locks=0;
 const document={pointerLockElement:null,exitPointerLock(){this.pointerLockElement=null}};
 const canvas={getBoundingClientRect:()=>({width:412,height:915}),requestPointerLock(){
   if(!lockSupported)return;
   locks++;document.pointerLockElement=canvas;return Promise.resolve();
 }};
 if(!lockSupported)delete canvas.requestPointerLock;
 const window={};
 const scope=vm.createContext({document,renderer:{domElement:canvas},navigator:{userAgent:ua},window});
 vm.runInContext(early,scope);
 return {begin:vm.runInContext('atelierDesktopBegin',scope),
   virtual:vm.runInContext('atelierDesktopVirtual',scope),
   end:vm.runInContext('atelierDesktopEnd',scope),
   diagnostic:()=>window.SWYRL_ENGINE_MOUSE_DELTA_DIAGNOSTICS.status(),
   get locks(){return locks;},document,canvas
 };
}
const mouse=(x,y,mx=0,my=0)=>({pointerId:17,button:0,pointerType:'mouse',
 clientX:x,clientY:y,movementX:mx,movementY:my,
 cancelable:true,preventDefault(){}});
const android=env('Mozilla/5.0 (Linux; Android 16) Chrome/156');
android.begin(mouse(314,209));
assert.equal(android.locks,0,'No pointer lock on Android');
let e=android.virtual(mouse(0,0,0,0));
assert.equal(e.clientX,314,'First captured mouse warp must not move X');
assert.equal(e.clientY,209,'First captured mouse warp must not move Y');
e=android.virtual(mouse(5,3));
assert.deepEqual([e.clientX,e.clientY],[319,212],'Next real move follows from grab');
e=android.virtual(mouse(12,7));
assert.deepEqual([e.clientX,e.clientY],[326,216],'Subsequent drag remains relative');
e=android.virtual(mouse(318,221,2,1));
assert.deepEqual([e.clientX,e.clientY],[328,217],'Second coordinate warp is discarded');
assert.equal(android.diagnostic().warps,2);
android.end();
const normal=env('Mozilla/5.0 (Linux; Android 16) Chrome/156');
normal.begin(mouse(250,300));
e=normal.virtual(mouse(260,304));
assert.deepEqual([e.clientX,e.clientY],[260,304],'Small client movements preserved');
normal.end();
const stationary=env('Mozilla/5.0 (Linux; Android 16) Chrome/156');
stationary.begin(mouse(250,300));
e=stationary.virtual(mouse(250,300,3,2));
assert.deepEqual([e.clientX,e.clientY],[253,302],'Relative fallback for frozen coordinates');
stationary.end();
const desktop=env('Mozilla/5.0 (X11; Linux x86_64) Chrome/156');
desktop.begin(mouse(314,209));
assert.equal(desktop.locks,1,'Desktop pointer-lock path unchanged');
e=desktop.virtual(mouse(0,0,8,-5));
assert.deepEqual([e.clientX,e.clientY],[322,204]);
desktop.end();
assert.equal(desktop.document.pointerLockElement,null);
const touch=env('Mozilla/5.0 (Linux; Android 16) Chrome/156');
const finger={...mouse(20,30),pointerType:'touch'};
touch.begin(finger);
assert.equal(touch.virtual(finger),finger,'Touch path remains unmodified');
assert.equal(touch.locks,0);
console.log('SE557_ANDROID_MOUSE_CAPTURED_DELTA_PASS');
