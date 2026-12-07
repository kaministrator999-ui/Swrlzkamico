#!/usr/bin/env python3
"""Verify the exact deployed packet UI script with an actual synthetic worker packet."""
import hashlib
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

def main():
    packet=json.load(sys.stdin)
    script=Path(sys.argv[1]).read_text()
    assert "SWRLZ_NATIVE_PACKET_UI_V1" in script and "</script" not in script.lower()
    origin="https://native-packet.invalid"
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
            proxy={"server":"http://127.0.0.1:9","bypass":""},
            args=["--proxy-bypass-list=<-loopback>","--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
        ctx=b.new_context(viewport={"width":412,"height":915},accept_downloads=True,service_workers="block")
        def route(r):
            if r.request.url==origin+"/":
                r.fulfill(status=200,content_type="text/html",body="<html><body><section class='code-block'><div class='code-head'>Code</div><pre><code></code></pre></section><script>"+script+"</script></body></html>")
            else:r.abort()
        ctx.route("**/*",route)
        page=ctx.new_page()
        try:
            page.goto(origin+"/",wait_until="domcontentloaded")
            page.locator("pre code").evaluate("(n,t)=>n.textContent=t",json.dumps(packet,ensure_ascii=False,separators=(",",":")))
            page.wait_for_selector("[data-native-packet][data-verified='true']",timeout=20000)
            page.wait_for_function("document.querySelector('[data-native-packet] img')?.naturalWidth>0")
            with page.expect_download(timeout=15000) as event:
                page.get_by_role("button",name="Download editable §E JSON").click()
            file=Path(event.value.path())
            assert hashlib.sha256(file.read_bytes()).hexdigest()==packet["geometry"]["sha256"]
            assert json.loads(file.read_text())["schema"]=="swyrl-model-atelier-v1"
            assert page.locator("pre").is_hidden()
            print("SWRLZ_NATIVE_PACKET_UI_QA_OK",flush=True)
        finally:
            ctx.close();b.close()
if __name__=="__main__":main()
