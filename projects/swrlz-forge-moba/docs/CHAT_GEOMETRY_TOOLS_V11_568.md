# SE568 — §Chat native geometry tools

## Scope and source of truth

This additive engine delivery layer extends the existing §C → native §E
typed-operation transport. The Model Atelier project, current editor snapshot,
renderer, native history, cloud save and schema remain authoritative. It does
not execute LLM-generated JavaScript or Python.

Source: `runtime/chat_geometry_tools_v11_568.js`, inserted by
`scripts/delivery_chat_geometry_v11_568.py` through the canonical
`scripts/package_static_delivery_v11_552.py`.

## Supported operations

| Command | Payload | Result |
| --- | --- | --- |
| `mesh.inspect` | `{op,id,vertexIds?}` | Counts, bounds, up to 24 sampled vertices, UVs and incident face counts |
| `mesh.audit` | `{op,id}` | Triangle counts, boundaries, nonmanifold/winding/zero-area diagnostics |
| `mesh.extract` | `{op,id,faceIds}` | Read-only bounded region (up to 24 triangles) with source ID mapping |
| `mesh.compare` | `{op,id,otherId}` | RMS/max vertex displacement **only for identical indexed topology** |
| `mesh.editVertices` | `{op,id,edits:[{id,position}]}` | At most 32 exact vertex positions per approved native batch; maximum 1 local unit per vertex |

`mesh.editVertices` preserves index and UV arrays, validates the entire
candidate, checkpoints native Undo and records a native editor change only if
coordinates differ. Edits to rigged/animated projects, authored meshes with
extra deformation metadata, active gestures and scratch workspaces are rejected.
Single-operation batches require a current lease/context and host validation.

These commands operate **only on indexed topology meshes** in an open native
Model Studio context. They do not generate or alter an arbitrary uploaded
JSON document merely because it appears in §C conversation history.

## Explicit exclusions

- No new renderer is introduced. Existing `editor.frame`, isolated §C
  `@render` production and screenshots are separate established systems.
- No spatial nearest-neighbor, facial landmark recognition or visual-reference
  image similarity exists in `mesh.compare`; correspondence must be exact.
- No complete geometry arrays are placed in the LLM's editor context.
- No AI-side planner change or production deployment is claimed by this commit.
  The deployed §C planner must recognize these new typed operations and issue
  the existing exact user-approved native batch.

## Verification

`node --check runtime/chat_geometry_tools_v11_568.js`

`node tests/chat_geometry_tools_v11_568.cjs`

`python tests/test_chat_geometry_delivery_v11_568.py`

GitHub Action: `verify-chat-geometry-v11-568.yml`.

The source and synthetic host checks cover topology, bounds, extraction,
comparison, UV/index preservation, invalid edits, and delivery anchor drift.
They do **not** establish a compiled SE609 runtime or live account end-to-end
acceptance.

## Production gate

The current `.deploy/engine-runtime/payload` and SE609 browser-reviewed
runtime must be treated as a baseline, not replaced by an older rebuilt v11.552
module. Before the established GitHub manual production deployment:

1. Rebase/add this scoped transform on the **current** reviewed production
   runtime, retaining all later SE609 code, model assets and manifests.
2. Build and parse-check the exact assembled module; run native editor
   context/batch/Undo integration tests, both mobile and desktop Chromium
   reviews, and proof of no existing character or VR regression.
3. Update only the approved runtime overlay and its hashes, stage via the
   existing guarded process, invoke the established manual production
   publishing workflow, then verify the actual served module and §C approvals.
4. Verify standalone `@render` separately; its planner and isolated worker
   are not modified by the engine-side SE568 changes.

Do not describe this source release as live until those gates pass.
