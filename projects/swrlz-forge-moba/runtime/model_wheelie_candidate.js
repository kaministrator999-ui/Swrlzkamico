/* §E Modeling §wheelie candidate — native tool adapter, dragon lineage scripts/wheely.js.
 * No mesh or scene mutation logic is duplicated. Production integration requires a reviewed runtime seal.
 */
(function(){
'use strict';
const doc=document, families=['Meshes','Transform','Sculpt','Lasso','Topology','Face','Appearance','Motion','References','Studio'];
const icons=['◇','✥','◒','⌁','⌬','△','✧','↻','▧','§'];
const make=(tag,cls,parent)=>{const el=doc.createElement(tag);el.className=cls;if(parent)parent.append(el);return el};
const btn=(parent,cls,label,fn)=>{const el=make('button',cls,parent);el.type='button';el.textContent=label;el.addEventListener('click',fn);return el};
const api=()=>window.SWYRL_ENGINE_PROGRESSIVE_TOOLS_474;
const panel=()=>doc.querySelector('#modelAtelierPanel');
const pending=()=>!!window.SWYRL_ENGINE_MODEL_WORKSHOP?.inspect?.()?.preview?.active;
const reduce=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let dockObserver=null,dockTarget=null;
let owner=null,launch=null,crown=null,crownStatus=null,overlay=null,stage=null,categoryRing=null,toolRing=null,info=null,hub=null,svg=null,geometry=null,frame=0,last=0,chosen='',page=0,open=false,observer=null,queued=false;
const css=`
#seModelWheel .se-wheel-primitive-art{width:22px;height:22px;justify-self:center;pointer-events:none}
#seModelWheelLaunch{touch-action:none;user-select:none}
html:has(#seModelWheel:not([hidden])) #swWheelyLaunch{visibility:hidden!important;pointer-events:none!important}


html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head{display:flex!important;flex-flow:row wrap!important;position:relative!important;justify-content:center!important;align-items:center!important;gap:5px!important;padding:6px 9px 9px!important;min-height:0!important;overflow:visible!important;background:transparent!important;border:0!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>:not(.se-wheel-crown):not(#se355UVEditorOpen){display:none!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head>.se-wheel-crown{position:relative!important;isolation:isolate;display:grid!important;grid-template-columns:minmax(0,1fr) 58px minmax(0,1fr);align-items:center;order:-10!important;flex:1 1 100%!important;width:100%;max-width:1100px;height:58px;box-sizing:border-box;margin:0 auto 5px;padding:0 16px;border:1px solid #c7a5ff;border-radius:34px;background:radial-gradient(ellipse at 50% 0%,#563b826b,transparent 55%),linear-gradient(145deg,#162741f5,#191b36f5 58%,#30204bf5);box-shadow:0 0 3px #e9c3ff,0 0 14px #ad79ff99,inset 0 0 15px #b589ff42;color:#f3e9ff;overflow:visible}
#seModelWheelCrown .se-wheel-crown-art{position:absolute;inset:0;width:100%;height:calc(100% + 12px);pointer-events:none;overflow:visible;z-index:-1}
#seModelWheelCrown .sw-crown-bloom{stroke:#a36aff;stroke-width:5;filter:blur(3px);opacity:.8}
#seModelWheelCrown .sw-crown-ribbon{stroke:url(#seWheelCrownLight);stroke-width:1.7;filter:drop-shadow(0 0 4px #bc8bff)}
#seModelWheelCrown .sw-crown-thread,#seModelWheelCrown .sw-crown-wing-light{stroke:#d7bbff;stroke-width:.9;opacity:.7}
#seModelWheelCrown .sw-crown-wing{stroke:#b990ff;stroke-width:3;opacity:.36;filter:blur(3px)}
#seModelWheelCrown .sw-crown-orbit{stroke:#ba91f5;stroke-width:.8;stroke-dasharray:2 5;opacity:.65}
#seModelWheelCrown .sw-crown-titleline{stroke:#9585c2;stroke-width:.8;opacity:.65}
#seModelWheelCrown .sw-crown-current{stroke:#97efff;stroke-width:1.6;filter:drop-shadow(0 0 3px #8deaff)}
#seModelWheelCrown #seModelWheelLaunch{grid-column:2;justify-self:center;align-self:start;width:48px!important;height:49px!important;min-width:48px!important;min-height:44px!important;margin:-2px 0 0!important;padding:0!important;border-radius:0 0 50% 50%!important;border:1px solid #d8b6ff!important;border-top:0!important;background:linear-gradient(155deg,#4a326b,#251b42)!important;color:#f1dcff!important;font:400 34px/1 system-ui,sans-serif!important;box-shadow:0 3px 12px #b477ffa8,inset 0 0 8px #bda0ef50!important}
#seModelWheelCrown .se-wheel-crown-name{grid-column:1;grid-row:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font:650 12px/1.2 system-ui,sans-serif;padding-right:4px}
#seModelWheelCrown .se-wheel-crown-status{display:none} 
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{position:absolute!important;z-index:3!important;display:block!important;top:15px!important;right:max(22px,calc((100% - 1100px)/2 + 16px))!important;width:auto!important;max-width:29%!important;min-height:34px!important;padding:6px 12px!important;margin:0!important;border:1px solid #8ca4cd99!important;border-radius:20px!important;background:#151d35!important;color:#a2e6f5!important;font:600 11px/1.2 system-ui,sans-serif!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media(max-width:680px){html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{top:13px!important;right:20px!important;min-height:34px!important;padding:5px 9px!important;font-size:10px!important}}
#seModelWheelCrown[hidden]{display:none!important}
html #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout][data-se473-rail-collapsed]:not(:has(>.atelier-head[data-se-wheel-studio-open=true])) #modelAtelierToolRail,html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model]:not(:has(>.atelier-head[data-se-wheel-studio-open=true])) #se474ToolFlyout{display:none!important;visibility:hidden!important;pointer-events:none!important}
html #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout=desktop][data-se473-rail-collapsed]:not(:has(>.atelier-head[data-se-wheel-studio-open=true])) .atelier-body{--se320-rail:0px!important}
html #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout=compact][data-se473-rail-collapsed]:not(:has(>.atelier-head[data-se-wheel-studio-open=true])) .atelier-body{grid-template-rows:minmax(140px,1fr) 0px minmax(0,32dvh)!important}
html #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout=compact][data-se473-rail-collapsed]:not(:has(>.atelier-head[data-se-wheel-studio-open=true])):is([data-se474-settings-open=false],[data-se320-inspector-collapsed=true],[data-se251-right-collapsed=true]) .atelier-body{grid-template-rows:minmax(140px,1fr) 0px 0px!important}
@media(max-width:680px){html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head>.se-wheel-crown{height:49px;grid-template-columns:minmax(0,1fr) 46px minmax(0,1fr);padding:0 11px}#seModelWheelCrown #seModelWheelLaunch{width:44px!important;height:44px!important;min-width:44px!important;font-size:31px!important}#seModelWheelCrown .se-wheel-crown-status{font-size:10px;padding:5px 7px}}

#seModelWheelLaunch{flex:0 0 42px;min-width:42px;min-height:42px;color:#e6d4ff;background:linear-gradient(135deg,#462b67,#252e49);border:1px solid #a485e4;border-radius:50%;font-size:24px;line-height:1;box-shadow:0 0 12px #9462d866}
#seModelWheel[hidden],#seModelWheelLaunch[hidden]{display:none!important}
#seModelWheel{position:fixed;inset:0;z-index:2147482000;background:#090b16b8;display:grid;place-items:center;overscroll-behavior:contain;touch-action:manipulation;color:#f0e8ff}
#seModelWheel .se-wheel-stage{position:relative;width:min(94vw,78dvh,560px);aspect-ratio:1;isolation:isolate;border-radius:50%;background:radial-gradient(circle,#251d3b 0,#121b2ded 70%,#0d1224a0 100%);animation:se-wheel-in .27s ease-out both}
#seModelWheel .se-wheel-art,#seModelWheel .se-wheel-categories,#seModelWheel .se-wheel-tools{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#seModelWheel .sw-guide,#seModelWheel .sw-outer-guide{stroke:#8974b2;stroke-width:1;stroke-dasharray:2 7;opacity:.45}
#seModelWheel .sw-dragon-glow{stroke:#9c68ed;stroke-width:22;opacity:.13}
#seModelWheel .sw-dragon-body{fill:url(#seWheelWyrm);stroke:#b59bf4;stroke-width:.8}
#seModelWheel .sw-dragon-spine{stroke:#c7b1fc;stroke-width:1.1;opacity:.8}
#seModelWheel .sw-dragon-scales path{fill:#baa0f2;stroke:#dfd2ff;stroke-width:.5;opacity:.8}
#seModelWheel button{position:absolute;transform:translate(-50%,-50%);pointer-events:auto;display:grid;place-content:center;text-align:center;padding:4px;border:1px solid #76669b;border-radius:10px;color:#f0e9ff;background:linear-gradient(145deg,#35294d,#19283c);font-size:clamp(10px,2.5vw,13px);line-height:1.12;white-space:normal;overflow-wrap:anywhere;min-height:40px}
#seModelWheel .se-wheel-category{width:19%;height:13%;gap:2px;font-size:clamp(10px,2.7vw,13px);overflow-wrap:normal;white-space:nowrap}
#seModelWheel .se-wheel-category span{font-size:16px;color:#d1b6ff}
#seModelWheel .se-wheel-category[aria-pressed=true]{border-color:#e0c4ff;box-shadow:0 0 15px #ad79e98c;background:#573b79}
#seModelWheel .se-wheel-tool{width:18%;min-height:44px;max-height:19%;background:#243a50;border-color:#7fb7d2;color:#d3f5ff}
#seModelWheel .se-wheel-tool[aria-pressed=true]{border-color:#fff;box-shadow:0 0 13px #a1dbf8}
#seModelWheel button:focus-visible,#seModelWheelLaunch:focus-visible{outline:2px solid #f4eaff;outline-offset:2px}
#seModelWheel button:disabled{opacity:.42;cursor:not-allowed}
#seModelWheel .se-wheel-hub{left:50%;top:50%;width:14%;aspect-ratio:1;border-radius:50%;font-size:clamp(24px,7vw,40px);background:#543775;border-color:#d8b4ff}
#seModelWheel .se-wheel-feedback{position:absolute;top:calc(100% + 46px);left:0;right:0;text-align:center;color:#e0d6f4;font-size:12px;min-height:30px;padding:0 8px}
#seModelWheel .se-wheel-page{width:30%;height:36px;min-height:36px;top:calc(100% + 20px);left:50%;font-size:11px}
@keyframes se-wheel-in{from{opacity:0;transform:scale(.6) rotate(-9deg)}to{opacity:1;transform:scale(1) rotate(0)}}
@media(prefers-reduced-motion:reduce){#seModelWheel .se-wheel-stage{animation:none}}
@media(max-height:460px),(max-width:335px){
#seModelWheel .se-wheel-stage{width:min(94vw,650px);max-height:92dvh;aspect-ratio:auto;border-radius:18px;display:grid;grid-template-columns:1.2fr 1fr;gap:10px;padding:10px;overflow:auto;align-items:start}
#seModelWheel .se-wheel-art{opacity:.25;height:100%}
#seModelWheel .se-wheel-categories,#seModelWheel .se-wheel-tools{position:relative;inset:auto;display:grid;gap:5px;height:auto;pointer-events:auto}
#seModelWheel .se-wheel-categories{grid-template-columns:repeat(3,minmax(0,1fr))}
#seModelWheel .se-wheel-tools{grid-template-columns:repeat(2,minmax(0,1fr))}
#seModelWheel .se-wheel-category,#seModelWheel .se-wheel-tool,#seModelWheel .se-wheel-page,#seModelWheel .se-wheel-hub{position:relative;left:auto!important;top:auto!important;transform:none;width:100%;height:auto;min-height:42px;max-height:none}
#seModelWheel .se-wheel-page{grid-column:1/-1;min-height:36px}
#seModelWheel .se-wheel-hub{grid-column:1/-1;justify-self:center;width:42px;height:42px;font-size:26px}
#seModelWheel .se-wheel-feedback{position:relative;top:auto;grid-column:1/-1;min-height:0}
}
@media(max-width:335px){#seModelWheel .se-wheel-stage{grid-template-columns:1fr}#seModelWheel .se-wheel-category span{font-size:14px}}


/* Keep top-level engine navigation available only while explicitly requested. */
html #modelAtelierPanel.se187-modeler-page[data-se-wheel-chrome=true][data-se496-studio=model]:not(:has(>.atelier-head[data-se-wheel-studio-open=true]))>.se187-model-tabs{display:none!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{font-size:0!important;line-height:1!important;padding:7px 12px!important;overflow:visible!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen>*{display:none!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen::before{content:none!important;display:none!important}
html #modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen::after{content:'UV EDITOR';font:600 10px/1.1 ui-monospace,monospace;letter-spacing:.06em;color:#b5efff}
#seModelWheelCrown .se-wheel-crown-name{display:flex;align-items:center;gap:7px;font-size:12px}
#seModelWheelCrown .se-wheel-crown-name>span{overflow:hidden;text-overflow:ellipsis;min-width:0}
#seModelWheelCrown .se-wheel-crown-mark{width:29px;height:29px;flex:0 0 29px;border:1px solid #b9a0f0;border-radius:50%;background:radial-gradient(circle at 30% 28%,#3172a0,#1b2753 48%,#32234f);box-shadow:0 0 9px #9e7af288;display:grid;place-items:center;color:#bbf6ff;font:18px/1 system-ui}
#seModelWheelCrown #seModelWheelLaunch::after{content:'';position:absolute;inset:auto -6px -4px;height:22px;border-bottom:1px solid #a0e9ff70;border-radius:0 0 50% 50%;pointer-events:none}
#seModelWheelCrown #seModelWheelLaunch{position:relative!important}
@media(max-width:680px){#seModelWheelCrown .se-wheel-crown-name{font-size:11px;gap:5px}#seModelWheelCrown .se-wheel-crown-mark{width:26px;height:26px;flex-basis:26px}}

 

/* Candidate 11: proportional spectral chrome, not merely a working menu. */
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head{padding:12px 12px 15px!important;gap:8px!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head>.se-wheel-crown{height:72px;max-width:1280px;grid-template-columns:minmax(0,1fr) 66px minmax(0,1fr);padding:0 22px;border-radius:42px;background:radial-gradient(ellipse at 50% 0%,#65489c70,transparent 65%),linear-gradient(125deg,#172945,#1b1b38 58%,#34234f);box-shadow:0 0 4px #e9c3ff,0 0 17px #ad79ff99,inset 0 0 20px #b589ff55}
#seModelWheelCrown #seModelWheelLaunch{width:60px!important;height:64px!important;min-width:60px!important;font-size:43px!important;margin-top:-7px!important;box-shadow:0 4px 15px #b477ffbb,inset 0 -5px 14px #bda0ef55!important}
#seModelWheelCrown .se-wheel-crown-name{border:0;background:transparent;color:#f3eaff;padding:5px 4px!important;text-align:left;min-height:48px;min-width:0;font-size:15px;gap:10px;border-radius:25px;cursor:pointer}
#seModelWheelCrown .se-wheel-crown-name[aria-expanded=true]{background:#8c6ac52e;box-shadow:inset 0 0 12px #ae8cf450}
#seModelWheelCrown .se-wheel-crown-mark{width:38px;height:38px;flex-basis:38px;font-size:23px;background:radial-gradient(circle at 32% 20%,#77dcff,#324b85 38%,#251a48 82%);text-shadow:0 0 7px #c7f5ff}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{top:25px!important;right:max(30px,calc((100% - 1280px)/2 + 24px))!important;min-height:44px!important;padding:9px 15px!important;max-width:30%!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen::after{font-size:12px;letter-spacing:.06em}
html #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout=desktop][data-se-wheel-library=closed] .atelier-body{--se320-left:0px!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model][data-se-wheel-library=closed] :is(#se251ModelLibrary,#se251-split-model-left){display:none!important;visibility:hidden!important;pointer-events:none!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] :is(#se320ModelTransform,.atelier-viewport-controls){background:linear-gradient(130deg,#1e2139ed,#251d3ded)!important;border:1px solid #a98bd176!important;border-radius:22px!important;padding:4px!important;gap:4px!important;box-shadow:0 0 10px #a17af325!important;max-width:calc(100% - 20px)!important;overflow-x:auto!important;scrollbar-width:thin}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] :is(#se320ModelTransform,.atelier-viewport-controls) button{border-radius:16px!important;min-height:36px!important;min-width:36px!important;flex-shrink:0;color:#e6dafa!important;background:linear-gradient(150deg,#34284a,#1b2840)!important;border-color:#8975b29c!important;font-size:12px!important;padding:7px 10px!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] :is(#se320ModelTransform,.atelier-viewport-controls) button[aria-pressed=true]{background:#563a79!important;border-color:#ddc1ff!important;box-shadow:0 0 7px #a579f26b}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] :is(#se320ModelTransform,.atelier-viewport-controls) button:disabled{opacity:.42!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-viewport-controls{bottom:12px!important;left:50%!important;transform:translateX(-50%)!important;width:max-content}
#seModelWheel{background:radial-gradient(ellipse at center,#16162d90,#090a16dc 76%);backdrop-filter:blur(3px)}
#seModelWheel .se-wheel-stage{width:min(92vw,77dvh,690px);background:radial-gradient(circle,#56367b50 0,#25213ee8 25%,#171e35ec 58%,#111529c9 77%,transparent 78%);box-shadow:0 0 36px #7c55cf26}
#seModelWheel button{border-radius:26px;border-color:#a88bd5;background:linear-gradient(150deg,#49345fef,#1c2943f5);font-weight:600;box-shadow:0 3px 12px #080b20a0,inset 0 1px 1px #c6a8ff33;padding:5px}
#seModelWheel .se-wheel-category{width:20%;height:14%;min-height:48px;gap:3px;font-size:clamp(12px,2.9vw,15px);white-space:normal;overflow-wrap:normal}
#seModelWheel .se-wheel-category span{font-size:clamp(18px,4.2vw,23px);color:#e1c9ff;text-shadow:0 0 8px #aa7ffc}
#seModelWheel .se-wheel-category[aria-pressed=true]{border-color:#f3d5ff;background:linear-gradient(135deg,#7952a6,#413064);box-shadow:0 0 15px #bc85fcaa,inset 0 0 10px #d7b8ff55}
#seModelWheel .se-wheel-tool{width:19.5%;min-height:48px;font-size:clamp(12px,2.8vw,15px);border-color:#83cce4;background:linear-gradient(145deg,#2d5270,#1c304a);color:#d8f7ff;box-shadow:0 0 9px #78d5ed24,inset 0 1px 3px #b9efff25}
#seModelWheel .se-wheel-hub{width:15%;font-size:clamp(30px,7vw,48px);background:radial-gradient(circle at 35% 25%,#8354b1,#3b2559 72%);box-shadow:0 0 16px #b180f598,inset 0 0 10px #cfadff50}
#seModelWheel .sw-dragon-glow{stroke-width:25;opacity:.24}
#seModelWheel .sw-dragon-body{stroke:#d3b8fc;stroke-width:1.1;filter:drop-shadow(0 0 3px #b987ff)}
#seModelWheel .sw-dragon-head{filter:drop-shadow(0 0 5px #b28aff)}
#seModelWheel .se-wheel-page{min-height:44px;height:44px;width:36%;top:calc(100% + 26px);font-size:13px}
#seModelWheel .se-wheel-feedback{top:calc(100% + 57px);font-size:13px;line-height:1.35}
@media (pointer:coarse) and (orientation:portrait),(max-width:1100px) and (orientation:portrait),(max-width:680px){
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head{padding:10px 11px 13px!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head>.se-wheel-crown{height:clamp(64px,10vw,100px);grid-template-columns:minmax(0,1fr) clamp(56px,10vw,94px) minmax(0,1fr);padding:0 14px}
 #seModelWheelCrown #seModelWheelLaunch{width:clamp(54px,8.8vw,86px)!important;height:clamp(60px,10vw,94px)!important;min-width:54px!important;font-size:clamp(39px,6.6vw,62px)!important;margin-top:-5px!important}
 #seModelWheelCrown .se-wheel-crown-name{font-size:clamp(13px,2.8vw,23px);gap:6px;min-height:48px}
 #seModelWheelCrown .se-wheel-crown-mark{width:clamp(34px,6vw,56px);height:clamp(34px,6vw,56px);flex-basis:clamp(34px,6vw,56px);font-size:clamp(20px,4vw,34px)}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{top:clamp(20px,3vw,36px)!important;right:23px!important;min-height:44px!important;padding:8px 11px!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen::after{font-size:clamp(11px,2.4vw,19px)}
 #seModelWheel .se-wheel-stage{width:min(92vw,76dvh,820px)}
 #seModelWheel .se-wheel-category,#seModelWheel .se-wheel-tool{font-size:clamp(12px,2.9vw,23px);min-height:48px}
 #seModelWheel .se-wheel-category span{font-size:clamp(18px,4.2vw,32px)}
 #seModelWheel .se-wheel-feedback,#seModelWheel .se-wheel-page{font-size:clamp(13px,2.7vw,21px)}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] :is(#se320ModelTransform,.atelier-viewport-controls) button{min-height:44px!important;min-width:44px!important;font-size:clamp(12px,2.6vw,20px)!important}
}
@media(max-height:460px),(max-width:335px){
 #seModelWheel .se-wheel-stage{width:min(94vw,650px);box-shadow:none}
 #seModelWheel .se-wheel-category,#seModelWheel .se-wheel-tool{width:100%;height:auto;min-height:44px;font-size:12px}
 #seModelWheel .se-wheel-page{width:100%;height:40px}
 #seModelWheel .se-wheel-hub{width:44px}
 #seModelWheel .se-wheel-feedback{font-size:12px}
}

html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model]:is([data-se474-settings-open=false],[data-se251-right-collapsed=true],[data-se320-inspector-collapsed=true]) #se251-split-model-right{display:none!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model][data-se251-layout=compact][data-se-wheel-library=open] #se251ModelLibrary{position:absolute!important;display:flex!important;visibility:visible!important;flex-direction:column;left:8px!important;top:8px!important;width:min(76%,290px)!important;height:auto!important;max-height:calc(100% - 16px)!important;z-index:110!important;border-radius:14px;border:1px solid #a88bd0;background:#201a35f5;box-shadow:0 6px 24px #080819b0;overflow:auto!important}

/* Candidate 12: legible labels and deliberate, selection-aware quick chrome. */
#seModelWheelCrown .se-wheel-crown-name{justify-self:start;width:max-content;max-width:100%;background:transparent!important;border:0!important;box-shadow:none!important}
#seModelWheelCrown .se-wheel-crown-name:hover,#seModelWheelCrown .se-wheel-crown-name[aria-expanded=true]{background:#a77bdb26!important}
#seModelWheelCrown .se-wheel-crown-name .se-wheel-crown-chevron{flex:0 0 auto;font:14px/1 system-ui;color:#c2b1ec;transition:transform .18s}
#seModelWheelCrown .se-wheel-crown-name[aria-expanded=true] .se-wheel-crown-chevron{transform:rotate(180deg)}
#seModelWheel .se-wheel-category,#seModelWheel .se-wheel-tool{grid-template-columns:minmax(0,1fr);align-content:center;padding:4px 3px;overflow:visible;word-break:normal;overflow-wrap:normal}
#seModelWheel .se-wheel-category .se-wheel-label,#seModelWheel .se-wheel-tool .se-wheel-label{display:block;min-width:0;max-width:100%;font-size:inherit;font-weight:600;color:inherit;text-shadow:none;white-space:normal;overflow-wrap:normal;word-break:normal;line-height:1.12;text-align:center}
#seModelWheel .se-wheel-category[data-family="Appearance"] .se-wheel-label{letter-spacing:-.025em}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform:not(:has(button:not(:disabled))){display:none!important}
html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform :is(.se320-transform-modes,.se320-transform-axes,.se320-transform-history):not(:has(button:not(:disabled))){display:none!important}
@media (pointer:coarse) and (orientation:portrait),(max-width:1100px) and (orientation:portrait),(max-width:680px){
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform{width:max-content!important;max-width:calc(100% - 16px)!important;flex-wrap:wrap!important;justify-content:flex-start!important;overflow:visible!important;border-radius:16px!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform .se320-transform-label{display:none!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform :is(.se320-transform-modes,.se320-transform-axes,.se320-transform-history){display:flex;flex-wrap:wrap;gap:3px!important;min-width:0;max-width:100%;flex-shrink:1}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] #se320ModelTransform button{padding:6px 8px!important;font-size:clamp(11px,2.5vw,20px)!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-viewport-controls{max-width:calc(100% - 14px)!important;gap:3px!important;padding:3px!important;justify-content:center!important;flex-wrap:wrap!important;overflow:visible!important}
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-viewport-controls button{min-width:44px!important;min-height:44px!important;padding:6px 6px!important;font-size:clamp(11px,2.5vw,20px)!important;white-space:nowrap;flex-shrink:1}
}

/* Reserve the measured viewport dock, including wrapped phone layouts. */
@media(max-width:699px){
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .se430-camera-orientation{
  top:auto!important;bottom:calc(var(--se-wheel-dock-reserve,118px) + 12px)!important;right:9px!important;
 }
 html #modelAtelierPanel#modelAtelierPanel[data-se-wheel-chrome=true][data-se496-studio=model] .atelier-viewport-controls{
  width:max-content!important;max-width:calc(100% - 16px)!important;
 }
}
`;
const style=make('style','',doc.head);style.id='seModelWheelStyles';style.textContent=css;
function toggleLibrary(){const p=panel();if(!p)return;const opening=p.dataset.seWheelLibrary!=='open';p.dataset.seWheelLibrary=opening?'open':'closed';if(opening&&p.dataset.se251Collapsed==='true')p.querySelector('.se320-tree-toggle')?.click();crown?.querySelector('.se-wheel-crown-name')?.setAttribute('aria-expanded',String(opening));}
function status(s){if(info)info.textContent=s}
function activeModel(p=panel()){if(!p||p.hidden||p.dataset.se496Studio!=='model')return false;const s=getComputedStyle(p);return s.display!=='none'&&s.visibility!=='hidden'&&p.getClientRects().length>0}
function place(el,i,n,r,offset=-90){const a=(offset+i*360/n)*Math.PI/180;el.style.left=(50+Math.cos(a)*r)+'%';el.style.top=(50+Math.sin(a)*r)+'%'}
const wheelPrimitives=[
  ['box','Cube','<path d="M32 5 57 19 32 33 7 19Z" fill="#c6b6f4"/><path d="M7 19 32 33 32 59 7 45Z" fill="#8c75c6"/><path d="M32 33 57 19 57 45 32 59Z" fill="#58447f"/><path d="M32 5 57 19V45L32 59 7 45V19Z" fill="none" stroke="#d4c8f4" stroke-width="1.2"/>'],
  ['sphere','Sphere','<defs><radialGradient id="se561SphereGradient" cx="30%" cy="26%" r="74%"><stop stop-color="#d8cafa"/><stop offset=".5" stop-color="#a18ad8"/><stop offset="1" stop-color="#57447c"/></radialGradient></defs><circle cx="32" cy="32" r="25" fill="url(#se561SphereGradient)"/>'],
  ['cylinder','Cylinder','<path d="M10 17V47C10 62 54 62 54 47V17Z" fill="#8c75c6"/><path d="M42 18V55Q54 51 54 47V17Z" fill="#5b4786"/><ellipse cx="32" cy="17" rx="22" ry="10" fill="#c6b6f4"/>'],
  ['cone','Cone','<path d="M32 5 8 48Q32 70 56 48Z" fill="#9b83d0"/><path d="M32 5 32 58Q48 56 56 48Z" fill="#5b4786"/>']
 ];
const primitiveItems=()=>wheelPrimitives.map(([key,name,art])=>({name,kind:'primitive',key,art,disabled:!window.SWYRL_ENGINE_MODEL_WORKSHOP?.create}));
const meshOps=[['extrude','Extrude'],['inset','Inset'],['subdivide','Subdivide'],['splitEdge','Split edge'],['solidify','Solidify'],['deleteFaces','Delete faces'],['fillHole','Fill hole'],['repairNormals','Repair normals']];
function flyoutItems(){return [...(panel()?.querySelectorAll('#se474ToolFlyout button[data-se474-kind="tool"]')||[])].map(b=>({name:b.dataset.se474Value,kind:b.dataset.se474ToolType,disabled:b.disabled||b.getAttribute('aria-disabled')==='true'})).filter(x=>x.name&&x.kind)}

/* Model Forge: native document round-trip, no generated defaults or append. */
let forgeDialog,forgeBubble,forgeInput,forgeStatus,forgeLast=null,forgeToken=null,forgePreviousSource=null,forgePreviousButton=null,forgeRefreshTimer=null,forgeBusy=false,forgeProgress=null,forgeProgressText=null,forgePages=null,forgePageIndex=0,forgePageBar=null,forgePageLabel=null,forgePageBack=null,forgePageNext=null,forgeMode='closed',forgeDrag=null,forgePoint=null;
const forgeBlank={schema:'swyrl-model-atelier-v1',name:'Untitled model',parts:[],meshGroups:[],references:[],poseFrames:[],poseNeutral:{},editedAt:'local'};
const forgeNative=()=>window.SWYRL_ENGINE_MODEL_FORGE_NATIVE;
function forgeCurrent(){
 if(!activeModel())throw Error('Open Model Studio first.');
 const state=forgeNative()?.snapshot?.();
 if(!state?.document||!Array.isArray(state.document.parts))throw Error('Native model bridge unavailable; scene unchanged.');
 return state;
}
const forgeSourceLimit=128*1024*1024;
function forgeBytes(raw){
 // Bound temporary allocations: avoid encoding an entire large JSON document into a second buffer.
 if(raw.length>forgeSourceLimit)return raw.length;
 if(raw.length<=Math.floor(forgeSourceLimit/3))return raw.length; // UTF-8 cannot exceed three bytes per UTF-16 code unit.
 const encoder=new TextEncoder();let total=0;
 for(let i=0;i<raw.length;){
  let end=Math.min(raw.length,i+65536);
  if(end<raw.length&&raw.charCodeAt(end-1)>=0xd800&&raw.charCodeAt(end-1)<=0xdbff)end--;
  total+=encoder.encode(raw.slice(i,end)).length;i=end;
  if(total>forgeSourceLimit)break;
 }
 return total;
}
function forgeFormat(document,raw){
 // A pretty-printed geometry array can exceed the original file's size several times over.
 // Preserve large sources verbatim rather than making a valid imported document impossible to apply.
 if(raw.length>=32*1024*1024)return raw;
 const pretty=JSON.stringify(document,null,2);
 return forgeBytes(pretty)<=forgeSourceLimit?pretty:raw;
}
function forgeCanonical(document){
 const raw=JSON.stringify(document);
 return forgeFormat(document,raw);
}
function forgeBuild(raw){
 if(typeof raw!=='string'||forgeBytes(raw)>forgeSourceLimit)throw Error('Source exceeds the 128 MiB import limit.');
 const value=JSON.parse(raw);
 if(!value||value.schema!=='swyrl-model-atelier-v1'||!Array.isArray(value.parts))throw Error('Expected a complete native model document.');
 // Native renderer owns validation of every part type. Never normalize or manufacture values.
 const ids=new Set();
 for(const [i,p] of value.parts.entries()){
  if(!p||typeof p.id!=='string'||!p.id||ids.has(p.id))throw Error('Missing or duplicate native part ID at part '+(i+1));
  ids.add(p.id);
 }
 return value;
}
function forgeMessage(text,error=false){forgeStatus.textContent=text;forgeStatus.dataset.error=String(error)}
const forgePageLimit=16384;
function forgeSplit(text){
 if(text.length<=forgePageLimit)return null;
 const pages=[];let offset=0;
 while(offset<text.length){
  let end=Math.min(text.length,offset+forgePageLimit);
  if(end<text.length){
   const line=text.slice(offset,end).lastIndexOf('\n');
   if(line>forgePageLimit/2)end=offset+line+1;
   // Never split a UTF-16 surrogate pair.
   const last=text.charCodeAt(end-1);if(last>=0xd800&&last<=0xdbff)end--;
  }
  pages.push(text.slice(offset,end));offset=end;
 }
 return pages;
}
function forgeSource(){
 if(!forgePages)return forgeInput.value;
 forgePages[forgePageIndex]=forgeInput.value;
 return forgePages.join('');
}
function forgePageControls(){
 if(!forgePageBar)return;
 forgePageBar.hidden=!forgePages;
 forgePageLabel.textContent=forgePages?'Source page '+(forgePageIndex+1)+' / '+forgePages.length+' · Apply, Copy and Save use all pages':'';
 forgePageBack.disabled=forgeBusy||!forgePages||forgePageIndex===0;
 forgePageNext.disabled=forgeBusy||!forgePages||forgePageIndex>=forgePages.length-1;
}
function forgeShowText(text){
 if(forgeInput.value!==text)forgeInput.value=text;
 forgeInput.scrollTop=0;forgeInput.scrollLeft=0;
}
function forgePageMove(delta){
 if(forgeBusy||!forgePages)return;
 const index=forgePageIndex+delta;
 if(index<0||index>=forgePages.length)return;
 forgePages[forgePageIndex]=forgeInput.value;forgePageIndex=index;
 forgeShowText(forgePages[index]);forgePageControls();
}
function forgeWrite(text){
 forgePages=forgeSplit(text);forgePageIndex=0;
 forgeShowText(forgePages?forgePages[0]:text);forgePageControls();
}
function forgeBackupSource(){
 const previous=forgeSource();
 if(forgeLast!==null&&previous!==forgeLast&&previous.length){
  forgePreviousSource=previous;
  if(forgePreviousButton)forgePreviousButton.hidden=false;
 }
}
function forgeReplaceSource(){
 if(forgeBusy)return;
 forgeBackupSource();
 forgeWrite('');
 forgeMessage('Paste or type the complete replacement source. Scene unchanged.');
}
function forgeFullPaste(text){
 const selected=forgeInput.selectionStart===0&&forgeInput.selectionEnd===forgeInput.value.length;
 return typeof text==='string'&&text.trimStart().startsWith('{')&&(selected||!forgeInput.value);
}
async function forgePrepare(raw,format=true){
 const local=()=>{const document=forgeBuild(raw);return{document,formatted:format?forgeFormat(document,raw):null}};
 if(typeof Worker==='undefined'||typeof URL==='undefined'||typeof Blob==='undefined'||raw.length<32768)return local();
 let worker,url;
 let result;
 try{
  url=URL.createObjectURL(new Blob(['const forgeSourceLimit='+forgeSourceLimit+';\n',forgeBytes.toString(),'\n',forgeFormat.toString(),'\n',forgeBuild.toString(),'\nself.onmessage=e=>{try{const document=forgeBuild(e.data.raw);self.postMessage({document,formatted:e.data.format?forgeFormat(document,e.data.raw):null})}catch(error){self.postMessage({error:String(error.message||error)})}}'],{type:'text/javascript'}));
  worker=new Worker(url);
  result=await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error('Source worker timed out')),120000);
   worker.onmessage=e=>{clearTimeout(timer);resolve(e.data)};
   worker.onerror=e=>{clearTimeout(timer);e.preventDefault?.();reject(Error('Source worker unavailable'))};
   try{worker.postMessage({raw,format})}catch(error){clearTimeout(timer);reject(error)}
  });
 }catch(error){if(error?.message==='Source worker timed out')throw error;return local()}
 finally{worker?.terminate();if(url)URL.revokeObjectURL(url)}
 if(result.error)throw Error(result.error);
 return result;
}
function forgeAdopt(state,formatted=forgeCanonical(state.document),write=true){
 if(write)forgeWrite(formatted);
 forgeLast=formatted;forgeToken=state.token;
 forgeDialog?.setAttribute('data-scene-token',String(state.token));
 forgeDialog?.setAttribute('data-scene-parts',String(state.document.parts.length));
}
function forgeFollow(refresh=false){
 if(forgeBusy||!forgeInput||!activeModel())return false;
 const token=forgeNative()?.identity?.();
 if(token==null||(!refresh&&token===forgeToken))return false;
 const state=forgeCurrent();
 if(token===forgeToken){
  const latest=forgeCanonical(state.document);
  if(latest===forgeLast)return false;
  if(forgeSource()!==forgeLast){
   forgeMessage('Model Studio changed while source was being edited. Save or copy your source, then Load the current model before applying.',true);
   return false;
  }
  forgeAdopt(state,latest);
  forgeMessage('Synced current Model Studio: '+state.document.parts.length+' native meshes.');
  return true;
 }
 if(forgeLast!==null&&forgeSource()!==forgeLast){
  forgePreviousSource=forgeSource();
  if(forgePreviousButton)forgePreviousButton.hidden=false;
 }
 forgeAdopt(state);
 forgeMessage('Active model changed. Loaded '+state.document.parts.length+' native meshes.'+(forgePreviousSource!==null?' Previous unapplied source is available to export.':''));
 return true;
}
function forgeLoad(initial=false){
 if(forgeBusy)return;
 try{
  if(pending())throw Error('Apply or cancel the active modeling preview first.');
  if(!initial&&forgeLast!==null&&forgeSource()!==forgeLast&&!window.confirm('Discard unapplied source edits and load the current model?'))return;
  const state=forgeCurrent();
  forgeAdopt(state);
  forgeMessage('Loaded '+state.document.parts.length+' native meshes. Scene unchanged.');
 }catch(e){forgeMessage(e?.message||String(e),true)}
}
async function forgeImport(file,paste=false){
 if(!file||forgeBusy)return;
 try{
  if(!/\.json$/i.test(file.name))throw Error('Choose a JSON model source file.');
  if(file.size>forgeSourceLimit)throw Error('JSON file exceeds 128 MiB.');
  if(pending())throw Error('Apply or cancel the active modeling preview first.');
  const state=forgeCurrent(),previous=forgeSource(),expected=JSON.stringify(state.document);
  if(!paste&&forgeLast!==null&&previous!==forgeLast&&!window.confirm('Replace unapplied source edits with the imported file?'))return;
  forgeMessage('Reading and formatting model source…');
  const raw=await file.text();
  if(forgeBusy)throw Error('A scene operation started during import. Try again.');
  const prepared=await forgePrepare(raw),next=prepared.document;
  if(forgeBusy)throw Error('A scene operation started during import. Try again.');
  if(!window.SWYRL_ENGINE_MODEL_FORGE_RENDER?.validate(next))throw Error('Native model validation rejected the imported source.');
  const now=forgeCurrent();
  if(now.token!==state.token||JSON.stringify(now.document)!==expected||forgeSource()!==previous)throw Error('Model or source changed during import. Try again.');
  if(paste)forgeBackupSource();
  forgeAdopt(now,forgeCanonical(now.document),false);
  forgeWrite(prepared.formatted);
  forgeMessage('Imported '+next.parts.length+' native meshes. Scene unchanged. Select Apply scene to replace it.');
 }catch(e){forgeMessage(e?.message||String(e),true)}
}
function forgePhase(label,stage){
 forgeProgress.hidden=false;
 forgeProgressText.textContent=label;
 const meter=forgeProgress.querySelector('progress');
 if(stage===2)meter.removeAttribute('value');else meter.value=stage;
 forgeDialog.setAttribute('data-apply-stage',String(stage));
}
function forgePaint(){return new Promise(resolve=>requestAnimationFrame(()=>setTimeout(resolve,0)))}
function forgeLock(busy){
 forgeBusy=busy;
 forgeDialog.setAttribute('aria-busy',String(busy));
 forgeDialog.setAttribute('data-apply-state',busy?'busy':'idle');
 forgeInput.readOnly=busy;
 for(const button of forgeDialog.querySelectorAll('button'))button.disabled=busy;
 forgePageControls();
}
async function forgeGenerate(){
 if(forgeBusy)return;
 forgeLock(true);
 const started=performance.now();
 let outcome='failed';
 try{
  forgePhase('1/3 · Reading and validating source',1);
  forgeMessage('Preparing model source…');
  await forgePaint();
  if(pending())throw Error('Apply or cancel the active modeling preview first.');
  const prepared=await forgePrepare(forgeSource(),false),next=prepared.document,state=forgeCurrent();
  if(forgeLast===null||state.token!==forgeToken||forgeCanonical(state.document)!==forgeLast)throw Error('Scene changed since Load. Copy your edits, then Load the current model before applying.');
  const expected=JSON.stringify(state.document);
  forgePhase('2/3 · Rebuilding and verifying '+next.parts.length+' native meshes',2);
  forgeMessage('Applying '+next.parts.length+' meshes. Keep this scene open.');
  await forgePaint();
  const buildStart=performance.now();
  const result=forgeNative().replace(next,forgeToken,expected);
  const buildMs=performance.now()-buildStart;
  if(!result?.ok)throw Error(result?.reason||'Native loader rejected this document.');
  forgePhase('3/3 · Synchronizing source and viewport',3);
  forgeAdopt(forgeCurrent());
  const elapsed=((performance.now()-started)/1000).toFixed(2);
  forgePhase((result.unchanged?'Unchanged scene · rebuild skipped':'Complete · '+next.parts.length+' meshes')+' · '+elapsed+' s (native '+(buildMs/1000).toFixed(2)+' s)',3);
  forgeMessage('Applied complete scene: '+next.parts.length+' native meshes. Save explicitly to keep project changes.');
  outcome='complete';
 }catch(e){forgeProgress.hidden=true;forgeMessage(e?.message||String(e),true)}
 finally{forgeLock(false);forgeDialog.setAttribute('data-apply-state',outcome)}
}
function forgeBounds(){
 const viewport=panel()?.querySelector('.atelier-viewport')||panel();
 const r=viewport?.getBoundingClientRect();
 if(!r||r.width<50||r.height<50)return {left:0,top:0,right:innerWidth,bottom:innerHeight};
 return {left:Math.max(0,r.left),top:Math.max(0,r.top),right:Math.min(innerWidth,r.right),bottom:Math.min(innerHeight,r.bottom)};
}
function forgePlace(x,y){
 const b=forgeBounds(),w=forgeBubble.offsetWidth||48,h=forgeBubble.offsetHeight||48;
 forgePoint={x:Math.max(b.left,Math.min(x,Math.max(b.left,b.right-w))),y:Math.max(b.top,Math.min(y,Math.max(b.top,b.bottom-h)))};
 forgeBubble.style.left=forgePoint.x+'px';forgeBubble.style.top=forgePoint.y+'px';
}
function forgeSync(){
 if(!forgeDialog)return;
 try{if(forgeMode!=='closed')forgeFollow()}catch(e){forgeMessage(e?.message||String(e),true)}
 const visible=activeModel();
 forgeDialog.hidden=!visible||forgeMode!=='open';forgeBubble.hidden=!visible||forgeMode!=='minimized'||open;
 if(!forgeBubble.hidden){const b=forgeBounds();forgePlace(forgePoint?.x??b.right-60,forgePoint?.y??b.top+(b.bottom-b.top)*.32)}
}
function forgeSet(mode){if(forgeBusy)return;forgeMode=mode;forgeSync();if(mode==='open'&&!forgeDialog.hidden){try{if(forgeLast===null)forgeLoad(true);else forgeFollow(true)}catch(e){forgeMessage(e?.message||String(e),true)}forgeDialog.focus({preventScroll:true});}if(mode==='minimized'&&!forgeBubble.hidden)forgeBubble.focus({preventScroll:true});if(mode==='closed')launch?.focus({preventScroll:true})}
function forgeOpen(){
 if(forgeBusy)return;
 close(false);
 if(!forgeDialog){
  const style=make('style','',doc.head);style.textContent=
  '#seModelForge[hidden],#seModelForgeBubble[hidden]{display:none!important}#seModelForge{position:fixed;z-index:2147482001;left:50%;top:50%;transform:translate(-50%,-50%);width:min(650px,94vw);max-height:85dvh;box-sizing:border-box;overflow:auto;display:grid;gap:10px;padding:14px;border:1px solid #bb94f5;border-radius:18px;background:linear-gradient(145deg,#201a35,#15243a);box-shadow:0 12px 50px #000b;color:#efe3ff;font:14px system-ui}#seModelForge header,#seModelForge footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap}#seModelForge header strong{flex:1}#seModelForge button,#seModelForgeBubble{border:1px solid #9479c3;border-radius:12px;color:#eee6ff;background:#372951;min-height:44px;padding:6px 12px;cursor:pointer}#seModelForge textarea{width:100%;box-sizing:border-box;min-height:120px;height:min(44dvh,360px);resize:vertical;background:#100e20;color:#e7defa;border:1px solid #776598;border-radius:10px;padding:10px;font:13px/1.5 monospace;tab-size:2}#seModelForge [role=status]{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;color:#aeeed9}#seModelForge [data-error=true]{color:#ffc5cb}#seModelForgeBubble{position:fixed;z-index:2147482001;width:48px;height:48px;min-width:48px;padding:0;border-radius:50%;font-size:21px;font-weight:600;touch-action:none;box-shadow:0 0 14px #b480ed80;user-select:none}'+
  '@media(min-width:681px){#seModelForge{left:auto;right:12px;top:50%;transform:translateY(-50%);width:min(520px,42vw);max-height:80dvh}}@media(max-width:680px){#seModelForge{left:50%;top:auto;bottom:10px;transform:translateX(-50%);width:96vw;max-height:53dvh;gap:6px;padding:9px;border-radius:14px}#seModelForge textarea{height:clamp(85px,21dvh,200px);min-height:85px;resize:vertical;font-size:16px}#seModelForge header,#seModelForge footer{gap:5px}#seModelForge footer button{padding:4px 7px;min-height:40px;font-size:12px}#seModelForge [role=status]{font-size:11px}}@media (pointer:coarse){#seModelForge textarea{font-size:16px!important}}#seModelForge .se-forge-progress{display:grid;gap:4px;color:#cfc3ff;font-size:12px}#seModelForge .se-forge-progress[hidden]{display:none!important}#seModelForge progress{width:100%;height:9px;accent-color:#b38afc}#seModelForge[aria-busy=true] button{opacity:.55;cursor:wait}#seModelForge .se-forge-pages{display:flex;align-items:center;gap:6px;font-size:11px}#seModelForge .se-forge-pages[hidden]{display:none!important}#seModelForge .se-forge-pages span{flex:1}#seModelForge textarea{contain:layout paint;overflow-anchor:none}';
  forgeDialog=make('section','',doc.body);forgeDialog.id='seModelForge';forgeDialog.setAttribute('role','dialog');forgeDialog.setAttribute('aria-label','Model Forge');forgeDialog.tabIndex=-1;forgeDialog.hidden=true;
  const head=make('header','',forgeDialog);make('strong','',head).textContent='§E · Model Forge';
  btn(head,'','−',()=>forgeSet('minimized')).setAttribute('aria-label','Minimize Model Forge');
  btn(head,'','×',()=>forgeSet('closed')).setAttribute('aria-label','Close Model Forge');
  make('div','',forgeDialog).textContent='Load the current native model, edit the complete JSON, then Apply scene. Nothing is generated or appended.';
  forgeInput=make('textarea','',forgeDialog);forgeInput.setAttribute('aria-label','Model Forge source');forgeInput.spellcheck=false;forgeInput.wrap='off';forgeInput.setAttribute('autocapitalize','off');forgeInput.setAttribute('autocomplete','off');forgeInput.value=JSON.stringify(forgeBlank,null,2);
  forgeInput.addEventListener('paste',event=>{
   const raw=event.clipboardData?.getData('text/plain');
   if(forgeBusy||!forgeFullPaste(raw))return;
   event.preventDefault();
   void forgeImport({name:'paste.json',size:new Blob([raw]).size,text:async()=>raw},true);
  });
  forgePageBar=make('div','se-forge-pages',forgeDialog);forgePageBar.hidden=true;
  forgePageBack=btn(forgePageBar,'','‹',()=>forgePageMove(-1));forgePageBack.setAttribute('aria-label','Previous source page');
  forgePageLabel=make('span','',forgePageBar);forgePageLabel.setAttribute('aria-live','polite');
  forgePageNext=btn(forgePageBar,'','›',()=>forgePageMove(1));forgePageNext.setAttribute('aria-label','Next source page');
  const foot=make('footer','',forgeDialog);
  btn(foot,'','Load',()=>forgeLoad());
  btn(foot,'','Replace source',()=>{forgeReplaceSource();if(!forgeBusy)forgeInput.focus({preventScroll:true})});
  const fileInput=make('input','',foot);fileInput.id='seModelForgeImportFile';fileInput.type='file';fileInput.accept='.json,application/json';fileInput.hidden=true;fileInput.setAttribute('aria-label','Import model JSON file');
  fileInput.addEventListener('change',()=>{const file=fileInput.files?.[0];fileInput.value='';void forgeImport(file)});
  btn(foot,'','Import JSON',()=>fileInput.click());
  btn(foot,'','Apply scene',forgeGenerate);
  btn(foot,'','Save source',()=>{try{const url=URL.createObjectURL(new Blob([forgeSource()],{type:'application/json'}));const a=make('a','',doc.body);a.href=url;a.download='model-forge.json';a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);forgeMessage('Source export requested.')}catch(e){forgeMessage(e.message,true)}});
  forgePreviousButton=btn(foot,'','Save previous source',()=>{if(forgePreviousSource===null)return;try{const url=URL.createObjectURL(new Blob([forgePreviousSource],{type:'application/json'}));const a=make('a','',doc.body);a.href=url;a.download='previous-model-forge.json';a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);forgeMessage('Previous source export requested. Active model unchanged.')}catch(e){forgeMessage(e.message,true)}});forgePreviousButton.hidden=true;
  btn(foot,'','Copy source',async()=>{try{await navigator.clipboard.writeText(forgeSource());forgeMessage('Source copied.')}catch(e){forgeMessage('Select the source and copy manually.',true)}});
  forgeProgress=make('div','se-forge-progress',forgeDialog);forgeProgress.hidden=true;
  forgeProgressText=make('div','',forgeProgress);forgeProgressText.setAttribute('aria-live','polite');
  const meter=make('progress','',forgeProgress);meter.max=3;meter.value=0;meter.setAttribute('aria-label','Scene apply progress');
  forgeStatus=make('div','',forgeDialog);forgeStatus.setAttribute('role','status');
  forgeBubble=btn(doc.body,'','§F',()=>{if(!forgeDrag?.moved){close(false);forgeSet('open')}});forgeBubble.id='seModelForgeBubble';forgeBubble.title='Drag or restore Model Forge';forgeBubble.setAttribute('aria-label','Restore Model Forge');forgeBubble.hidden=true;
  for(const el of [forgeDialog,forgeBubble]){el.addEventListener('pointerdown',e=>e.stopPropagation());el.addEventListener('click',e=>e.stopPropagation());el.addEventListener('keydown',e=>{e.stopPropagation();if(e.key==='Escape'){e.preventDefault();forgeSet('minimized')}})}
  forgeBubble.addEventListener('pointerdown',e=>{if(e.button!==0)return;const r=forgeBubble.getBoundingClientRect();forgeDrag={id:e.pointerId,x:e.clientX,y:e.clientY,dx:e.clientX-r.left,dy:e.clientY-r.top,moved:false};if(e.isTrusted)forgeBubble.setPointerCapture(e.pointerId)});
  forgeBubble.addEventListener('pointermove',e=>{if(forgeDrag?.id!==e.pointerId)return;if(Math.hypot(e.clientX-forgeDrag.x,e.clientY-forgeDrag.y)>5)forgeDrag.moved=true;if(forgeDrag.moved)forgePlace(e.clientX-forgeDrag.dx,e.clientY-forgeDrag.dy)});
  forgeBubble.addEventListener('pointerup',e=>{if(forgeDrag?.id!==e.pointerId)return;if(forgeBubble.hasPointerCapture(e.pointerId))forgeBubble.releasePointerCapture(e.pointerId);setTimeout(()=>{forgeDrag=null},0)});
  forgeBubble.addEventListener('pointercancel',()=>{forgeDrag=null});
  window.addEventListener('resize',forgeSync);
  window.addEventListener('swyrl-forge-scene-change',forgeSync);
  window.addEventListener('swyrl-forge-native-edit',()=>{if(forgeBusy||!forgeInput||forgeMode!=='open')return;clearTimeout(forgeRefreshTimer);forgeRefreshTimer=setTimeout(()=>{try{forgeFollow(true)}catch(e){forgeMessage(e?.message||String(e),true)}},180)});
 }
 forgeSet('open');
}

