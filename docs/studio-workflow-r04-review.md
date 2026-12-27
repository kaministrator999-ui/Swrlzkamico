# Studio Workflow R04: portrait lab dock

Stacked on exact R03 source 396dfead6db225679215b10c01463f95ebdaeb69.
CSS-only, portrait max-width 680px. Actual existing canvas resizes when Pose/Rigging/Animation controls open; native ResizeObserver updates projection; closing restores full viewport. No duplicate canvas, new rig mutation, native action replacement, VR/game UI, or startup changes. Native environment actions stay reachable in slim left rail; Explore expands its existing panel when opened.

Actual isolated Aeloria (same exact private fixture as R03) 390×844 browser:
- Full native canvas 390×709.31, all three open lab canvases 390×307.22, aspect 0.55007 → 1.27036; native lab top y409.23, canvas bottom y399.22 (10px gap).
- Native Pose close restored 390×709.31, actual orbit drag changed camera, selected Head persisted through Pose→Rigging→Animation; no page errors.
- Actual screenshot inspection: model no longer covered by Pose or wide default environment panel. Existing floating § Tools/Chat buttons can still overlay the very bottom of the scrolling lab panel; native scroll and actions remain available. Not represented as a complete desktop, physical-phone or VR ergonomics certification.
- No production network, credentials, asset upload or deploy.

Run `CHROMIUM_EXECUTABLE=<path> node scripts/test_studio_workflow_r04_browser.cjs <generated-overlay> <output-dir> <private-native-model.json>`.
