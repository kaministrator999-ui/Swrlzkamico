// Lanternreach VR spatial R02. Only the native Lanternreach Play session owns this UI.
// No new save fields, item equip/placement system, combat attributes or class unlocks.
const EF639_VR_FRAME=Object.freeze({forward:3.1,rise:5.4,azimuthRatio:.77,aimHeight:.95});
const EF639_CANVAS=Object.freeze({w:1024,h:720,width:2.75,height:1.93359375});
const EF639_QUADRANTS=Object.freeze([
 {id:'stats',label:'Stats',glyph:'◇',side:-1,row:1},
 {id:'equipment',label:'Equipped',glyph:'♢',side:-1,row:-1},
 {id:'skills',label:'Skills',glyph:'✧',side:1,row:1},
 {id:'inventory',label:'Inventory',glyph:'▦',side:1,row:-1}
]);
const EF639_CLOSE=Object.freeze({x:926,y:27,w:65,h:65});
const EF639_EXIT=Object.freeze({x:788,y:641,w:203,h:49});
function ef639LanternreachXR(s){return !!(s?.lanternreach&&renderer.xr?.isPresenting&&se181XR.session);}
function ef639VRModal(s){return !!(ef639LanternreachXR(s)&&s.ef639Spatial?.open?.size);}
function ef639VRBasics(s){
 const p=ef194HeroPosition(s),c=EF639_VR_FRAME;
 const focus=new THREE.Vector3(p.x,p.y+c.aimHeight,p.z);
 const eye=focus.clone().add(new THREE.Vector3(c.forward*c.azimuthRatio,c.rise,c.forward));
 const q=new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(eye,focus,new THREE.Vector3(0,1,0)));
 return {p,focus,eye,q};
}
function ef639SpatialData(s){
 const pr=currentProject?.arpg?.characterProfile;
 const hero=currentProject?.arpg?.playableHero;
 const named=!!pr&&typeof pr.name==='string'&&pr.name.length<=24&&['nyx','aeloria'].includes(pr.hero)&&pr.hero===hero;
 const name=named?pr.name:hero==='aeloria'?'Aeloria':hero==='nyx'?'Nyx':'Wayfarer';
 const cls=hero==='aeloria'?'Aeloria · Emberdrake':hero==='nyx'?'Nyx · Void Duelist':'Unassigned class';
 return {name,cls,mode:'Exploration',quest:String(s.quest||'Explore the town'),items:Array.isArray(s.inventory)?s.inventory.map(i=>typeof i?.name==='string'?i.name.slice(0,48):'Unnamed item'):[]};
}
function ef639CanvasPlane(name,w,h,worldW,worldH,order){
 const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext('2d');if(!ctx)throw Error('Lanternreach spatial panel canvas unavailable');
 const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=false;
 const material=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthTest:false,depthWrite:false,toneMapped:false,side:THREE.DoubleSide});
 const mesh=new THREE.Mesh(new THREE.PlaneGeometry(worldW,worldH),material);
 mesh.name=name;mesh.renderOrder=order;mesh.frustumCulled=false;scene.add(mesh);
 return {canvas,ctx,texture,material,mesh,worldW,worldH,dispose(){mesh.removeFromParent();mesh.geometry.dispose();material.dispose();texture.dispose();}};
}
function ef639CanvasBox(c,x,y,w,h,fill,stroke='#685642',radius=12){
 c.beginPath();c.roundRect(x,y,w,h,radius);c.fillStyle=fill;c.fill();c.strokeStyle=stroke;c.lineWidth=2;c.stroke();
}
function ef639CanvasText(c,text,x,y,size=26,color='#eee6d6',maxWidth=900,bold=false,align='left'){
 c.fillStyle=color;c.font=(bold?'600 ':'')+size+'px system-ui,sans-serif';c.textAlign=align;c.textBaseline='alphabetic';c.fillText(String(text),x,y,maxWidth);
}
function ef639DrawBubble(q,data,hover){
 const c=q.bubble.ctx,k=q.bubble.canvas;
 c.clearRect(0,0,k.width,k.height);
 ef639CanvasBox(c,3,3,k.width-6,k.height-6,hover?'rgba(77,58,34,.98)':'rgba(17,27,35,.95)',hover?'#f5c57b':'#a48753',22);
 ef639CanvasText(c,q.glyph,27,72,53,'#e9c890',64,true);
 ef639CanvasText(c,q.label,96,62,43,'#f4e7d0',346,true);
 const description=q.id==='inventory'?(data.items.length+' collected'):'Open panel';
 ef639CanvasText(c,description,97,99,24,'#c3b89e',350);
 q.bubble.texture.needsUpdate=true;
}
function ef639DrawStatus(v,data){
 const c=v.hint.ctx,k=v.hint.canvas;
 c.clearRect(0,0,k.width,k.height);
 ef639CanvasBox(c,2,2,k.width-4,k.height-4,'rgba(15,22,28,.94)','#93744c',22);
 ef639CanvasText(c,data.name+' · '+data.mode,26,43,33,'#f0e5cb',590,true);
 ef639CanvasText(c,'Aim + trigger · Panels     Y · Recenter',26,84,26,'#c5aa7e',590);
 v.hint.texture.needsUpdate=true;
}
function ef639GhostIcon(c,shape,x,y,size){
 const xml=new DOMParser().parseFromString('<svg xmlns="http://www.w3.org/2000/svg">'+(ef637SlotShapes[shape]||'')+'</svg>','image/svg+xml');
 c.save();c.translate(x-size/2,y-size/2);c.scale(size/24,size/24);c.strokeStyle='#8b969a';c.lineWidth=1.3;c.lineCap='round';c.lineJoin='round';
 for(const el of xml.documentElement.children){
  if(el.localName==='path'){const d=el.getAttribute('d');if(d)c.stroke(new Path2D(d));}
  else if(el.localName==='circle'){c.beginPath();c.arc(Number(el.getAttribute('cx')),Number(el.getAttribute('cy')),Number(el.getAttribute('r')),0,Math.PI*2);c.stroke();}
  else if(el.localName==='rect'){c.beginPath();c.roundRect(Number(el.getAttribute('x')),Number(el.getAttribute('y')),Number(el.getAttribute('width')),Number(el.getAttribute('height')),Number(el.getAttribute('rx')||0));c.stroke();}
 }
 c.restore();
}
function ef639DrawQuadrant(q,data,hover,compact){
 const {ctx:c,canvas:k,texture}=q.panel;
 c.clearRect(0,0,k.width,k.height);
 const grad=c.createLinearGradient(0,0,0,k.height);grad.addColorStop(0,'rgba(25,33,43,.99)');grad.addColorStop(1,'rgba(12,19,27,.99)');
 ef639CanvasBox(c,3,3,k.width-6,k.height-6,grad,'#a38451',20);
 ef639CanvasText(c,'LANTERNREACH  /  '+data.name,31,43,25,'#d0b68b',870,true);
 ef639CanvasText(c,q.label,31,104,49,'#fff0d4',860,true);
 const close=EF639_CLOSE;ef639CanvasBox(c,close.x,close.y,close.w,close.h,hover==='close-'+q.id?'#775331':'#27313d','#ad8a56',11);ef639CanvasText(c,'×',close.x+close.w/2,close.y+48,48,'#f1e2c5',60,true,'center');
 if(q.id==='inventory'){
  ef639CanvasText(c,'Backpack · '+data.items.length+' collected',35,148,28,'#e7d5b3',950,true);
  const size=64,gap=5,x0=35,y0=172;
  for(let i=0;i<60;i++){const x=x0+i%10*(size+gap),y=y0+Math.floor(i/10)*(size+gap);ef639CanvasBox(c,x,y,size,size,'#141e28','#6e7880',5);}
  ef639CanvasText(c,'10 × 6 preview',742,215,27,'#e3c28d',240,true);
  ef639CanvasText(c,'Item placement',742,252,24,'#b9c1c7',240);
  ef639CanvasText(c,'not connected',742,282,24,'#b9c1c7',240);
  if(data.items.length){ef639CanvasText(c,'Collected items',742,350,25,'#e3c28d',240,true);for(let i=0;i<Math.min(5,data.items.length);i++)ef639CanvasText(c,data.items[i],742,386+i*33,23,'#d4d6d6',240);}
  else {ef639CanvasText(c,'Nothing',742,350,25,'#b9c1c7',240,true);ef639CanvasText(c,'collected yet',742,379,24,'#b9c1c7',240);}
 }else if(q.id==='equipment'){
  ef639CanvasText(c,'Slot assignment is not connected yet.',35,148,29,'#c5cbd0',950);
  for(let i=0;i<ef637EquipmentSlots.length;i++){
   const [,label,shape]=ef637EquipmentSlots[i],x=35+i%5*192,y=185+Math.floor(i/5)*179;
   ef639CanvasBox(c,x,y,179,160,'#151e29','#65717a',11);ef639GhostIcon(c,shape,x+89.5,y+67,85);ef639CanvasText(c,label,x+89.5,y+132,28,'#b8c0c5',167,true,'center');
  }
  ef639CanvasText(c,'Visible starter gear remains on the live character.',35,570,27,'#c6b18a',950);
 }else if(q.id==='stats'){
  for(const [i,a] of [['Character',data.name],['Class',data.cls],['Mode',data.mode],['Objective',data.quest]].entries()){
   const y=150+i*91;ef639CanvasBox(c,34,y,956,74,'#1b2731','#62656b',8);
   ef639CanvasText(c,a[0],56,y+48,32,'#d3bc90',270,true);ef639CanvasText(c,a[1],337,y+48,32,'#f0e9dc',630,true);
  }
  ef639CanvasText(c,'Combat attributes are not configured in Lanternreach yet.',34,568,28,'#b9c1c7',958);
 }else{
  ef639CanvasBox(c,35,149,954,390,'#151f2a','#65717a');
  ef639CanvasText(c,'No class skill tree configured',64,266,42,'#e6d9c0',900,true);
  ef639CanvasText(c,'Unlocks and skill assignment',64,341,34,'#aebbc3',880);
  ef639CanvasText(c,'are not connected yet.',64,390,34,'#aebbc3',880);
  ef639CanvasText(c,'No placeholder skills shown as usable.',64,486,28,'#aebbc3',880);
 }
 ef639CanvasText(c,'Aim + trigger · Close     Y · Recenter',34,678,29,'#c8b28a',730);
 if(q.id==='stats'){const e=EF639_EXIT;ef639CanvasBox(c,e.x,e.y,e.w,e.h,hover==='exit'?'#65412c':'#29323d','#93744c',8);ef639CanvasText(c,'Exit VR',e.x+e.w/2,e.y+34,29,'#efdcc0',182,true,'center');}
 texture.needsUpdate=true;
}
function ef639MakeSpatial(s){
 if(typeof ef638Inventory!=='undefined'&&ef638Inventory.session)ef638CloseInventory(false);
 const quadrants=EF639_QUADRANTS.map(meta=>({...meta,compact:null,bubble:ef639CanvasPlane('Lanternreach XR · '+meta.label+' bubble',480,120,1.15,.2875,10021),panel:ef639CanvasPlane('Lanternreach XR · '+meta.label+' panel',1024,720,EF639_CANVAS.width,EF639_CANVAS.height,10022)}));
 for(const q of quadrants)q.panel.mesh.visible=false;
 const v={session:s,open:new Set(),focused:null,hover:null,dirty:true,lastKey:'',lastHint:'',frames:0,clicks:0,lastAction:'closed',inputs:new Map(),controllerParents:new Map(),quadrants,hint:ef639CanvasPlane('Lanternreach XR · Character menu hint',640,106,2.12,.351125,10021)};
 if(s.pet?.name==='Wayfarer Lantern · companion'&&s.pet.userData?.ef194Runtime){v.pet=s.pet;v.petPriorVisible=Object.prototype.hasOwnProperty.call(s,'ef634PetPriorVisible')?s.ef634PetPriorVisible:s.pet.visible;}
 s.ef639Spatial=v;return v;
}
function ef639SetOpen(v,id,open){
 if(!v||!v.quadrants.some(q=>q.id===id)||v.open.has(id)===open)return false;
 if(open){v.open.add(id);v.focused=id;ef194.down.clear();ef194.resetStick?.();v.session.target=null;v.session.attackTarget=null;}
 else {v.open.delete(id);if(v.focused===id)v.focused=Array.from(v.open).at(-1)||null;}
 v.hover=null;v.dirty=true;v.lastAction=(open?'opened ':'closed ')+id;return true;
}
function ef639CloseAll(v){for(const id of Array.from(v.open))ef639SetOpen(v,id,false);}
function ef639SpatialButton(v,id){
 if(id==='exit'){ef639CloseAll(v);void se181XRExit();return true;}
 if(id?.startsWith('open-'))return ef639SetOpen(v,id.slice(5),true);
 if(id?.startsWith('close-'))return ef639SetOpen(v,id.slice(6),false);
 return false;
}
function ef639XRInputSource(record){
 const list=Array.from(renderer.xr.getSession()?.inputSources||[]),hand=record?.input?.handedness;return (hand&&list.find(i=>i.handedness===hand))||list[record?.index]||record?.input||null;
}
function ef639Layout(v,f){
 const side=new THREE.Vector3(1,0,0).applyQuaternion(f.q),up=new THREE.Vector3(0,1,0).applyQuaternion(f.q),front=new THREE.Vector3(0,0,1).applyQuaternion(f.q);
 const counts={left:v.quadrants.filter(q=>q.side<0&&v.open.has(q.id)).length,right:v.quadrants.filter(q=>q.side>0&&v.open.has(q.id)).length};
 const place=(mesh,x,y,z,scale=1)=>{mesh.position.copy(f.focus).addScaledVector(side,x).addScaledVector(up,y).addScaledVector(front,z);mesh.quaternion.copy(f.q);mesh.scale.setScalar(scale);mesh.updateWorldMatrix(true,false);};
 for(const q of v.quadrants){
  const n=counts[q.side<0?'left':'right'],isOpen=v.open.has(q.id),compact=isOpen&&n===2;
  if(compact!==q.compact){q.compact=compact;v.dirty=true;}
  q.panel.mesh.visible=isOpen;q.bubble.mesh.visible=!isOpen;
  if(isOpen)place(q.panel.mesh,q.side*(compact?1.69:1.78),q.row*(compact?.87:.22),2.42,compact?.8:1);
  else place(q.bubble.mesh,q.side*(n?1.78:1.34),q.row*(n?1.37:.68),n?2.42:1.58,n?1.05:1);
 }
 place(v.hint.mesh,0,-.83,1.58);v.hint.mesh.visible=!v.open.size;
}
function ef639SpatialHit(v,record){
 if(!v||!ef639XRInputSource(record)||record.controller?.parent!==v.session.xrRig)return null;
 record.controller.updateWorldMatrix(true,false);const origin=record.controller.getWorldPosition(new THREE.Vector3()),direction=new THREE.Vector3(0,0,-1).transformDirection(record.controller.matrixWorld).normalize();
 const lookup=new Map();for(const q of v.quadrants)lookup.set(v.open.has(q.id)?q.panel.mesh:q.bubble.mesh,q);
 const hit=new THREE.Raycaster(origin,direction,.025,18).intersectObjects([...lookup.keys()],false)[0];
 if(!hit?.uv)return null;const q=lookup.get(hit.object);if(!q)return null;
 if(!v.open.has(q.id))return {id:'open-'+q.id,distance:hit.distance};
 const x=hit.uv.x*1024,y=(1-hit.uv.y)*720,inside=r=>x>=r.x&&x<=r.x+r.w&&y>=r.y&&y<=r.y+r.h;
 return {id:inside(EF639_CLOSE)?'close-'+q.id:q.id==='stats'&&inside(EF639_EXIT)?'exit':null,distance:hit.distance};
}
function ef639SpatialSelect(s,record){
 const v=s?.ef639Spatial;if(!ef639LanternreachXR(s)||!v)return false;const hit=ef639SpatialHit(v,record);
 if(hit?.id){v.clicks++;ef639SpatialButton(v,hit.id);}return true;
}
function ef639XRFrame(s){
 if(!ef639LanternreachXR(s)||!s.xrRig)return false;
 const v=s.ef639Spatial||ef639MakeSpatial(s),f=ef639VRBasics(s);v.frames++;if(v.pet)v.pet.visible=false;
 ef639Layout(v,f);const data=ef639SpatialData(s);
 const hintKey=data.name+'|'+data.mode;if(hintKey!==v.lastHint){ef639DrawStatus(v,data);v.lastHint=hintKey;}
 const key=JSON.stringify(data);if(key!==v.lastKey){v.dirty=true;v.lastKey=key;}
 let hover=null;
 for(const record of se181XR.controllers){
  const cont=record.controller;if(!v.controllerParents.has(record)){v.controllerParents.set(record,cont.parent||scene);s.xrRig.add(cont);}
  const input=ef639XRInputSource(record),gamepad=input?.gamepad,hand=input?.handedness;
  const pressed=i=>!!gamepad?.buttons?.[i]?.pressed||Number(gamepad?.buttons?.[i]?.value||0)>.5;
  const a=pressed(4),b=pressed(5),prior=v.inputs.get(record)||{a:false,b:false};
  if(a!==prior.a||b!==prior.b)v.lastInputEdge={frame:v.frames,hand,a,b,prior};
  if(a&&!prior.a){
   if(hand==='left'){if(v.open.size)ef639CloseAll(v);else ef639SetOpen(v,'inventory',true);}
   else if(hand==='right'){const keys=EF639_QUADRANTS.map(q=>q.id),next=keys[(keys.indexOf(v.focused)+1)%keys.length];if(!v.open.has(next))ef639SetOpen(v,next,true);else v.focused=next;}
  }
  if(b&&!prior.b){if(hand==='right'&&v.focused)ef639SetOpen(v,v.focused,false);else if(hand==='left'){s.xrRestPose=null;v.lastAction='recentered';}}
  v.inputs.set(record,{a,b});if(record.se192?.beam)record.se192.beam.visible=false;if(record.se192?.dot)record.se192.dot.visible=false;
  if(record.ray){const hit=ef639SpatialHit(v,record);record.ray.visible=!!input&&(v.open.size>0||!!hit?.id);record.ray.scale.z=hit?.distance||6;record.ray.material.color.setHex(hit?.id?0xf9d486:record.index===0?0x65f1bc:0xffd97e);if(hit?.id)hover=hit.id;}
 }
 if(v.hover!==hover){v.hover=hover;v.dirty=true;}
 ef639Layout(v,f);if(v.dirty){for(const q of v.quadrants){if(v.open.has(q.id))ef639DrawQuadrant(q,data,v.hover,q.compact);else ef639DrawBubble(q,data,v.hover==='open-'+q.id);}v.dirty=false;}
 return true;
}
function ef639ReleaseSpatial(s){
 const v=s?.ef639Spatial;if(!v)return;
 for(const [record,parent] of v.controllerParents){if(record.controller?.parent===s.xrRig)(parent||scene).add(record.controller);if(record.ray){record.ray.visible=true;record.ray.scale.z=10;record.ray.material.color.setHex(record.index===0?6682876:16766843);}}
 if(v.pet)v.pet.visible=v.petPriorVisible;
 for(const q of v.quadrants){q.bubble.dispose();q.panel.dispose();}v.hint.dispose();v.controllerParents.clear();v.inputs.clear();v.open.clear();delete s.ef639Spatial;
}
window.SWYRL_ENGINE_LANTERNREACH_VR=Object.freeze({status:()=>{
 const s=ef194.session,v=s?.ef639Spatial;if(!ef639LanternreachXR(s)||!v)return {active:false};
 const f=ef639VRBasics(s),xrCamera=renderer.xr.getCamera(),cameras=xrCamera?.cameras||[];
 const eyes=cameras.map(c=>{const root=f.p.clone().project(c),head=f.p.clone().add(new THREE.Vector3(0,1.8,0)).project(c),center=f.focus.clone().project(c);return {centerNDC:center.toArray(),bodySpan:Math.abs(head.y-root.y)/2,viewOrientation:new THREE.Quaternion().setFromRotationMatrix(c.matrixWorldInverse.clone().invert()).toArray()};});
 s.xrRig.updateWorldMatrix(true,false);const toTracking=s.xrRig.matrixWorld.clone().invert();
 const targets={},panels={};
 const target=(mesh,x,y,w,h)=>new THREE.Vector3((x/w-.5)*mesh.geometry.parameters.width,(.5-y/h)*mesh.geometry.parameters.height,0).applyMatrix4(mesh.matrixWorld).applyMatrix4(toTracking).toArray();
 for(const q of v.quadrants){
  const mesh=v.open.has(q.id)?q.panel.mesh:q.bubble.mesh;mesh.updateWorldMatrix(true,false);
  if(v.open.has(q.id)){targets['close-'+q.id]=target(mesh,EF639_CLOSE.x+EF639_CLOSE.w/2,EF639_CLOSE.y+EF639_CLOSE.h/2,1024,720);if(q.id==='stats')targets.exit=target(mesh,EF639_EXIT.x+EF639_EXIT.w/2,EF639_EXIT.y+EF639_EXIT.h/2,1024,720);}
  else targets['open-'+q.id]=target(mesh,240,60,480,120);
  const gw=mesh.geometry.parameters.width/2,gh=mesh.geometry.parameters.height/2;const rects=cameras.map(c=>{const points=[[-gw,-gh],[-gw,gh],[gw,-gh],[gw,gh]].map(([x,y])=>new THREE.Vector3(x,y,0).applyMatrix4(mesh.matrixWorld).project(c));return {left:Math.min(...points.map(p=>p.x)),right:Math.max(...points.map(p=>p.x)),bottom:Math.min(...points.map(p=>p.y)),top:Math.max(...points.map(p=>p.y))};});
  panels[q.id]={open:v.open.has(q.id),compact:!!q.compact,side:q.side,row:q.row,rects};
 }
 return {active:true,menuOpen:v.open.size>0,open:[...v.open],focused:v.focused,hover:v.hover,lastAction:v.lastAction,clicks:v.clicks,frames:v.frames,fit:{distance:f.eye.distanceTo(f.focus),hero:f.p.toArray(),eyes},panels,hintVisible:v.hint.mesh.visible,controllerCount:v.controllerParents.size,lastInputEdge:v.lastInputEdge||null,inputs:[...v.controllerParents].map(([r])=>{const i=ef639XRInputSource(r),g=i?.gamepad;return {hand:i?.handedness||null,sampled:v.inputs.get(r)||null,buttons:Array.from(g?.buttons||[],b=>({pressed:!!b?.pressed,value:Number(b?.value||0)})),axes:Array.from(g?.axes||[])};}),targets};
}});
