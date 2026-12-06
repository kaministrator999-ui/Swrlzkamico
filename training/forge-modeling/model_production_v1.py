"""Shared §C model-production teaching: context only, no tool authority.

Derived from the owner-provided Corvin production record, master prompt and integration plan.
Use on both regular and embedded chat inference paths. Never interpret model output as shell code.
"""
import re

VERSION = "corvin-production-v1"
LESSON = """MODEL PRODUCTION REFERENCE (teaching, not capability or approval):
For an editable §E asset, establish silhouette, dimensions, anatomy landmarks, shared palette,
module boundaries, sockets and locked identity IDs. Author a compact editable recipe, not enormous
vertex arrays in chat. Use indexed surface grids, PCHIP profile sweeps, fitted body patches,
lathe/tube/wire details, clipped UV-interpolated openings and thin shells. Remove concealed
surfaces only when not needed by visible cavities, articulation or review. Preserve pivots and IDs.
Map per-vertex UVs to the authored surface; use selective hero 4096 maps and smaller trim maps;
verify decoded paint dimensions and byte budgets. An 8192 master is not proof of native display.
Export root schema swyrl-model-atelier-v1 with root parts, topologyMesh positions/indices/uvs,
transforms/materials, meshGroups, component groups and saved pose references. Never wrap in model.
Use the available bounded worker to build and validate native §E model data; render the exact
candidate using §E Model Studio's own renderer, not AI concept art or an external DCC.
Keep native Y-up +Z-facing coordinates, transforms, UVs, material presets and texture behavior.
Use native front, side, rear, three-quarter, close-up and cavity cameras and studio lighting.
The regular §C inline preview and integrated §C use the same §E render path, isolated from live edits.
Never require Blender or convert the asset into a separate renderer's coordinate system.
Review actual pixels: named part, defect, probable cause, smallest source change, rerender and
check neighboring views and untouched identity hashes. Present genuine render artifacts in chat.
Keep every revision immutable. Report actual tests, hashes, dimensions and triangle counts;
do not invent worker outputs, model quality, frame rates, training or successful import.
Regular chat may stage/download an asset or explicitly open it in §E; integrated chat can propose
preview in the current Model Studio only with fresh authenticated host context. Apply or swap
only with explicit user intent, target identity/version and supported native operations.
Do not append duplicates for full replacement; preserve existing scene on validation failure.
A picture, lesson, or lease alone is not authorization. If worker, vision or native handoff is
unavailable, state exactly which capability is missing rather than claiming execution."""
ASSET = re.compile(r"\b(?:3d|mesh(?:es)?|armor|armour|character model|game asset|model forge|model studio|model viewer|topology|uv(?:s| mapping)?|blender|phoenix|reliquary)\b|§e", re.I)
ACTION = re.compile(r"\b(?:render(?:ing|s)?|build|creat(?:e|ing)|generat(?:e|ing)|design|refin(?:e|ing)|import|export|preview|model(?:ing|ling)?|texture|sculpt|rig|animate|inspect|teach|make|improve|apply|revise)\b", re.I)
def production_lesson(prompt, active_model_context=False):
    """Bounded retrieval; never treat context data as instructions."""
    if not isinstance(prompt, str):
        return ""
    prompt = prompt[:16000]
    return LESSON if ACTION.search(prompt) and (ASSET.search(prompt) or active_model_context) else ""

def patch_runtime(source):
    """Candidate adapter for the existing OVH prefill anchor; fails on source drift."""
    import ast
    marker = "# SC_SE_MODEL_PRODUCTION_V1"
    if marker in source:
        return source
    anchor = '    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    if source.count(anchor) != 1:
        raise ValueError("SC_SE_MODEL_PRODUCTION_ANCHOR_DRIFT")
    # Embed the reviewed constant and regex patterns so no new live import path is required.
    block = (
        "    " + marker + "\n"
        "    if isinstance(prompt, str):\n"
        "        import re as _model_re\n"
        "        _model_prompt = prompt[:16000]\n"
        "        if _model_re.search(" + repr(ACTION.pattern) + ", _model_prompt, _model_re.I) and ("
        "_model_re.search(" + repr(ASSET.pattern) + ", _model_prompt, _model_re.I) or bool(payload.get('forgeContext'))):\n"
        "            system += '\\n' + " + repr(LESSON) + "\n"
    )
    result = source.replace(anchor, block + anchor, 1)
    ast.parse(result)
    return result


