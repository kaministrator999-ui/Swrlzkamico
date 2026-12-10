'use strict';
// Regression: Bluetooth mouse first grab must not create a pointer-lock jump.
// Runs without a browser; the real HTML build must additionally be resealed.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {spawnSync} = require('node:child_process');

const root = path.resolve(__dirname, '..');
const runtime = fs.readFileSync(path.join(root,
  'runtime/model_atelier_desktop_edit_v11_76.js'), 'utf8');
const gizmo = fs.readFileSync(path.join(root,
  'runtime/model_atelier_selection_gizmo_v11_65.js'), 'utf8');
// Exercise the actual Python patch, without modifying the byte-sealed source.
const fixture = runtime +
  '\nfunction atelierMeshToolbarRefresh(){\n atelierMeshGizmoBuild();\n atelierMeshToolbarPosition();\n}\nfunction atelierMeshPrimitiveDensityGeometry(){}\n';
const py = [
 'import importlib.util,sys',
 'from pathlib import Path',
 "p=Path('projects/swrlz-forge-moba/patches/v11_556_android_bluetooth_gizmo_drag.py')",
 's=importlib.util.spec_from_file_location("se556",p)',
 'm=importlib.util.module_from_spec(s);s.loader.exec_module(m)',
 'sys.stdout.write(m.apply(sys.stdin.read()))'
].join('\n');
const patched = spawnSync('python3', ['-c', py], {
 cwd:path.resolve(root,'..','..'), input:fixture, encoding:'utf8'
});
assert.equal(patched.status,0,patched.stderr);
assert.match(patched.stdout, /Android Bluetooth mouse: preserve stable absolute pointer coordinates/);
assert.match(patched.stdout, /if\(!atelierMeshDrag\)atelierMeshGizmoBuild\(\)/);
assert.match(gizmo, /setPointerCapture\?\.\(e\.pointerId\);\s*pressed=null;atelierMeshToolbarRefresh\(\)/);

function makeEnv(userAgent){
 const state={locks:0};
 const document={pointerLockElement:null,exitPointerLock(){
   this.pointerLockElement=null;
 }};
 const canvas={requestPointerLock(){
   state.locks++;document.pointerLockElement=canvas;
   return Promise.resolve();
 }};
 const context=vm.createContext({navigator:{userAgent},document,renderer:{domElement:canvas}});
 vm.runInContext(patched.stdout,context,{timeout:1000});
 return {
   state,document,canvas,
   begin:vm.runInContext('atelierDesktopBegin',context),
   virtual:vm.runInContext('atelierDesktopVirtual',context),
   end:vm.runInContext('atelierDesktopEnd',context)
 };
}
const down={pointerType:'mouse',button:0,pointerId:7,clientX:314,clientY:209};
const android=makeEnv('Mozilla/5.0 (Linux; Android 16) Chrome Mobile');
android.begin(down);
assert.equal(android.state.locks,0,'Android Bluetooth mouse must not lock pointer');
const mousemove={...down,movementX:96,movementY:-53,cancelable:true,preventDefault(){}};
assert.equal(android.virtual(mousemove),mousemove,
  'Android absolute pointer coordinates must remain native');
android.end();

const desktop=makeEnv('Mozilla/5.0 (X11; Linux x86_64) Chrome');
desktop.begin(down);
assert.equal(desktop.state.locks,1,'Retain desktop pointer-lock capability');
const relative=desktop.virtual({...mousemove,movementX:8,movementY:3});
assert.equal(relative.clientX,322);
assert.equal(relative.clientY,212);
desktop.end();
assert.equal(desktop.document.pointerLockElement,null);

const touch=makeEnv('Mozilla/5.0 (Linux; Android 16) Chrome Mobile');
touch.begin({...down,pointerType:'touch'});
assert.equal(touch.state.locks,0,'Touch must remain unaffected');
console.log('SE556_ANDROID_BLUETOOTH_MOUSE_GIZMO_REGRESSION_PASS');
