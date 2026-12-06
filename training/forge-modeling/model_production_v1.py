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

if __name__ == "__main__":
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
