/* SE-STARTUP-TEMPLATES-R01 — presentational routes, native authority and templates preserved. */
(()=>{"use strict";
 const d=document,q=id=>d.getElementById(id),status=()=>window.SWYRL_ENGINE_STARTUP_476?.inspect?.();
 let intendedRoute=null,filterFrame=0,gateTimer=0,observedPane=null;
 const notify=(message)=>{const node=q("se476StartupStatus");if(node){node.textContent=message;node.dataset.error="true"}};
 function syncGate(){
   const gate=q("se476StartupGate"),st=status(),native=q("se476ContinueLocal");
   const enabled=!!(gate&&!gate.hidden&&st?.ready&&!st.finished&&!st.opening&&native&&!native.disabled);
   for(const id of ["seStartupBrowseStarters","seStartupBrowseSaved"]){const b=q(id);if(b)b.disabled=!enabled}
   if(gate?.hidden||st?.finished){clearInterval(gateTimer);gateTimer=0}
 }
 function chooseRoute(route){
   const st=status(),native=q("se476ContinueLocal"),gate=q("se476StartupGate");
   if(!st?.ready||st.finished||st.opening||!native||native.disabled||gate?.hidden)return;
   intendedRoute=route;
   // Reuse the exact existing continue action. Do not open a project, change
   // defaults, assert account status, or hide the gate ourselves.
   native.click();
   if(!status()?.finished&&!gate.hidden){intendedRoute=null;syncGate()}
 }
 function openLibraryAfterExplicitContinue(){
   const route=intendedRoute;intendedRoute=null;syncGate();if(!route)return;
   let retries=0;
   const attempt=()=>{
     const control=q("projectBtn"),hub=q("projectHub"),tab=q(route==="saved"?"se170-tab-mine":"se170-tab-starter");
     if(!status()?.finished||!control||!hub||!tab){if(++retries<40)setTimeout(attempt,100);return}
     control.click();if(!hub.classList.contains("show")){if(++retries<40)setTimeout(attempt,100);return}
     tab.click();
     if(route==="starters"){mountCatalog();q("seStartupTemplateSearch")?.focus({preventScroll:true})}
     else tab.focus({preventScroll:true});
   };
   requestAnimationFrame(attempt);
 }
 function grids(){const tabs=q("se236StarterGroups");if(!tabs)return [];
   return [...tabs.querySelectorAll('[role="tab"][aria-controls]')].map(tab=>({tab,panel:q(tab.getAttribute("aria-controls"))})).filter(x=>x.panel);
 }
 function candidate(child){return child.matches("button[data-project-template],.project-card,#ef628HubCard,#ef625HeroRoster")||!!child.querySelector("button[data-project-template],button.project-card,#ef628HubMenu,button[data-lanternreach-hero]")||!!child.querySelector("button")}
 function words(value){return String(value||"").trim().toLowerCase().split(/\s+/u).filter(Boolean)}
 function applyFilter(){
   filterFrame=0;const input=q("seStartupTemplateSearch"),out=q("seStartupTemplateStatus"),clear=q("seStartupClearSearch");if(!input||!out)return;
   const terms=words(input.value),groups=grids();let visible=0,total=0,activeLabel="";
   for(const {tab,panel} of groups){
     const active=tab.getAttribute("aria-selected")==="true"&&!panel.hidden;
     if(active)activeLabel=tab.textContent.trim();
     for(const child of panel.children){
       if(!candidate(child))continue;
       const card=child.matches("[data-project-template]")?child:child.querySelector("[data-project-template]");
       const hay=(child.textContent+" "+(card?.dataset?.projectTemplate||"").replace(/[-_]+/g," ")).toLowerCase();
       const match=terms.every(t=>hay.includes(t));
       if(match){if(child.hasAttribute("data-se-start-filtered"))child.removeAttribute("data-se-start-filtered")}
       else if(child.dataset.seStartFiltered!=="true")child.dataset.seStartFiltered="true";
       if(active&&!child.hidden){total++;if(match)visible++}
     }
   }
   clear.disabled=!input.value;
   const message=activeLabel?(visible===0&&terms.length?"No matching entries in "+activeLabel+". Clear search or choose another category.":visible+" of "+total+" entries · "+activeLabel+(terms.length?" · filtered":" · open any card to start")):"Choose a starter category.";
   if(out.textContent!==message)out.textContent=message;
 }
 function queueFilter(){if(!filterFrame)filterFrame=requestAnimationFrame(applyFilter)}
 function mountCatalog(){
   const pane=q("se170-pane-starter"),tabs=q("se236StarterGroups");if(!pane||!tabs)return false;
   if(!q("seStartupCatalogTools")){
     const section=d.createElement("div");section.id="seStartupCatalogTools";section.setAttribute("role","search");section.setAttribute("aria-label","Find a starter project");
     section.innerHTML='<label for="seStartupTemplateSearch">Find a starter project</label><input id="seStartupTemplateSearch" type="search" autocomplete="off" placeholder="Search this category…" maxlength="120" aria-describedby="seStartupTemplateStatus"><button type="button" id="seStartupClearSearch" disabled>Clear</button><p id="seStartupTemplateStatus" role="status" aria-live="polite"></p>';
     tabs.after(section);
     q("seStartupTemplateSearch").addEventListener("input",queueFilter);
     q("seStartupTemplateSearch").addEventListener("search",queueFilter);
     q("seStartupClearSearch").addEventListener("click",()=>{const input=q("seStartupTemplateSearch");input.value="";queueFilter();input.focus()});
     tabs.addEventListener("click",queueFilter);
     tabs.addEventListener("keydown",queueFilter);
   }
   if(observedPane!==pane){
     observedPane=pane;
     new MutationObserver(records=>{if(records.some(r=>!r.target.closest?.("#seStartupCatalogTools")))queueFilter()}).observe(pane,{childList:true,subtree:true,attributes:true,attributeFilter:["hidden","aria-selected"]});
   }
   queueFilter();return true;
 }
 function install(){
   q("seStartupBrowseStarters")?.addEventListener("click",()=>chooseRoute("starters"));
   q("seStartupBrowseSaved")?.addEventListener("click",()=>chooseRoute("saved"));
   window.addEventListener("swrlz:engine-startup-complete",openLibraryAfterExplicitContinue);
   syncGate();if(!status()?.finished)gateTimer=setInterval(syncGate,250);
   const hub=q("projectHub");if(!hub)return;
   if(!mountCatalog()){
     const observer=new MutationObserver(()=>{if(mountCatalog())observer.disconnect()});
     observer.observe(hub,{childList:true,subtree:true});
   }
   hub.addEventListener("click",e=>{if(e.target.closest?.("#se170-tab-starter")){mountCatalog();queueFilter()}});
 }
 if(d.readyState==="loading")d.addEventListener("DOMContentLoaded",install,{once:true});else queueMicrotask(install);
})();
