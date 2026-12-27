# Studio Workflow R03 (source-only review)

Base exact R02b at 681e1b61bb4b879d06042cb7d6b8701355cf006a. Applies only after R01/R02 shell patches. 
- Manual Model Studio file-import parity for direct native swyrl-model-atelier-v1 JSON and existing wrapped form, through unchanged existing validation.
- Native Frame All invoked only after successful import, never on navigation; quiet and view-only.
- Rig refresh treats authoritative selected joint as source of truth, not hidden stale Rig dropdown. Before: selecting Head in Pose Lab and changing to Animation reverted to motion_pivot_b; after: Head persists through Pose→Animation→Pose→Model.

Actual isolated Chromium with exact 15,063,660-byte private Aeloria starter fixture (SHA-256 b4f02df58f093cbd14e674d6dd54c2342d0b71ec0f15b99f815015a5e8ea7a9d). Direct import retained 37 bones, six original clips, active clip. Camera distance 11.2 → 3.0320940592354613. Selected Head rotated via range keyboard input, named pose saved; playback/stop through contextual native buttons and return across all labs. Invalid direct input rejected without altering loaded rig or camera. Actual native export download (80,531,962-byte wrapper), parse and re-import through native file picker preserved named pose, original clips and active clip; file round-trip in same isolated application context, not a cloud save or fresh app restart. Native export used existing handler dispatch. Zero page errors. Fixture and export bytes are not committed. No live network or credentials; no deployment. 

Known separate issue: portrait Pose Lab overlays model. R04 may explore true viewport resizing; not part of R03.

Run `CHROMIUM_EXECUTABLE=<path> node scripts/test_studio_workflow_r03_browser.cjs <generated-overlay> <output-dir> <private-native-model.json>`.
