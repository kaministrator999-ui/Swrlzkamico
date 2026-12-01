#!/usr/bin/env python3
"""Isolated server Chromium acceptance of the optional approval UI."""
import hashlib,json,os,socket,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ORIGIN="https://swrlz-chat.duckdns.org:8443"
PROJECT="a"*32
GRANT="b"*32
CODE="ABCDE-FG234"
def main():
    assert os.geteuid()!=0
    source=Path(sys.argv[1]).read_bytes()
    for profile,viewport in (("desktop",{"width":1440,"height":900}),("mobile",{"width":412,"height":915})):
        state={"approved":False,"revoked":False}
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
                proxy={"server":"http://127.0.0.1:9","bypass":""},
                args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
            try:
                ctx=browser.new_context(viewport=viewport,is_mobile=profile=="mobile",has_touch=profile=="mobile",
                    device_scale_factor=1,service_workers="block")
                def route(r):
                    req=r.request;url=req.url
                    def answer(data,status=200):r.fulfill(status=status,json=data,headers={"Cache-Control":"no-store"})
                    if url==ORIGIN+"/forge/agent":
                        r.fulfill(status=200,body=source,headers={"Content-Type":"text/html"});return
                    if url==ORIGIN+"/api/account/me":
                        answer({"user":{"displayName":"Synthetic QA account"},"durable":True});return
                    if url==ORIGIN+"/api/forge/projects":
                        answer({"projects":[{"id":PROJECT,"name":"Fixture native project","revision":1}]});return
                    if url==ORIGIN+"/api/forge/agent/device/inspect":
                        assert req.post_data_json=={"userCode":CODE}
                        answer({"agentName":"Codex fixture","requested":["project.read","project.write"],"expiresAt":9999999999});return
                    if url==ORIGIN+"/api/forge/agent/device/approve":
                        assert req.post_data_json=={"userCode":CODE,"projectId":PROJECT,"scopes":["project.read"]}
                        state["approved"]=True;answer({"approved":True});return
                    if url==ORIGIN+"/api/forge/agent/grants":
                        answer({"grants":[{"grantId":GRANT,"agentName":"Codex fixture","projectId":PROJECT,
                            "scopes":["project.read"],"expiresAt":9999999999}] if state["approved"] and not state["revoked"] else []});return
                    if url==ORIGIN+"/api/forge/agent/grants/revoke":
                        assert req.post_data_json=={"grantId":GRANT}
                        state["revoked"]=True;answer({"revoked":True});return
                    r.abort()
                ctx.route("**/*",route)
                page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)[:150]))
                page.goto(ORIGIN+"/forge/agent",wait_until="domcontentloaded")
                page.locator("#signedIn").wait_for(state="visible")
                page.locator("#code").fill(CODE)
                page.locator("#inspect").click()
                page.locator("#details").wait_for(state="visible")
                assert not page.locator("#write").is_checked()
                assert page.locator("#project").input_value()==PROJECT
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.locator("#approve").click()
                page.get_by_role("button",name="Revoke connection").wait_for(state="visible")
                assert state["approved"] and not page.locator("#details").is_visible()
                page.get_by_role("button",name="Revoke connection").click()
                page.get_by_text("No active agent connections.").wait_for(state="visible")
                assert state["revoked"] and not errors
                print("SWRLZ_FORGE_AGENT_BROWSER_OK",profile,hashlib.sha256(source).hexdigest(),flush=True)
                ctx.close()
            finally:browser.close()
    print("SWRLZ_FORGE_AGENT_BROWSER_FIXTURE_OK",socket.gethostname(),flush=True)

if __name__=="__main__":main()
