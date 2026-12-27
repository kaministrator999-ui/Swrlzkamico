// Lanternreach VR spatial R08. Only the native Lanternreach Play session owns this UI.
// No new save fields, item equip/placement system, combat attributes or class unlocks.
const EF639_VR_FRAME=Object.freeze({forward:2.48,rise:4.32,azimuthRatio:.77,aimHeight:.95});
const EF639_CANVAS=Object.freeze({w:1024,h:960,width:2.75,height:2.578125});
const EF639_QUADRANTS=Object.freeze([
 {id:'skills',label:'Skills',glyph:'✧',side:-1,row:1},
 {id:'inventory',label:'Inventory',glyph:'▦',side:1,row:-1}
]);
const EF639_CLOSE=Object.freeze({x:926,y:27,w:65,h:65});
const EF639_INVENTORY=Object.freeze({w:1440,h:1200,width:3.2,height:2.6666666667,close:{x:1337,y:26,w:76,h:76},exit:{x:1180,y:1129,w:232,h:48}});
const EF639_PAPER_DOLL=Object.freeze([
 ['helm',350,186,170,95],['amulet',540,201,88,80],
 ['weapon',45,267,155,170],['armor',350,293,170,144],['offhand',700,267,155,170],
 ['gloves',45,449,155,76],['ring1',218,449,104,76],['belt',350,449,170,76],['ring2',548,449,104,76],['boots',700,449,155,76]
]);
const EF639_SKILL_DIRECTIONS=Object.freeze([
 {id:'up',label:'North',glyph:'↑',cx:331,cy:270,r:73},
 {id:'left',label:'West',glyph:'←',cx:141,cy:455,r:73},
 {id:'right',label:'East',glyph:'→',cx:521,cy:455,r:73},
 {id:'down',label:'South',glyph:'↓',cx:331,cy:640,r:73}
]);
const EF639_ACTIVE_ORB=Object.freeze({cx:331,cy:455,r:80});
function ef639OrbContains(orb,x,y){return Number.isFinite(x)&&Number.isFinite(y)&&Math.hypot(x-orb.cx,y-orb.cy)<=orb.r;}
const EF639_SKILL_LIST=Object.freeze({x:645,y:211,w:342,h:86,stride:94,max:5});
const EF639_SKILL_CLEAR=Object.freeze({x:645,y:745,w:342,h:78});
// Only class abilities explicitly unlocked by the native game session are assignable.
// The legacy generic slash/bolt/nova prototype is intentionally not a Lanternreach class catalog.
function ef639SkillCatalog(s){
 const seen=new Set();return (Array.isArray(s?.classSkills)?s.classSkills:[]).filter(k=>k?.unlocked===true&&typeof k.id==='string'&&/^[a-z0-9_-]{1,48}$/i.test(k.id)&&typeof k.label==='string'&&k.label.length>0&&k.label.length<=48&&!seen.has(k.id)&&seen.add(k.id)).slice(0,128).map(k=>({id:k.id,label:k.label}));
}
function ef639SkillStoreKey(profile){
 return profile&&typeof profile.id==='string'&&profile.id.length<=100&&['nyx','aeloria'].includes(profile.hero)?'lanternreach.vr.skill-bindings.v1:'+profile.hero+':'+encodeURIComponent(profile.id):null;
}
function ef639SanitizeBindings(value,catalog){
 const ids=new Set(catalog.map(k=>k.id)),out={up:null,left:null,right:null,down:null};
 if(value&&typeof value==='object')for(const d of EF639_SKILL_DIRECTIONS)if(typeof value[d.id]==='string'&&ids.has(value[d.id]))out[d.id]=value[d.id];
 return out;
}
function ef639SkillDirection(x,y,prior){
 if(!Number.isFinite(x)||!Number.isFinite(y))return null;
 const m=Math.hypot(x,y);if(m<.34)return null;if(m<.65)return prior;
 // Hold the previous sector through a small diagonal hysteresis band to prevent jitter.
 if(prior&&Math.abs(Math.abs(x)-Math.abs(y))<.15&&[x>=0?'right':'left',y>=0?'down':'up'].includes(prior))return prior;
 return Math.abs(x)>=Math.abs(y)?(x>=0?'right':'left'):(y>=0?'down':'up');
}
function ef639SkillSelect(state,x,y,catalog,modal){
 const direction=ef639SkillDirection(x,y,state.stickSector);
 if(modal){state.stickSector=direction;return false;}
 const changed=direction&&direction!==state.stickSector;state.stickSector=direction;
 if(!changed)return false;
 const id=state.bindings[direction];
 if(!id||!catalog.some(k=>k.id===id)||(state.active===id&&state.activeDirection===direction))return false;
 state.active=id;state.activeDirection=direction;return true;
}
function ef639CreateSkillState(s){
 const profile=currentProject?.arpg?.characterProfile,key=profile?.hero===currentProject?.arpg?.playableHero?ef639SkillStoreKey(profile):null,catalog=ef639SkillCatalog(s);
 let raw=null;if(key)try{const x=localStorage.getItem(key);if(x&&x.length<4096)raw=JSON.parse(x)}catch(_){}
 return {key,bindings:ef639SanitizeBindings(raw,catalog),savedBindings:raw,active:null,activeDirection:null,stickSector:null,assignDirection:null,page:0,notice:''};
}
function ef639AssignSkill(v,id){
 const state=v.skill,catalog=ef639SkillCatalog(v.session),dir=state.assignDirection;
 if(!EF639_SKILL_DIRECTIONS.some(d=>d.id===dir)||id!==null&&!catalog.some(k=>k.id===id))return false;
 const next={...state.bindings,[dir]:id};
 if(state.key)try{localStorage.setItem(state.key,JSON.stringify(next))}catch(_){state.notice='Could not save; assignment unchanged.';v.dirty=true;return false;}
 state.bindings=next;state.savedBindings=next;
 if(state.activeDirection===dir){state.active=null;state.activeDirection=null;}
 state.notice=id?'Assigned '+catalog.find(k=>k.id===id).label:'Slot cleared';state.assignDirection=null;v.dirty=true;return true;
}
// Official xr-standard menu mappings for Quest Touch Plus v2, Touch Pro and Touch v3.
// Require the actual left-side eighth button; older browser profiles expose only seven.
// Never sample the right controller's OS Home/Meta button.
const EF639_MENU_HOLD_MS=350;
const EF639_MENU_PROFILES=Object.freeze(['meta-quest-touch-plus-v2','meta-quest-touch-pro','oculus-touch-v3']);
function ef639MenuButtonIndex(input){
 if(input?.handedness!=='left'||input.gamepad?.mapping!=='xr-standard'||!input.gamepad?.buttons?.[7])return -1;
 return Array.from(input.profiles||[]).some(p=>EF639_MENU_PROFILES.includes(p))?7:-1;
}
function ef639HoldStep(state,down,now){
 if(!state.ready){state.ready=true;state.blocked=!!down;state.downAt=null;state.fired=false;return null;}
 if(state.blocked){if(!down)state.blocked=false;return null;}
 if(down){
  if(state.downAt===null){state.downAt=now;state.fired=false;return null;}
  if(!state.fired&&now-state.downAt>=EF639_MENU_HOLD_MS){state.fired=true;return 'hold';}
  return null;
 }
 if(state.downAt===null)return null;
 const action=state.fired?null:now-state.downAt>=EF639_MENU_HOLD_MS?'hold':'tap';state.downAt=null;state.fired=false;return action;
}
function ef639LeftHoldActions(state,source,xPressed,menuPressed,now,visible=true){
 if(!source||!visible){state.source=null;state.menu={};state.x={};return null;}
 if(state.source!==source){state.source=source;state.menu={};state.x={};}
 const menu=ef639HoldStep(state.menu,menuPressed,now);
 // A simultaneous press must not toggle twice; reset X until released.
 if(menuPressed||state.menu.downAt!==null||menu==='hold'||menu==='tap'){
  state.x={ready:true,blocked:!!xPressed,downAt:null,fired:false};
  return menu==='hold'?'menu-hold':null;
 }
 const x=ef639HoldStep(state.x,xPressed,now);
 return x==='hold'?'x-hold':x==='tap'?'x-tap':null;
}
// Existing project-native Quest Touch v3 controller data, unmodified. Use only the
// native WebXR grip space for mesh placement; target ray space remains authoritative.
const EF639_CONTROLLER_ASSETS=Object.freeze({
 left:{sha:'847182ad3713f2a4a61af9dface84a250173cd41ce2d05af5225f88973e139c7',bytes:852958},
 right:{sha:'055a6f0227c4a424cae37ba9ae0fdd823d65d30cfd9f278e91614083adc0f0c8',bytes:847935}
});
const EF639_BUTTON_SURFACES=Object.freeze({
 menu:{part:'controller-1',u:417/512,v:1-234/512,r:.076},
 x:{part:'x_button',u:174/512,v:1-201/512,r:.066}
});
// The Menu glyph is baked onto housing rather than a separate part. Resolve its
// position and surface normal from the exact atlas UV triangle, not a guessed point.
function ef639ControllerUvAnchor(asset,spec){
 const m=asset?.parts?.find(p=>p.key===spec.part)?.mesh;if(!m)return null;
 const uv=i=>[m.uvs[i*2],m.uvs[i*2+1]],pos=i=>m.positions.slice(i*3,i*3+3);
 for(let i=0;i<m.indices.length;i+=3){
  const ids=m.indices.slice(i,i+3),a=uv(ids[0]),b=uv(ids[1]),c=uv(ids[2]),x=b[0]-a[0],y=b[1]-a[1],z=c[0]-a[0],w=c[1]-a[1],u=spec.u-a[0],v=spec.v-a[1],det=x*w-y*z;
  if(Math.abs(det)<1e-9)continue;const p=(u*w-v*z)/det,q=(x*v-y*u)/det;if(p<-.00001||q<-.00001||p+q>1.00001)continue;
  const A=pos(ids[0]),B=pos(ids[1]),C=pos(ids[2]),AB=B.map((n,j)=>n-A[j]),AC=C.map((n,j)=>n-A[j]);
  const n=[AB[1]*AC[2]-AB[2]*AC[1],AB[2]*AC[0]-AB[0]*AC[2],AB[0]*AC[1]-AB[1]*AC[0]],len=Math.hypot(...n);if(len<1e-9)continue;
  return {point:A.map((t,j)=>t+p*AB[j]+q*AC[j]),normal:n.map(t=>t/len),triangle:ids};
 }
 return null;
}
function ef639HoldProgress(state,pressed,now){
 return pressed&&state?.downAt!==null&&state?.downAt!==undefined&&!state.blocked?Math.max(0,Math.min(1,(now-state.downAt)/EF639_MENU_HOLD_MS)):0;
}
const ef639PanelSize=q=>q.id==='inventory'?EF639_INVENTORY:{...EF639_CANVAS,close:EF639_CLOSE};
function ef639LanternreachXR(s){return !!(s?.lanternreach&&renderer.xr?.isPresenting&&se181XR.session);}
function ef639VRModal(s){return !!(ef639LanternreachXR(s)&&(s.ef639Spatial?.open?.size||renderer.xr.getSession()?.visibilityState!=='visible'));}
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
 const num=v=>Number.isFinite(v)?String(Math.round(v)):'—';
 return {name,cls,level:num(s.level),health:num(s.hp)+' / '+num(s.maxHp),mana:num(s.mana)+' / '+num(s.maxMana),mode:'Exploration',skills:ef639SkillCatalog(s),quest:String(s.quest||'Explore the town'),items:Array.isArray(s.inventory)?s.inventory.map(i=>typeof i?.name==='string'?i.name.slice(0,48):'Unnamed item'):[]};
}
function ef639CanvasPlane(name,w,h,worldW,worldH,order){
 const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;
 const ctx=canvas.getContext('2d');if(!ctx)throw Error('Lanternreach spatial panel canvas unavailable');
 const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;texture.minFilter=THREE.LinearMipmapLinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=true;texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy()||1);
 const material=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthTest:false,depthWrite:false,toneMapped:false,side:THREE.DoubleSide});
 const mesh=new THREE.Mesh(new THREE.PlaneGeometry(worldW,worldH),material);
 mesh.name=name;mesh.renderOrder=order;mesh.frustumCulled=false;scene.add(mesh);
 return {canvas,ctx,texture,material,mesh,worldW,worldH,dispose(){mesh.removeFromParent();mesh.geometry.dispose();material.dispose();texture.dispose();}};
}
function ef639CanvasBox(c,x,y,w,h,fill,stroke='#685642',radius=12){
 c.beginPath();c.roundRect(x,y,w,h,radius);c.fillStyle=fill;c.fill();c.strokeStyle=stroke;c.lineWidth=3;c.stroke();
}
function ef639CanvasText(c,text,x,y,size=26,color='#eee6d6',maxWidth=900,bold=false,align='left'){
 c.fillStyle=color;c.font=(bold?'700 ':'500 ')+size+'px system-ui,sans-serif';c.textAlign=align;c.textBaseline='alphabetic';c.fillText(String(text),x,y,maxWidth);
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
 ef639CanvasText(c,v.skill.active?'Active: '+(data.skills.find(k=>k.id===v.skill.active)?.label||'None')+' · Right stick selects':(v.menuButtonAvailable?'Hold Menu or X · Open all':'Hold X · Open all')+'  |  Aim + trigger',26,84,26,'#c5aa7e',590);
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
// A glass-like magical orb with an engraved rim. Empty slots stay dim;
 // assignment focus is gold; a genuinely active unlocked ability is violet.
function ef639DrawSkillOrb(c,cx,cy,r,{focused=false,active=false,filled=false}={}){
 c.save();
 const g=c.createRadialGradient(cx-r*.32,cy-r*.38,r*.03,cx,cy,r);
 if(active){g.addColorStop(0,'#eee1ff');g.addColorStop(.24,'#b582f5');g.addColorStop(.62,'#6635aa');g.addColorStop(1,'#1b1236');}
 else if(focused){g.addColorStop(0,'#a98a60');g.addColorStop(.28,'#745732');g.addColorStop(.75,'#382c25');g.addColorStop(1,'#18171c');}
 else if(filled){g.addColorStop(0,'#88a4df');g.addColorStop(.28,'#5973a6');g.addColorStop(.72,'#293b5a');g.addColorStop(1,'#131b2a');}
 else {g.addColorStop(0,'#526275');g.addColorStop(.35,'#344457');g.addColorStop(.8,'#182635');g.addColorStop(1,'#0d151e');}
 c.beginPath();c.arc(cx,cy,r,0,Math.PI*2);c.fillStyle=g;c.fill();
 if(active||focused){c.shadowColor=active?'#b680ff':'#f0c782';c.shadowBlur=8;}
 c.strokeStyle=active?'#e4cdff':focused?'#f1cd87':filled?'#a7c7e5':'#788b9c';c.lineWidth=3.5;c.stroke();
 c.shadowBlur=0;c.beginPath();c.arc(cx,cy,r-6,0,Math.PI*2);c.strokeStyle=focused?'#bb9457':active?'#996bcb':'#435769';c.lineWidth=1.5;c.stroke();
 c.beginPath();c.ellipse(cx-r*.25,cy-r*.46,r*.43,r*.13,-.45,0,Math.PI*2);c.fillStyle='rgba(255,255,255,.14)';c.fill();
 c.restore();
}
function ef639DrawQuadrant(q,data,hover,compact,skill){
 const {ctx:c,canvas:k,texture}=q.panel,sz=ef639PanelSize(q);
 c.clearRect(0,0,k.width,k.height);
 const grad=c.createLinearGradient(0,0,0,k.height);grad.addColorStop(0,'rgba(32,36,43,.99)');grad.addColorStop(1,'rgba(12,19,27,.99)');
 ef639CanvasBox(c,3,3,k.width-6,k.height-6,grad,'#a38451',20);
 ef639CanvasBox(c,12,12,k.width-24,k.height-24,'rgba(0,0,0,0)','#51432e',16);
 ef639CanvasText(c,'LANTERNREACH  /  '+data.name,32,44,28,'#d0b68b',k.width-160,true);
 ef639CanvasText(c,q.id==='inventory'?'Character inventory':q.label,32,109,51,'#fff0d4',k.width-160,true);
 const close=sz.close;ef639CanvasBox(c,close.x,close.y,close.w,close.h,hover==='close-'+q.id?'#775331':'#27313d','#ad8a56',11);ef639CanvasText(c,'×',close.x+close.w/2,close.y+close.h*.75,48,'#f1e2c5',60,true,'center');
 if(q.id==='inventory'){
  ef639CanvasBox(c,26,128,850,410,'#141c25','#76664c',12);
  ef639CanvasText(c,'Equipped items',44,174,37,'#e7d5b3',810,true);
  for(const [id,x,y,w,h] of EF639_PAPER_DOLL){
   const [,label,shape]=ef637EquipmentSlots.find(slot=>slot[0]===id);
   ef639CanvasBox(c,x,y,w,h,'#17212b','#717b82',8);
   const icon=Math.min(w*.68,(h-24)*.88,98);
   ef639GhostIcon(c,shape,x+w/2,y+(h-22)*.5,icon);
   ef639CanvasText(c,label,x+w/2,y+h-7,25,'#e0e7ef',w-8,true,'center');
  }
  ef639CanvasBox(c,26,550,850,563,'#141c25','#76664c',12);
  ef639CanvasText(c,'Backpack · '+data.items.length+' collected',44,594,34,'#e7d5b3',805,true);
  const size=78,gap=4,x0=44,y0=611;
  for(let i=0;i<60;i++){const x=x0+i%10*(size+gap),y=y0+Math.floor(i/10)*(size+gap);ef639CanvasBox(c,x,y,size,size,'#101923','#69747c',5);}
  ef639CanvasBox(c,891,128,523,985,'#18232d','#76664c',12);
  ef639CanvasText(c,'Character stats',918,179,42,'#e7d5b3',470,true);
  const rows=[['Name',data.name],['Class',data.cls],['Level',data.level],['Health',data.health],['Mana',data.mana],['Mode',data.mode],['Objective',data.quest]];
  for(const [i,[label,value]] of rows.entries()){
   const y=204+i*76;
   ef639CanvasBox(c,912,y,481,68,'#1c2933','#454e54',6);
   ef639CanvasText(c,label,927,y+28,28,'#dbc49d',445,true);
   ef639CanvasText(c,value,927,y+60,35,'#fff4e2',445,true);
  }
  ef639CanvasText(c,'Equipment / grid placement',918,770,33,'#d3bd97',475,true);
  ef639CanvasText(c,'not connected yet.',918,808,30,'#b9c1c7',475);
  if(data.items.length){ef639CanvasText(c,'Collected items (not placed)',918,857,30,'#d3bd97',475,true);for(let i=0;i<Math.min(3,data.items.length);i++)ef639CanvasText(c,data.items[i],918,901+i*34,29,'#d4d6d6',475);}
  else ef639CanvasText(c,'No collected items yet.',918,862,31,'#b9c1c7',475);
  ef639CanvasText(c,'10 × 6 · 60 cells    |    Aim + trigger · close',32,1165,30,'#c8b28a',1100);
  const e=sz.exit;ef639CanvasBox(c,e.x,e.y,e.w,e.h,hover==='exit'?'#65412c':'#29323d','#93744c',8);ef639CanvasText(c,'Exit VR',e.x+e.w/2,e.y+34,29,'#efdcc0',210,true,'center');
 }else{
  ef639CanvasText(c,'Choose a direction, then an unlocked skill.',32,147,29,'#e7d5b3',960);
  const catalog=data.skills||[];
  for(const d of EF639_SKILL_DIRECTIONS){
   const assigned=catalog.find(k=>k.id===skill.bindings[d.id]),focused=skill.assignDirection===d.id||hover==='skill-dir-'+d.id,active=!!assigned&&skill.active===assigned.id&&skill.activeDirection===d.id;
   ef639DrawSkillOrb(c,d.cx,d.cy,d.r,{focused,active,filled:!!assigned});
   ef639CanvasText(c,d.glyph,d.cx,d.cy-8,54,'#fff3de',94,true,'center');
   ef639CanvasText(c,d.label,d.cx,d.cy+34,31,'#fff3de',128,true,'center');
   if(d.id==='up'||d.id==='down')ef639CanvasText(c,assigned?.label||'Unassigned',d.cx+d.r+16,d.cy+12,29,assigned?'#f3e5c8':'#a5b0bd',205,true);else ef639CanvasText(c,assigned?.label||'Unassigned',d.cx,d.cy+d.r+37,29,assigned?'#f3e5c8':'#a5b0bd',182,true,'center');
  }
  const activeAbility=catalog.find(k=>k.id===skill.active),o=EF639_ACTIVE_ORB;
  ef639DrawSkillOrb(c,o.cx,o.cy,o.r,{active:!!activeAbility,filled:!!activeAbility});
  ef639CanvasText(c,'ACTIVE',o.cx,o.cy-31,30,'#f4deb5',136,true,'center');
  ef639CanvasText(c,'✧',o.cx,o.cy+12,53,activeAbility?'#fff0ff':'#c4af86',76,true,'center');
  ef639CanvasText(c,activeAbility?.label||'None',o.cx,o.cy+48,29,'#fff4e2',130,true,'center');
  ef639CanvasBox(c,632,180,365,655,'#151f2a','#65717a',10);
  const list=catalog.slice(skill.page*EF639_SKILL_LIST.max,(skill.page+1)*EF639_SKILL_LIST.max);
  if(!catalog.length){ef639CanvasText(c,'No unlocked class skills',647,245,31,'#f8e9ce',340,true);ef639CanvasText(c,'Lanternreach class progression',647,291,27,'#d5dfe3',340);ef639CanvasText(c,'is not configured yet.',647,331,27,'#d5dfe3',340);}
  for(const [i,k] of list.entries()){
   const y=EF639_SKILL_LIST.y+i*EF639_SKILL_LIST.stride,active=!!skill.assignDirection,hot=hover==='skill-entry-'+i;
   ef639DrawSkillOrb(c,682,y+43,35,{focused:hot&&active,active:k.id===skill.active,filled:true});ef639CanvasText(c,'✧',682,y+57,39,'#e6dbf8',40,true,'center');ef639CanvasText(c,k.label,737,y+54,34,active?'#e7d5b3':'#87929b',245,true);
  }
  const e=EF639_SKILL_CLEAR;ef639CanvasBox(c,e.x,e.y,e.w,e.h,skill.assignDirection?'#263640':'#17212b','#65717a',8);
  ef639CanvasText(c,'Clear selected direction',e.x+e.w/2,e.y+51,31,skill.assignDirection?'#e7d5b3':'#78848e',e.w-20,true,'center');
  if(catalog.length>EF639_SKILL_LIST.max){for(const [id,x,label] of [['skill-prev',648,'‹'],['skill-next',922,'›']]){ef639CanvasBox(c,x,697,62,34,hover===id?'#4b3c29':'#263640','#65717a',5);ef639CanvasText(c,label,x+31,725,28,'#e7d5b3',60,true,'center');}ef639CanvasText(c,(skill.page+1)+' / '+Math.ceil(catalog.length/EF639_SKILL_LIST.max),814,725,25,'#b9c1c7',190,true,'center');}
  ef639CanvasText(c,skill.notice||'Flick right stick to select; release to retain.',33,805,32,'#d0b68b',590);
  ef639CanvasText(c,'Selection does not cast a skill.',33,850,29,'#aebbc3',590);
  ef639CanvasText(c,'Aim + trigger · Assign / Close     Y · Recenter',34,922,32,'#c8b28a',930);
 }
 texture.needsUpdate=true;
}
function ef639ControllerHoldMarker(model,asset,key){
 const spec=EF639_BUTTON_SURFACES[key],anchor=ef639ControllerUvAnchor(asset,spec);if(!anchor)return null;
 const root=new THREE.Group();root.name='Lanternreach · '+key+' hold feedback';root.position.fromArray(anchor.point);const normal=new THREE.Vector3(...anchor.normal).normalize();root.position.addScaledVector(normal,.012);root.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),normal);
 const fill=new THREE.Mesh(new THREE.CircleGeometry(spec.r*.82,32),new THREE.MeshBasicMaterial({color:0xffd583,transparent:true,opacity:.12,depthWrite:false,side:THREE.DoubleSide,toneMapped:false}));
 const rim=new THREE.Mesh(new THREE.RingGeometry(spec.r*.95,spec.r*1.13,48),new THREE.MeshBasicMaterial({color:0xffda93,transparent:true,opacity:.3,depthWrite:false,side:THREE.DoubleSide,toneMapped:false}));
 const progressGeo=new THREE.RingGeometry(spec.r*1.15,spec.r*1.35,48,1,Math.PI/2,Math.PI*2);
 const progress=new THREE.Mesh(progressGeo,new THREE.MeshBasicMaterial({color:0xffe8a7,transparent:true,opacity:.98,depthWrite:false,side:THREE.DoubleSide,toneMapped:false}));
 progressGeo.setDrawRange(0,0);progress.position.z=.001;root.add(fill,rim,progress);root.visible=false;model.add(root);
 return {root,fill,rim,progress,progressGeo,anchor};
}
async function ef639LoadControllerAsset(v,visual){
 const side=visual.side,pin=EF639_CONTROLLER_ASSETS[side];
 try{
  const res=await fetch(new URL('assets/models/webxr-touch-v3/'+side+'.json',document.baseURI).href,{credentials:'same-origin'});
  if(!res.ok)throw Error('Controller asset '+res.status);const bytes=await res.arrayBuffer();
  if(bytes.byteLength!==pin.bytes)throw Error('Controller asset byte mismatch');
  if(!crypto?.subtle)throw Error('Controller asset integrity unavailable');
  const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),n=>n.toString(16).padStart(2,'0')).join('');
  if(hash!==pin.sha)throw Error('Controller asset hash mismatch');
  const asset=JSON.parse(new TextDecoder().decode(bytes));se361StarterCheck(asset,{side});
  if(v.session.ef639Spatial!==v||v.controllerVisuals.get(visual.record)!==visual)return;
  const texture=await new THREE.TextureLoader().loadAsync(asset.colorTexturePNG);
  if(v.session.ef639Spatial!==v||v.controllerVisuals.get(visual.record)!==visual){texture.dispose();return;}
  texture.colorSpace=THREE.SRGBColorSpace;texture.flipY=true;texture.needsUpdate=true;
  const material=new THREE.MeshStandardMaterial({color:0xffffff,roughness:.76,metalness:.09,map:texture,side:THREE.DoubleSide});
  const model=new THREE.Group();model.name='Lanternreach · original Quest Touch '+side;model.scale.setScalar(.09);model.position.y=-1.79*.09;
  visual.model=model;visual.material=material;visual.texture=texture;
  for(const part of asset.parts){
   const t=part.mesh,geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(t.positions,3));geo.setAttribute('uv',new THREE.Float32BufferAttribute(t.uvs,2));geo.setIndex(t.indices);geo.computeVertexNormals();const mesh=new THREE.Mesh(geo,material);mesh.name=part.title;mesh.frustumCulled=false;model.add(mesh);
  }
  if(side==='left')for(const key of ['menu','x']){const mark=ef639ControllerHoldMarker(model,asset,key);if(mark)visual.markers[key]=mark;}
  visual.root.add(model);visual.ready=true;visual.hash=hash;visual.partCount=asset.parts.length;visual.error=null;
 }catch(e){if(v.controllerVisuals.get(visual.record)===visual)visual.error=String(e?.message||e);}
}
function ef639ReleaseControllerVisual(v,record){
 const visual=v.controllerVisuals.get(record);if(!visual)return;v.controllerVisuals.delete(record);
 visual.root.removeFromParent();if(visual.grip.parent===v.session.xrRig){if(visual.priorParent)visual.priorParent.add(visual.grip);else visual.grip.removeFromParent();}
 const geos=new Set(),mats=new Set();visual.root.traverse(o=>{if(o.geometry)geos.add(o.geometry);if(o.material)for(const m of Array.isArray(o.material)?o.material:[o.material])mats.add(m);});for(const g of geos)g.dispose();for(const m of mats)m.dispose();visual.texture?.dispose();visual.root.clear();
}
function ef639UpdateControllerVisual(v,record,input,now){
 const source=Array.from(renderer.xr.getSession()?.inputSources||[]).find(i=>i===input&&i.gripSpace&&['left','right'].includes(i.handedness));
 let visual=v.controllerVisuals.get(record);
 if(!source){if(visual)ef639ReleaseControllerVisual(v,record);return;}
 if(visual&&visual.source!==source){ef639ReleaseControllerVisual(v,record);visual=null;}
 if(!visual){
  const grip=renderer.xr.getControllerGrip(record.index);if(!grip)return;
  const root=new THREE.Group();root.name='Lanternreach controller grip visual';const priorParent=grip.parent;v.session.xrRig.add(grip);grip.add(root);
  visual={record,source,side:source.handedness,root,grip,priorParent,markers:{},ready:false,error:null,tracked:false};v.controllerVisuals.set(record,visual);void ef639LoadControllerAsset(v,visual);
 }
 let pose=null;try{pose=renderer.xr.getFrame()?.getPose(source.gripSpace,renderer.xr.getReferenceSpace())||null;}catch(_){}
 visual.tracked=!!pose;visual.root.visible=!!pose&&visual.ready;
 if(pose){
  const t=pose.transform,expected=new THREE.Vector3(t.position.x,t.position.y,t.position.z),q=new THREE.Quaternion(t.orientation.x,t.orientation.y,t.orientation.z,t.orientation.w);
  visual.posePositionError=visual.grip.position.distanceTo(expected);visual.poseAngleError=visual.grip.quaternion.angleTo(q);
 }
 if(visual.side==='left'){
  const menuIndex=ef639MenuButtonIndex(source),pressed=i=>i>=0&&(!!source.gamepad?.buttons?.[i]?.pressed||Number(source.gamepad?.buttons?.[i]?.value||0)>.5);
  for(const [key,index] of [['menu',menuIndex],['x',4]]){
   const mark=visual.markers[key];if(!mark)continue;
   const down=pressed(index),p=ef639HoldProgress(v.menuHold[key],down,now);mark.root.visible=down&&p>=0&&!v.menuHold[key]?.blocked;mark.fill.material.opacity=.12+p*.36;mark.rim.material.opacity=.35+p*.6;mark.progressGeo.setDrawRange(0,Math.floor(p*48)*6);mark.fraction=p;
  }
 }
}
function ef639MakeSpatial(s){
 if(typeof ef638Inventory!=='undefined'&&ef638Inventory.session)ef638CloseInventory(false);
 const quadrants=EF639_QUADRANTS.map(meta=>({...meta,compact:null,bubble:ef639CanvasPlane('Lanternreach XR · '+meta.label+' bubble',480,120,1.15,.2875,10021),panel:ef639CanvasPlane('Lanternreach XR · '+meta.label+' panel',ef639PanelSize(meta).w,ef639PanelSize(meta).h,ef639PanelSize(meta).width,ef639PanelSize(meta).height,10022)}));
 for(const q of quadrants)q.panel.mesh.visible=false;
 const v={session:s,menuHold:{source:null,menu:{},x:{}},menuButtonAvailable:false,menuCombinedActions:0,controllerVisuals:new Map(),skill:ef639CreateSkillState(s),open:new Set(),focused:null,hover:null,dirty:true,lastKey:'',lastHint:'',frames:0,clicks:0,lastAction:'closed',inputs:new Map(),controllerParents:new Map(),quadrants,hint:ef639CanvasPlane('Lanternreach XR · Character menu hint',640,106,2.12,.351125,10021)};
 if(s.pet?.name==='Wayfarer Lantern · companion'&&s.pet.userData?.ef194Runtime){v.pet=s.pet;v.petPriorVisible=Object.prototype.hasOwnProperty.call(s,'ef634PetPriorVisible')?s.ef634PetPriorVisible:s.pet.visible;}
 s.ef639Spatial=v;return v;
}
function ef639SetOpen(v,id,open){
 if(!v||!v.quadrants.some(q=>q.id===id)||v.open.has(id)===open)return false;
 if(open){v.open.add(id);v.focused=id;ef194.down.clear();ef194.resetStick?.();v.session.target=null;v.session.attackTarget=null;}
 else {v.open.delete(id);if(id==='skills'){v.skill.assignDirection=null;v.skill.notice='';}if(v.focused===id)v.focused=Array.from(v.open).at(-1)||null;}
 v.hover=null;v.dirty=true;v.lastAction=(open?'opened ':'closed ')+id;return true;
}
function ef639CloseAll(v){for(const id of Array.from(v.open))ef639SetOpen(v,id,false);}
function ef639ToggleCombined(v,action){
 const all=v.quadrants.every(q=>v.open.has(q.id));
 if(all)ef639CloseAll(v);else for(const q of v.quadrants)ef639SetOpen(v,q.id,true);
 v.menuCombinedActions++;v.lastAction=(all?'closed all':'opened all')+' via '+action;v.dirty=true;
}
function ef639SpatialButton(v,id){
 if(id?.startsWith('skill-dir-')){v.skill.assignDirection=id.slice(10);v.skill.notice='Choose an unlocked skill.';v.dirty=true;return true;}
 if(id?.startsWith('skill-entry-')){const k=ef639SkillCatalog(v.session)[v.skill.page*EF639_SKILL_LIST.max+Number(id.slice(12))];return !!k&&ef639AssignSkill(v,k.id);}
 if(id==='skill-clear')return ef639AssignSkill(v,null);
 if(id==='skill-prev'||id==='skill-next'){v.skill.page=Math.max(0,Math.min(Math.max(0,Math.ceil(ef639SkillCatalog(v.session).length/EF639_SKILL_LIST.max)-1),v.skill.page+(id==='skill-next'?1:-1)));v.dirty=true;return true;}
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
 const uiDepthOffset=f.eye.distanceTo(f.focus)-Math.hypot(3.1*.77,5.4,3.1);
 const counts={left:v.quadrants.filter(q=>q.side<0&&v.open.has(q.id)).length,right:v.quadrants.filter(q=>q.side>0&&v.open.has(q.id)).length};
 const place=(mesh,x,y,z,scale=1)=>{mesh.position.copy(f.focus).addScaledVector(side,x).addScaledVector(up,y).addScaledVector(front,z+uiDepthOffset);mesh.quaternion.copy(f.q);mesh.scale.setScalar(scale);mesh.updateWorldMatrix(true,false);};
 for(const q of v.quadrants){
  const n=counts[q.side<0?'left':'right'],isOpen=v.open.has(q.id),compact=isOpen&&n===2;
  if(compact!==q.compact){q.compact=compact;v.dirty=true;}
  q.panel.mesh.visible=isOpen;q.bubble.mesh.visible=!isOpen;
  if(isOpen)place(q.panel.mesh,q.side*(q.id==='inventory'?1.94:1.78),q.id==='inventory'?0:.22,2.42,1);
  else place(q.bubble.mesh,q.side*(n?1.78:1.34),q.row*(n?1.37:.68),n?2.42:1.58,n?1.05:1);
 }
 place(v.hint.mesh,0,-1.39,1.58);v.hint.mesh.visible=!v.open.size;
}
function ef639SpatialHit(v,record){
 if(!v||!ef639XRInputSource(record)||record.controller?.parent!==v.session.xrRig)return null;
 record.controller.updateWorldMatrix(true,false);const origin=record.controller.getWorldPosition(new THREE.Vector3()),direction=new THREE.Vector3(0,0,-1).transformDirection(record.controller.matrixWorld).normalize();
 const lookup=new Map();for(const q of v.quadrants)lookup.set(v.open.has(q.id)?q.panel.mesh:q.bubble.mesh,q);
 const hit=new THREE.Raycaster(origin,direction,.025,18).intersectObjects([...lookup.keys()],false)[0];
 if(!hit?.uv)return null;const q=lookup.get(hit.object);if(!q)return null;
 if(!v.open.has(q.id))return {id:'open-'+q.id,distance:hit.distance};
 const sz=ef639PanelSize(q),x=hit.uv.x*sz.w,y=(1-hit.uv.y)*sz.h,inside=r=>x>=r.x&&x<=r.x+r.w&&y>=r.y&&y<=r.y+r.h;
 let id=inside(sz.close)?'close-'+q.id:q.id==='inventory'&&inside(sz.exit)?'exit':null;
 if(!id&&q.id==='skills'){
  const d=EF639_SKILL_DIRECTIONS.find(orb=>ef639OrbContains(orb,x,y));if(d)id='skill-dir-'+d.id;
  const catalog=ef639SkillCatalog(v.session),page=catalog.slice(v.skill.page*EF639_SKILL_LIST.max,(v.skill.page+1)*EF639_SKILL_LIST.max);
  if(!id&&v.skill.assignDirection){for(let i=0;i<page.length;i++)if(inside({...EF639_SKILL_LIST,y:EF639_SKILL_LIST.y+i*EF639_SKILL_LIST.stride})){id='skill-entry-'+i;break;}if(inside(EF639_SKILL_CLEAR))id='skill-clear';}
  if(!id&&catalog.length>EF639_SKILL_LIST.max){if(inside({x:648,y:697,w:62,h:34}))id='skill-prev';if(inside({x:922,y:697,w:62,h:34}))id='skill-next';}
 }
 return {id,distance:hit.distance};
}
function ef639SpatialSelect(s,record){
 const v=s?.ef639Spatial;if(!ef639LanternreachXR(s)||!v)return false;const hit=ef639SpatialHit(v,record);
 if(hit?.id){v.clicks++;ef639SpatialButton(v,hit.id);}return true;
}
function ef639XRFrame(s){
 if(!ef639LanternreachXR(s)||!s.xrRig)return false;
 const v=s.ef639Spatial||ef639MakeSpatial(s),f=ef639VRBasics(s);v.frames++;if(v.pet)v.pet.visible=false;
 ef639Layout(v,f);const data=ef639SpatialData(s);
 const xrSession=renderer.xr.getSession?.(),left=Array.from(xrSession?.inputSources||[]).find(i=>i.handedness==='left'&&i.gamepad&&i.targetRayMode==='tracked-pointer')||null;
 const menuIndex=ef639MenuButtonIndex(left);v.menuButtonAvailable=menuIndex>=0;
 const menuPressed=menuIndex>=0&&(!!left.gamepad.buttons[menuIndex].pressed||Number(left.gamepad.buttons[menuIndex].value||0)>.5);
 const xPressed=!!left?.gamepad?.buttons?.[4]?.pressed||Number(left?.gamepad?.buttons?.[4]?.value||0)>.5;
 const action=ef639LeftHoldActions(v.menuHold,left,xPressed,menuPressed,performance.now(),xrSession?.visibilityState==='visible');
 if(action==='menu-hold'||action==='x-hold')ef639ToggleCombined(v,action);else if(action==='x-tap'){if(v.open.size)ef639CloseAll(v);else ef639SetOpen(v,'inventory',true);}
 const hintKey=data.name+'|'+data.mode+'|'+(v.skill.active||'')+'|'+v.menuButtonAvailable;if(hintKey!==v.lastHint){ef639DrawStatus(v,data);v.lastHint=hintKey;}
 const catalogKey=JSON.stringify(data.skills);if(v.skill.catalogKey!==catalogKey){v.skill.catalogKey=catalogKey;v.skill.bindings=ef639SanitizeBindings(v.skill.savedBindings,data.skills);if(!data.skills.some(k=>k.id===v.skill.active)){v.skill.active=null;v.skill.activeDirection=null;}v.dirty=true;}
 const key=JSON.stringify(data);if(key!==v.lastKey){v.dirty=true;v.lastKey=key;}
 let hover=null;
 for(const record of se181XR.controllers){
  const cont=record.controller;if(!v.controllerParents.has(record)){v.controllerParents.set(record,cont.parent||scene);s.xrRig.add(cont);}
  const input=ef639XRInputSource(record),gamepad=input?.gamepad,hand=input?.handedness;ef639UpdateControllerVisual(v,record,input,performance.now());
  const pressed=i=>!!gamepad?.buttons?.[i]?.pressed||Number(gamepad?.buttons?.[i]?.value||0)>.5;
  if(hand==='right'){
   const axes=gamepad?.axes||[],x=Number(axes.length>=4?axes[2]:axes[0]),y=Number(axes.length>=4?axes[3]:axes[1]);
   if(ef639SkillSelect(v.skill,x,y,data.skills,v.open.size>0)){v.dirty=true;v.skill.notice='Selected '+data.skills.find(k=>k.id===v.skill.active).label;}
  }
  const a=pressed(4),b=pressed(5),prior=v.inputs.get(record)||{a:false,b:false};
  if(a!==prior.a||b!==prior.b)v.lastInputEdge={frame:v.frames,hand,a,b,prior};
  if(a&&!prior.a){
   if(hand==='right'){const keys=EF639_QUADRANTS.map(q=>q.id),next=keys[(keys.indexOf(v.focused)+1)%keys.length];if(!v.open.has(next))ef639SetOpen(v,next,true);else v.focused=next;}
  }
  if(b&&!prior.b){if(hand==='right'&&v.focused)ef639SetOpen(v,v.focused,false);else if(hand==='left'){s.xrRestPose=null;v.lastAction='recentered';}}
  v.inputs.set(record,{a,b});if(record.se192?.beam)record.se192.beam.visible=false;if(record.se192?.dot)record.se192.dot.visible=false;
  if(record.ray){const hit=ef639SpatialHit(v,record);record.ray.visible=!!input&&v.open.size>0;record.ray.scale.z=hit?.distance||6;record.ray.material.color.setHex(hit?.id?0xf9d486:record.index===0?0x65f1bc:0xffd97e);if(hit?.id)hover=hit.id;}
 }
 if(v.hover!==hover){v.hover=hover;v.dirty=true;}
 ef639Layout(v,f);if(v.dirty){for(const q of v.quadrants){if(v.open.has(q.id))ef639DrawQuadrant(q,data,v.hover,q.compact,v.skill);else ef639DrawBubble(q,data,v.hover==='open-'+q.id);}v.dirty=false;}
 return true;
}
// Lanternreach has its own native Play controls. The legacy Sheep Tag frame-gap
// recovery suppresses X while held and can re-show its ray; do not run that path
// for this game. Still honor actual WebXR visibility and neutralize held menu
// controls across genuine system overlays.
function ef639RenderOwnedFrame(s){
 const session=renderer.xr.getSession?.();
 if(!ef639LanternreachXR(s))return false;
 se192PanelsVisible(false);
 if(session?.visibilityState==='visible')return ef639XRFrame(s);
 const v=s.ef639Spatial;if(v){ef639LeftHoldActions(v.menuHold,null,false,false,performance.now(),false);for(const o of v.controllerVisuals.values())o.root.visible=false;}
 for(const r of se181XR.controllers){if(r.ray)r.ray.visible=false;if(r.se192?.beam)r.se192.beam.visible=false;if(r.se192?.dot)r.se192.dot.visible=false;}
 return true;
}
function ef639ReleaseSpatial(s){
 const v=s?.ef639Spatial;if(!v)return;
 for(const [record,parent] of v.controllerParents){if(record.controller?.parent===s.xrRig)(parent||scene).add(record.controller);if(record.ray){record.ray.visible=true;record.ray.scale.z=10;record.ray.material.color.setHex(record.index===0?6682876:16766843);}}
 for(const record of Array.from(v.controllerVisuals.keys()))ef639ReleaseControllerVisual(v,record);if(v.pet)v.pet.visible=v.petPriorVisible;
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
  if(v.open.has(q.id)){const sz=ef639PanelSize(q),cl=sz.close;targets['close-'+q.id]=target(mesh,cl.x+cl.w/2,cl.y+cl.h/2,sz.w,sz.h);if(q.id==='inventory')targets.exit=target(mesh,sz.exit.x+sz.exit.w/2,sz.exit.y+sz.exit.h/2,sz.w,sz.h);else for(const d of EF639_SKILL_DIRECTIONS)targets['skill-dir-'+d.id]=target(mesh,d.cx,d.cy,sz.w,sz.h);}
  else targets['open-'+q.id]=target(mesh,240,60,480,120);
  const gw=mesh.geometry.parameters.width/2,gh=mesh.geometry.parameters.height/2;const rects=cameras.map(c=>{const points=[[-gw,-gh],[-gw,gh],[gw,-gh],[gw,gh]].map(([x,y])=>new THREE.Vector3(x,y,0).applyMatrix4(mesh.matrixWorld).project(c));return {left:Math.min(...points.map(p=>p.x)),right:Math.max(...points.map(p=>p.x)),bottom:Math.min(...points.map(p=>p.y)),top:Math.max(...points.map(p=>p.y))};});
  panels[q.id]={open:v.open.has(q.id),compact:!!q.compact,side:q.side,row:q.row,rects,...(q.id==='inventory'?{sections:{equipment:{x:26,y:128,w:850,h:410,slots:EF639_PAPER_DOLL.length,paperDoll:EF639_PAPER_DOLL},inventory:{x:26,y:550,w:850,h:563,cols:10,rows:6},stats:{x:891,y:128,w:523,h:985}}}:{})};
 }
 const hintMesh=v.hint.mesh;hintMesh.updateWorldMatrix(true,false);const hw=hintMesh.geometry.parameters.width/2,hh=hintMesh.geometry.parameters.height/2;const hintRects=cameras.map(c=>{const pp=[[-hw,-hh],[-hw,hh],[hw,-hh],[hw,hh]].map(([x,y])=>new THREE.Vector3(x,y,0).applyMatrix4(hintMesh.matrixWorld).project(c));return {left:Math.min(...pp.map(p=>p.x)),right:Math.max(...pp.map(p=>p.x)),bottom:Math.min(...pp.map(p=>p.y)),top:Math.max(...pp.map(p=>p.y))};});
 return {active:true,controllerVisuals:[...v.controllerVisuals.values()].map(o=>({side:o.side,ready:o.ready,tracked:o.tracked,error:o.error,hash:o.hash,parts:o.partCount,gripAttached:o.root.parent===o.grip&&o.grip.parent===s.xrRig,posePositionError:o.posePositionError,poseAngleError:o.poseAngleError,rayVisible:!!o.record.ray?.visible,markers:Object.fromEntries(Object.entries(o.markers).map(([k,m])=>[k,{visible:m.root.visible,fraction:m.fraction}]))})),menuShortcut:{available:v.menuButtonAvailable,holdMs:EF639_MENU_HOLD_MS,combinedActions:v.menuCombinedActions},hintRects,menuOpen:v.open.size>0,skill:{presentation:'orbs-readable',orbs:EF639_SKILL_DIRECTIONS.map(d=>({id:d.id,cx:d.cx,cy:d.cy,r:d.r})),active:v.skill.active,bindings:{...v.skill.bindings},assignDirection:v.skill.assignDirection,stickSector:v.skill.stickSector,available:ef639SkillCatalog(s).length},layout:"equipment-above-bag-stats-right",open:[...v.open],focused:v.focused,hover:v.hover,lastAction:v.lastAction,clicks:v.clicks,frames:v.frames,fit:{distance:f.eye.distanceTo(f.focus),hero:f.p.toArray(),eyes},panels,hintVisible:v.hint.mesh.visible,controllerCount:v.controllerParents.size,lastInputEdge:v.lastInputEdge||null,inputs:[...v.controllerParents].map(([r])=>{const i=ef639XRInputSource(r),g=i?.gamepad;return {hand:i?.handedness||null,sampled:v.inputs.get(r)||null,buttons:Array.from(g?.buttons||[],b=>({pressed:!!b?.pressed,value:Number(b?.value||0)})),axes:Array.from(g?.axes||[])};}),targets};
}});
