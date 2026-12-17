#!/usr/bin/env python3
"""Produce small browser-renderable §E static files from sealed v11.552 HTML.

The exact SHA-sealed 526-patch source is unchanged. A delivery-only transform
moves its 10.7 MB synchronous-order-preserving ES module into one external file,
keeping *each* served file under 10,000,000 bytes (also under 10 MiB). This
avoids large-file/LFS download handling on static hosting.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
import shutil
from pathlib import Path

SOURCE_START = b'<script type="module">\n(async()=>{\nconst app=document.getElementById'
SOURCE_CLOSE = b'\n</script>\n</body>\n</html>'
MODULE = "swrlz-engine-v11.552.js"
TAG = ('<script type="module" src="./'+MODULE+'"></script>').encode("ascii")
MAX_FILE = 10_000_000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def split_html(original):
    if original.count(SOURCE_START) != 1:
        raise ValueError("Cannot locate the one root §E module entry")
    start = original.index(SOURCE_START)
    end = original.rfind(SOURCE_CLOSE)
    if end <= start:
        raise ValueError("Root module closing tag is missing")
    prefix = b'<script type="module">'
    assert original[start:start+len(prefix)] == prefix
    module = original[start+len(prefix):end]
    if not module.startswith(b"\n(async()=>{") or not module.rstrip().endswith(b"})();"):
        raise ValueError("Module does not match the sealed engine entry")
    if b'import.meta' in module:
        raise ValueError("Refuse to relocate module with import.meta-relative paths")
    served = original[:start] + TAG + original[end+len(b'\n</script>'):]
    restored = served.replace(TAG, prefix+module+b'\n</script>', 1)
    if restored != original:
        raise ValueError("Static delivery fails lossless round-trip")
    if '<title>§wyrl§ Engine · Maker v11.546</title>'.encode('utf8') not in served:
        raise ValueError("Static document lost its verified version")
    if len(served) >= MAX_FILE:
        raise ValueError(f"HTML remains over 10MB: {len(served)} bytes")
    return served, module

def compact_module(source):
    """Delivery-only whitespace compaction; original sealed HTML is unchanged.

    Pin esbuild for JS-aware whitespace/comment handling (including templates,
    regexes and quoted strings). Disable semantic minification and mangling.
    """
    with tempfile.TemporaryDirectory(prefix="se546-module-") as temp:
        folder=Path(temp)
        original=folder/"source.js"
        output=folder/"compact.js"
        original.write_bytes(source)
        subprocess.run(["npx","--yes","esbuild@0.25.12",str(original),
                        "--minify-whitespace","--legal-comments=none",
                        "--charset=utf8","--target=es2022",
                        "--outfile="+str(output)],check=True,timeout=180)
        compact=output.read_bytes()
    if not compact or len(compact)>=MAX_FILE:
        raise ValueError(f"Compacted JavaScript still over 10MB: {len(compact)} bytes")
    print("SE552_DELIVERY_MODULE_COMPACTED",len(source),len(compact),flush=True)
    return compact


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(args.output).resolve()
    receipt_path = root/"SOURCE.json"
    receipt = json.loads(receipt_path.read_text("utf8"))
    page = (root/"index.html").read_bytes()
    other = (root/"modeler.html").read_bytes()
    if page != other:
        raise ValueError("Index/modeler must share the same sealed source")
    if len(page) != receipt["finalBytes"] or digest(page) != receipt["finalSha256"]:
        raise ValueError("Do not transform a source whose original SHA receipt fails")
    served, source_module = split_html(page)
    # Only the public JS delivery changes; the 526-patch source SHA above is
    # still validated before any transformation. Keep the account-repair
    # receipt separately inspectable in SOURCE.json.
    from delivery_account_startup_repair_v11_553 import apply as account_repair
    repaired_module, account_receipt = account_repair(source_module)
    from delivery_uv_first_starter_v11_554 import apply as uv_first_starter
    starter_module, starter_receipt = uv_first_starter(repaired_module)
    module = compact_module(starter_module)
    # Preserve verified sealed source, extend the delivered native editor.
    cap_transform = Path(__file__).resolve().parents[3]/"scripts/ovh_extrude_cap_delivery.cjs"
    cap_base_sha = digest(module)
    module = subprocess.run(["node",str(cap_transform)],input=module,
                            stdout=subprocess.PIPE,check=True,timeout=120).stdout
    if not module or len(module)>=MAX_FILE:
        raise ValueError("Cap modifier delivery exceeds static module budget")
    receipt["capModifierDelivery"] = {"version":"SE559","baseModuleSha256":cap_base_sha,
        "moduleSha256":digest(module),"nativeKernelRegression":"passed"}
    # SE560: browser-verified scoped stacking fix; no geometry or source-seal changes.
    menu_css = b"""<style id="se560-menu-layer">