function nativeItems(family=chosen){const p=panel();if(family==='Meshes'){const native=api()?.inspect()?.family===family?flyoutItems():(window.SWYRL_E_CONTEXT?.groups?.()?.[family]||[]).filter(n=>typeof n==='string'&&n.trim()).map(name=>({name,kind:'native'}));return [...primitiveItems(),...native]}if(family==='Studio')return [{name:'Model Forge',kind:'studio'},{name:'Studio controls',kind:'studio'},{name:'UV editor',kind:'studio',disabled:!p?.querySelector('#se355UVEditorOpen')},{name:'Mesh library',kind:'studio',disabled:!p?.querySelector('#se251ModelLibrary')},...(location.origin==='https://swrlz-engine.duckdns.org'?[{name:'Find tool',kind:'search',disabled:!window.SWYRL_E_TOOL_SEARCH_543?.open}]:[{name:'Account',kind:'account'},{name:'Projects',kind:'studio',disabled:!p?.querySelector('#se320ModelProjects')}])];if(family==='Transform')return [...(p?.querySelectorAll('#se320ModelTransform [data-se320-transform]')||[])].filter(b=>['move','rotate','scale'].includes(b.dataset.se320Transform)).map(b=>({name:b.dataset.se320Transform[0].toUpperCase()+b.dataset.se320Transform.slice(1),kind:'transform',key:b.dataset.se320Transform,disabled:b.disabled||b.getAttribute('aria-disabled')==='true',pressed:b.getAttribute('aria-pressed')==='true'}));if(api()?.inspect()?.family===family&&flyoutItems().length)return flyoutItems();if(family==='Sculpt'||family==='Topology')return meshOps.map(([kind,name])=>({name,kind}));const names=window.SWYRL_E_CONTEXT?.groups?.()?.[family]||[];return [...new Set(names.filter(n=>typeof n==='string'&&n.trim()))].map(name=>({name,kind:'native'}))}
function availableFamilies(){return families.filter(family=>nativeItems(family).length>0)}
function labelButton(b,name){b.textContent='';const label=make('span','se-wheel-label',b);label.textContent=name;b.title=name;return label}
function fitLabels(){if(!open)return;for(const label of stage.querySelectorAll('.se-wheel-label')){label.style.fontSize='';let size=parseFloat(getComputedStyle(label).fontSize);while(label.clientWidth&&label.scrollWidth>label.clientWidth+1&&size>10){size-=.5;label.style.fontSize=size+'px'}}}
function renderCats(){categoryRing.replaceChildren();const available=availableFamilies();available.forEach((family,i)=>{const b=btn(categoryRing,'se-wheel-category',family,()=>selectFamily(family));labelButton(b,family);const icon=make('span','se-wheel-category-icon');icon.textContent=icons[families.indexOf(family)];icon.setAttribute('aria-hidden','true');b.prepend(icon);b.dataset.family=family;b.setAttribute('aria-pressed',String(family===chosen));place(b,i,available.length,42);});fitLabels()}
function selectFamily(family){
 if(pending()){status('Apply or cancel the geometry preview first.');return}
 if(!api()?.inspect()){status('Native modeling tools are not ready.');return}
 chosen=family;page=0;renderCats();renderTools();categoryRing.querySelector('[data-family="'+family+'"]')?.focus({preventScroll:true});status(nativeItems().length?family+' · choose a tool':'No tools currently available in '+family);
}
function selectTool(item){
 if(pending()){status('Apply or cancel the geometry preview first.');return}
 const a=api();const native=nativeItems().find(x=>x.name===item.name&&x.kind===item.kind);
 if(!native||native.disabled||!a?.inspect()){status('Tool is no longer available. Reopen its category.');return}
 if(item.kind==='primitive'){const workshop=window.SWYRL_ENGINE_MODEL_WORKSHOP;const result=workshop?.create(native.key);if(!result?.ok){status(result?.reason||result?.error||'Unable to create mesh.');return}close();window.SWYRL_ENGINE_MODEL_CAMERA?.frame?.('selected');return}
 if(item.kind==='search'){close();window.SWYRL_E_TOOL_SEARCH_543?.open?.();return}
 if(item.kind==='account'){close();document.dispatchEvent(new Event('swrlz:open-account'));return}
 if(item.kind==='studio'){if(item.name==='Model Forge'){forgeOpen();return}close();if(item.name==='Mesh library'){toggleLibrary();return}const head=panel()?.querySelector('.atelier-head');if(item.name==='Studio controls'){head?.setAttribute('data-se-wheel-studio-open','true');head?.querySelector('#se496ModeTabs button')?.focus({preventScroll:true});return}const target=panel()?.querySelector(item.name==='Projects'?'#se320ModelProjects':'#se355UVEditorOpen');target?.click();return}
 if(item.kind==='transform'){const b=panel()?.querySelector('#se320ModelTransform [data-se320-transform="'+native.key+'"]');if(!b||b.disabled){status('Select an editable mesh first.');return}b.click();if(b.getAttribute('aria-pressed')==='true'){close();return}requestAnimationFrame(()=>{if(!open)return;if(b.getAttribute('aria-pressed')==='true')close();else status('Native gizmo not active. Check selection.');});return}
 if(a.inspect().family!==chosen)a.chooseFamily(chosen);
 const actual=flyoutItems().find(x=>x.name===item.name&&x.kind===item.kind);
 if(a.inspect()?.family!==chosen||!actual||actual.disabled){status('Native tool unavailable. Check its prerequisites.');renderTools();return}
 a.chooseTool(actual.name,actual.kind);
 if(a.inspect()?.tool!==item.name){status('Native tool did not activate. Check its prerequisites.');return}
 close(false);
 // Focus the native operation settings when present, otherwise restore the launcher.
 const target=panel()?.querySelector('#se474SpecificModes button:not([disabled])');if(target&&target.getClientRects().length)target.focus({preventScroll:true});else launch?.focus({preventScroll:true});
}
function renderTools(){toolRing.replaceChildren();const items=chosen?nativeItems():[];const size=4,pages=Math.max(1,Math.ceil(items.length/size));page=Math.min(page,pages-1);const active=api()?.inspect()?.tool;
 items.slice(page*size,(page+1)*size).forEach((item,i)=>{const b=btn(toolRing,'se-wheel-tool',item.name,()=>selectTool(item));labelButton(b,item.name);if(item.kind==='primitive'){b.dataset.primitive=item.key;const art=doc.createElementNS('http://www.w3.org/2000/svg','svg');art.setAttribute('viewBox','0 0 64 64');art.setAttribute('aria-hidden','true');art.classList.add('se-wheel-primitive-art');art.innerHTML=item.art.replaceAll('se561SphereGradient','seWheelSphereGradient');b.prepend(art);}b.disabled=item.disabled;b.setAttribute('aria-pressed',String(item.pressed===true||(item.kind!=='transform'&&active===item.name)));place(b,i,4,19,0)});
 if(pages>1){const b=btn(toolRing,'se-wheel-page',(page+1)+' / '+pages+' · Next',()=>{page=(page+1)%pages;renderTools();toolRing.querySelector('.se-wheel-page')?.focus({preventScroll:true})});b.setAttribute('aria-label','Next tool page')}
 fitLabels();
}
  function dragon(t){
    if(!geometry)return;
    const {cx,cy,rx1,ry1}=geometry;const points=[];
    for(let i=0;i<=100;i++){const a=(-165+i*330/100)*Math.PI/180, wave=Math.sin(a*6+t)*Math.min(9,rx1*.075)*Math.sin(Math.PI*i/100);points.push([cx+(rx1+wave)*Math.sin(a),cy-(ry1+wave)*Math.cos(a)])}
    const d=points.map((p,i)=>(i?"L":"M")+p[0].toFixed(2)+" "+p[1].toFixed(2)).join(" ");
    for(const c of [".sw-dragon-glow",".sw-dragon-spine"])svg.querySelector(c).setAttribute("d",d);
    const edges=[[],[]];for(let i=0;i<points.length;i++){const p=points[i],a=points[Math.max(0,i-1)],b=points[Math.min(100,i+1)],dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy)||1,thick=1+9*Math.pow(i/100,.75)+1.5*Math.sin(i*.23+t)*Math.sin(Math.PI*i/100);edges[0].push([p[0]-dy/len*thick,p[1]+dx/len*thick]);edges[1].push([p[0]+dy/len*thick,p[1]-dx/len*thick])}const shape=edges[0].concat(edges[1].reverse()).map((p,i)=>(i?"L":"M")+p.map(x=>x.toFixed(2)).join(" ")).join(" ")+"Z";svg.querySelector(".sw-dragon-body").setAttribute("d",shape);
    const tip=points.at(-1),prev=points.at(-3),ang=Math.atan2(tip[1]-prev[1],tip[0]-prev[0])*180/Math.PI;
    svg.querySelector(".sw-dragon-head").setAttribute("transform","translate("+tip.join(" ")+") rotate("+ang+") scale(1.04)");
    const scales=svg.querySelector(".sw-dragon-scales");if(!scales.childNodes.length){for(let i=4;i<98;i+=3){const p=doc.createElementNS(svg.namespaceURI,"path");p.setAttribute("d","M-7 3 Q-4 -7 1 -10 L3 -3 8 1 Q1 -1 -7 3Z");scales.append(p)}}
    [...scales.children].forEach((s,k)=>{const i=4+k*3,p=points[i],a=points[i+1],angle=Math.atan2(a[1]-p[1],a[0]-p[0])*180/Math.PI;s.setAttribute("transform","translate("+p.join(" ")+") rotate("+angle+") scale("+(.35+.65*i/100)+")")});
  }

