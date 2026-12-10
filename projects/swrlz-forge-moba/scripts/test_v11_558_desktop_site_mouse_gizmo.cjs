'use strict';
// Reproduce the customer's captured Android Bluetooth mouse in Chrome Desktop site.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const runtime=fs.readFileSync(path.join(root,'runtime/model_atelier_desktop_edit_v11_76.js'),'utf8');
const fixture=runtime+
 '\nfunction atelierMeshToolbarRefresh(){\n atelierMeshGizmoBuild();\n atelierMeshToolbarPosition();\n}\nfunction atelierMeshPrimitiveDensityGeometry(){}\n';
const py=[
 'import importlib.util,sys',
 'from pathlib import Path',
 'base=Path("projects/swrlz-forge-moba/patches")',
 'for name in ("v11_556_android_bluetooth_gizmo_drag","v11_557_mouse_drag_origin_guard","v11_558_touch_capability_pointer_lock_guard"):',
 ' p=base/(name+".py")',
 ' spec=importlib.util.spec_from_file_location(name,p)',
 ' m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)',
 ' sys.stdin_input=m.apply(getattr(sys,"stdin_input",sys.stdin.read()))',
 'sys.stdout.write(sys.stdin_input)'
].join('\n');
const applied=spawnSync('python3',['-c',py],{
 cwd:path.resolve(root,'..','..'),input:fixture,encoding:'utf8'
});
assert.equal(applied.status,0,applied.stderr);
const transformed=applied.stdout;
assert.equal(transformed.split('function atelierDesktopTouchCapable(){').length-1,1);
const early=transformed.slice(transformed.indexOf('let atelierDesktopDrag='),
 transformed.indexOf('function atelierDesktopWireRefresh('));
assert.ok(early.includes('function atelierDesktopMeshMotion(e){'));
function setup({ua='Mozilla/5.0 (X11; Linux x86_64) Chrome/156',touchPoints=0,coarse=false,platform='Linux x86_64'}={}){
 const state={locks:0,previews:[]};
 const document={pointerLockElement:null,exitPointerLock(){this.pointerLockElement=null}};
 const canvas={getBoundingClientRect:()=>({left:0,top:0,width:412,height:915}),
  requestPointerLock(){state.locks++;document.pointerLockElement=canvas;return Promise.resolve()}};
 const scope=vm.createContext({
  document,renderer:{domElement:canvas},
  navigator:{userAgent:ua,maxTouchPoints:touchPoints,platform},
  window:{},matchMedia:()=>({matches:coarse}),
  orbit:{distance:20},partById:()=>({}),checkPart:()=>true,
  atelierMeshSensitivity:()=>1,
  atelierMeshCandidates:(_snap,_pivot,_mode,_axis,amount)=>[
   {id:'roof',position:[0,amount,0],rotation:[0,0,0],scale:[1,1,1]}],
  atelierMeshLiveDragPreview:next=>state.previews.push(next),
  atelierMeshDrag:null
 });
 vm.runInContext(early,scope,{timeout:1000});
 return {state,scope,canvas,document,
  begin:vm.runInContext('atelierDesktopBegin',scope),
  virtual:vm.runInContext('atelierDesktopVirtual',scope),
  motion:vm.runInContext('atelierDesktopMeshMotion',scope),
  end:vm.runInContext('atelierDesktopEnd',scope),
  device:()=>scope.window.SWYRL_ENGINE_POINTER_DEVICE_DIAGNOSTICS.status(),
  input:s=>Object.assign(scope,{atelierMeshDrag:s})
 };
}
const e=(x,y,mx=0,my=0)=>({pointerType:'mouse',pointerId:19,button:0,
 clientX:x,clientY:y,movementX:mx,movementY:my,cancelable:true,preventDefault(){}});
function expectMobile(opts,label){
 const c=setup(opts),start=e(314,209);
 c.input({pointerId:19,mode:'move',axis:'y',startX:314,startY:209,
  direction:{x:0,y:1},snapshot:[{id:'roof'}],pivot:{},amount:0});
 c.begin(start);
 assert.equal(c.device().touchCapable,true,label+' detection');
 assert.equal(c.state.locks,0,label+' must not request pointer lock');
 assert.equal(c.device().pointerLocked,false,label+' must not lock cursor');
 const warp=c.virtual(e(0,0));
 assert.deepEqual([warp.clientX,warp.clientY],[314,209],label+' first coordinate warp');
 c.motion(warp);
 assert.equal(c.state.previews.at(-1)[0].position[1],0,label+' initial model Y unchanged');
 const drag=c.virtual(e(5,3));
 c.motion(drag);
 const moved=c.state.previews.at(-1)[0].position[1];
 assert.ok(moved>0&&moved<0.1,label+' next real mouse movement is small');
 c.end();
}
expectMobile({ua:'Mozilla/5.0 (X11; Linux x86_64) Chrome/156',touchPoints:5},
 'Android Chrome spoofed desktop user-agent with touchscreen');
expectMobile({ua:'Mozilla/5.0 (X11; Linux x86_64) Chrome/156',coarse:true},
 'Desktop UA with any-pointer coarse and hidden touch count');
expectMobile({ua:'Mozilla/5.0 (Linux; Android 16) Chrome/156'},
 'Ordinary Android browser');
const desktop=setup();
desktop.begin(e(314,209));
assert.equal(desktop.state.locks,1,'Mouse-only desktop retains pointer lock');
let moved=desktop.virtual(e(0,0,8,-5));
assert.deepEqual([moved.clientX,moved.clientY],[322,204],
 'Desktop pointer lock uses relative mouse movement');
desktop.end();
assert.equal(desktop.document.pointerLockElement,null);
const touch=setup({touchPoints:5});
const finger={...e(314,209),pointerType:'touch'};
touch.begin(finger);
assert.equal(touch.virtual(finger),finger,'Touch route unchanged');
assert.equal(touch.state.locks,0,'No lock for touch');
console.log('SE558_DESKTOP_SITE_BLUETOOTH_MOUSE_NO_TELEPORT_PASS');
