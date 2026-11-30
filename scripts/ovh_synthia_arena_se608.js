/* SE608_FRACTURED_REALITY: editable arena built entirely from native serialized actors. */
const SE608_ID="synthia-fractured-reality";
var se608Session;
function se608IsArena(){return currentProject?.template===SE608_ID&&se607IsProject()}
function se608BuildArena(){
 const folder="Fractured Reality/";
 const cyan="#42dce9",violet="#a375ff",gold="#d8b46b";
 const structure=(kind,name,pos,scale,color,ry=0)=>{
  const a=makeDenStructure(kind,pos,true,name,color);a.position.fromArray(pos);a.scale.fromArray(scale);a.rotation.y=ry;a.userData.folder=folder+"Architecture";a.userData.tags=["fractured-reality",kind];a.userData.spawnPos=a.position.toArray();return a;
 };
 // Solid continuous flat floor; illuminated insets sit above the foundation with deliberate depth clearance.
 structure("slab","Obsidian foundation",[0,-.3,0],[20,.3,20],violet);
 for(const sign of [-1,1]){
  structure("floorPlate","Long perimeter circuit "+sign,[sign*9.65,-.022,0],[.28,.22,19.5],cyan);
  structure("floorPlate","End perimeter circuit "+sign,[0,-.022,sign*9.65],[19.0,.22,.28],violet);
  structure("floorPlate","Guide circuit "+sign,[sign*1.6,-.022,0],[.13,.22,12],gold);
  for(const z of [-8,-3,3,8]){
   structure("pillar","Obsidian pylon "+sign+" / "+z,[sign*8.5,0,z],[.85,4.0,.85],violet);
   structure("floorPlate","Pylon cap "+sign+" / "+z,[sign*8.5,3.99,z],[1.4,.8,1.4],z<0?cyan:violet);
  }
 }
 const exit=makePortal([0,0,-8.0],violet,true,"Fracture Gate");exit.userData.folder=folder+"Objectives";exit.userData.tags=["fractured-reality","fracture-gate"];
 for(const [id,x,z,color] of [["alpha",-4,-3,cyan],["beta",4,-3,violet],["gamma",0,-5.5,gold]]){
  const relay=makeCrystal([x,0,z],color,true,"Energy Relay "+id.toUpperCase(),.8);
  relay.userData.folder=folder+"Objectives";relay.userData.tags=["fractured-reality","energy-relay","relay-"+id];
 }
 const sign=makeWorkspaceSign("Arena instructions","FRACTURED REALITY\nReach a relay and press trigger · activate all three",{accent:cyan,width:4.2,height:1.15,folder:folder+"Signs"},true);
 sign.position.set(-4.6,2.7,-7.6);sign.userData.spawnPos=sign.position.toArray();
}
function se608NewState(){return {project:currentProject,active:new Set(),held:new Set(),completed:false}}
function se608State(){if(!se608Session||se608Session.project!==currentProject)se608Session=se608NewState();return se608Session}
function se608Relays(){return actors.filter(a=>a.userData.tags?.includes("energy-relay"))}
function se608Reset(){
 if(se608Session){for(const a of se608Relays()){const gem=a.children[1];if(gem?.material?.emissive){gem.material.color.set(a.userData.visualColor);gem.material.emissive.set(a.userData.visualColor)}}}
 se608Session=null;
}
function se608Activate(position){
 if(!se608IsArena()||!position?.isVector3)return false;
 const s=se608State();let chosen=null,nearest=.60;
 for(const a of se608Relays()){
  const id=a.userData.id;if(s.active.has(id)||!a.visible)continue;
  const gem=a.children[1];if(!gem)continue;
  const d=gem.getWorldPosition(new THREE.Vector3()).distanceTo(position);if(d<nearest){chosen=a;nearest=d}
 }
 if(!chosen)return false;
 s.active.add(chosen.userData.id);
 const gem=chosen.children[1];gem.material.color.set("#e7ffed");gem.material.emissive.set("#72ffae");
 const n=se608Relays().length;s.completed=n>0&&s.active.size===n;
 toast(s.completed?"All three energy relays synchronized. Objective complete.":"Energy relay synchronized · "+s.active.size+" / "+n);
 return true;
}
function se608Input(inputs,sample,avatar){
 if(!se608IsArena()||avatar.inspect().mode!=="embodied")return;
 const s=se608State();
 for(const input of inputs){
  const side=input.handedness==="left"?"pos":input.handedness==="right"?"neg":null;if(!side)continue;
  const pressed=!!input.gamepad?.buttons?.[0]?.pressed,prior=s.held.has(side);
  if(pressed&&!prior){s.held.add(side);const target=sample.arms?.[side];if(target)se608Activate(new THREE.Vector3(...target.position))}
  else if(!pressed)s.held.delete(side);
 }
}
function se608InstallCard(){
 const list=document.getElementById("se236StarterGames")||document.querySelector("#se170-pane-starter .project-grid");
 const original=document.querySelector('button[data-project-template="synthia-vr-lab"]');
 if(!list||!original||list.querySelector('[data-project-template="'+SE608_ID+'"]'))return false;
 const button=original.cloneNode(false);button.type="button";button.dataset.projectTemplate=SE608_ID;button.removeAttribute("id");button.innerHTML='<span class="template-tag">Starter game · VR</span><strong>Synthia · Fractured Reality</strong><span>Obsidian arena, three energy relays and a fracture gate. Includes the native tracked avatar.</span>';button.onclick=()=>void se183OpenStarter(SE608_ID);list.append(button);se128StarterValues.add(SE608_ID);se128InstallStarterChoices();return true;
}
window.SWYRL_ENGINE_FRACTURED_REALITY=Object.freeze({inspect:()=>({active:se608IsArena(),relays:se608IsArena()?se608Relays().length:0,activated:se608Session?.active.size||0,completed:!!se608Session?.completed}),installCard:se608InstallCard});
/* SE608_FRACTURED_REALITY_END */