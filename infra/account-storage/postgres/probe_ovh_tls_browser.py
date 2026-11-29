#!/usr/bin/env python3
"""Fresh unauthenticated Chromium TLS probe. No trust overrides, no credentials."""
import json
import re
from playwright.sync_api import sync_playwright

URLS=("https://swrlz-chat.duckdns.org:8443/","https://swrlz-engine.duckdns.org/")
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
        args=["--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
    try:
        for url in URLS:
            ctx=browser.new_context(ignore_https_errors=False)
            page=ctx.new_page()
            cdp=ctx.new_cdp_session(page)
            cdp.send("Security.enable")
            cdp.send("Network.enable")
            def security(event):
                state=event.get("visibleSecurityState",{})
                print("CHROMIUM_SECURITY",url,json.dumps({"state":state.get("securityState"),
                    "issues":state.get("securityStateIssueIds"),
                    "certificateError":(state.get("certificateSecurityState") or {}).get("certificateNetworkError")}),flush=True)
            def response(event):
                res=event.get("response",{})
                if res.get("url","").rstrip("/")==url.rstrip("/"):
                    sec=res.get("securityDetails") or {}
                    print("CHROMIUM_ORIGIN",url,json.dumps({"status":res.get("status"),"securityState":res.get("securityState"),
                        "issuer":sec.get("issuer"),"protocol":sec.get("protocol")}),flush=True)
            cdp.on("Security.visibleSecurityStateChanged",security)
            cdp.on("Network.responseReceived",response)
            try:
                page.goto(url,wait_until="domcontentloaded",timeout=12000)
            except Exception as exc:
                match=re.search(r"net::ERR_[A-Z0-9_]+",str(exc))
                print("CHROMIUM_NAVIGATION",url,match.group() if match else type(exc).__name__,flush=True)
            page.wait_for_timeout(1000)
            ctx.close()
    finally:
        browser.close()
print("SWRLZ_BROWSER_TLS_PROBE_COMPLETE")
