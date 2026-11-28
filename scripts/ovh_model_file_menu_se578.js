/* SE578_NATIVE_FILE_MENU: expose existing native file picker, fit dropdown to viewport. */
(()=>{
 const selector='#modelAtelierPanel #seAtelierExportMenu';
 let active=null,queued=false;
 const fit=()=>{
  const menu=document.querySelector(selector),box=menu?.querySelector('.se-export-options');
  if(!menu?.open||!box)return;
  const anchor=menu.getBoundingClientRect(),v=window.visualViewport;
  const left=v?.offsetLeft||0,top=v?.offsetTop||0,right=left+(v?.width||innerWidth),bottom=top+(v?.height||innerHeight);
  const margin=8,width=Math.max(0,Math.min(260,right-left-2*margin));
  const x=Math.max(left+margin,Math.min(anchor.left,right-margin-width));
  const roomBelow=bottom-anchor.bottom-margin-5,roomAbove=anchor.top-top-margin-5;
  const above=roomBelow<160&&roomAbove>roomBelow;
  const height=Math.max(0,Math.min(420,above?roomAbove:roomBelow));
  for(const [k,val] of Object.entries({position:'absolute',left:(x-anchor.left)+'px',right:'auto',width:width+'px','min-width':'0','max-width':width+'px','box-sizing':'border-box','max-height':height+'px','overflow-y':'auto','overscroll-behavior':'contain',top:above?'auto':'calc(100% + 5px)',bottom:above?'calc(100% + 5px)':'auto'})){
    if(box.style.getPropertyValue(k)!==val||box.style.getPropertyPriority(k)!=='important')box.style.setProperty(k,val,'important');
  }
 };
 const install=()=>{
  const menu=document.querySelector(selector),box=menu?.querySelector('.se-export-options'),input=document.getElementById('modelAtelierImportFile');
  if(!menu||!box||!input)return;
  if(active!==menu){active=menu;menu.addEventListener('toggle',fit)}
  let button=box.querySelector('#se578ImportModel');
  if(!button){
    button=document.createElement('button');button.type='button';button.id='se578ImportModel';
    button.textContent='Import Model JSON';button.title='Open an editable .model.json or .swyrl.json model file';
    button.addEventListener('click',()=>{
      const picker=document.getElementById('modelAtelierImportFile');
      if(!picker||picker.disabled)return;
      picker.value='';picker.click();menu.open=false;
    });
    box.prepend(button);
  }
  fit();
 };
 const schedule=()=>{if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;install()})}};
 new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true});
 window.addEventListener('resize',schedule,{passive:true});
 window.visualViewport?.addEventListener('resize',schedule,{passive:true});
 window.visualViewport?.addEventListener('scroll',schedule,{passive:true});
 install();
})();
