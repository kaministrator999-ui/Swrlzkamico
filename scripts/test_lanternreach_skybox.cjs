'use strict';
// Source-level deterministic panorama and ownership test; no owner asset or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const source=fs.readFileSync(path.join(__dirname,'lanternreach_skybox.js'),'utf8');
let pixels=null,materialDisposed=0,textureDisposed=0;
const scene={objects:[],traverse(f){this.objects.forEach(f);}};
const renderer={info:{render:{calls:7}}};
const document={createElement(tag){assert.equal(tag,'canvas');return {width:0,height:0,getContext(type,options){
 assert.equal(type,'2d');assert.equal(options.alpha,false);
 return {createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(width*height*4)}),putImageData(img){pixels=img.data;}};
}};}};
class CanvasTexture{constructor(image){this.image=image;}dispose(){textureDisposed++;}}
class SphereGeometry{constructor(radius,w,h){assert.equal(radius,1);this.index={count:w*(h-1)*2*3};}}
class ShaderMaterial{
 constructor(o){Object.assign(this,o);this.events={};}
 addEventListener(n,f){this.events[n]=f;}
 dispose(){materialDisposed++;this.events.dispose?.();}
}
class Mesh{constructor(geometry,material){this.geometry=geometry;this.material=material;this.userData={};this.castShadow=false;}}
const THREE={CanvasTexture,SphereGeometry,ShaderMaterial,Mesh,SRGBColorSpace:'srgb',RepeatWrapping:'repeat',ClampToEdgeWrapping:'clamp',LinearFilter:'linear',BackSide:'back'};
const window={};
const context=vm.createContext({scene,renderer,document,THREE,window,console});
vm.runInContext(source,context);
const diagnostics=()=>JSON.parse(JSON.stringify(window.SWYRL_ENGINE_LANTERNREACH_SKY.status()));
const group={add:o=>scene.objects.push(o)};
context.group=group;
vm.runInContext('efInstallLanternreachDuskSky(group)',context);
const a=scene.objects[0],first=crypto.createHash('sha256').update(pixels).digest('hex');
assert.equal(diagnostics().count,1);assert.equal(diagnostics().triangles,960);
assert.equal(diagnostics().width*diagnostics().height*4,2*1024*1024);
assert.equal(a.material.uniforms.panorama.value.generateMipmaps,false);assert.equal(a.material.depthWrite,false);assert.equal(a.material.depthTest,true);
assert.equal(a.material.toneMapped,false);assert.equal(a.material.fog,false);assert.equal(a.frustumCulled,false);
assert.match(a.material.vertexShader,/mat3\(viewMatrix\)\*position/);assert.match(a.material.vertexShader,/clip\.xyww/);
assert.equal(a.raycast(),undefined);assert.equal(a.castShadow,false);
let seam=0,min=255,max=0;
for(let y=0;y<512;y++){for(let c=0;c<3;c++)seam=Math.max(seam,Math.abs(pixels[y*1024*4+c]-pixels[(y*1024+1023)*4+c]));}
for(let i=0;i<pixels.length;i+=4){assert.equal(pixels[i+3],255);min=Math.min(min,pixels[i],pixels[i+1],pixels[i+2]);max=Math.max(max,pixels[i],pixels[i+1],pixels[i+2]);}
assert(seam<10,'azimuth wrap seam '+seam);assert(max-min>100,'palette has contrast');
a.material.dispose();a.material.dispose();scene.objects=[];
assert.equal(textureDisposed,1);assert.equal(diagnostics().disposed,1);assert.equal(diagnostics().active,false);
vm.runInContext('efInstallLanternreachDuskSky(group)',context);const second=crypto.createHash('sha256').update(pixels).digest('hex');
assert.equal(first,second);assert.equal(diagnostics().created,2);assert.equal(diagnostics().count,1);assert.equal(diagnostics().disposed,1);
scene.objects[0].material.dispose();scene.objects=[];assert.equal(textureDisposed,2);assert.equal(diagnostics().count,0);
console.log(JSON.stringify({passed:true,dimensions:[1024,512],uncompressedTextureBytes:2097152,drawTriangles:960,wrapSeamMaxByte:seam,paletteRange:[min,max],deterministic:true,disposeCalls:textureDisposed}));
