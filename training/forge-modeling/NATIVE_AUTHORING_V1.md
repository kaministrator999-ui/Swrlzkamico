# Inference-authored native modeling (first bounded release)

## Grounded reference contract

The owner's Google Drive SWRLZ Model Library was inspected using the actual JSON from Vesper-Meridian-Regent-R11, Vesper-Meridian-Regent-Meridian-Scepter, Tideglass-Riptide-Jackal and Act-I-Hollow-Sun-Road. These are data-format references, not models to copy into a fixture catalog. No Drive binaries are committed.

All four use root schema `swyrl-model-atelier-v1`, root `parts`, `meshGroups`, `references`, `poseNeutral`, `poseFrames`, `assemblies`. Their parts are `topologyMesh` with flat xyz positions, UV pairs, integer triangle indices; stable id, name, group, position, rotation, scale, color, material. Observed material values: matte, metal, silk, gloss, emissive. The reference files additionally contain `referenceLayout`, `editJournal`, `poseActive` and in some models `rigging`. UV paint is embedded data URI (`uvPaintPNG` can carry JPEG), with `uvPaintSourceW`, `uvPaintSourceH`, `uvPaintSourceBytes`, optional `uvPaintMaxSize`. Vesper R11 has `pbrSurface` schema swyrl-pbr-surface-v1 with preset, parameters, maps (response, normal, occlusion); and `runtimeLOD` enabled, switchDistance, low. These fields are observed, not a guarantee that all combinations or data sizes are accepted by every importer build.

Reference raw sizes range from ~5 MB to 122.8 MB. Current inline transport permits 200 KB native source and 110 KB encoded packet. Do not simply remove those limits. Large owner-scoped artifact storage and authenticated retrieval are a separate required upgrade.

## Execution

The ordinary native request is routed to the existing coder inference callback. It produces a compact typed modeling program (JSON data). Reviewed Python functions interpret operations into native geometry and serialize the final editable JSON. No arbitrary model-authored Python, eval, shell, filesystem/network calls or model-provided executable source. Supports boxes, ellipsoids, lathes, spatial tubes, swept custom rings, explicit custom indexed meshes, recolor, translate, resize, replace, add and remove. It is general composition, not asset-specific templates. The old cube/sword builders remain regression fixtures, and the existing exact legacy revision lane preserves historical sword semantics.

The actual sealed native renderer captures the exact document in disposable scratch. The chat packet carries real source and preview hashes. Prior revisions are recovered from the server-owned thread, not the client or a global path. Inference receives only part metadata, not giant vertex arrays. Revision lineage identifies parent SHA, changed/added/removed IDs and preserved count. No render or editor mutation is claimed on failure.

## Acceptance

Offline test: bounded program validation, arbitrary composition, unchanged-component preservation, rejected unknown op and duplicate keys, inference callback fixture. Live: unseen beacon, explicit two-part geometry, one-part recolor with exact unaffected source, identical rerender, persistence, packet UI download. These do not establish visual artistic quality or successful import of the full Drive library. Future work: artifact storage, procedural texture/PBR production, broader revision operators, automated visual feedback, integrated authenticated editor placement. No training of model weights is claimed.
