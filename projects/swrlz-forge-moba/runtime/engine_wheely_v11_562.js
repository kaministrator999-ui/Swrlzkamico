/* SE567: global launcher is crown-owned; only active-studio tools may float. */
if(location.origin==="https://swrlz-engine.duckdns.org"){
  const boot=()=>{
    if(document.getElementById("swWheelyLaunch"))return true;
    const studios=window.SWYRL_ENGINE_STUDIOS;
    if(!studios?.change||!document.body)return false;
    const q=s=>document.querySelector(s);
    const entries=[
      {id:"game",title:"Game Engine",preview:"Main world builder · scenes, actors, play and simulate",detail:"World Builder"},
      {id:"modeler",title:"Modeling",preview:"Meshes, sculpt, topology and Model Forge",detail:"Studio"},
      {id:"rig",title:"Rigging",preview:"Skeleton, bones and skin weights",detail:"Studio"},
      {id:"animate",title:"Animation",preview:"Poses, keyframes and animation clips",detail:"Studio"},
      {id:"particles",title:"Particle Studio",preview:"Emitters and visual effects",detail:"Studio"},
      {id:"materials",title:"Materials & Textures",preview:"Paint, materials and textures",detail:"Studio"}
    ];
    const active=()=>{const w=studios.active(),m=window.SWYRL_ENGINE_MINI_STUDIOS_496?.mode?.();return w==="modeler"&&["rig","animate"].includes(m)?m:w};
    const label=()=>entries.find(e=>e.id===active())?.title||"§E Engine";
    const make=(tag,cls,parent)=>{const e=document.createElement(tag);e.className=cls;if(parent)parent.append(e);return e};
    const button=(parent,cls,title,fn)=>{const b=make("button",cls,parent);b.type="button";b.textContent=title;b.addEventListener("click",fn);return b};
    const visible=e=>!!(e?.isConnected&&e.getClientRects().length&&getComputedStyle(e).visibility!=="hidden");
    const chat=()=>{const b=q("#seChatToggle");if(b&&b.getAttribute("aria-expanded")!=="true")b.click()};
    const projects=()=>{const b=q("#projectBtn");if(b&&!b.disabled)b.click()};
    const closeChat=()=>{const b=q("#seChatToggle");if(b?.getAttribute("aria-expanded")==="true")b.click()};
    const actions={
      game:[["Add objects","#drawerBtn","＋"],["Move","#moveBtn","✥"],["Rotate","#rotateBtn","↻"],["Scale","#scaleBtn","◇"],["Undo","#undoBtn","↶"],["Redo","#redoBtn","↷"],["Simulate","#simulateBtn","◉"],["Play","#playBtn","▶"]],
      rig:[["Create rig","#se496CreateRig","＋"],["Add child bone","#se496AddBone","⌬"],["Show skeleton","#modelAtelierRigShowBones","◎"],["Open pose","#modelAtelierRigOpen","✋"],["Fist pose","#modelAtelierRigFist","✊"],["Undo pose","#modelAtelierRigUndo","↶"]],
      animate:[["Save key","#modelAtelierRigKey","＋"],["Delete key","#modelAtelierRigDeleteKey","−"],["Play clip","#modelAtelierRigPlay","▶"],["Stop clip","#modelAtelierRigStop","■"],["Loop","#modelAtelierRigLoop","↻"],["Undo pose","#modelAtelierRigUndo","↶"]],
      particles:[["Create emitter","#se223Create","＋"],["Duplicate emitter","#se223Duplicate","▣"],["Preview all","#se223Preview","▶"],["Burst now","#se223Burst","✦"],["Import VFX JSON","#se223Import","⇧"],["Export VFX JSON","#se223Export","⇩"]],
      materials:[["Create material","#se225MCreate","＋"],["Duplicate material","#se225MDuplicate","▣"],["Apply material","#se225MAssign","✓"],["Restore original","#se225MUnassign","↶"],["Import library","#se225MImportLibrary","⇧"],["Export library","#se225MExportLibrary","⇩"]]
    };
    const local=button(document.body,"se566-context-launch","§",()=>openContext());local.id="seStudioToolLaunch";local.hidden=true;local.setAttribute("aria-label","Open active studio tools");local.setAttribute("aria-controls","seStudioToolWheel");local.setAttribute("aria-expanded","false");
    const context=make("div","se566-context-overlay",document.body);context.id="seStudioToolWheel";context.hidden=true;context.inert=true;context.setAttribute("role","dialog");context.setAttribute("aria-modal","true");context.setAttribute("aria-label","Active studio tools");
    const ring=make("div","se566-context-ring",context),title=make("div","se566-context-title",ring),cards=make("div","se566-context-cards",ring);
    const hub=button(ring,"se566-context-hub","§",()=>closeContext(true));hub.setAttribute("aria-label","Close active studio tools");
    let contextMode=null;
    const available=b=>!!(b&&!b.disabled&&b.getAttribute("aria-disabled")!=="true"&&!b.closest("[inert]"));
    function closeContext(focus=false){context.hidden=true;context.inert=true;local.setAttribute("aria-expanded","false");contextMode=null;if(focus&&visible(local))local.focus({preventScroll:true})}
    function openContext(){
      const mode=active(),list=actions[mode];if(!list||local.hidden)return;
      closeChat();window.SWYRL_ENGINE_WHEELY_562?.close?.(false);contextMode=mode;title.textContent=label()+" · Tools";cards.replaceChildren();
      list.forEach(([name,selector,icon],i)=>{
        const b=button(cards,"se566-context-tool","",()=>{const target=q(selector);if(!available(target))return;closeContext();target.click()});
        b.dataset.action=selector;b.setAttribute("aria-label",name);b.title=name;b.disabled=!available(q(selector));
        make("span","se566-context-icon",b).textContent=icon;make("span","se566-context-label",b).textContent=name;
        const a=i*2*Math.PI/list.length-Math.PI/2;b.style.setProperty("--se566-x",Math.cos(a)*36+"%");b.style.setProperty("--se566-y",Math.sin(a)*36+"%");
      });
      context.hidden=false;context.inert=false;local.setAttribute("aria-expanded","true");hub.focus({preventScroll:true});
    }
    context.addEventListener("click",e=>{e.stopPropagation();if(e.target===context)closeContext(true)});
    context.addEventListener("pointerdown",e=>e.stopPropagation());
    context.addEventListener("keydown",e=>{if(e.key==="Escape"){e.preventDefault();e.stopPropagation();closeContext(true)}if(e.key==="Tab"){const b=[...context.querySelectorAll("button:not(:disabled)")];if(e.shiftKey&&document.activeElement===b[0]){e.preventDefault();b.at(-1)?.focus()}else if(!e.shiftKey&&document.activeElement===b.at(-1)){e.preventDefault();b[0]?.focus()}}});
    async function select(id){
      if(!entries.some(e=>e.id===id))return;
      closeContext();window.SWYRL_ENGINE_MODEL_WHEELIE?.close?.(false);
      if(["modeler","rig","animate"].includes(id)){
        if(studios.active()!=="modeler")studios.change("modeler");
        const mode=id==="modeler"?"model":id;
        for(let i=0;i<40;i++){if(studios.active()==="modeler"&&window.SWYRL_ENGINE_MINI_STUDIOS_496?.set?.(mode))return;await new Promise(r=>setTimeout(r,100))}
      }else studios.change(id);
    }
    const wheel=installWheely({engine:true,theme:false,historyNode:document.body,threads:()=>entries,active,select,newChat:chat,settings:projects,profile:()=>document.dispatchEvent(new Event("swrlz:open-account")),closeOther:()=>{closeChat();closeContext();window.SWYRL_ENGINE_MODEL_WHEELIE?.close?.(false)}});
    const launch=q("#swWheelyLaunch");launch.setAttribute("aria-label","Open global engine navigation");
    // Never inherit obsolete floating state from earlier launcher implementations.
    delete launch.dataset.se565Positioned;delete launch.dataset.se565Dragging;launch.style.removeProperty("--se565-x");launch.style.removeProperty("--se565-y");
    const crown=make("div","se566-global-crown",document.body);crown.id="seGlobalWheelCrown";crown.hidden=true;
    const art=document.createElementNS("http://www.w3.org/2000/svg","svg");art.setAttribute("viewBox","0 0 400 72");art.setAttribute("preserveAspectRatio","none");art.setAttribute("aria-hidden","true");
    art.innerHTML='<defs><linearGradient id="seGlobalCrownLight"><stop stop-color="#72dfff" stop-opacity=".15"/><stop offset=".5" stop-color="#f3d2ff"/><stop offset="1" stop-color="#76ebff" stop-opacity=".15"/></linearGradient></defs><g fill="none" stroke-linecap="round"><path d="M4 14 Q52 8 112 8 C170 8 165 51 200 51 C235 51 230 8 288 8 Q350 8 396 14" stroke="url(#seGlobalCrownLight)" stroke-width="2"/><path d="M23 4 C108 21 140 -8 170 22 Q200 72 230 22 C260 -8 292 21 377 4" stroke="#a68be4" stroke-width=".8"/><path d="M153 30 A47 35 0 0 0 247 30 M144 32 A56 42 0 0 0 256 32" stroke="#ba91f5" stroke-dasharray="2 5" opacity=".6"/><circle cx="200" cy="63" r="1.8" fill="#a9efff"/></g>';crown.append(art);
    make("span","se566-global-brand",crown).textContent="◈ §E";const current=make("span","se566-global-current",crown);
    function sync(){
      const mode=active(),modelCrown=q("#seModelWheelCrown"),gated=visible(q("#se476StartupGate"));
      if(contextMode!==null&&contextMode!==mode)closeContext();
      if(mode==="modeler"&&visible(modelCrown)){if(launch.parentElement!==modelCrown)modelCrown.append(launch);if(!crown.hidden)crown.hidden=true}
      else{
        const host=mode==="game"?q("#se320GameHeader"):mode==="particles"?q("#se249Root .se249-commandbar"):mode==="materials"?q("#se225Shell .se225-workspace-header"):q("#modelAtelierPanel .atelier-head");
        const parent=visible(host)?host:document.body;
        if(crown.parentElement!==parent)parent.prepend(crown);
        crown.toggleAttribute("data-se566-floating",parent===document.body);
        if(launch.parentElement!==crown)crown.append(launch);
        if(crown.hidden!==gated)crown.hidden=gated;if(current.textContent!==label())current.textContent=label();
      }
      const hideLocal=gated||mode==="modeler";
      if(local.hidden!==hideLocal)local.hidden=hideLocal;
      window.SWYRL_ENGINE_LAUNCHER_INPUT_564?.restore?.();
    }
    window.SWYRL_ENGINE_WHEELY_562=Object.freeze({open:wheel.open,close:wheel.close,inspect:()=>({mounted:true,workspace:studios.active(),studio:active(),navigation:entries.map(e=>e.id),contextOpen:!context.hidden})});
    sync();setInterval(sync,150);return true;
  };
  let attempts=0;const timer=setInterval(()=>{if(boot()||++attempts>=600)clearInterval(timer)},100);
}
