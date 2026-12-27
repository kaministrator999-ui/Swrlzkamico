# Nyx R02 held source review — swift arm drive and slightly longer strides

R02 preserves the previously validated held R01 candidate (#631) as its exact parent. This stacked source-only review does not change the published runtime, assets, release manifest or promotion files. Exact R01 reconstructed SHA256 `5ea2300014fe5bf705d3f112224bc4a8559531f6c88b6b26ba019a13bf85a602`; final R02 candidate SHA256 `5ee14ed26ae9288f2d4052221d8212a2f882c1e194b922a898a0efc8cb7f80c2`. Scope is Nyx B14 starter gameplay only, not Aeloria or the character-selection showcase.

Added controlled sagittal shoulder pitch opposite the leg, an anatomical elbow hinge flex, and phase-aware 180 ms blending. Original wrist local quaternions and digit pose remain intact; both daggers are rigidly attached. Leg stride gain increases from 1.48/1.73/1.92 to 1.52/1.79/1.97, with cadence references updated. Walk/run/sprint movement targets remain **1.02/2.80/4.42 m/s**. Existing torso motion, smooth turns, floor collision and native character skin are preserved.

Exact private fixture hashes are unchanged from R01:
- Nyx R11 starter JSON: `bb22676f0ff9605b77bfd965e16b5ec8b3029f51586214eda7675185cbd80be4`
- B14 arrival ZIP: `7959e60e653392e51be44bdf0a51d6aecf5e5f3dbc4e1a23e329390d2a9c6bd0`
- B14 collision JSON: `990148b5a6d7fa4032b708196886f6264bf55028c890e3036ca26da9e4f25715`

Actual native browser A/B gameplay tests passed using the exact pins, no page/shader errors. Both ran continuous walk/run/sprint/reverse/walk/stop and real W key input. Equal-input rendered playback sampled 18 frames per gait per runtime, software-rendered 12 FPS capture (not an actual Quest FPS test). Steady-state wrist sagittal travel R01→R02: 13.1→27.6 cm walk, 15.3→33.8 cm run, 20.8→40.1 cm sprint; ankle sagittal travel grew approximately 2.7–3.6%. Median stance-foot longitudinal sliding improved .228→.221 m/s, .852→.741 m/s, .864→.596 m/s. Mean walk sliding changed .309→.315 m/s; run/sprint means improved .786→.762 and 1.157→1.101 m/s. Foot vertices remain above ground; actual arm and leg lengths preserved within 1.3e-14 m numerical error. Steady local wrist quaternions matched native authoring within 3.3e-14 degrees; maximum arm local rotation step during tested transitions was 6.53°/frame at 60Hz. No physical-device performance claim.

Offline exact native skin audit included all rigid dagger components and 552 gait samples. Blade median remains at least 2.5 cm medial to the gripping-hand median; nearest vertex proxy to non-grasp body >7.5 cm. This excludes intentional grasp surfaces and is not full-character collision certification. Original 48-bone skeleton and 24 clips/poses unchanged, no new asset file or public private-data access.

## Reproduce without modifying published runtime

```
python3 scripts/nyx-r11-locomotion/build_nyx_r11_locomotion_candidate.py --baseline .deploy/engine-runtime/payload/overlay/swrlz-engine-v11.552.js --output /tmp/nyx-r01.js
python3 scripts/nyx-r11-locomotion-r02/build_nyx_r11_locomotion_r02.py --baseline /tmp/nyx-r01.js --output /tmp/nyx-r02.js
```

Both scripts check SHA and node syntax, do not overwrite baseline, and R02 verifies byte-invariance outside actor animation adapter and the exact Nyx cadence references. QA operator supplies private fixture manifest (overlay directory containing candidate runtime and existing unchanged assets, output directory, runtimeSha, Chromium path, IWER bundle path, and three local SHA-verified assets). Run `node scripts/nyx-r11-locomotion-r02/qa_nyx_r11_locomotion_r02.cjs /private/config.json`. This creates actual native transition samples and rendered frames. No fixture bytes are committed. Owner approval and release sealing required before any promotion.
