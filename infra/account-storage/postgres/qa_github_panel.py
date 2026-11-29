#!/usr/bin/env python3
"""Isolated Chromium check of exact live panel markup and handlers, synthetic data only."""
import base64,re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
s=Path(sys.argv[1]).read_text()
start=s.index('<div class="github-connect" id="githubConnection"')
depth=0;end=None
for m in re.finditer(r"<div\b[^>]*>|</div\s*>",s[start:],re.I):
    depth+=-1 if m.group().startswith("</") else 1
    if depth==0:
        end=start+m.end();break
assert end is not None
panel=s[start:end]
js_start=s.index('const githubConnectStatus=document.getElementById("githubConnectStatus");')
last=s.index('githubDisconnectButton.addEventListener("click",async()=>{',js_start)
js_end=s.index("\n      });",last)+len("\n      });")
script=s[js_start:js_end]
styles="\n".join(re.findall(r"<style\b[^>]*>[\s\S]*?</style>",s,re.I))
fixture="""<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">"""+styles+"""</head><body style="margin:0;background:#071b2c;color:#d7efff"><main style="padding:20px;max-width:390px">"""+panel+"</main></body></html>"
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,args=["--disable-dev-shm-usage"])
    try:
        ctx=browser.new_context(viewport={"width":393,"height":740},device_scale_factor=1,ignore_https_errors=False)
        page=ctx.new_page()
        page.route("**/*",lambda route:route.abort())
        page.set_content(fixture)
        setup="""async () => {
          const accountUser={id:"google:synthetic"};
          let saved="owner/alpha";
          window.qaCalls=[];
          const fetch=async (url,opt={})=>{
            if(url==="/api/github/status")return {ok:true,json:async()=>({configured:true,linked:true,login:"synthetic",repo:saved})};
            if(url==="/api/github/repositories")return {ok:true,json:async()=>({repositories:[{fullName:"owner/alpha"},{fullName:"owner/beta"}]})};
            if(url==="/api/github/default-repo"){
              const body=JSON.parse(opt.body);saved=body.repository;window.qaCalls.push(saved);
              return {ok:true,json:async()=>({ok:true,repo:saved})};
            }
            throw Error("Unexpected synthetic request");
          };
        """+script+"\n await refreshGitHub();}"
        page.evaluate(setup)
        assert page.locator("#githubRepoSelect").is_visible()
        assert page.locator("#githubRepoSelect").input_value()=="owner/alpha"
        for i in ("githubRepoManual","githubRepoSave","githubReadStart","githubWorkflowGuide","githubProjectGuide","githubEngineGuide","githubStarterPackGuide","githubCheckOperation","githubCheckAccess"):
            assert not page.locator("#"+i).is_visible(),i
        assert page.locator("#githubDisconnectButton").is_visible()
        page.locator("#githubRepoSelect").select_option("owner/beta")
        page.wait_for_function("window.qaCalls.length===1 && !document.getElementById('githubRepoSelect').disabled")
        assert page.locator("#githubConnectStatus").inner_text()=="Default repository: owner/beta."
        page.locator("#githubRepoSelect").select_option("")
        page.wait_for_function("window.qaCalls.length===2 && !document.getElementById('githubRepoSelect').disabled")
        assert page.evaluate("window.qaCalls")==["owner/beta",""]
        assert page.locator("#githubConnectStatus").inner_text()=="No default repository selected."
        shot=page.locator("#githubConnection").screenshot(type="jpeg",quality=80)
        assert len(shot)<150000
        print("SWRLZ_GITHUB_PANEL_SYNTHETIC_JPEG",base64.b64encode(shot).decode())
        print("SWRLZ_GITHUB_PANEL_BROWSER_OK")
    finally:browser.close()
