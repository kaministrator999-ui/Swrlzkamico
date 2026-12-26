/* Original Emberfall scene and native hero preview. The editor scene is never
   attached to this renderer. One canvas/context and at most one native hero
   visual are owned by an open menu, with explicit disposal on every exit. */
function ef630CreateMenuVisual(dialog){
 const get=id=>document.getElementById(id),reduce=matchMedia('(prefers-reduced-motion: reduce)');
 const mobile=matchMedia('(max-width: 700px), (any-pointer: coarse)');
 const home=get('ef630MainScene'),stage=get('ef630HeroScene'),message=get('ef630PreviewStatus'),label=get('ef630HeroLabel'),connect=get('ef630PreviewConnect');
 let gl=null,sc=null,cam=null,host=null,mode='',heroVisual=null,heroKey='',wanted='',wantedLabel='',ready=false,active=false,frame=0,raf=0,last=0,t=0,turn=0,observer=null,controller=null,debounce=0,serial=0,sceneObjects=null,lastReport=null,contextLost=false,cacheOpen=false;
 let created=0,disposed=0,heroCreated=0,heroDisposed=0,requests=0,cancelled=0,frameCount=0,lastStats={triangles:0,calls:0,geometries:0,textures:0},frameMs=0,frameCountSession=0;
 const mats=()=>({
  stone:new THREE.MeshStandardMaterial({color:0x424b63,roughness:.9}),
  stoneLight:new THREE.MeshStandardMaterial({color:0x77808d,roughness:.8}),
  dark:new THREE.MeshStandardMaterial({color:0x252a3a,roughness:1}),
  road:new THREE.MeshStandardMaterial({color:0x4c4d59,roughness:.92}),
  gold:new THREE.MeshStandardMaterial({color:0xb18a53,metalness:.55,roughness:.45}),
  glow:new THREE.MeshBasicMaterial({color:0xffb75a}),
  glowBlue:new THREE.MeshBasicMaterial({color:0x91c9fa}),
  moss:new THREE.MeshStandardMaterial({color:0x253d41,roughness:1}),
  metal:new THREE.MeshStandardMaterial({color:0x303244,metalness:.55,roughness:.52}),
  ember:new THREE.MeshBasicMaterial({color:0xf7b773,transparent:true,opacity:.76}),
 });
 const mesh=(group,g,m,x=0,y=0,z=0)=>{const a=new THREE.Mesh(g,m);a.position.set(x,y,z);group.add(a);return a};
 const box=(group,x,y,z,w,h,d,m)=>mesh(group,new THREE.BoxGeometry(w,h,d),m,x,y,z);
 const cyl=(group,x,y,z,r1,r2,h,m,n=16)=>mesh(group,new THREE.CylinderGeometry(r1,r2,h,n),m,x,y,z);
 const ring=(group,x,y,z,r,w,m,flat=true)=>{const a=mesh(group,new THREE.TorusGeometry(r,w,6,48),m,x,y,z);if(flat)a.rotation.x=Math.PI*.5;return a};
 const light=(group,color,power,pos)=>{const a=new THREE.DirectionalLight(color,power);a.position.set(...pos);group.add(a);return a};
 function status(text,error=false){if(!message)return;message.textContent=text;message.dataset.error=String(error);message.hidden=!text;connect.hidden=!(error&&/Drive/i.test(text));}
 function closeHero(){
  if(heroVisual){heroVisual.dispose();heroDisposed++;heroVisual=null;}
  ready=false;heroKey='';lastReport=null;
 }
 function cancelLoad(){
  clearTimeout(debounce);debounce=0;serial++;
  if(controller){controller.abort();controller=null;cancelled++}
  closeHero();
 }
 function disposeScene(){
  if(!sc)return;
  const geometry=new Set(),materials=new Set(),textures=new Set();
  sc.traverse(o=>{if(o.geometry)geometry.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:o.material?[o.material]:[]){materials.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v);for(const v of Object.values(m.uniforms||{}))if(v?.value?.isTexture)textures.add(v.value)}});
  for(const g of geometry)g.dispose();for(const m of materials)m.dispose();for(const tx of textures)tx.dispose();
  sc.clear();sc=null;cam=null;sceneObjects=null;
 }
 function stopDrawing(){
  if(raf)cancelAnimationFrame(raf);raf=0;last=0;
 }
 function stopRenderer(){
  stopDrawing();cancelLoad();disposeScene();observer?.disconnect();observer=null;
  if(gl){gl.domElement.removeEventListener('webglcontextlost',lost);gl.dispose();gl.forceContextLoss?.();gl.domElement.remove();gl=null;disposed++;}
  host=null;mode='';contextLost=false;
 }
 function cacheStart(){
  if(cacheOpen)return;
  try{window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.beginMenuPreview?.();cacheOpen=true}catch(_e){}
 }
 function cacheEnd(){
  if(!cacheOpen)return;
  try{window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.endMenuPreview?.()}catch(_e){}
  cacheOpen=false;
 }
 function lost(e){
  e.preventDefault();contextLost=true;stopDrawing();cancelLoad();
  if(mode==='select')status('Live preview graphics are unavailable. You can still create a character and Start Game.',true);
  else dialog.dataset.ef630Graphics='fallback';
 }
 function ensureRenderer(target){
  if(contextLost)return false;
  if(!gl){
   try{
    gl=new THREE.WebGLRenderer({antialias:!mobile.matches,alpha:false,powerPreference:'low-power',preserveDrawingBuffer:false});
    gl.setPixelRatio(Math.min(devicePixelRatio||1,mobile.matches?1:1.4));
    gl.outputColorSpace=THREE.SRGBColorSpace;gl.toneMapping=THREE.ACESFilmicToneMapping;gl.toneMappingExposure=1.06;
    gl.domElement.className='ef630-scene-canvas';gl.domElement.setAttribute('aria-hidden','true');
    gl.domElement.addEventListener('webglcontextlost',lost);created++;
   }catch(_e){dialog.dataset.ef630Graphics='fallback';return false;}
  }
  if(host!==target){observer?.disconnect();host=target;host.append(gl.domElement);observer=new ResizeObserver(()=>{resize();draw(true)});observer.observe(host);}
  dialog.dataset.ef630Graphics='live';resize();return true;
 }
 function resize(){
  if(!gl||!host)return;
  const r=host.getBoundingClientRect(),w=Math.round(r.width),h=Math.round(r.height);
  if(w<1||h<1)return;
  const size=gl.getSize(new THREE.Vector2());
  if(size.x!==w||size.y!==h)gl.setSize(w,h,false);
  if(cam){cam.aspect=w/h;cam.updateProjectionMatrix();}
 }
 function sky(group,hero=false){
  const mat=new THREE.ShaderMaterial({
   uniforms:{zenith:{value:new THREE.Color(hero?0x101324:0x121f3d)},horizon:{value:new THREE.Color(hero?0x50364e:0x84546a)},ground:{value:new THREE.Color(0x0b1120)}},
   vertexShader:'varying vec3 vDir; void main(){vDir=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
   fragmentShader:'uniform vec3 zenith;uniform vec3 horizon;uniform vec3 ground;varying vec3 vDir;void main(){float y=normalize(vDir).y;vec3 c=mix(horizon,zenith,smoothstep(-0.04,0.72,y));c=mix(c,ground,smoothstep(0.0,0.38,-y));gl_FragColor=vec4(c,1.0); #include <tonemapping_fragment>\n #include <colorspace_fragment>\n}',
   side:THREE.BackSide,depthWrite:false
  });
  // Shader includes require own line before preprocessor tokens.
  mat.fragmentShader=mat.fragmentShader.replace('; #include',';\n #include');
  const a=mesh(group,new THREE.SphereGeometry(55,24,14),mat);a.frustumCulled=false;a.renderOrder=-10;return a;
 }
 function archBlock(group,mat,angle,inside,outside,depth,cx,cy,cz){
  const half=.078,x=a=>Math.cos(a),y=a=>Math.sin(a),shape=new THREE.Shape();
  shape.moveTo(inside*x(angle-half),inside*y(angle-half));shape.absarc(0,0,inside,angle-half,angle+half,false);
  shape.lineTo(outside*x(angle+half),outside*y(angle+half));shape.absarc(0,0,outside,angle+half,angle-half,true);shape.closePath();
  const g=new THREE.ExtrudeGeometry(shape,{depth,bevelEnabled:true,bevelSegments:1,steps:1,bevelSize:.022,bevelThickness:.022,curveSegments:3});
  return mesh(group,g,mat,cx,cy,cz-depth*.5);
 }
 function lantern(group,m,x,z,height=1.4,scale=1){
  const a=new THREE.Group();a.position.set(x,0,z);a.scale.setScalar(scale);group.add(a);
  cyl(a,0,.12,0,.26,.29,.24,m.stone,8);cyl(a,0,height*.5,0,.075,.11,height,m.dark,8);
  const top=height+.12;box(a,0,top-.12,0,.38,.1,.38,m.gold);
  box(a,0,top+.15,0,.27,.43,.27,m.glow);
  for(const x1 of [-.19,.19])for(const z1 of [-.19,.19])box(a,x1,top+.15,z1,.043,.48,.043,m.metal);
  const roof=mesh(a,new THREE.ConeGeometry(.37,.23,4),m.gold,0,top+.52,0);roof.rotation.y=Math.PI/4;
  const aura=mesh(a,new THREE.SphereGeometry(.27,10,6),new THREE.MeshBasicMaterial({color:0xffb458,opacity:.08,transparent:true,depthWrite:false}),0,top+.17,0);
  return aura;
 }
 function pillar(group,m,x,z,h=2.6){
  box(group,x,.16,z,.8,.32,.8,m.dark);box(group,x,.36,z,.68,.11,.68,m.gold);
  for(let i=0;i<5;i++)box(group,x,.48+(h-.74)*(i+.5)/5,z,.55,(h-.74)/5-.025,.57,i%2?m.stone:m.stoneLight);
  box(group,x,h-.24,z,.67,.11,.67,m.gold);box(group,x,h-.11,z,.78,.19,.78,m.dark);
 }
 function motes(group,color,count,spread,seed=17){
  let pr=seed>>>0;const rand=()=>{pr=(pr*1664525+1013904223)>>>0;return pr/4294967296};
  const bases=[],coords=new Float32Array(count*3);
  for(let i=0;i<count;i++){const r=spread*(.35+rand()*.65),a=rand()*Math.PI*2,y=.3+rand()*spread*.8;bases.push([Math.cos(a)*r,y,Math.sin(a)*r,rand()*Math.PI*2]);}
  const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(coords,3));
  const points=new THREE.Points(geometry,new THREE.PointsMaterial({color,size:.045,transparent:true,opacity:.78,depthWrite:false,sizeAttenuation:true,blending:THREE.AdditiveBlending}));points.frustumCulled=false;group.add(points);
  return {points,bases,coords};
 }
 function drift(obj,seconds,still){
  if(!obj)return;for(let i=0;i<obj.bases.length;i++){const [x,y,z,p]=obj.bases[i],r=still?0:seconds;obj.coords[i*3]=x+Math.sin(r*.19+p)*.17;obj.coords[i*3+1]=y+Math.sin(r*.47+p)*.23;obj.coords[i*3+2]=z+Math.cos(r*.23+p)*.16;}obj.points.geometry.attributes.position.needsUpdate=true;
 }
 function mountain(group,m,x,z,r,h,color,seed){
  // Layered irregular ridges, broad snowless peaks and shaded facets rather
  // than a row of simple triangular cones. Geometry is deliberately light.
  const rings=[],n=11;for(let j=0;j<4;j++){
   const rr=[1,.77,.43,.18][j],yy=[0,.23,.55,.82][j];
   for(let i=0;i<n;i++){const a=i*Math.PI*2/n+seed,noise=.83+.17*Math.sin(i*2.19+j*1.6+seed)+.08*Math.cos(i*3.7+seed);
    rings.push([Math.cos(a)*r*rr*noise+r*.12*j/4,h*(yy+(j===0?0:.06*Math.sin(i*1.9+seed+j))),Math.sin(a)*r*rr*noise]);}
  }
  const verts=[],colors=[],base=new THREE.Color(color),peak=[r*.10,h*.94,-r*.11],shade=(i,l)=>.78+.21*Math.sin(i*.82+seed)+l*.11;
  const tri=(a,b,c,k,l)=>{verts.push(...a,...b,...c);const col=base.clone().multiplyScalar(shade(k,l));for(let i=0;i<3;i++)colors.push(col.r,col.g,col.b);};
  for(let j=0;j<3;j++)for(let i=0;i<n;i++){const k=(i+1)%n;tri(rings[j*n+i],rings[(j+1)*n+i],rings[(j+1)*n+k],i,j);tri(rings[j*n+i],rings[(j+1)*n+k],rings[j*n+k],i+1,j);}
  for(let i=0;i<n;i++)tri(rings[3*n+i],peak,rings[3*n+(i+1)%n],i,3);
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));g.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));g.computeVertexNormals();
  mesh(group,g,new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide}),x,-.02,z);
 }
 function sceneMain(){
  const s=new THREE.Scene();s.background=new THREE.Color(0x11192e);s.fog=new THREE.FogExp2(0x30354e,.026);
  sky(s);const m=mats();const world=new THREE.Group();s.add(world);
  s.add(new THREE.HemisphereLight(0xb6c9f1,0x404055,2.0));light(s,0xffd299,2.25,[-5,9,5]);light(s,0x829cfe,1.6,[5,4,-6]);
  const moon=mesh(s,new THREE.SphereGeometry(1.1,20,12),new THREE.MeshBasicMaterial({color:0xf3dcb0}),-5.5,13,-25);
  for(let i=0;i<12;i++)mountain(world,m,-29+i*5.4,-25-(i%3)*5,5+i%4,7+(i*7%11),i%2?0x28334c:0x202b43,i*.81);
  for(let i=0;i<10;i++)mountain(world,m,-23+i*5,-16-(i%2)*4,3.1,4+(i*3%7),i%2?0x29364b:0x31384c,i*.47);
  const meadow=cyl(world,0,-.23,0,18,18,.43,m.moss,48);
  cyl(world,0,-.03,0,7.6,7.8,.28,m.dark,48);
  cyl(world,0,.14,0,7.25,7.25,.1,m.road,48);
  for(let i=0;i<38;i++){
   const a=i*Math.PI*2/38,r=6.93,tile=box(world,Math.sin(a)*r,.205,Math.cos(a)*r,1.03,.08,.48,i%3?m.stone:m.stoneLight);tile.rotation.y=a;
  }
  for(let z=6;z>=-1.6;z-=.84)for(let x=-1.2;x<=1.2;x+=.8){
   const tile=box(world,x,.209,z,.77,.10,.80,Math.round((x+2)*10+z*10)%3?m.stoneLight:m.stone);tile.rotation.y=.015*Math.sin(z*2+x);
  }
  for(let i=0;i<3;i++)cyl(world,0,.2+i*.13,-1.1,2.7-i*.21,2.75-i*.21,.15,i===2?m.stoneLight:m.dark,48);
  ring(world,0,.49,-1.1,2.05,.018,m.gold);
  const gateZ=-2.1,portalY=2.65;
  for(const x of [-1.85,1.85])pillar(world,m,x,gateZ,2.78);
  for(let i=0;i<=16;i++)archBlock(world,i%2?m.stoneLight:m.stone,i*Math.PI/16,1.61,2.04,.52,0,2.55,gateZ);
  const glowRing=ring(world,0,2.54,gateZ+.31,1.58,.026,m.glowBlue,false);
  const portalMat=new THREE.ShaderMaterial({uniforms:{time:{value:0}},vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',fragmentShader:'varying vec2 vUv;uniform float time;void main(){vec2 p=(vUv-.5)*2.;float r=length(p);float a=atan(p.y,p.x);float fil=sin(a*4.+r*18.-time*.85)*.5+.5;vec3 c=mix(vec3(.055,.075,.17),vec3(.32,.51,.79),smoothstep(.2,.9,r)*(.3+.7*fil));float rim=smoothstep(.78,.96,r);gl_FragColor=vec4(c+rim*vec3(.18,.23,.38),(1.-smoothstep(.93,1.,r))*.78);} ',transparent:true,depthWrite:false,side:THREE.DoubleSide});
  const portal=mesh(world,new THREE.CircleGeometry(1.56,48),portalMat,0,2.54,gateZ+.005);
  // Open arch supports and plinth read as physical stone, not a flat backdrop.
  for(const x of [-3.6,3.6])pillar(world,m,x,gateZ-.5,2.15);
  const flames=[];for(const [x,z] of [[-2.7,3.6],[2.7,3.6],[-3,-.6],[3,-.6],[-5.1,1],[5.1,1]])flames.push(lantern(world,m,x,z,1.8,1));
  for(const x of [-2.7,2.7]){const l=new THREE.PointLight(0xffb970,15,5,2);l.position.set(x,1.9,3.6);s.add(l)}
  for(const x of [-4.5,4.5,-6.6,6.6])for(const z of [-3.4,-5.8]){
   cyl(world,x,.5,z,.09,.14,1,m.dark,6);for(let i=0;i<3;i++)mesh(world,new THREE.ConeGeometry(.8-i*.14,1.35,7),m.moss,x,1.1+i*.62,z);
  }
  const floating=new THREE.Group();floating.position.set(0,4.85,gateZ);world.add(floating);
  mesh(floating,new THREE.OctahedronGeometry(.29),m.gold);
  const runeRing=ring(floating,0,0,0,.58,.016,m.glowBlue,false);
  const embers=motes(world,0xffc481,60,6,41);
  const camera=new THREE.PerspectiveCamera(48,1,.08,100);
  return {scene:s,camera,animate(seconds,still){const q=still?0:seconds;const portrait=host?.clientHeight>host?.clientWidth;
    camera.position.set(6.7+Math.sin(q*.13)*.45,portrait?3.8:3.75,portrait?13.2:10.9);camera.lookAt(portrait?.1:-1.5,portrait?2.1:1.9,-1.15);
    portalMat.uniforms.time.value=q;floating.rotation.y=q*.25;floating.position.y=4.85+Math.sin(q*.7)*.075;runeRing.rotation.z=q*.16;
    flames.forEach((o,i)=>o.scale.setScalar(1+Math.sin(q*1.5+i)*.12));drift(embers,q,still);
  }};
 }
 function sceneSelect(){
  const s=new THREE.Scene();s.background=new THREE.Color(0x101726);s.fog=new THREE.Fog(0x11182a,9,28);sky(s,true);
  const m=mats(),world=new THREE.Group(),heroMount=new THREE.Group();m.stone.color.setHex(0x303c50);m.stoneLight.color.setHex(0x515b6d);m.dark.color.setHex(0x1f293c);s.add(world);s.add(heroMount);heroMount.position.y=.23;
  s.add(new THREE.HemisphereLight(0xd1dafa,0x7b6472,2.25));light(s,0xffe1bf,3.15,[-3,5,4]);light(s,0xa6b7ff,2.2,[3,3,-5]);light(s,0xf8a3b3,.75,[-3,2,-2]);
  cyl(world,0,-.17,0,5,5,.3,m.dark,32);cyl(world,0,.04,0,1.22,1.4,.21,m.stone,32);
  cyl(world,0,.19,0,1.03,1.10,.13,m.stoneLight,32);ring(world,0,.263,0,.98,.014,m.gold);
  ring(world,0,.01,0,1.5,.015,m.glowBlue);
  for(let i=0;i<16;i++){const a=i*Math.PI/8,r=1.28,b=box(world,Math.sin(a)*r,.04,Math.cos(a)*r,.08,.022,.23,m.gold);b.rotation.y=a;}
  for(const x of [-1.9,1.9]){pillar(world,m,x,-2.3,2.9);lantern(world,m,x*.95,-1.35,1.4,.9)}
  for(let i=0;i<=12;i++)archBlock(world,m.stone,i*Math.PI/12,1.67,1.91,.34,0,2.62,-2.3);
  const embers=motes(world,0xdec09a,28,2.5,81);
  const camera=new THREE.PerspectiveCamera(38,1,.05,40);
  return {scene:s,camera,heroMount,animate(seconds,still){
    const a=.16+turn+(still?0:Math.sin(seconds*.20)*.09),portrait=host?.clientHeight>host?.clientWidth;
    const radius=portrait?3.92:4.20;
    camera.position.set(Math.sin(a)*radius,1.67,Math.cos(a)*radius);camera.lookAt(wanted==='aeloria'?-.16:0,1.23,0);
    drift(embers,seconds,still);
  }};
 }
 function installScene(which){
  cancelLoad();disposeScene();mode=which;t=0;last=0;turn=0;
  const target=which==='main'?home:stage;if(!ensureRenderer(target))return false;
  sceneObjects=which==='main'?sceneMain():sceneSelect();sc=sceneObjects.scene;cam=sceneObjects.camera;
  resize();sceneObjects.animate(0,reduce.matches);return true;
 }
 function draw(force=false,now=performance.now()){
  if(!active||!dialog.open||!gl||!sc||!cam||document.hidden||contextLost)return;
  if(ready&&window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()?.active!==true){cancelLoad();status('Connect your authorized Drive in Projects to preview this hero.',true);}
  const limit=mobile.matches?20:30;if(!force&&now-last<1000/limit)return;const dt=last?Math.min(.10,(now-last)/1000):0;last=now;
  if(!reduce.matches)t+=dt;
  const begin=performance.now();
  sceneObjects.animate(t,reduce.matches);
  if(ready&&heroVisual&&!reduce.matches)heroVisual.animate(heroKey==='nyx'?'idle_armed_main_r02':'idle_regal_main',dt);
  gl.render(sc,cam);frameCount++;frameCountSession++;frameMs=performance.now()-begin;
  lastStats={triangles:gl.info.render.triangles,calls:gl.info.render.calls,geometries:gl.info.memory.geometries,textures:gl.info.memory.textures};
 }
 function tick(now){raf=0;if(!active||!dialog.open||document.hidden||reduce.matches||!gl||!sc||contextLost)return;draw(false,now);raf=requestAnimationFrame(tick)}
 function startDrawing(){stopDrawing();draw(true);if(active&&dialog.open&&!document.hidden&&!reduce.matches&&gl&&sc&&!contextLost)raf=requestAnimationFrame(tick);}
 const paused=()=>{if(!active)return;if(document.hidden)stopDrawing();else startDrawing()};
 document.addEventListener('visibilitychange',paused);reduce.addEventListener?.('change',paused);
 window.addEventListener('swrlz:menu-preview-auth-invalidated',()=>{if(active&&mode==='select'){cancelLoad();status('Connect your authorized Drive in Projects to preview this hero.',true);draw(true)}});
 function show(which){
  if(!active)return;if(which===mode&&sc){startDrawing();return;}
  if(!installScene(which)){if(which==='select')status('Live preview graphics are unavailable. You can still create and play.',true);return;}
  if(which==='select'){label.textContent='Choose a character';status('Choose a hero to preview the actual model.');}
  startDrawing();
 }
 function select(key,description){
  if(!active||!dialog.open||mode!=='select'||!['nyx','aeloria'].includes(key))return;
  label.textContent=description|| (key==='nyx'?'Nyx · Void Duelist':'Aeloria · Emberdrake');
  wantedLabel=description||'';if(wanted===key&&(ready||controller||debounce))return;
  wanted=key;cancelLoad();if(!gl||!sc||contextLost){status('Live preview graphics are unavailable. You can still create and play.',true);return;}
  const id=serial;status('Loading verified hero model…');draw(true);
  debounce=setTimeout(async()=>{
   debounce=0;if(id!==serial||!active||mode!=='select')return;
   const c=new AbortController();controller=c;let visual=null;requests++;
   const role=key==='nyx'?'character':'aeloria';
   try{
    let d=await window.SWYRL_ENGINE_LANTERNREACH_ASSETS.loadGuardianCharacter(role,p=>{if(id===serial&&!c.signal.aborted){const n=Number(p?.total)>0?Math.round(Number(p.loaded)/Number(p.total)*100):0;status(p?.phase==='verify'?'Verifying native model…':'Loading verified hero model… '+n+'%');}},{signal:c.signal,preview:true});
    if(id!==serial||c.signal.aborted||!active||mode!=='select')return;
    visual=efNativeActorVisual(THREE,d,{nativeAvatarMaterial:true,aeloriaMotion:key==='aeloria'});d=null;heroCreated++;
    heroVisual=visual;
    status('Preparing model textures…');
    const r=await visual.loadTextures(32*1024*1024);
    if(id!==serial||c.signal.aborted||!active||mode!=='select'){if(heroVisual===visual)closeHero();return;}
    if(!r.loaded||r.failed)throw Error('Preview texture validation failed');
    const clip=key==='nyx'?'idle_armed_main_r02':'idle_regal_main';
    if(!visual.resetAnimation(clip))throw Error('Preview idle clip unavailable');
    sceneObjects.heroMount.add(visual.root);heroKey=key;ready=true;lastReport=r;turn=0;
    status('Live native model · authored idle');draw(true);
   }catch(e){
    if(id===serial&&!c.signal.aborted&&active&&mode==='select'){
     if(heroVisual===visual&&visual)closeHero();
     const unavailable=/Connect Google Drive|authorization|denied access|private Drive asset unavailable/i.test(String(e?.message||e));
     status(unavailable?'Connect your authorized Drive in Projects to preview this hero.':'Live model could not load. Try selecting the hero again.',unavailable);
    }
   }finally{if(controller===c)controller=null}
  },180);
 }
 function turnHero(delta){if(!active||mode!=='select')return;turn+=delta;draw(true)}
 get('ef630RotateLeft').onclick=()=>turnHero(-Math.PI/5);
 get('ef630RotateRight').onclick=()=>turnHero(Math.PI/5);
 function open(){active=true;cacheStart();frameCountSession=0;wanted='';wantedLabel='';}
 function close({keepCache=false}={}){active=false;wanted='';wantedLabel='';stopRenderer();if(!keepCache)cacheEnd();}
 function resume(which,key,description){active=true;cacheStart();wanted='';show(which);if(which==='select')select(key,description)}
 return {open,show,select,close,resume,inspect:()=>({active,mode,context:!!gl,loop:!!raf,ready,hero:heroKey||null,wanted:wanted||null,clip:heroVisual?.inspectAnimation?.()||null,frames:frameCount,sessionFrames:frameCountSession,lastFrameMs:frameMs,render:lastStats,created,disposed,heroCreated,heroDisposed,requests,cancelled,loading:!!controller||!!debounce,textureReport:lastReport,cache:window.SWYRL_ENGINE_LANTERNREACH_ASSETS?.menuPreviewStatus?.()||null})};
}