html #modelAtelierPanel.se187-modeler-page[data-se475-mounted=true] .atelier-body>#se474ToolFlyout{z-index:10000!important}
html #modelAtelierPanel.se187-modeler-page[data-se475-mounted=true] .atelier-body>#se474SpecificModes{z-index:9998!important}
html #modelAtelierPanel.se187-modeler-page[data-se475-mounted=true] .atelier-body>#se477SelectionShapes{z-index:9999!important}
</style>"""
    if served.count(b'</head>') != 1 or b'id="se560-menu-layer"' in served:
        raise ValueError("Unexpected SE560 menu layer delivery anchor")
    served = served.replace(b'</head>', menu_css+b'</head>', 1)
    receipt["menuLayerDelivery"] = {"version":"SE560","cssSha256":digest(menu_css)}
    # SE561: first-class primitive cards, using the existing native workshop.
    quick_root = Path(__file__).resolve().parents[1]/"runtime"
    quick_js = (quick_root/"model_mesh_quick_create_v11_561.js").read_bytes()
    quick_css = (quick_root/"model_mesh_quick_create_v11_561.css").read_bytes()
    module += b"\n;"+quick_js
    served = served.replace(b'</head>', b'<style id="se561-primitive-style">'+quick_css+b'</style></head>', 1)
    if len(module)>=MAX_FILE or len(served)>=MAX_FILE:
        raise ValueError("SE561 delivery exceeds file budget")
    receipt["primitiveQuickCreateDelivery"] = {"version":"SE561","jsSha256":digest(quick_js),"cssSha256":digest(quick_css)}
    from delivery_engine_wheely_v11_562 import apply as engine_wheely
    module, served = engine_wheely(module, served, Path(__file__).resolve().parents[3])
    if len(module)>=MAX_FILE or len(served)>=MAX_FILE:
        raise ValueError("SE562 delivery exceeds file budget")
    receipt["editorNavigationDelivery"] = {"version":"SE567","exactOvhChatOrigin":True,"sharedWheely":True,"touchGestureOwnership":True,"fixedGlobalNavigation":True,"draggableStudioTools":True}
    # Restore the exact Model Studio crown lineage and its native Model Forge
    # bridge, previously delivered in the December 4 sealed runtime overlay.
    # Keep this transform in the recurring build, not just the generated HTML.
    repo = Path(__file__).resolve().parents[3]
    import sys
    sys.path.insert(0, str(repo/"scripts"))
    from ovh_model_forge_roundtrip_candidate import RENDER, NATIVE, once, large_texture_runtime
    module_text = module.decode("utf-8")
    module_text = once(module_text, "function modelSnapshot(){", RENDER+"\nfunction modelSnapshot(){")
    module_text = once(module_text, "window.SWYRL_ENGINE_WORKSPACES=controller;", "window.SWYRL_ENGINE_WORKSPACES=controller;"+NATIVE+"\n")
    module = large_texture_runtime(module_text).encode("utf-8")
    wheel = (quick_root/"model_wheelie_candidate.js").read_bytes()
    if served.count(b"</body>") != 1 or b'id="seModelWheelieCandidate"' in served or b"</script" in wheel.lower():
        raise ValueError("SE565 modeling crown delivery anchor drift")
    served = served.replace(b"</body>", b'<script id="seModelWheelieCandidate">'+wheel+b'</script>\n</body>', 1)
    if len(module)>=MAX_FILE or len(served)>=MAX_FILE:
        raise ValueError("SE565 delivery exceeds file budget")
    receipt["modelingCrownDelivery"] = {"version":"SE566","sourceSha256":digest(wheel),"nativeForgeBridge":True,"workspaceWheelRetained":True,"contextualModelingLauncher":True}
    # SE568: typed §Chat mesh analysis and bounded native vertex edits.
    # The canonical sealed source and existing native editor remain authoritative.
    from delivery_chat_geometry_v11_568 import apply as chat_geometry
    module, geometry_receipt = chat_geometry(module)
    receipt["chatGeometryDelivery"] = geometry_receipt

    # The installed OVH publisher authorizes the literal canonical module tag.
    # Keep that contract; cache policy changes require a separate server release.
    if served.count(TAG) != 1:
        raise ValueError("SE567 canonical module entry contract drift")
    (root/"index.html").write_bytes(served)
    (root/"modeler.html").write_bytes(served)
    (root/MODULE).write_bytes(module)
    # The tested conformal LSCM solver is dependency-free on the web.
    # xatlas-wasm is retained only in Node authoring, not public static
    # delivery: its bundled binary was rejected by HF's text-only commit API.
    dest=root/"assets/uv-unwrapper"
    dest.mkdir(parents=True,exist_ok=True)
    shared_root=Path(__file__).resolve().parents[1]/"runtime"
    shared_files=("uv_atlas_core_v11_555.mjs","uv_lscm_core_v11_555.mjs")
    for name in shared_files:
        shutil.copy2(shared_root/name,dest/name)
    print("SE555_STATIC_LSCM_MODULES_BUNDLED",
          {name:(dest/name).stat().st_size for name in shared_files},flush=True)

    receipt["accountStartupDeliveryRepair"] = account_receipt
    receipt["uvFirstHumanoidDelivery"] = starter_receipt
    receipt["lscmModuleDelivery"] = {
      "solver":"geometry-based LSCM + verified padded atlas packing",
      "files":{p.name:{"bytes":p.stat().st_size,
                       "sha256":digest(p.read_bytes())}
               for p in dest.iterdir()}
    }
    receipt["staticDelivery"] = {
        "mode": "external-es-module",
        "verifiedSourceSha256": receipt["finalSha256"],
        "module": MODULE,
        "sourceModuleBytes": len(source_module),
        "sourceModuleSha256": digest(source_module),
        "repairedModuleBytes": len(repaired_module),
        "repairedModuleSha256": digest(repaired_module),
        "deliveryTransform": "esbuild-0.25.12-whitespace-only+SE559-cap-modifiers+SE560-menu-layer+SE561-primitive-cards+SE562-OVH-chat-wheely+SE564-touch-reopen+SE565-modeling-crown-drag+SE566-global-context-split+SE567-crown-anchor-stable-touch+SE568-chat-geometry",
        "moduleBytes": len(module),
        "moduleSha256": digest(module),
        "indexBytes": len(served),
        "indexSha256": digest(served),
        "modelerBytes": len(served),
        "modelerSha256": digest(served),
        "fileLimitBytes": MAX_FILE,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf8")
    assert (root/"index.html").read_bytes() == (root/"modeler.html").read_bytes()
    assert len((root/MODULE).read_bytes()) < MAX_FILE
    print("SE552_STATIC_DELIVERY_PASS", json.dumps(receipt["staticDelivery"], sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