function layout(){const w=stage.clientWidth;if(!w)return;geometry={cx:w/2,cy:w/2,rx1:w*.32,ry1:w*.32};svg.setAttribute('viewBox','0 0 '+w+' '+w);const aura=svg.querySelector('.sw-aura');for(const [k,v] of Object.entries({cx:w/2,cy:w/2,rx:w/2,ry:w/2}))aura.setAttribute(k,v);for(const [cl,r] of [['.sw-guide',w*.32],['.sw-outer-guide',w*.42]])svg.querySelector(cl).setAttribute('d','M'+w/2+' '+(w/2-r)+'a'+r+' '+r+' 0 1 1 0 '+(r*2)+'a'+r+' '+r+' 0 1 1 0 '+(-r*2));dragon(0);fitLabels()}
function tick(t){if(!open)return;if(t-last>33){last=t;dragon(t*.0016)}frame=requestAnimationFrame(tick)}
function show(){if(forgeBusy||open||!activeModel()||!api()?.inspect())return;if(forgeMode==='open')forgeSet('minimized');panel()?.querySelector('.atelier-head')?.removeAttribute('data-se-wheel-studio-open');open=true;forgeSync();overlay.hidden=false;overlay.inert=false;launch.setAttribute('aria-expanded','true');const s=api().inspect();const available=availableFamilies();chosen=chosen==='Transform'&&available.includes(chosen)?chosen:available.includes(s.family)?s.family:available[0]||'';page=0;renderCats();renderTools();status(chosen?'Choose a tool or category':'Choose a modeling category');hub.focus({preventScroll:true});layout();if(!reduce())frame=requestAnimationFrame(tick)}
function close(focus=true){if(!open)return;open=false;forgeSync();cancelAnimationFrame(frame);frame=0;overlay.hidden=true;overlay.inert=true;launch?.setAttribute('aria-expanded','false');if(focus&&activeModel())launch?.focus({preventScroll:true})}
function syncDock(p){const dock=p?.querySelector('.atelier-viewport-controls');if(dock===dockTarget)return;dockObserver?.disconnect();dockTarget=dock;if(!dock)return;const update=()=>{const height=Math.ceil(dock.getBoundingClientRect().height);p.style.setProperty('--se-wheel-dock-reserve',(height+12)+'px')};update();if(typeof ResizeObserver!=='undefined'){dockObserver=new ResizeObserver(update);dockObserver.observe(dock)}}
function mount(){const p=panel(),head=p?.querySelector('.atelier-head');if(!head||!api()?.inspect())return;syncDock(p);forgeSync();if(owner===p&&launch?.isConnected){const hidden=!activeModel(p);if(crown.hidden!==hidden)crown.hidden=hidden;if(launch.hidden!==hidden)launch.hidden=hidden;if(hidden){close(false);head.removeAttribute('data-se-wheel-studio-open')}const mode=api()?.inspect()?.tool||'Modeling';if(crownStatus.textContent!==mode)crownStatus.textContent=mode;return}
 close(false);crown?.remove();launch?.remove();owner=p;crown=make('div','se-wheel-crown');crown.id='seModelWheelCrown';head.prepend(crown);const art=doc.createElementNS('http://www.w3.org/2000/svg','svg');art.setAttribute('class','se-wheel-crown-art');art.setAttribute('viewBox','0 0 400 72');art.setAttribute('preserveAspectRatio','none');art.setAttribute('aria-hidden','true');art.innerHTML="<defs><linearGradient id=\"seWheelCrownLight\"><stop stop-color=\"#72dfff\" stop-opacity=\".15\"/><stop offset=\".32\" stop-color=\"#9b6cff\" stop-opacity=\".7\"/><stop offset=\".5\" stop-color=\"#f3d2ff\"/><stop offset=\".72\" stop-color=\"#9e76ff\" stop-opacity=\".65\"/><stop offset=\"1\" stop-color=\"#76ebff\" stop-opacity=\".15\"/></linearGradient></defs><g fill=\"none\" stroke-linecap=\"round\"><path class=\"sw-crown-bloom\" d=\"M4 14 Q52 8 112 8 C170 8 165 51 200 51 C235 51 230 8 288 8 Q350 8 396 14\"/><path class=\"sw-crown-ribbon\" d=\"M4 14 Q52 8 112 8 C170 8 165 51 200 51 C235 51 230 8 288 8 Q350 8 396 14\"/><path class=\"sw-crown-thread\" d=\"M23 4 C108 21 140 -8 170 22 Q200 72 230 22 C260 -8 292 21 377 4\"/><path class=\"sw-crown-orbit\" d=\"M153 30 A47 35 0 0 0 247 30 M144 32 A56 42 0 0 0 256 32\"/><path class=\"sw-crown-wing\" d=\"M38 9 C84 4 103 -11 145 4 S178 45 200 51 M362 9 C316 4 297 -11 255 4 S222 45 200 51\"/><path class=\"sw-crown-wing-light\" d=\"M80 5 C118 -13 141 -3 159 16 S181 49 200 51 M320 5 C282 -13 259 -3 241 16 S219 49 200 51\"/><path class=\"sw-crown-titleline\" d=\"M39 53 H149\"/><path class=\"sw-crown-current\" d=\"M39 53 H102\"/><circle cx=\"200\" cy=\"63\" r=\"1.8\" fill=\"#a9efff\" stroke=\"none\"/><path d=\"M200 67 l2 2 -2 2 -2 -2Z\" fill=\"#dfc9ff\" stroke=\"none\"/></g>";crown.append(art);const label=btn(crown,'se-wheel-crown-name','',toggleLibrary);label.setAttribute('aria-label','Toggle mesh library');label.setAttribute('aria-controls','se251ModelLibrary');if(!p.dataset.seWheelLibrary)p.dataset.seWheelLibrary='closed';label.setAttribute('aria-expanded',String(p.dataset.seWheelLibrary==='open'));const mark=make('span','se-wheel-crown-mark',label);mark.textContent='◈';mark.setAttribute('aria-hidden','true');const title=make('span','',label);title.textContent='Model Studio';const chevron=make('span','se-wheel-crown-chevron',label);chevron.textContent='⌄';chevron.setAttribute('aria-hidden','true');label.title='Toggle mesh library';launch=btn(location.origin==='https://swrlz-engine.duckdns.org'?doc.body:crown,'','§',show);if(location.origin==='https://swrlz-engine.duckdns.org')launch.dataset.se566Context='true';crownStatus=make('div','se-wheel-crown-status',crown);crownStatus.textContent=api()?.inspect()?.tool||'Modeling';p.dataset.seWheelChrome='true';crown.hidden=!activeModel(p);launch.id='seModelWheelLaunch';launch.setAttribute('aria-label','Open Modeling §wheelie');launch.setAttribute('aria-expanded','false');launch.setAttribute('aria-controls','seModelWheel');launch.hidden=!activeModel(p);
 if(overlay)return;
 overlay=make('div','',doc.body);overlay.id='seModelWheel';overlay.hidden=true;overlay.inert=true;overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-label','Modeling §wheelie');
 stage=make('div','se-wheel-stage',overlay);
 svg=doc.createElementNS('http://www.w3.org/2000/svg','svg');svg.classList.add('se-wheel-art');svg.setAttribute('aria-hidden','true');stage.append(svg);
   svg.innerHTML='<defs><linearGradient id="seWheelWyrm"><stop stop-color="#7255c8" stop-opacity=".12"/><stop offset=".35" stop-color="#9c69ed" stop-opacity=".52"/><stop offset=".8" stop-color="#d1acff" stop-opacity=".4"/><stop offset="1" stop-color="#76dbef" stop-opacity=".65"/></linearGradient><linearGradient id="seWheelHorn"><stop stop-color="#9b77ec" stop-opacity=".25"/><stop offset="1" stop-color="#a7efff" stop-opacity=".8"/></linearGradient><radialGradient id="seWheelCoreGlow"><stop stop-color="#9958ed" stop-opacity=".18"/><stop offset="1" stop-color="#9958ed" stop-opacity="0"/></radialGradient></defs><ellipse class="sw-aura" fill="url(#seWheelCoreGlow)"/><path class="sw-guide" fill="none"/><path class="sw-outer-guide" fill="none"/><path class="sw-dragon-glow" fill="none"/><path class="sw-dragon-body" fill="none"/><path class="sw-dragon-spine" fill="none"/><g class="sw-dragon-scales"></g><g class="sw-dragon-head"><path d="M-28 1 Q-20 -5 -19 -12 L-13 -9 -14 -18 -6 -12 Q0 -15 7 -10 L13 -8 22 -8 28 -4 32 1 28 5 18 6 15 9 7 8 -1 15 -8 9 -18 12 -13 4Z" fill="url(#seWheelHorn)" stroke="#cfb5ff" stroke-width="1.2" stroke-opacity=".92"/><path d="M-9 -10 Q-24 -18 -22 -30 Q-16 -23 -10 -20 L-4 -12 M3 -10 Q7 -25 19 -28 L13 -20 12 -12" fill="none" stroke="#cbb4ff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M-6 -10 -11 -20 -1 -12 M-15 1 -22 5 -15 8 M-3 8 -9 19 0 13" fill="#b8a1f9" fill-opacity=".55" stroke="#d7c0ff" stroke-width=".7"/><path d="M7 -4 15 -5 12 0 7 -1Z" fill="#bdf7ff"/><path d="M11 -4 11 -1" stroke="#18223b" stroke-width="1.2"/><path d="M18 2 28 1 M22 -3 24 -3 M12 6 18 5" stroke="#e4d5ff" stroke-opacity=".8" stroke-width=".9" stroke-linecap="round"/><path d="M24 4 Q41 14 46 5 M20 7 Q33 24 48 17 M-2 11 Q-1 22 -10 26" fill="none" stroke="#a6dff4" stroke-opacity=".75" stroke-width="1.2"/></g>';
 categoryRing=make('div','se-wheel-categories',stage);toolRing=make('div','se-wheel-tools',stage);hub=btn(stage,'se-wheel-hub','§',()=>close());hub.setAttribute('aria-label','Close Modeling §wheelie');info=make('div','se-wheel-feedback',stage);info.id='seModelWheelFeedback';info.setAttribute('role','status');overlay.setAttribute('aria-describedby',info.id);
 overlay.addEventListener('pointerdown',e=>e.stopPropagation());overlay.addEventListener('click',e=>{e.stopPropagation();if(e.target===overlay)close()});
 overlay.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}if(e.key==='Tab'){const b=[...overlay.querySelectorAll('button:not(:disabled)')];if(!b.length)return;if(e.shiftKey&&doc.activeElement===b[0]){e.preventDefault();b.at(-1).focus()}else if(!e.shiftKey&&doc.activeElement===b.at(-1)){e.preventDefault();b[0].focus()}}});
 window.addEventListener('resize',()=>{if(open)layout()});
}
function schedule(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;mount()})}
function init(){observer=new MutationObserver(records=>{if(!owner?.isConnected||!launch?.isConnected||records.some(r=>r.type==='attributes'&&(r.target===owner||r.target.contains(owner))))schedule()});observer.observe(doc.body,{childList:true,subtree:true,attributes:true,attributeFilter:['data-se496-studio','hidden','class']});mount()}
if(doc.readyState==='loading')doc.addEventListener('DOMContentLoaded',init,{once:true});else init();
window.SWYRL_ENGINE_MODEL_WHEELIE=Object.freeze({version:'SE566-contextual-modeling-wheel',open:show,close,inspect:()=>({forgeMode,open,category:chosen,page,availableFamilies:availableFamilies(),native:api()?.inspect()||null})});
})();
