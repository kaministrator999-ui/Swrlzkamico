# Standalone game VR entry R15

Native Emberfall project hub → game menu → character creation → game-start presentation hides the editor toolbar by design. The original editor Enter VR button was no longer visible after starting the game. R15 places a separate Enter VR button on the existing game HUD, only visible while the standalone game presentation is active on an XR-capable browser. It calls the existing user-gesture WebXR entry, respects busy/session state, hides while immersed and restores on session end. No new gameplay logic or shared editor project assumptions. Menu navigation remains project-specific and existing browser-only gameplay remains unchanged.

The owner-only combined overlay additionally incorporates the independently verified alchemical VR resources. Proprietary media and the combined private overlay are excluded from public source review. Physical headset testing remains the owner's next validation step.