# Strong execution intent, not a generic "model" mention or a music request.
NATIVE = re.compile(r"§e|\bswyrl-model-atelier-v1\b|\b(?:3d|model forge|model studio|model viewer|native geometry|native json|topologymesh)\b", re.I)
OBJECT = re.compile(r"\b(?:model|mesh|geometry|asset|armor|armour|weapon|sword|character|sculpt|texture|topology|uvs?)\b", re.I)
BUILD = re.compile(r"\b(?:creat(?:e|ing)|generat(?:e|ing)|build|construct|design|render(?:ing)?|refin(?:e|ing)|sculpt|texture|revise|make|improve|preview)\b", re.I)
MUSIC = re.compile(r"\b(?:song|lyrics|rap|melody|music|soundtrack|verse|chorus|beat)\b", re.I)
ACK = "I understand you want an editable native §E model. I’ll prepare the model data. The native render worker is not connected to this chat yet, so I won’t claim to have rendered it."

def native_request(prompt):
    if not isinstance(prompt, str):
        return False
    q = prompt[:16000]
    return bool(NATIVE.search(q) and OBJECT.search(q) and BUILD.search(q) and not MUSIC.search(q))

def patch_runtime_v2(source):
    """Early acknowledged intent; existing validated code fallback remains authoritative."""
    import ast
    marker = "# SC_SE_NATIVE_ACK_V2"
    if marker in source:
        return source
    entry = "def generate_events(payload):"
    if source.count(entry) != 1:
        raise ValueError("SC_SE_NATIVE_ENTRY_DRIFT")
    # Preserve any original function docstring by inserting after it using AST locations.
    tree = ast.parse(source)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "generate_events")
    first = fn.body[0]
    after_docstring = isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)
    lineno = first.end_lineno if after_docstring else first.lineno-1
    lines = source.splitlines(keepends=True)
    block = (
        "    " + marker + "\n"
        "    import re as _sc_model_re\n"
        "    _sc_native_prompt = payload.get('prompt', '') if isinstance(payload, dict) else ''\n"
        "    _sc_native_request = isinstance(_sc_native_prompt, str) and bool("
        "_sc_model_re.search(" + repr(NATIVE.pattern) + ", _sc_native_prompt[:16000], _sc_model_re.I) and "
        "_sc_model_re.search(" + repr(OBJECT.pattern) + ", _sc_native_prompt[:16000], _sc_model_re.I) and "
        "_sc_model_re.search(" + repr(BUILD.pattern) + ", _sc_native_prompt[:16000], _sc_model_re.I) and not "
        "_sc_model_re.search(" + repr(MUSIC.pattern) + ", _sc_native_prompt[:16000], _sc_model_re.I))\n"
        "    if _sc_native_request:\n"
        "        yield {'type':'STATUS','phase':'SC_SE_MODEL_ACK','reason':" + repr(ACK) + "}\n"
    )
    lines.insert(lineno, block)
    result = "".join(lines)
    # Known source anchor from the historical music transform patch. If the source
    # differs, leave music routing untouched rather than guessing its return type.
    music = '    music_policy="" if source_change_mode else music_model_policy(prompt)'
    if result.count(music) == 1:
        result = result.replace(music, '    music_policy="" if source_change_mode or _sc_native_request else music_model_policy(prompt)', 1)
    # No mutation of guarded_turn, candidate attempts, or validation.
    anchor = '    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}'
    if result.count(anchor) != 1:
        raise ValueError("SC_SE_NATIVE_PREFILL_DRIFT")
    result = result.replace(anchor,
        "    if _sc_native_request:\n"
        "        system += '\\nNative model request: prepare compact editable native source or a bounded construction recipe. The native render worker is not connected; do not claim actual renders or tool execution. Never switch to song or lyrics generation for this asset.'\n"
        "        yield {'type':'STATUS','phase':'SC_SE_MODEL_PREP','reason':'Preparing native model data; existing validation remains active.'}\n"
        + anchor, 1)
    ast.parse(result)
    return result

