# Held GLB import study R01 — not a release

Base commit: `81f4de524842be61a5f3af6bfad5666c2aacbe83`. Exact sealed runtime SHA-256: `c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9`.

This directory intentionally has **no deployment workflow, shipped runtime changes, private models, screenshots or credentials**. The local benchmark harness injects one prototype in memory when requested. The deployed Model Studio and Forge currently accept JSON only; forced GLB selection is rejected by JSON parsing.

## Reproduce locally

Use Node, Playwright and a Chromium executable with software WebGL (SwiftShader). Point the harness at the exact archived deployment overlay and at a pair of authorized local files for the same independently produced asset. The private fixture must have named `root` and `head` bones and `idle_main`/`idle_look` clips; edit the proof for other fixtures.

Create a local JSON config outside the checkout:
```json
{
  "prototype": true,
  "overlay": "/path/to/exact/sealed/overlay",
  "fixtureDir": "/path/to/authorized/local/model/pair",
  "out": "/path/to/private/receipts",
  "chromium": "/path/to/chromium",
  "nativeTargetPartId": "<native target id>",
  "files": {
    "model.json": {"name":"example.model.json","sha256":"<exact private file sha256>"},
    "glb": {"name":"example.glb","sha256":"<exact private file sha256>"}
  },
  "expect": {"triangles":0,"vertices":0,"bones":0,"clips":["idle_main","idle_look"],"textureDims":[4096,4096]}
}
```
Run `node scripts/se-glb-import-benchmark-r01/benchmark.cjs /path/to/local.config.json`. Fill actual counts and SHA values rather than placeholders. The isolated harness aborts on mismatch, checks visible workspace and engine-native rig and actual pose application/restoration, and waits for texture-queue completion followed by two animation frame callbacks. Set `prototype:false` to test the exact unchanged runtime and forced GLB rejection. Local timings exclude network/Drive and page startup. The paired test alternates 3 cold browser contexts per format on one browser process.

## Scope

This is a limited study only: one embedded primitive, one mesh, one skin, named world-oriented rest joint reconstruction, embedded PNG/JPEG color atlas, supported rotation tracks, no arbitrary animations or GLTF/GLB guarantee. Native-only authoring metadata, source normal vectors and extra PBR texture maps are not represented by this path; the original GLB remains intact; do not merge or deploy the prototype. Native interpolation differs from glTF animation sampling; round-trip parity remains unverified. Improve complete format fidelity, bounds checks/security, bind transforms, PBR textures, interpolation, multiple meshes/materials and real-device benchmarking before proposing a release.
