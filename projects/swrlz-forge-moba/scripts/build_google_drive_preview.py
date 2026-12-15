#!/usr/bin/env python3
"""Build a separate, explicitly unsealed Drive preview; never change the release manifest."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--client-id", required=True, help="Public browser OAuth client ID, not a secret")
    p.add_argument("--picker-key", required=True, help="Restricted public browser API key")
    p.add_argument("--app-id", required=True, help="Google Cloud project number")
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.apps\.googleusercontent\.com", args.client_id):
        p.error("Invalid public browser client ID")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11,200}", args.picker_key) or not args.app_id.isdigit():
        p.error("Invalid public Picker key or app ID")
    out = Path(args.output).resolve()
    if out.exists() and any(out.iterdir()):
        p.error("Choose a new empty preview output directory")
    subprocess.run([sys.executable, str(ROOT / "build_space.py"), "--output", str(out)], check=True)
    runtime = (ROOT / "runtime/project_google_drive_candidate.js").read_text("utf-8")
    config = json.dumps({"clientId":args.client_id,"developerKey":args.picker_key,"appId":args.app_id}, separators=(",", ":"))
    anchor = "/* SE529_MY_PROJECTS_BROWSER_UI_END */"
    index = out / "index.html"
    modeler = out / "modeler.html"
    html = index.read_text("utf-8")
    assert modeler.read_text("utf-8") == html, "Native routes differ"
    assert html.count(anchor) == 1, "My Projects anchor changed"
    assert "</script" not in runtime.lower()
    html = html.replace(anchor, anchor + "\nwindow.SWYRL_ENGINE_DRIVE_CONFIG=Object.freeze(" + config + ");\n" + runtime, 1)
    data = html.encode("utf-8")
    for path in (index, modeler):
        path.write_bytes(data)
    # The canonical receipt belongs to the base, not the preview. Preserve it
    # under a different name rather than passing off preview bytes as sealed.
    receipt = out / "SOURCE.json"
    if receipt.exists():
        receipt.rename(out / "BASE_SOURCE.json")
    (out / "DRIVE_PREVIEW_UNSEALED.json").write_text(json.dumps({
        "deployable":False,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
        "scope":"Google Drive standalone model preview"
    }, indent=2) + "\n", encoding="utf-8")
    print("UNSEALED Drive preview built. Do not publish using the production workflow.")
if __name__ == "__main__":
    main()
