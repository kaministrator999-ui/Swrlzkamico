from pathlib import Path
import sys, hashlib, json
SRC=Path(sys.argv[1]); OUT=Path(sys.argv[2]); raw=SRC.read_text()
CSS=r'''
<style id="seWyvelNamingPresentation">
/* §wyvel — presentation only. Existing wheel and studio handlers/IDs remain unchanged. */
html :is(#seModelWheelCrown,#seGlobalWheelCrown)>#swWheelyLaunch{
  padding-bottom:10px!important; position:absolute!important;
}
html :is(#seModelWheelCrown,#seGlobalWheelCrown)>#swWheelyLaunch::after{
  content:'§wyvel';position:absolute;left:0;right:0;bottom:5px;text-align:center;
  color:#c9f7ff;font:700 clamp(8px,1.5vw,10px)/1 system-ui,sans-serif;
  letter-spacing:0;pointer-events:none;text-shadow:0 1px 3px #0b1020;
}
html :is(#seStudioToolLaunch,body>#seModelWheelLaunch[data-se566-context]){
  font-size:26px!important;padding-bottom:10px!important;
}
html :is(#seStudioToolLaunch,body>#seModelWheelLaunch[data-se566-context])::after{
  content:'TOOLS';position:absolute;left:0;right:0;bottom:6px;text-align:center;
  color:#c9f7ff;font:700 8px/1 system-ui,sans-serif;
  letter-spacing:.035em;pointer-events:none;text-shadow:0 1px 3px #0b1020;
}
/* Reserve the actual wrapped viewport rail; a user-dragged position always wins. */
@media(max-width:699px),(pointer:coarse){
  html body>#seModelWheelLaunch[data-se566-context]:not([data-se565-positioned]),
  html:has(#modelAtelierPanel:not([hidden])) #seStudioToolLaunch:not([data-se565-positioned]){
    bottom:max(calc(84px + env(safe-area-inset-bottom,0px)),var(--se-wyvel-dock-bottom,84px))!important;
  }
}
#swWheely .se-wyvel-caption{
  position:absolute;top:calc(env(safe-area-inset-top,0px) + 31px);left:50%;
  transform:translateX(-50%);z-index:4;text-align:center;max-width:calc(100vw - 22px);
  pointer-events:none;color:#e9defa;white-space:normal;
}
#swWheely .se-wyvel-caption strong{
  display:block;color:#f2e9ff;font:700 22px/1.15 system-ui,sans-serif;letter-spacing:.01em;
  text-shadow:0 0 13px #9871dc70;
}
#swWheely .se-wyvel-caption small{
  display:block;margin-top:4px;color:#c2dfe9;font:500 12px/1.35 system-ui,sans-serif;
}
#swWheely:has(.sw-wheel-search:not([hidden])) .se-wyvel-caption{display:none}
@media(max-height:440px) and (orientation:landscape){
  #swWheely .se-wyvel-caption{left:calc(env(safe-area-inset-left,0px) + 12px);top:8px;transform:none;text-align:left;max-width:130px}
  #swWheely .se-wyvel-caption strong{font-size:17px}
  #swWheely .se-wyvel-caption small{display:none}
}
</style>
'''
JS=r'''
<script id="seWyvelNamingAdapter">
(function(){
  'use strict';
  const sync=()=>{
    const launch=document.getElementById('swWheelyLaunch'),wheel=document.getElementById('swWheely');
    if(!launch||!wheel)return false;
    launch.title='§wyvel · Global navigation';
    launch.setAttribute('aria-description','§wyvel workspace navigation');
    wheel.setAttribute('aria-label','§wyvel editor navigation');
    const close=wheel.querySelector('.sw-wheel-core');
    if(close){close.title='Close §wyvel';close.setAttribute('aria-label','Close §wyvel')}
    if(!wheel.querySelector('.se-wyvel-caption')){
      const heading=document.createElement('div');heading.className='se-wyvel-caption';
      heading.setAttribute('aria-hidden','true');
      const label=document.createElement('strong');label.textContent='§wyvel';
      const hint=document.createElement('small');hint.textContent='Workspace navigation · drag the ring or select a studio';
      heading.append(label,hint);wheel.prepend(heading);
    }
    const local=document.getElementById('seStudioToolLaunch');
    if(local)local.title='Active studio tools';
    return true;
  };
  if(sync())return;
  const observer=new MutationObserver(()=>{if(sync())observer.disconnect()});
  observer.observe(document.body,{childList:true,subtree:true});
  setTimeout(()=>observer.disconnect(),60000);
})();
</script>
'''
assert raw.count('</head>')==1
assert raw.rfind('</body>')>0
for old,new in [('Open Modeling §wheelie','Open Modeling §wyvel tools'),('Close Modeling §wheelie','Close Modeling §wyvel tools'),("'Modeling §wheelie'","'Modeling §wyvel tools'")]:
 assert raw.count(old)==1,(old,raw.count(old))
 raw=raw.replace(old,new,1)
dock_anchor="p.style.setProperty('--se-wheel-dock-reserve',(height+12)+'px')"
assert raw.count(dock_anchor)==1
raw=raw.replace(dock_anchor,dock_anchor+";if(height>0){const top=dock.getBoundingClientRect().top;doc.documentElement.style.setProperty('--se-wyvel-dock-bottom',Math.ceil(innerHeight-top+8)+'px')}",1)
raw=raw.replace('</head>',CSS+'</head>',1)
idx=raw.rfind('</body>');raw=raw[:idx]+JS+raw[idx:]
OUT.write_text(raw)
print(json.dumps({"source_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),"candidate_sha256": hashlib.sha256(OUT.read_bytes()).hexdigest(),"source_bytes":len(SRC.read_bytes()),"candidate_bytes":len(OUT.read_bytes())},indent=2))
