# SYNTHIA SE600 — pre-rig checkpoint

- Facial surface refinement over SE599: reduce baked shadows; preserve the geometry and UV topology. Native PBR maps rebound to the matching paint.
- Candidate inspection: https://github.com/kaministrator999-ui/Swrlzkamico/actions/runs/46311401195. Both desktop and mobile Chromium receipts passed and actual 16-view screenshots were visually inspected.
- Native PBR gold-pixel retention: desktop 20,616 / 23,946 (86.1%); mobile 1,312 / 1,741 (75.4%). Both receipts have zero errors and confirm source unchanged, original material intact, UV/paint mismatch rejection, texture and clay mode respect.
- Exact scene SHA256: 201a524e7730a9b5bc0be2e774fd639608a69d706639f5c5647606cdb478e6dd
- Exact paint SHA256: 10e49f0ed67b3df6201f9998d0f6d9a37b477372e094c087dec30c36fc5bd8f8
- Clean runtime SHA256: a005cf0dc925d2e863f626968ac6994128ed2b54cbde753c0a761289f7bf64d1
- Pre-rig inventory generator: scripts/synthia_pre_rig_inventory.py. 8,880 render vertices, 7,707 welded vertices, 15,302 triangles, 22,953 closed edges, 34 components (one flexible body and 33 rigid candidates), 1,115 coincident vertex groups. No bones or weights applied.
- Production release initiated: https://github.com/kaministrator999-ui/Swrlzkamico/actions/runs/46315490583. This checkpoint does not assert production or live verification completed.
- Remaining caveat: facial chin shading still appears strong in the matte renderer; PBR is softer. Further visual work should be driven by rigged pose testing rather than speculative static changes.
