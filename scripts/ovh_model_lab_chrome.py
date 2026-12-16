"""Shared Model/Rigging/Pose/Animation lab chrome for the sealed native runtime.

Only exact production anchors are changed; repeated application is idempotent.
"""
import re

MODULE = [
    ("const modes=[\"model\",\"rig\",\"animate\"]", "const modes=[\"model\",\"rig\",\"pose\",\"animate\"]"),
    ("[[\"model\",\"Model\"],[\"rig\",\"Rigging\"],[\"animate\",\"Animation\"]]", "[[\"model\",\"Model\"],[\"rig\",\"Rigging\"],[\"pose\",\"Pose Lab\"],[\"animate\",\"Animation\"]]"),
    ("[\"model\",\"rig\",\"animate\"].includes(saved.studioMode)", "[\"model\",\"rig\",\"pose\",\"animate\"].includes(saved.studioMode)"),
    ("native.hidden=active===\"model\"||!valid;if(valid&&active!==\"model\")native.open=true", "native.hidden=active===\"model\"||active===\"pose\"||!valid;if(valid&&(active===\"rig\"||active===\"animate\"))native.open=true"),
    ("$2(\"se496GoRig\").hidden=active!==\"animate\"", "$2(\"se496GoRig\").hidden=active!==\"animate\"&&active!==\"pose\""),
    ("if(active===\"animate\"&&next!==\"animate\")se220Playing=false;active=next;install2();se220RigRefresh();update();", "if(active===\"animate\"&&next!==\"animate\")se220Playing=false;if(active!==next){if(sePoseLab)sePoseLab.close();panel.dataset.seLabControls=\"closed\";panel.querySelector(\".atelier-head\")?.removeAttribute(\"data-se-wheel-studio-open\")}active=next;install2();se220RigRefresh();update();if(next===\"pose\"&&se220RigAvailable()&&!sePoseLab)sePoseLabShow();"),
    ("[\"rig\",\"animate\"].includes(mode())", "[\"rig\",\"pose\",\"animate\"].includes(mode())"),
    ("{id:\"animate\",title:\"Animation\",preview:\"Poses, keyframes and animation clips\",detail:\"Studio\"},", "{id:\"pose\",title:\"Pose Lab\",preview:\"Joint poses, pose library and transition previews\",detail:\"Studio\"},\n      {id:\"animate\",title:\"Animation\",preview:\"Keyframes, playback and animation clips\",detail:\"Studio\"},"),
    ("[\"rig\",\"animate\"].includes(m)", "[\"rig\",\"pose\",\"animate\"].includes(m)"),
    ("[\"modeler\",\"rig\",\"animate\"].includes(id)", "[\"modeler\",\"rig\",\"pose\",\"animate\"].includes(id)"),
    ("rig:[[\"Create rig\"", "rig:[[\"Lab controls\",\"#seLabControls\",\"⚙\"],[\"Create rig\""),
    ("animate:[[\"Delete key\"", "pose:[[\"Pose controls\",\"#sePoseLabOpen\",\"◇\"],[\"Save pose\",\"#sePoseLab [data-pl=save]\",\"＋\"],[\"Neutral\",\"#sePoseLab [data-pl=neutral]\",\"○\"],[\"Mirror\",\"#sePoseLab [data-pl=mirror]\",\"⇄\"],[\"Undo\",\"#sePoseLab [data-pl=undo]\",\"↶\"]],\n      animate:[[\"Lab controls\",\"#seLabControls\",\"⚙\"],[\"Delete key\""),
    ("if(mode===\"modeler\"&&visible(modelCrown))", "if([\"modeler\",\"rig\",\"pose\",\"animate\"].includes(mode)&&visible(modelCrown))"),
]
HTML = [
    ("function toggleLibrary(){const p=panel();if(!p)return;", "function toggleLibrary(){const p=panel();if(!p)return;if(p.dataset.se496Studio!=='model'){const h=p.querySelector('.atelier-head');if(h)h.toggleAttribute('data-se-lab-header-open');h?.setAttribute('data-se-wheel-studio-open',h.hasAttribute('data-se-lab-header-open')?'true':'false');return;}"),
    ("function activeModel(p=panel()){", "function activeLab(p=panel()){if(!p||p.hidden||!['model','rig','pose','animate'].includes(p.dataset.se496Studio))return false;const s=getComputedStyle(p);return s.display!=='none'&&s.visibility!=='hidden'&&p.getClientRects().length>0}\nfunction activeModel(p=panel()){"),
    ("const hidden=!activeModel(p);if(crown.hidden!==hidden)crown.hidden=hidden;if(launch.hidden!==hidden)launch.hidden=hidden;if(hidden){close(false);head.removeAttribute('data-se-wheel-studio-open')}", "const hidden=!activeModel(p),labHidden=!activeLab(p);if(crown.hidden!==labHidden)crown.hidden=labHidden;if(launch.hidden!==hidden)launch.hidden=hidden;if(hidden)close(false);const labMode=p.dataset.se496Studio,labButton=crown.querySelector('#seLabControls'),label=crown.querySelector('.se-wheel-crown-name'),title=label?.querySelector('span:not(.se-wheel-crown-mark):not(.se-wheel-crown-chevron)');if(labButton){labButton.hidden=labMode==='model';const opened=labMode==='pose'?!!window.SWYRL_ENGINE_POSE_LAB?.inspect()?.open:p.dataset.seLabControls==='open';const caption=opened?'HIDE TOOLS':'LAB TOOLS';if(labButton.textContent!==caption)labButton.textContent=caption;labButton.setAttribute('aria-expanded',String(opened))}const labTitle=({rig:'Rigging Lab',pose:'Pose Lab',animate:'Animation Lab'})[labMode]||'Model Studio';if(title&&title.textContent!==labTitle)title.textContent=labTitle;if(label){const isModel=labMode==='model';label.setAttribute('aria-label',isModel?'Toggle mesh library':'Toggle studio navigation and settings');label.setAttribute('aria-controls',isModel?'se251ModelLibrary':'se496ModeTabs');label.setAttribute('aria-expanded',String(isModel?p.dataset.seWheelLibrary==='open':head.getAttribute('data-se-wheel-studio-open')==='true'));label.title=isModel?'Toggle mesh library':'Toggle studio navigation and settings'}"),
    ("crownStatus.textContent=api()?.inspect()?.tool||'Modeling';p.dataset.seWheelChrome='true';crown.hidden=!activeModel(p);", "crownStatus.textContent=api()?.inspect()?.tool||'Modeling';const labButton=btn(crown,'se-lab-tools','LAB TOOLS',()=>{const m=p.dataset.se496Studio;if(m==='pose'){if(!document.getElementById('sePoseLabOpen')?.disabled)document.getElementById('sePoseLabOpen')?.click();return;}p.dataset.seLabControls=p.dataset.seLabControls==='open'?'closed':'open';});labButton.id='seLabControls';labButton.hidden=p.dataset.se496Studio==='model';labButton.setAttribute('aria-label','Toggle lab controls');labButton.setAttribute('aria-expanded','false');p.dataset.seWheelChrome='true';crown.hidden=!activeLab(p);"),
]
CSS = "\n/* SE lab chrome: one crown, one viewport, contextual controls on demand. */\n#seLabControls[hidden]{display:none!important}\n#seModelWheelCrown #seLabControls{grid-column:3;grid-row:1;justify-self:end;max-width:100%;min-height:44px;padding:8px 12px;border:1px solid #8ca4cd99;border-radius:22px;background:#151d35;color:#b5efff;font:600 12px/1.1 ui-monospace,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\nhtml #modelAtelierPanel[data-se496-studio]:not([data-se496-studio=model]) .atelier-head:not([data-se-wheel-studio-open=true])>#se355UVEditorOpen{display:none!important}\nhtml #modelAtelierPanel#modelAtelierPanel:is([data-se496-studio=rig],[data-se496-studio=animate])[data-se-lab-controls=closed] #modelAtelierRigStudio{display:none!important}\nhtml #modelAtelierPanel#modelAtelierPanel[data-se496-studio=pose] #modelAtelierRigStudio{display:none!important}\nhtml #modelAtelierPanel#modelAtelierPanel:is([data-se496-studio=rig],[data-se496-studio=animate]) #modelAtelierRigStudio:not([hidden]){top:8px!important;right:8px!important;width:min(340px,48%)!important;max-height:calc(100% - 16px)!important;border-radius:14px!important;background:#141b32f5!important;border:1px solid #a88bd0!important;box-shadow:0 6px 24px #080819b0}\nhtml #modelAtelierPanel.se187-modeler-page[data-se320-ui][data-se251-layout=desktop][data-se496-studio=pose] .atelier-body{display:grid!important;grid-template-columns:0px minmax(0,1fr) 0px 0px!important}\nhtml #modelAtelierPanel[data-se320-ui][data-se251-layout=compact][data-se496-studio=pose] .atelier-body{display:grid!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:minmax(0,1fr) 0px 0px!important}\nhtml #modelAtelierPanel[data-se496-studio=pose] :is(#modelAtelierToolRail,.atelier-inspector,#se251ModelLibrary,#se251-split-model-left,#se251-split-model-right,#se474ToolFlyout,#se320ModelTransform){display:none!important;pointer-events:none!important}\n@media(max-width:680px),(any-pointer:coarse) and (max-width:1100px){\n#seModelWheelCrown #seLabControls{font-size:clamp(10px,2.3vw,18px);padding:6px 8px;min-height:40px}\nhtml #modelAtelierPanel#modelAtelierPanel:is([data-se496-studio=rig],[data-se496-studio=animate]) #modelAtelierRigStudio:not([hidden]){top:auto!important;right:8px!important;bottom:calc(var(--se-wheel-dock-reserve,52px) + 8px)!important;width:calc(100% - 16px)!important;max-height:min(46dvh,calc(100% - 90px))!important;overflow:auto!important}\n}\n"

