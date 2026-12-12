/* SE562: §E uses the shared §wheely navigator and native studio controller. */
if(location.origin==="https://swrlz-engine.duckdns.org"){
  const boot=()=>{
    if(document.getElementById("swWheelyLaunch"))return true;
    const studios=window.SWYRL_ENGINE_STUDIOS;
    if(!studios?.change||!document.body)return false;
    const entries=[
      {id:"game",title:"Game Engine",preview:"Scene, actors, play and simulate",detail:"Workspace"},
      {id:"modeler",title:"Modeling",preview:"Meshes, sculpt, rig and animate",detail:"Workspace"},
      {id:"particles",title:"Particle Studio",preview:"Emitters and visual effects",detail:"Workspace"},
      {id:"materials",title:"Materials & Textures",preview:"Paint, materials and textures",detail:"Workspace"}
    ];
    const chat=()=>{
      const b=document.getElementById("seChatToggle");
      if(b&&b.getAttribute("aria-expanded")!=="true")b.click();
    };
    const projects=()=>{
      const b=document.getElementById("se320ModelProjects");
      (b?.getClientRects().length?b:document.getElementById("projectBtn"))?.click();
    };
    const wheel=installWheely({
      engine:true,theme:false,historyNode:document.body,
      threads:()=>entries,active:()=>studios.active(),
      select:id=>{if(entries.some(e=>e.id===id))studios.change(id);},
      newChat:chat,settings:projects,profile:()=>window.SWYRL_E_TOOL_SEARCH_543?.open?.(),
      closeOther:()=>{const b=document.getElementById("seChatToggle");if(b?.getAttribute("aria-expanded")==="true")b.click();}
    });
    window.SWYRL_ENGINE_WHEELY_562=Object.freeze({open:wheel.open,close:wheel.close,inspect:()=>({mounted:true,workspace:studios.active()})});
    return true;
  };
  let attempts=0;
  const timer=setInterval(()=>{if(boot()||++attempts>=600)clearInterval(timer);},100);
}