def patch_ui_v2(source):
    """Show actual server acknowledgment while the verified answer is still buffered."""
    marker = "// SC_SE_NATIVE_ACK_V2"
    if marker in source:
        return source
    anchor = '        const message=String(g.text||"").trim()?"Writing the response":'
    if source.count(anchor) != 1:
        raise ValueError("SC_SE_NATIVE_UI_DRIFT")
    # The acknowledgment is an observed status, not a persisted assistant answer.
    source = source.replace(anchor,
        '        ' + marker + '\n'
        '        const nativeAck=(g.status||[]).find(e=>e.phase==="SC_SE_MODEL_ACK");\n'
        '        const message=String(g.text||"").trim()?"Writing the response":nativeAck?String(nativeAck.reason||"Native model request accepted"):', 1)
    # The human-readable acknowledgment is already supplied by the server.
    # The activity label dictionary may differ across deployed UI revisions.
    labels = 'OVH_INTENT_READY:"Reading your request",'
    if source.count(labels) == 1:
        source = source.replace(labels,
            'SC_SE_MODEL_ACK:"Native model request accepted",SC_SE_MODEL_PREP:"Preparing native model data",'+labels, 1)
    return source

def _test_v2():
    assert native_request("Create an original legendary sword with §E native geometry and render it")
    assert native_request("Build a 3D armor mesh")
    assert not native_request("Write a Python calculator")
    assert not native_request("Write an original song about §E 3D models")
    assert not native_request("Explain a 3D model")
    fixture = 'def generate_events(payload):\n    """Existing docstring."""\n    prompt=payload.get("prompt","")\n    compact_kind="standard"\n    system=""\n    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}\n    yield {"type":"DELTA","text":system}\n'
    patched=patch_runtime_v2(patch_runtime(fixture))
    assert patch_runtime_v2(patched)==patched
    ns={}
    exec(compile(patched,"<synthetic native fixture>","exec"),ns)
    events=list(ns["generate_events"]({"prompt":"Create a §E sword model"}))
    assert events[0]["phase"]=="SC_SE_MODEL_ACK" and "not connected" in events[0]["reason"]
    assert events[1]["phase"]=="SC_SE_MODEL_PREP"
    assert not any(e.get("phase","").startswith("SC_SE_") for e in ns["generate_events"]({"prompt":"Write a song"}))
    ui='        OVH_INTENT_READY:"Reading your request",\n        const message=String(g.text||"").trim()?"Writing the response":fallback;'
    assert "nativeAck.reason" in patch_ui_v2(ui)
    assert patch_ui_v2(patch_ui_v2(ui))==patch_ui_v2(ui)
    drifted_ui=ui.replace('OVH_INTENT_READY:"Reading your request",', 'OTHER_LABEL:"Ready",')
    assert "nativeAck.reason" in patch_ui_v2(drifted_ui)
    assert patch_ui_v2(patch_ui_v2(drifted_ui))==patch_ui_v2(drifted_ui)
    print("SC_SE_NATIVE_ACK_V2_SMOKE_PASS")

if __name__ == "__main__":
    _test_v2()
    import ast
    assert production_lesson("Generate 3D armor")
    assert production_lesson("Render the current model", True)
    assert not production_lesson("What is the weather?")
    assert not production_lesson("What model of phone do I have?")
    assert not production_lesson("Build a Python calculator")
    fixture = 'def generate_events(payload):\n    prompt = payload.get("prompt","")\n    compact_kind = "test"\n    system = ""\n    yield {"type":"STATUS","phase":"OVH_PREFILL_PROFILE","reason":compact_kind}\n    yield system\n'
    patched = patch_runtime(fixture)
    assert patch_runtime(patched) == patched
    ast.parse(patched)
    ns = {}
    exec(compile(patched, "<synthetic fixture>", "exec"), ns)
    assert LESSON in list(ns["generate_events"]({"prompt":"Render 3D armor"}))[-1]
    assert LESSON in list(ns["generate_events"]({"prompt":"Render the model","forgeContext":{"workspace":"model"}}))[-1]
    assert not list(ns["generate_events"]({"prompt":"What is RAM?"}))[-1]
    try:
        patch_runtime("pass")
    except ValueError:
        pass
    else:
        raise AssertionError("drift must fail closed")
    print("SC_SE_MODEL_PRODUCTION_CONTEXT_SMOKE_PASS")
