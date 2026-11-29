# SYNTHIA SE596 — screenshot-driven chest refinement
- SE595: 147 vertices changed, 16-view desktop/mobile Chromium run 46302791200 passed. Actual screenshot inspection showed a slightly pointed side contour.
- SE596: one welded-neighbor smoothing pass along Z, 105 vertices changed, max additional displacement 0.02388, retained roughly 82% of peak added depth. Source 25b0826aa672d2c7ad5ac57c90cb060247a69540; staged adc697d9e7f1e338ab56aefc3d953cf41e22a239.
- SE596 run 46303221260: both server Chromium profiles passed and both 16-view contact sheets visually inspected. Geometry artifact 15326542291, desktop 15326731827, mobile 15327011141.
- 8,880 render vertices, 15,302 triangles, 22,953 closed welded edges. Area ratio 0.8961344–1.0075600, min normal cosine 0.9628615. Zero UV degeneracies, negative winding or positive-area overlaps.
- UVs, indices, rigid armor geometry and all four texture maps unchanged. Fuller contour partly occludes the core rim from some angles without hiding the jewel in reviewed views.
- Scene SHA256 5c86f16de47865cb464e5e561a4245d0eba0040906bfbf3e3296ebb150f992d8.
- Asset-only release run 46303532542; no production verification claim until live receipts pass. No rigging or animation work yet.
- Lesson: GitHub concurrency groups replace pending runs even with cancel-in-progress=false. Check cancellation and retry only after shared browser lock releases; preserve other active UI candidates.
