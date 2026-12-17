"""Exercise the served composer, owner session and actual local WebGL preview."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def verify():
    url="http://127.0.0.1:8766/chat/%C2%A7wyrlz/"
    # White base color ensures the red pixel assertion fails if JPEG decoding falls back.
    atlas="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAEAAQDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAX/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/8QAFQEBAQAAAAAAAAAAAAAAAAAABgf/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwCEAKqw/9k="
    doc={"schema":"swyrl-model-atelier-v1","parts":[{"topologyMesh":{
        "positions":[-1,-1,0,1,-1,0,0,1,0],"indices":[0,1,2],"uvs":[0,0,1,0,.5,1]},"color":"#ffffff","uvPaintPNG":atlas}]}
    data=json.dumps(doc).encode()+b" "*300000
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",chromium_sandbox=True,
            args=["--disable-dev-shm-usage","--enable-unsafe-swiftshader","--disable-background-networking"])
        page=browser.new_page(viewport={"width":412,"height":915},service_workers="block")
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith("http://127.0.0.1:8766/") else r.abort())
        page.set_default_timeout(15000)
        page.goto(url,wait_until="domcontentloaded")
        page.wait_for_function("window.swrlzUpload && !document.querySelector('#prompt').disabled")
        page.wait_for_timeout(800)
        picker=page.locator("#nativeUploadPicker")
        card=page.locator(".swrlz-native-packet-card canvas")
        with page.expect_response(lambda r:r.url.endswith("/api/lalm_station/send")) as first:
            picker.set_input_files({"name":"triangle.json","mimeType":"application/json","buffer":data})
        assert first.value.ok
        payload=first.value.request.post_data_json
        assert payload["nativeUpload"] and "projectFiles" not in payload and len(first.value.request.post_data)<100000
        card.first.wait_for()
        # Station can replace the card on sync. Sample the current connected
        # preview until it actually contains the JPEG color, in both renders.
        def verify_texture(index):
            page.wait_for_function("""i=>{
              const c=document.querySelectorAll('.swrlz-native-packet-card canvas')[i];
              if(!c || !c.isConnected)return false;
              const p=document.createElement('canvas').getContext('2d');
              p.drawImage(c,-400,-400);
              const [r,g,b]=p.getImageData(0,0,1,1).data;
              return r>b+20
            }""",arg=index,polling=150,timeout=12000)
        verify_texture(0)
        page.fill("#prompt","Render it again")
        with page.expect_response(lambda r:r.url.endswith("/api/lalm_station/send")) as second:
            page.click("#sendButton")
        assert second.value.ok and second.value.request.post_data_json["nativeUpload"]==payload["nativeUpload"]
        card.nth(1).wait_for()
        verify_texture(1)
        card.last.screenshot(path=str(Path.cwd()/"native-upload-qa.png"))
        browser.close()
        print('SWRLZ_NATIVE_WORKER_TRACE {"case":"uploaded-json-chromium","views":2}',flush=True)


if __name__=="__main__":
    verify()
