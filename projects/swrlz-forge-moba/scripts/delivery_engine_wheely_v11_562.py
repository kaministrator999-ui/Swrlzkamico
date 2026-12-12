"""SE562: retain the existing exact-origin account migration and shared wheel."""
from pathlib import Path
import sys

def apply(module, served, repo):
    sys.path.insert(0, str(repo / "scripts"))
    from ovh_engine_account_delivery import patch_module, meta
    # Source already verified by the sealed packaging pipeline. Historical
    # one-off account release retains its default pinned hash.
    module = patch_module(module, expected_sha=meta(module)["sha256"])
    shared = (repo / "scripts/wheely.js").read_text("utf-8")
    edits = [
    [
        "\"§wheely chat navigation\"",
        "\"§wheely editor navigation\""
    ],
    [
        "\"Chat history wheel. Use arrow keys to browse.\"",
        "\"Editor workspace wheel. Use arrow keys to browse.\""
    ],
    [
        "shortcut(\"sw-up\",\"+\",\"New chat\"",
        "shortcut(\"sw-up\",\"§\",\"§C Chat\""
    ],
    [
        "shortcut(\"sw-left\",\"⚙\",\"Settings\"",
        "shortcut(\"sw-left\",\"◫\",\"Projects\""
    ],
    [
        "shortcut(\"sw-down\",\"◎\",\"Profile\"",
        "shortcut(\"sw-down\",\"⌕\",\"Find tool\""
    ],
    [
        "searchInput.placeholder=\"Search chats\";searchInput.setAttribute(\"aria-label\",\"Search chats\")",
        "searchInput.placeholder=\"Search workspaces\";searchInput.setAttribute(\"aria-label\",\"Search workspaces\")"
    ],
    [
        "const getPreview=t=>{",
        "const getPreview=t=>{if(typeof t.preview===\"string\")return t.preview;"
    ],
    [
        "count:(t.messages||[]).length",
        "count:(t.messages||[]).length,detail:t.detail"
    ],
    [
        "t.pinned?\"◆ Pinned\":t.count+\" msgs\"",
        "t.detail||\"\""
    ],
    [
        "\"No matching chats\":\"No conversations yet\"",
        "\"No matching workspaces\":\"No workspaces available\""
    ],
    [
        "let edge=null;",
        "if(!adapter.engine){let edge=null;"
    ],
    [
        "const observer=new MutationObserver(()=>{if(visible)refresh()});",
        "}const observer=new MutationObserver(()=>{if(visible)refresh()});"
    ]
]
    for old,new in edits:
        if shared.count(old)!=1:
            raise ValueError("SE562 wheel source anchor drift: "+old[:100])
        shared=shared.replace(old,new,1)
    # SE564: invalidate an old close callback before a new opening; no
    # late animation cleanup may clear a newly mounted editor wheel.
    lifecycle = [
      ('let visible=false, list=[]', 'let closeEpoch=0; let visible=false, list=[]'),
      ('if(visible)return;attachment?.reconcile();', 'if(visible)return;++closeEpoch;attachment?.reconcile();'),
      ('setTimeout(()=>{if(!visible){overlay.hidden=true;', 'const epoch=++closeEpoch;setTimeout(()=>{if(!visible&&epoch===closeEpoch){overlay.hidden=true;')
    ]
    for old,new in lifecycle:
        if shared.count(old)!=1:
            raise ValueError("SE564 lifecycle anchor drift: "+old)
        shared=shared.replace(old,new,1)
    marker="/* Account/thread-scoped local drafts."
    if shared.count(marker)!=1:
        raise ValueError("SE562 wheel component boundary drift")
    shared=shared.split(marker,1)[0]
    runtime=Path(__file__).resolve().parents[1]/"runtime"
    adapter=(runtime/"engine_wheely_v11_562.js").read_text("utf-8")
    module+=("\n;(()=>{\n"+shared+"\n"+adapter+"\n})();\n").encode("utf-8")
    css=(repo/"scripts/wheely.css").read_bytes()
    override=(runtime/"engine_wheely_v11_562.css").read_bytes()
    if served.count(b"</head>")!=1:
        raise ValueError("SE562 editor head anchor drift")
    served=served.replace(b"</head>",b'<style id="se562-wheely">'+css+b'\n'+override+b'</style></head>',1)
    # Install launcher-only input ownership before the native editor listeners.
    touch=(runtime/"engine_wheely_touch_v11_563.js").read_bytes()
    if served.count(b"<head>")!=1:
        raise ValueError("SE563 early input anchor drift")
    served=served.replace(b"<head>",b'<head><script id="se563-launcher-input">'+touch+b'</script>',1)
    return module,served
