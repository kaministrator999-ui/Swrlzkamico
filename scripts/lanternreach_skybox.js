// Lanternreach ambient panorama, built from original deterministic mathematical shapes.
// Session-owned decoration only: no actor, collision, project data, image request or remote texture.
const efLanternreachSkyCounters={created:0,disposed:0};
function efLanternreachDuskSky(THREE){
 const width=1024,height=512;
 const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
 const context=canvas.getContext('2d',{alpha:false});
 if(!context)throw Error('Lanternreach sky canvas unavailable');
 const pixels=context.createImageData(width,height),data=pixels.data;
 const tau=Math.PI*2,clamp=x=>Math.max(0,Math.min(1,x));
 const smooth=(a,b,v)=>{const t=clamp((v-a)/(b-a));return t*t*(3-2*t);};
 const mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t];
 const blend=(a,b,t)=>{for(let i=0;i<3;i++)a[i]+=(b[i]-a[i])*t;return a;};
 const layers=[];
 // Periodic seeded value noise; broad cloud bodies and fine edges are generated once.
 const hash=(x,y,seed)=>{let n=Math.imul(x+137,0x45d9f3b)^Math.imul(y+193,0x27d4eb2d)^Math.imul(seed+17,0x165667b1);n=Math.imul(n^(n>>>16),0x45d9f3b);return ((n^(n>>>16))>>>0)/4294967295;};
 const noise=(u,v,n,m,seed)=>{
  const x=u*n,y=v*m,ix=Math.floor(x),iy=Math.floor(y);
  const fx=x-ix,fy=y-iy,a=fx*fx*(3-2*fx),b=fy*fy*(3-2*fy),i=((ix%n)+n)%n,k=(i+1)%n;
  const lo=hash(i,iy,seed)*(1-a)+hash(k,iy,seed)*a,hi=hash(i,iy+1,seed)*(1-a)+hash(k,iy+1,seed)*a;
  return lo*(1-b)+hi*b;
 };
 const ridge=(u,n,seed)=>.49*noise(u,0,n,1,seed)+.27*noise(u,0,n*3,1,seed+37)+.16*noise(u,0,n*7,1,seed+73)+.08*noise(u,0,n*19,1,seed+113);
 for(let x=0;x<width;x++){
  const u=(x+.5)/width,a=(u-.5)*tau;
  const glow=Math.pow(Math.max(0,Math.cos(a-Math.PI/4)),7);
  const cloudShift=(noise(u,0,5,1,18)-.5)*.14;
  const cloudMass=.38+noise(u,0,7,1,43)*.62;
  layers.push({u,glow,cloudShift,cloudMass,far:.025+.16*ridge(u,7,11),mid:.012+.093*ridge(u,9,47),near:.004+.062*ridge(u,13,81)});
 }
 for(let y=0;y<height;y++){
  const elevation=Math.PI*(.5-(y+.5)/height),ground=elevation<0;
  const groundDepth=smooth(-.37,-.025,elevation),upperDepth=smooth(.005,1.24,elevation);
  for(let x=0;x<width;x++){
   const {u,glow,cloudShift,cloudMass,far,mid,near}=layers[x];
   let color=ground?mix([18,28,42],[110,116,132],groundDepth):mix([163,151,150],[21,36,62],upperDepth);
   const warm=Math.exp(-Math.pow((elevation-.05)/.23,2))*glow;
   blend(color,[221,171,125],warm*.7);
   if(!ground&&elevation<1.02){
    // Two irregular cloud strata with large horizontal shapes and small broken highlights.
    const v=(elevation+cloudShift)/1.02;
    const coarse=noise(u,v,9,9,204),middle=noise(u,v,23,22,163),fine=noise(u,v,57,49,79),fray=noise(u,v,121,103,38);
    const field=.51*coarse+.27*middle+.15*fine+.07*fray;
    const band=Math.exp(-Math.pow((elevation-.23-cloudShift)/.19,2));
    const cloud=smooth(.43,.67,field)*band*cloudMass;
    const wisps=smooth(.52,.68,middle*.65+fine*.25+fray*.1)*Math.exp(-Math.pow((elevation-.59-cloudShift)/.14,2));
    blend(color,[60,73,101],cloud*.91);
    blend(color,[181,151,135],cloud*warm*.55);
    blend(color,[104,121,150],wisps*.48);
   }
   // Atmospheric perspective: three nonrepeating ridgelines dissolve into depth mist.
   const baseFog=smooth(-.068,.015,elevation);
   if(elevation<far+.004)blend(color,[102,111,132],(1-smooth(far-.003,far+.003,elevation))*baseFog*.72);
   if(elevation<mid+.004)blend(color,[75,88,111],(1-smooth(mid-.003,mid+.003,elevation))*baseFog*.73);
   if(elevation<near+.004)blend(color,[53,66,88],(1-smooth(near-.003,near+.003,elevation))*baseFog*.78);
   const dither=(((x*19+y*31)%17)/16-.5)*1.5;
   const i=(y*width+x)*4;for(let c=0;c<3;c++)data[i+c]=Math.round(color[c]+dither);data[i+3]=255;
  }
 }
 context.putImageData(pixels,0,0);
 const texture=new THREE.CanvasTexture(canvas);
 texture.name='Lanternreach · Ashen Dusk panorama';texture.colorSpace=THREE.SRGBColorSpace;
 texture.wrapS=THREE.RepeatWrapping;texture.wrapT=THREE.ClampToEdgeWrapping;
 texture.generateMipmaps=false;texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;
 const geometry=new THREE.SphereGeometry(1,32,16);
 const material=new THREE.ShaderMaterial({name:'Lanternreach · distant atmosphere',uniforms:{panorama:{value:texture}},
  side:THREE.BackSide,depthTest:true,depthWrite:false,toneMapped:false,fog:false,
  vertexShader:`varying vec3 skyDirection;
   void main(){skyDirection=position;
    // Remove translation for normal and XR eye cameras alike; place at the far depth.
    vec4 clip=projectionMatrix*vec4(mat3(viewMatrix)*position,1.0);
    gl_Position=clip.xyww;
   }`,
  fragmentShader:`uniform sampler2D panorama;
   varying vec3 skyDirection;
   void main(){vec3 d=normalize(skyDirection);
    vec2 uv=vec2(atan(d.z,d.x)/6.28318530718+0.5,asin(clamp(d.y,-1.0,1.0))/3.14159265359+0.5);
    gl_FragColor=texture2D(panorama,uv);
    #include <colorspace_fragment>
   }`});
 // Play cleanup already disposes transient materials/geometry; explicitly release our panorama too.
 let disposed=false;
 material.addEventListener('dispose',()=>{if(!disposed){disposed=true;texture.dispose();efLanternreachSkyCounters.disposed++;}});
 const sky=new THREE.Mesh(geometry,material);sky.name='Lanternreach · Ashen Dusk skybox';
 sky.userData.ef194Runtime=true;sky.userData.efLanternreachSky=true;
 sky.frustumCulled=false;sky.renderOrder=999;sky.raycast=()=>{};efLanternreachSkyCounters.created++;
 return sky;
}
function efInstallLanternreachDuskSky(group){
 try{group.add(efLanternreachDuskSky(THREE));}
 catch(e){console.warn('Lanternreach sky fallback:',String(e?.message||e));}
}

// Read-only verification of session ownership and resource budget (no mutators).
window.SWYRL_ENGINE_LANTERNREACH_SKY=Object.freeze({status:()=>{
 let count=0,found=null;scene.traverse(o=>{if(o.userData?.efLanternreachSky){count++;found=o;}});
 const texture=found?.material?.uniforms?.panorama?.value;
 return {active:count===1,count,created:efLanternreachSkyCounters.created,disposed:efLanternreachSkyCounters.disposed,
  width:texture?.image?.width||0,height:texture?.image?.height||0,triangles:(found?.geometry?.index?.count||0)/3,
  depthWrite:found?.material?.depthWrite??null,shadow:found?.castShadow??null,renderCalls:renderer.info.render.calls};
}});
