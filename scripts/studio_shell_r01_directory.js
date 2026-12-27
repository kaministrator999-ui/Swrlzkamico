  /* SE-STUDIO-SHELL-R01: native §wyvel Studio Directory + optional original Orbit. */
  const studioDirectory=adapter.engine?make("section","se-studio-directory",overlay):null;
  let studioView="orbit",studioSearch=null,directoryClose=null,directoryCards=null,directoryStatus=null,orbitToggle=null;
  const studioPref="swyrl.engine.wyvel.view.r01";
  function readStudioView(){try{return localStorage.getItem(studioPref)==="orbit"?"orbit":"directory"}catch(_){return "directory"}}
  function chooseStudioView(view,persist=true,focus=true){
    if(!studioDirectory||!["directory","orbit"].includes(view))return;
    studioView=view;overlay.dataset.seStudioView=view;
    const directory=view==="directory";
    studioDirectory.hidden=!directory;studioDirectory.inert=!directory;
    stage.hidden=directory;stage.inert=directory;
    if(directory)stage.setAttribute("aria-hidden","true");else stage.removeAttribute("aria-hidden");
    orbitToggle.hidden=directory;
    if(directory){searchBox.hidden=true;searchInput.value="";renderStudioDirectory()}
    else{layout();refresh(true);const current=list.findIndex(t=>String(t.id)===String(adapter.active()));if(current>=0)phase=current;paint()}
    if(persist)try{localStorage.setItem(studioPref,view)}catch(_){}
    if(focus)(directory?directoryClose:closeBtn).focus({preventScroll:true})
  }
  function renderStudioDirectory(){
    if(!studioDirectory)return;
    const active=String(adapter.active()),query=studioSearch.value.trim().toLowerCase(),source=adapter.threads();
    const current=source.find(t=>String(t.id)===active);
    const currentText=studioDirectory.querySelector("[data-studio-current]");
    currentText.textContent=current?"Current · "+current.title:"Choose a workspace";
    directoryCards.replaceChildren();
    const glyph={game:"▦",modeler:"◇",rig:"⌬",pose:"✧",animate:"▷",particles:"✦",materials:"◐"};
    const groups=[["Build",["game","modeler"]],["Bring to life",["rig","pose","animate"]],["Finish",["materials","particles"]]];
    let found=0;
    for(const [name,ids] of groups){
      const matches=ids.map(id=>source.find(t=>t.id===id)).filter(t=>t&&(!query||[t.title,t.preview,t.detail,t.id].join(" ").toLowerCase().includes(query)));
      if(!matches.length)continue;
      const section=make("section","se-studio-directory-group",directoryCards);
      const heading=make("h3","",section);heading.textContent=name;
      const row=make("div","se-studio-directory-grid",section);
      for(const t of matches){
        const card=btn(row,"se-studio-directory-card","Open "+t.title,"",()=>{close(false);Promise.resolve(adapter.select(t.id)).catch(e=>console.error("Studio navigation failed",e))});
        card.dataset.studioId=t.id;card.setAttribute("aria-current",String(t.id===active));
        const mark=make("span","se-studio-card-glyph",card);mark.setAttribute("aria-hidden","true");mark.textContent=glyph[t.id]||"◇";
        const words=make("span","se-studio-card-copy",card);
        const title=make("strong","",words);title.textContent=t.title;
        const desc=make("small","",words);desc.textContent=String(t.preview||"");
        const arrow=make("span","se-studio-card-arrow",card);arrow.setAttribute("aria-hidden","true");arrow.textContent=t.id===active?"✓":"→";
        found++;
      }
    }
    directoryStatus.textContent=found?found+" workspace"+(found===1?"":"s"):"No matching studios";
  }
  if(studioDirectory){
    studioDirectory.hidden=true;studioDirectory.inert=true;
    studioDirectory.setAttribute("aria-label","Studio directory");
    const head=make("header","se-studio-directory-head",studioDirectory);
    const identity=make("div","se-studio-directory-title",head);
    const kicker=make("small","",identity);kicker.textContent="§E / §wyvel";
    const title=make("h2","",identity);title.textContent="Studios";
    const cur=make("span","se-studio-active",identity);cur.dataset.studioCurrent="";
    const nav=make("div","se-studio-directory-controls",head);
    btn(nav,"se-studio-mode-btn","Switch to Orbit wheel","Orbit",()=>chooseStudioView("orbit"));
    directoryClose=btn(nav,"se-studio-close","Close §wyvel directory","×",()=>close());
    const search=make("label","se-studio-search-wrap",studioDirectory);
    make("span","",search).textContent="Find studio";
    studioSearch=make("input","se-studio-search",search);studioSearch.type="search";studioSearch.placeholder="Search modeling, worlds, animation…";
    studioSearch.addEventListener("input",renderStudioDirectory);
    directoryStatus=make("div","se-studio-directory-status",studioDirectory);directoryStatus.setAttribute("aria-live","polite");
    directoryCards=make("div","se-studio-directory-cards",studioDirectory);
    const utility=make("footer","se-studio-utilities",studioDirectory);
    btn(utility,"","Open Projects","▤  Projects",()=>{close(false);adapter.settings()});
    btn(utility,"","Open §C Chat","§  Chat",()=>{close(false);adapter.newChat()});
    btn(utility,"","Open Account","◎  Account",()=>{close(false);adapter.profile()});
    orbitToggle=btn(overlay,"se-studio-orbit-toggle","Switch to Studio directory","☷  Studio directory",()=>chooseStudioView("directory"));
    orbitToggle.hidden=true;
  }
