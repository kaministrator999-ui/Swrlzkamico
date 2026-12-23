"""Deploy only §C's worker status display while the model service stays intact."""
import hashlib
from pathlib import Path
import subprocess
import sys
import urllib.request

OLD_PACKET="e8718ee933a57d1ee308e343082e8f238f6c56dd4f0efb39e3e8d0c0f0c917ac"
OLD_FEED="d47155c503cdfd23187f3ecb1d146d13ebe1f440b5e3af3f6fc98af8c0e53ce4"
BEGIN="/* NATIVE_RENDER_FEED_V1 */"
END="/* END_NATIVE_RENDER_FEED */"
PACKET="/* SWRLZ_NATIVE_PACKET_UI_V1"
ROUTE="http://127.0.0.1:8766/chat/%C2%A7wyrlz/"

def fingerprint(value):
    return hashlib.sha256(value.strip().encode()).hexdigest()

def patch(html,feed,packet):
    """Reject unknown versions before replacing either isolated client region."""
    if any(html.count(m)!=1 for m in (BEGIN,END,PACKET)):
        raise ValueError("Activity component boundaries changed")
    if "</script" in (feed+packet).lower():
        raise ValueError("Unsafe component boundary")
    i=html.index(PACKET)
    j=html.index("</script>",i)
    if html[html.rindex("<script>",0,i)+len("<script>"):i].strip():
        raise ValueError("Unexpected code before packet component")
    if fingerprint(html[i:j]) not in (OLD_PACKET,fingerprint(packet)):
        raise ValueError("Unknown packet UI version")
    html=html[:i]+packet.strip()+"\n"+html[j:]
    i=html.index(BEGIN)
    j=html.index(END,i)+len(END)
    if fingerprint(html[i:j]) not in (OLD_FEED,fingerprint(feed)):
        raise ValueError("Unknown render feed version")
    html=html[:i]+feed.strip()+html[j:]
    old='const message=String(g.text||"").trim()?"Writing the response":'
    new='const message=(g.status||[]).some(e=>String(e?.phase||"").startsWith("NATIVE_MODEL_"))?"§E model activity":String(g.text||"").trim()?"Writing the response":'
    if html.count(old)==1:html=html.replace(old,new,1)
    return html

def browser_check(helper,html_path):
    sys.path.insert(0,str(helper))
    from native_upload import FEED
    from native_packet_ui_qa import check_stream,check_composer,check_stop_gate
    from playwright.sync_api import sync_playwright
    html=html_path.read_text()
    script=(helper/"native_packet_ui_v1.js").read_text()
    if patch(html,FEED,script)!=html or script.strip() not in html or FEED.strip() not in html:
        raise RuntimeError("Installed UI did not match reviewed components")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,
            args=["--disable-dev-shm-usage","--disable-background-networking"])
        try:
            for width in (360,412,1440):
                ctx=browser.new_context(viewport={"width":width,"height":900},service_workers="block")
                ctx.route("**/*",lambda route:route.abort())
                check_stream(ctx,script)
                if width==412:
                    check_composer(ctx,html)
                    check_stop_gate(ctx,html)
                ctx.close()
        finally:browser.close()

def deploy(rev,source,preview,write_atomic,health,restart):
    # Only the static index may change. No Station, inference or renderer modules.
    helper=source/"training/forge-modeling"
    sys.path.insert(0,str(helper))
    from native_upload import FEED
    script=(helper/"native_packet_ui_v1.js").read_text()
    ui=preview/"chat/§wyrlz/index.html"
    original=ui.read_bytes()
    updated=patch(original.decode(),FEED,script).encode()
    browser="/srv/swrlz/browser-venv/bin/python"
    def current():
        with urllib.request.urlopen(ROUTE,timeout=10) as r:
            body=r.read(8*1024*1024)
            return FEED.strip().encode() in body and script.strip().encode() in body
    restarted=False
    try:
        if updated!=original:write_atomic(ui,updated)
        if not current():
            restarted=True
            restart()
        if not current():raise RuntimeError("Activity UI missing from served chat")
        subprocess.run([browser,"-B",str(Path(__file__).resolve()),str(helper),str(ui)],
                       cwd=preview,check=True,timeout=95)
        # Exercise real Station import, repeat rendering and texture display
        # in a fresh guest browser. This sends only the synthetic triangle.
        subprocess.run([browser,str(helper/"native_upload_qa.py")],cwd=preview,check=True,timeout=100)
        health()
        if ui.read_bytes()!=updated or not current():raise RuntimeError("Activity component changed during QA")
    except BaseException:
        if updated!=original and ui.read_bytes()==updated:
            write_atomic(ui,original)
            if restarted:restart()
        raise
    print("SWRLZ_NATIVE_ACTIVITY_UI_LIVE_OK",flush=True)
    print(rev,flush=True)

if __name__=="__main__":
    browser_check(Path(sys.argv[1]),Path(sys.argv[2]))
