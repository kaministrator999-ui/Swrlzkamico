    /* SE-STUDIO-SHELL-R02: respect native rig setup and collapse only redundant editor chrome. */
    const rigRequired=new Set(["#se496AddBone","#modelAtelierRigShowBones","#sePoseLabOpen","#modelAtelierRigOpen","#modelAtelierRigFist","#modelAtelierRigUndo","#sePoseLab [data-pl=save]","#sePoseLab [data-pl=neutral]","#sePoseLab [data-pl=mirror]","#sePoseLab [data-pl=undo]","#modelAtelierRigDeleteKey","#modelAtelierRigKey","#modelAtelierRigPlay","#modelAtelierRigStop","#modelAtelierRigLoop"]);
    function needsArmature(){const setup=q("#se496RigSetup");return ["rig","pose","animate"].includes(active())&&!!setup&&!setup.hidden}
    function toolBlockedReason(selector){return needsArmature()&&rigRequired.has(selector)?"Create or load a rig first":""}
    const available=(b,selector)=>!!(b&&!b.disabled&&b.getAttribute("aria-disabled")!=="true"&&!b.closest("[inert]")&&!toolBlockedReason(selector)&&(!["#se496CreateRig","#se496GoRig"].includes(selector)||!b.hidden));
    function markEmptyTopbar(mode,gated){
      const app=q(".app[data-se351-game-actions]"),bar=app?.querySelector(":scope > .topbar");if(!bar)return;
      if(mode!=="game"||gated||app.classList.contains("runtime-play")||document.body.classList.contains("ef628-game-session")||window.SWYRL_ENGINE_XR?.read?.()?.active){delete app.dataset.seStudioTopbarEmpty;return}
      // Compute the control's own and nested wrapper visibility, not its bounding
      // box: the bar may already be collapsed. Any newly visible native control
      // reopens this row, including disabled controls and alternate device UIs.
      const usable=[...bar.querySelectorAll("button,select,textarea,input:not([type=file]),summary,a[href],[role=button]")].some(el=>{
        for(let node=el;node&&node!==bar;node=node.parentElement){const c=getComputedStyle(node);if(node.hidden||node.inert||node.getAttribute("aria-hidden")==="true"||c.display==="none"||c.visibility==="hidden")return false}return true
      });
      if(usable)delete app.dataset.seStudioTopbarEmpty;else if(app.dataset.seStudioTopbarEmpty!=="true")app.dataset.seStudioTopbarEmpty="true";
    }