# Lanternreach Nyx R11 locomotion — held source review

**Scope:** Nyx B14 starter gameplay only. Exact source baseline is the owner-published runtime at commit `81f4de524842be61a5f3af6bfad5666c2aacbe83`. No game asset file, menu, showcase, Aeloria, town, collision, credentials or package-promotion metadata is changed. This draft is not a deployment payload; production sealing/promotion is intentionally separate.

The original 7 m/s input displacement is disconnected from the short R11 walk/run/sprint cycle. The candidate increases sagittal stride using two-bone IK (1.48/1.73/1.92 times), preserves existing leg bone lengths and authored boot world orientation/ankle height, preserves original upper-body pose quaternions and hand-rigid dual blades, blends mode changes over 180 ms, and preserves an equivalent gait phase between movement cycles, including authored two-cycle variants. Gait phase advances from achieved physical distance; input speed targets are 1.02/2.80/4.42 m/s. Actual achieved speed controls gait during acceleration/deceleration. Heading turns at a bounded rate and travel is reduced during reversal. The original exact native asset, 48-bone rig, 24 clips and all poses remain untouched.

Native browser QA uses the exact owner-provided B14 map, collision document and R11 starter model via a private local fixture manifest; these are not committed. The browser test launches the actual game through character creation, validates all fixture SHA-256 hashes before use, and exercises transition, reversal, keyboard input and return to idle. Configure private `overlay`, `output`, `runtimeSha`, `chromium`, `iwerBundle` and `assets` fields (id, name, local file, MIME type, SHA-256), then run:
```
node scripts/nyx-r11-locomotion/qa_lanternreach_nyx_locomotion_transition.cjs /private/fixture-config.json
```

The local Chromium game passed native loads and zero page/shader errors. Continuous transition and reversal QA passed; physical keyboard input reached sprint, then stop returned to idle. Exact geometry audit sampled 552 authored motion frames across the three gaits and three run variants; long-bone lengths retained floating-point precision, ankle heights unchanged, blade-to-leg nearest-vertex distance proxy remained above 0.10 m. This is not a complete all-triangle collision certification. Rendered frames are private owner review evidence. Software rendering proves actual geometry and animation playback, not physical Quest frame rate. Owner approval and runtime release sealing are still required before promotion.

## Reproducible candidate

The exact 10,883,804-byte baseline JavaScript is sealed at SHA256 `c8b9a21db4654c900bb79795f5cf935387b445426f996bf9ab63a8d94f0090a9`. The held patch reconstructs the final tested runtime SHA256 `5ea2300014fe5bf705d3f112224bc4a8559531f6c88b6b26ba019a13bf85a602`, checks JavaScript syntax, and never writes into the baseline or release manifest. No other runtime bytes are changed except the precise disjoint patch hunks. Build with:
```
python scripts/nyx-r11-locomotion/build_nyx_r11_locomotion_candidate.py --baseline .deploy/engine-runtime/payload/overlay/swrlz-engine-v11.552.js --output /tmp/nyx-r11-candidate.js
```

Exact private asset hashes (operator supplies the actual files via the existing authenticated library; files are not present in the repository):
- R11 Nyx level-one starter native JSON: `bb22676f0ff9605b77bfd965e16b5ec8b3029f51586214eda7675185cbd80be4`.
- B14 arrival ZIP: `7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0`.
- collision JSON: `990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715`.

Actual native game A/B median longitudinal stance-foot skating measured from rigid foot-sole vertices (stable samples, ground threshold 4 cm; not claiming zero sliding): walk 2.199→0.210 m/s (32/31 contact samples), run 3.709→0.871 m/s (21/22), sprint 5.002→0.678 m/s (13/21). Steady player speed: walk 2.80→1.02, run 4.90→2.80, sprint 7.00→4.42 m/s. Native mesh and rig unchanged. Minimum measured foot vertices remained above floor (9–13 mm); max measured bone length error <1.2e−14 m. A/B playback and continuous mode-change, reversed movement, bounded yaw, real keyboard, stop and idle passed without page/shader errors. Review video is native scene frame rendering at 12 FPS playback capture, not a headset performance benchmark.
