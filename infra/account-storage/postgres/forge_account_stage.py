#!/usr/bin/env python3
"""Stage and syntax-check a bounded account integration, without live writes."""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
LIVE=Path("/srv/swrlz/staging/chat-ovh-preview")
PYTHON="/srv/swrlz/chat-venv/bin/python"
sys.path.insert(0,str(HERE))
from patch_forge_station import patch_station
from patch_forge_ui import patch_ui

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active=None
        self.scripts=[]
    def handle_starttag(self, tag, attrs):
        if tag=="script":
            a=dict(attrs)
            self.active=[] if "src" not in a and a.get("type","") in ("","text/javascript","application/javascript","module") else None
            self.module=a.get("type")=="module"
    def handle_data(self,data):
        if self.active is not None:
            self.active.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.active is not None:
            self.scripts.append(("".join(self.active), self.module))
            self.active=None

def prepare():
    station=LIVE/"station.py"
    ui=LIVE/"chat/§wyrlz/index.html"
    files={
        station:patch_station(station.read_bytes().decode("utf-8")).encode("utf-8"),
        ui:patch_ui(ui.read_bytes().decode("utf-8")).encode("utf-8"),
    }
    for name in ("forge_embed_runtime.py","forge_embed_client.js","forge_connect.html"):
        dest=LIVE/name
        if dest.exists() or dest.is_symlink():
            raise ValueError("Unexpected existing Forge component: "+name)
        files[dest]=(HERE/name).read_bytes()
    for path,data in files.items():
        if path.is_symlink():
            raise ValueError("Unexpected symlink")
        if path.suffix==".py":
            compile(data,str(path),"exec")
    return files

def chromium_syntax(root):
    from playwright.sync_api import sync_playwright
    root=Path(root)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path="/usr/bin/chromium",headless=True,
            chromium_sandbox=True,args=["--disable-dev-shm-usage","--disable-background-networking"],timeout=20000)
        try:
            page=browser.new_page()
            for script in sorted(root.glob("*.js")):
                result=page.evaluate("(source)=>{try{new Function(source);return true;}catch(e){return false;}}",script.read_text("utf-8"))
                if result is not True:
                    raise ValueError("Chromium script syntax rejected: "+script.name)
            if list(root.glob("*.mjs")):
                raise ValueError("Module script requires a separate module parse gate")
        finally:
            browser.close()

def syntax(files):
    with tempfile.TemporaryDirectory(prefix="forge-account-stage-") as directory:
        root=Path(directory)
        for n,(p,data) in enumerate(files.items()):
            if p.suffix==".html":
                parser=Scripts()
                parser.feed(data.decode("utf-8"))
                for i,(body,module) in enumerate(parser.scripts):
                    f=root/("script-"+str(n)+"-"+str(i)+(".mjs" if module else ".js"))
                    f.write_text(body,encoding="utf-8")
            elif p.suffix==".js":
                (root/p.name).write_bytes(data)
        subprocess.run(["/srv/swrlz/browser-venv/bin/python","-I",str(Path(__file__).resolve()),
            "--chromium-syntax",str(root)],check=True,timeout=90)
        print("SWRLZ_FORGE_ACCOUNT_SYNTAX_OK",flush=True)
    for p,data in files.items():
        print("SWRLZ_FORGE_ACCOUNT_CANDIDATE",p.name,len(data),hashlib.sha256(data).hexdigest(),flush=True)

def main():
    files=prepare()
    syntax(files)
    print("SWRLZ_FORGE_ACCOUNT_STAGE_OK",flush=True)

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--chromium-syntax":
        chromium_syntax(sys.argv[2])
    else:
        main()
