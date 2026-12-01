#!/usr/bin/env python3
"""Add optional Codex navigation to the exact live engine HTML only."""
import hashlib,json,sys
from pathlib import Path
from ovh_engine_account_delivery import meta,once,R,U,MODULE
BASE_HTML="fd21bf0526571c7cc7b2772d934bf676291fa6ddc0c4371543f34a099fa47005"
BASE_MODULE="880f898c628a60248adfc2f59834d797651abbd1396b1d415b0420526cb9d08e"
LINK="https://swrlz-chat.duckdns.org:8443/forge/agent"
START='<button id="se476SignIn" type="button" class="se476-primary">Sign in with Google</button>'
LINK_HTML='<a id="seAgentStartupLink" class="se-agent-link" href="'+LINK+'" target="_blank" rel="noopener noreferrer">Connect Codex <span>· optional</span></a>'
DIALOG='''<dialog id="seAgentAccountDialog" aria-labelledby="seAgentTitle">
 <div class="se-agent-account">
  <div class="se-agent-eyebrow">§E · §C · ACCOUNT</div>
  <h2 id="seAgentTitle">Account &amp; connections</h2>
  <p id="seAgentGoogleStatus" role="status">Checking shared Google account…</p>
  <button type="button" id="seAgentGoogleSignIn">Sign in with Google</button>
  <a class="se-agent-link" id="seAgentManage" href="'''+LINK+'''" target="_blank" rel="noopener noreferrer">Connect Codex / manage connected agents</a>
  <p>Optional project-scoped access. Review permissions and revoke connections at any time. Normal Google login is independent.</p>
  <form method="dialog"><button>Back to studio</button></form>
 </div>
</dialog>
<style>
#seAgentAccountDialog{color:#f4ecff;background:#1c1729;border:1px solid #9e7bc5;border-radius:22px;padding:0;width:min(480px,calc(100vw - 32px));max-height:calc(100dvh - 32px);box-sizing:border-box;box-shadow:0 0 30px #8a5fdc50;overflow:auto}
#seAgentAccountDialog::backdrop{background:#090817b8;backdrop-filter:blur(5px)}
.se-agent-account{padding:24px;display:grid;gap:12px}.se-agent-account h2,.se-agent-account p{margin:0}.se-agent-account p{color:#cbc1dd;line-height:1.45;font-size:14px}
.se-agent-eyebrow{color:#bca6e7;font-size:11px;letter-spacing:.13em}
.se-agent-link,#seAgentAccountDialog button{display:flex;align-items:center;justify-content:center;min-height:44px;box-sizing:border-box;border:1px solid #9275bf;border-radius:12px;background:linear-gradient(145deg,#302346,#20283f);color:#eadbff;font:600 14px/1.35 system-ui,sans-serif;text-decoration:none;padding:10px;text-align:center;gap:6px;cursor:pointer}
.se-agent-link span{font-weight:400;color:#c7b6e3}#seAgentGoogleSignIn[hidden]{display:none!important}#seAgentAccountDialog form button{width:100%}
.se-agent-link:focus-visible,#seAgentAccountDialog button:focus-visible{outline:2px solid #9ce6ff;outline-offset:3px}
</style>
<script id="seAgentAccountController">
(()=>{"use strict";const d=document.getElementById("seAgentAccountDialog"),b=document.getElementById("seAgentGoogleSignIn"),s=document.getElementById("seAgentGoogleStatus");
let timer=0;
const refresh=()=>{const api=window.SWYRL_ENGINE_STARTUP_ACCOUNT_476;const connected=api?.connected?.()===true;const ready=api?.ready?.()===true;s.textContent=connected?"Google account connected to §E and §C":ready?"Google account not connected":"Account service connecting…";b.hidden=connected;b.disabled=!ready;};
document.addEventListener("swrlz:open-account",()=>{refresh();if(!d.open)d.showModal();clearInterval(timer);timer=setInterval(refresh,500);});
d.addEventListener("close",()=>clearInterval(timer));
b.addEventListener("click",()=>{const api=window.SWYRL_ENGINE_STARTUP_ACCOUNT_476;if(api?.ready?.())api.signIn();});
})();
</script>'''
def main():
    p=R/"manifest.json";m=json.loads(p.read_text())
    assert m["qaOnly"] is False and m["assets"][MODULE]["sha256"]==BASE_MODULE
    assert m["assets"]["modeler.html"]["sha256"]==BASE_HTML
    for rel,rec in m["assets"].items():assert meta((R/"overlay"/rel).read_bytes())==rec,rel
    up=U/"manifest.json";u=json.loads(up.read_text())
    u["assets"]={**u["assets"],**u.pop("unchangedAssets",{})}
    assert u["assets"]==m["requiredStarterAssets"]
    for rel,rec in u["assets"].items():assert meta((U/"overlay"/rel).read_bytes())=={k:rec[k] for k in ("bytes","sha256")}
    up.write_text(json.dumps(u,indent=2)+"\n")
    wheel=Path("projects/swrlz-forge-moba/runtime/model_wheelie_candidate.js").read_text()
    old="if(family==='Studio')return [{name:'Studio controls',kind:'studio'},"
    new="if(family==='Studio')return [{name:'Account',kind:'account'},{name:'Studio controls',kind:'studio'},"
    patched=once(wheel,old,new)
    anchor=" if(item.kind==='studio'){close();"
    patched=once(patched,anchor," if(item.kind==='account'){close();document.dispatchEvent(new Event('swrlz:open-account'));return}\n"+anchor)
    for page in ("index.html","modeler.html"):
        f=R/"overlay"/page;s=f.read_text()
        s=once(s,START,START+"\n"+LINK_HTML)
        s=once(s,wheel,patched)
        s=once(s,"</body>",DIALOG+"\n</body>")
        data=s.encode();f.write_bytes(data);m["assets"][page]=meta(data)
    m["priorBrowserReceipt"]=m["browserReceipt"];m["qaOnly"]=True
    m["browserReceipt"]={"realStarterCard":False,"errors":["Account shortcut Chromium QA pending"]}
    m["accountBridge"]["optionalAgentShortcuts"]={"startup":True,"studio":True,"normalLoginIndependent":True}
    m["sourceCommit"]=sys.argv[1];m["browserRun"]=int(sys.argv[2])
    p.write_text(json.dumps(m,indent=2)+"\n")
    print("SWRLZ_ENGINE_AGENT_SHORTCUT_CANDIDATE",m["assets"]["modeler.html"]["sha256"])
if __name__=="__main__":main()
