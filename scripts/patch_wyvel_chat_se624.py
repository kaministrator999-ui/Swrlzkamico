from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:])
s=src.read_text()
assert s.count('</head>')==1
assert s.count('id="seWyvelNamingPresentation"')==1
assert 'id="seWyvelChatDockClearance"' not in s
assert s.count("setProperty('--se-wyvel-dock-bottom'")==1
css='''
<style id="seWyvelChatDockClearance">
/* Model Studio portrait: use the same measured lower control rail clearance as §wyvel Tools.
   Leave landscape, desktop, game, Chat panel, and user-positioned controls unchanged. */
@media(max-width:699px) and (orientation:portrait){
 html:has(#modelAtelierPanel:not([hidden])) #seChatToggle:not([data-se565-positioned]){
  /* Reserve the 112px orientation widget plus its 9px right inset and 11px gap. */
  right:calc(132px + env(safe-area-inset-right,0px))!important;
  bottom:max(calc(84px + env(safe-area-inset-bottom,0px)),var(--se-wyvel-dock-bottom,84px))!important;
 }
}
</style>
'''
dst.write_text(s.replace('</head>',css+'</head>',1))