def replace_once(source, old, new):
    if new in source:
        return source
    assert source.count(old) == 1, ('Lab chrome anchor', old[:160], source.count(old))
    return source.replace(old, new, 1)

def patch_module(source):
    for old, new in MODULE:
        source = replace_once(source, old, new)
    return source

def patch_html(source):
    for old, new in HTML:
        source = replace_once(source, old, new)
    if '/* SE lab chrome: one crown' in source:
        return source
    start = source.index('const css=`', source.index('id="seModelWheel'))
    end = source.index('`;', start)
    original = source[start:end]
    old = '[data-se496-studio=model]'
    new = ':is([data-se496-studio=model],[data-se496-studio=rig],[data-se496-studio=pose],[data-se496-studio=animate])'
    def shared(line):
        if old not in line:
            return line
        if ' .atelier-head:not([data-se-wheel-studio-open=true])>:not(.se-wheel-crown)' in line:
            return line.replace(old, new)
        if 'se355UVEditorOpen' not in line and (re.search(r' \.atelier-head(?:\{|>\.se-wheel-crown)', line) or '.atelier-viewport-controls' in line or '>.se187-model-tabs' in line or '.se430-camera-orientation' in line):
            return line.replace(old, new)
        return line
    changed = '\n'.join(map(shared, original.split('\n')))
    assert changed != original, 'Shared crown CSS anchors missing'
    return source[:start] + changed + CSS + source[end:]
