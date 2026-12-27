// Lanternreach VR spatial R01. Only the native Lanternreach Play session owns this UI.
// No new save fields, item equip/placement system, combat attributes or class unlocks.
const EF639_VR_FRAME=Object.freeze({forward:3.1,rise:5.4,azimuthRatio:.77,aimHeight:.95});
const EF639_TABS=Object.freeze(['inventory','equipment','stats','skills']);
const EF639_TAB_LABELS=Object.freeze(['Inventory','Equipment','Stats','Skills']);
const EF639_CANVAS=Object.freeze({w:1024,h:720,width:2.75,height:1.93359375});
const EF639_BUTTONS=Object.freeze({tabs:EF639_TABS.map((id,i)=>({id,x:32+i*240,y:106,w:228,h:66})),close:{id:'close',x:942,y:24,w:50,h:55},exit:{id:'exit',x:798,y:643,w:194,h:47}});
function ef639LanternreachXR(s){return !!(s?.lanternreach&&renderer.xr?.isPresenting&&se181XR.session);}
function ef639VRModal(s){return !!(ef639LanternreachXR(s)&&s.ef639Spatial?.open);}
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
function ef639SpatialButton(state,id){if(id==='open'){ef639SetOpen(state,true);return true;}if(id==='close'){ef639SetOpen(state,false);return true;}if(id==='exit'){ef639SetOpen(state,false);void se181XRExit();return true;}if(EF639_TABS.includes(id)){state.tab=id;state.lastAction='selected '+id;state.dirty=true;return true;}return false;}
function ef639DrawHint(v,data){
 const {ctx:c,canvas:k,texture}=v.hint;
 c.clearRect(0,0,k.width,k.height);ef639CanvasBox(c,2,2,k.width-4,k.height-4,'rgba(15,22,28,.94)','#93744c',22);
 ef639CanvasText(c,data.name+'  ·  '+data.mode,26,46,32,'#f0e5cb',580,true);
 ef639CanvasText(c,'X / Aim + trigger · Menu      Y · Recenter',26,92,27,'#c5aa7e',580,false);
 texture.needsUpdate=true;
}
function ef639DrawPanel(v,data){
 const {ctx:c,canvas:k,texture}=v.panel;
 c.clearRect(0,0,k.width,k.height);
 const grad=c.createLinearGradient(0,0,0,k.height);grad.addColorStop(0,'rgba(23,31,40,.98)');grad.addColorStop(1,'rgba(11,17,24,.98)');
 ef639CanvasBox(c,3,3,k.width-6,k.height-6,grad,'#997748',20);
 ef639CanvasText(c,'L A N T E R N R E A C H',32,45,23,'#cfb789',800,true);
 ef639CanvasText(c,data.name+'  /  '+data.mode,32,86,34,'#fbf1dc',870,true);
 const close=EF639_BUTTONS.close;ef639CanvasBox(c,close.x,close.y,close.w,close.h,v.hover==='close'?'#764f2c':'#29323d','#a98a57');ef639CanvasText(c,'×',close.x+close.w/2,close.y+41,42,'#f1e2c5',45,true,'center');
 for(let i=0;i<EF639_BUTTONS.tabs.length;i++){const b=EF639_BUTTONS.tabs[i],active=v.tab===b.id,hot=v.hover===b.id;ef639CanvasBox(c,b.x,b.y,b.w,b.h,active?'#55452d':hot?'#3c4650':'#202a34',active?'#ebc57f':hot?'#e3bd7d':'#645b4e',8);ef639CanvasText(c,EF639_TAB_LABELS[i],b.x+b.w/2,b.y+45,27,active?'#ffe8b7':'#c8cbd0',b.w-12,active,'center');}
 if(v.tab==='inventory'){
  ef639CanvasText(c,'Backpack',34,209,28,'#e6d3ae',620,true);
  ef639CanvasText(c,data.items.length+' collected',638,209,23,'#b5c2c7',344,false,'right');
  const size=56,gap=5,x0=35,y0=229;
  for(let i=0;i<60;i++){const x=x0+(i%10)*(size+gap),y=y0+Math.floor(i/10)*(size+gap);ef639CanvasBox(c,x,y,size,size,'#151e29','#56616b',4);}
  ef639CanvasText(c,'10 × 6 preview',663,250,27,'#dfc492',323,true);
  ef639CanvasText(c,'Item placement',663,286,24,'#b9c1c7',323);
  ef639CanvasText(c,'not connected',663,316,24,'#b9c1c7',323);
  if(data.items.length){
    ef639CanvasText(c,'Collected items',663,383,25,'#dfc492',326,true);
    for(let i=0;i<Math.min(5,data.items.length);i++)ef639CanvasText(c,data.items[i],663,420+i*32,23,'#d4d6d6',326);
  }else ef639CanvasText(c,'No items collected',663,385,25,'#b9c1c7',326);
 }else if(v.tab==='equipment'){
  ef639CanvasText(c,'Equipment slots',34,211,29,'#e6d3ae',900,true);
  ef639CanvasText(c,'Slot assignment is not connected yet.',34,247,24,'#b9c1c7',900);
  const labels=ef637EquipmentSlots.map(([,label])=>label);
  for(let i=0;i<labels.length;i++){const x=35+i%5*192,y=278+Math.floor(i/5)*125;ef639CanvasBox(c,x,y,179,112,'#151e29','#56616b',10);ef639CanvasText(c,'◇',x+90,y+51,34,'#6a7176',160,false,'center');ef639CanvasText(c,labels[i],x+90,y+90,23,'#9ba5ac',167,false,'center');}
  ef639CanvasText(c,'Visible starter gear remains on the live character.',35,570,25,'#c3aa80',930);
 }else if(v.tab==='stats'){
  ef639CanvasText(c,'Character details',34,218,31,'#e6d3ae',900,true);
  for(const [i,a] of [['Character',data.name],['Class',data.cls],['Mode',data.mode],['Objective',data.quest]].entries()){
   const y=254+i*67;ef639CanvasBox(c,34,y,956,56,'#19232d','#48505a',8);ef639CanvasText(c,a[0],56,y+37,26,'#b8a27b',270,true);ef639CanvasText(c,a[1],338,y+37,26,'#eee7db',630);
  }
  ef639CanvasText(c,'Combat attributes are not configured in Lanternreach yet.',34,560,25,'#b9c1c7',950);
 }else{
  ef639CanvasText(c,'Class skills',34,218,31,'#e6d3ae',900,true);
  ef639CanvasBox(c,35,258,954,278,'#151f2a','#56616b');
  ef639CanvasText(c,'No class skill tree configured',64,345,34,'#e5d8bf',900,true);
  ef639CanvasText(c,'Unlocks and skill assignment are not connected.',64,397,27,'#aab6bf',880);
  ef639CanvasText(c,'No placeholder skills are presented as usable.',64,448,25,'#aab6bf',880);
 }
 ef639CanvasText(c,'X / B  Close     A  Next     Y  Recenter',34,676,25,'#c4ad86',748);
 const e=EF639_BUTTONS.exit;ef639CanvasBox(c,e.x,e.y,e.w,e.h,v.hover==='exit'?'#65412c':'#29323d','#93744c',8);ef639CanvasText(c,'Exit VR',e.x+e.w/2,e.y+33,25,'#efdcc0',180,true,'center');
 texture.needsUpdate=true;v.dirty=false;
}
function ef639MakeSpatial(s){
 if(typeof ef638Inventory!=='undefined'&&ef638Inventory.session)ef638CloseInventory(false);
 const v={session:s,open:false,tab:'inventory',hover:null,dirty:true,lastKey:'',lastHint:'',frames:0,clicks:0,lastAction:'closed',inputs:new Map(),controllerParents:new Map(),hint:ef639CanvasPlane('Lanternreach XR · Character menu hint',640,116,2.12,.38425,10021),panel:ef639CanvasPlane('Lanternreach XR · Character panel',1024,720,EF639_CANVAS.width,EF639_CANVAS.height,10022)};
 v.panel.mesh.visible=false;
 if(s.pet?.name==='Wayfarer Lantern · companion'&&s.pet.userData?.ef194Runtime){v.pet=s.pet;v.petPriorVisible=Object.prototype.hasOwnProperty.call(s,'ef634PetPriorVisible')?s.ef634PetPriorVisible:s.pet.visible;}
 s.ef639Spatial=v;return v;
}
function ef639SetOpen(v,open){
 if(!v||v.open===open)return;
 v.open=open;v.hover=null;v.dirty=true;v.lastAction=open?'menu opened':'menu closed';
 if(open){ef194.down.clear();ef194.resetStick?.();v.session.target=null;v.session.attackTarget=null;}
}
function ef639XRInputSource(record){
 const list=Array.from(renderer.xr.getSession()?.inputSources||[]),hand=record?.input?.handedness;return (hand&&list.find(i=>i.handedness===hand))||list[record?.index]||record?.input||null;
}
function ef639SpatialHit(v,record){
 if(!v||!ef639XRInputSource(record)||record.controller?.parent!==v.session.xrRig)return null;
 const mesh=v.open?v.panel.mesh:v.hint.mesh;if(!mesh.visible)return null;
 record.controller.updateWorldMatrix(true,false);mesh.updateWorldMatrix(true,false);
 const origin=record.controller.getWorldPosition(new THREE.Vector3()),direction=new THREE.Vector3(0,0,-1).transformDirection(record.controller.matrixWorld).normalize();
 const hit=new THREE.Raycaster(origin,direction,.025,18).intersectObject(mesh,false)[0];
 if(!hit?.uv)return null;if(!v.open)return {id:'open',distance:hit.distance};
 const x=hit.uv.x*1024,y=(1-hit.uv.y)*720;
 const b=[...EF639_BUTTONS.tabs,EF639_BUTTONS.close,EF639_BUTTONS.exit].find(r=>x>=r.x&&x<=r.x+r.w&&y>=r.y&&y<=r.y+r.h);
 return {id:b?.id||null,distance:hit.distance};
}
function ef639SpatialSelect(s,record){
 const v=s?.ef639Spatial;if(!ef639LanternreachXR(s)||!v)return false;
 const hit=ef639SpatialHit(v,record);
 if(hit?.id){v.clicks++;ef639SpatialButton(v,hit.id);}return true;
}
function ef639XRFrame(s){
 if(!ef639LanternreachXR(s)||!s.xrRig)return false;
 const v=s.ef639Spatial||ef639MakeSpatial(s),f=ef639VRBasics(s);v.frames++;if(v.pet)v.pet.visible=false;
 const side=new THREE.Vector3(1,0,0).applyQuaternion(f.q),up=new THREE.Vector3(0,1,0).applyQuaternion(f.q),front=new THREE.Vector3(0,0,1).applyQuaternion(f.q);
 v.hint.mesh.position.copy(f.focus).addScaledVector(up,-.83).addScaledVector(front,1.58);v.hint.mesh.quaternion.copy(f.q);v.hint.mesh.visible=!v.open;
 v.panel.mesh.position.copy(f.focus).addScaledVector(side,1.78).addScaledVector(front,2.42);v.panel.mesh.quaternion.copy(f.q);v.panel.mesh.visible=v.open;
 const data=ef639SpatialData(s);
 const hintKey=data.name+'|'+data.mode;if(hintKey!==v.lastHint){ef639DrawHint(v,data);v.lastHint=hintKey;}
 const key=JSON.stringify(data);if(key!==v.lastKey){v.dirty=true;v.lastKey=key;}
 let hover=null;
 for(const record of se181XR.controllers){
  const cont=record.controller;if(!v.controllerParents.has(record)){v.controllerParents.set(record,cont.parent||scene);s.xrRig.add(cont);}
  const input=ef639XRInputSource(record),gamepad=input?.gamepad,hand=input?.handedness;
  const pressed=i=>!!gamepad?.buttons?.[i]?.pressed||Number(gamepad?.buttons?.[i]?.value||0)>.5;
  const a=pressed(4),b=pressed(5),prior=v.inputs.get(record)||{a:false,b:false};
  if(a!==prior.a||b!==prior.b)v.lastInputEdge={frame:v.frames,hand,a,b,prior};
  if(a&&!prior.a){if(hand==='left')ef639SetOpen(v,!v.open);else if(hand==='right'&&v.open)ef639SpatialButton(v,EF639_TABS[(EF639_TABS.indexOf(v.tab)+1)%EF639_TABS.length]);}
  if(b&&!prior.b){if(hand==='right')ef639SetOpen(v,false);else if(hand==='left'){s.xrRestPose=null;v.lastAction='recentered';}}
  v.inputs.set(record,{a,b});
  if(record.se192?.beam)record.se192.beam.visible=false;if(record.se192?.dot)record.se192.dot.visible=false;
  if(record.ray){const hit=ef639SpatialHit(v,record);record.ray.visible=!!input&&(v.open||!!hit?.id);record.ray.scale.z=hit?.distance||6;record.ray.material.color.setHex(hit?.id?0xf9d486:record.index===0?0x65f1bc:0xffd97e);if(hit?.id)hover=hit.id;}
 }
 if(v.hover!==hover){v.hover=hover;v.dirty=true;}
 v.hint.mesh.visible=!v.open;v.panel.mesh.visible=v.open;
 if(v.open&&v.dirty)ef639DrawPanel(v,data);
 return true;
}
function ef639ReleaseSpatial(s){
 const v=s?.ef639Spatial;if(!v)return;
 for(const [record,parent] of v.controllerParents){if(record.controller?.parent===s.xrRig)(parent||scene).add(record.controller);if(record.ray){record.ray.visible=true;record.ray.scale.z=10;record.ray.material.color.setHex(record.index===0?6682876:16766843);}}
 if(v.pet)v.pet.visible=v.petPriorVisible;v.panel.dispose();v.hint.dispose();v.controllerParents.clear();v.inputs.clear();delete s.ef639Spatial;
}
window.SWYRL_ENGINE_LANTERNREACH_VR=Object.freeze({status:()=>{
 const s=ef194.session,v=s?.ef639Spatial;if(!ef639LanternreachXR(s)||!v)return {active:false};
 const f=ef639VRBasics(s);const xrCamera=renderer.xr.getCamera();const eyes=(xrCamera?.cameras||[]).map(c=>{const root=f.p.clone().project(c),head=f.p.clone().add(new THREE.Vector3(0,1.8,0)).project(c),center=f.focus.clone().project(c);return {centerNDC:center.toArray(),bodySpan:Math.abs(head.y-root.y)/2,viewOrientation:new THREE.Quaternion().setFromRotationMatrix(c.matrixWorldInverse.clone().invert()).toArray()};});
 const panel=v.panel.mesh;panel.updateWorldMatrix(true,false);s.xrRig.updateWorldMatrix(true,false);
 const toTracking=s.xrRig.matrixWorld.clone().invert();
 v.hint.mesh.updateWorldMatrix(true,false);const targets={open:new THREE.Vector3().applyMatrix4(v.hint.mesh.matrixWorld).applyMatrix4(toTracking).toArray()};for(const b of [...EF639_BUTTONS.tabs,EF639_BUTTONS.close,EF639_BUTTONS.exit])targets[b.id]=new THREE.Vector3(((b.x+b.w/2)/1024-.5)*EF639_CANVAS.width,(.5-(b.y+b.h/2)/720)*EF639_CANVAS.height,0).applyMatrix4(panel.matrixWorld).applyMatrix4(toTracking).toArray();
 return {active:true,menuOpen:v.open,tab:v.tab,hover:v.hover,lastAction:v.lastAction,clicks:v.clicks,frames:v.frames,fit:{distance:f.eye.distanceTo(f.focus),hero:f.p.toArray(),eyes},panelVisible:panel.visible,hintVisible:v.hint.mesh.visible,controllerCount:v.controllerParents.size,lastInputEdge:v.lastInputEdge||null,inputs:[...v.controllerParents].map(([r])=>{const i=ef639XRInputSource(r),g=i?.gamepad;return {hand:i?.handedness||null,sampled:v.inputs.get(r)||null,buttons:Array.from(g?.buttons||[],b=>({pressed:!!b?.pressed,value:Number(b?.value||0)})),axes:Array.from(g?.axes||[])};}),targets};
}});
