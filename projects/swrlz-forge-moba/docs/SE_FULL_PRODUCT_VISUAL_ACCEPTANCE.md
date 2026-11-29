# §E full product visual acceptance

Scope: all user-facing §E surfaces, not only the currently loaded character. A
successful load, screenshot capture, source check or deployment is not visual
acceptance. A capture without review remains CAPTURED, not APPROVED.

## Coverage matrix

| Surface | Initial UI capture in candidate runner | Further behavior to exercise before acceptance |
| --- | --- | --- |
| Startup and Projects | Local startup, game/model starters, My Projects | Resume, blank project, search, save/reopen, clone, delete confirmation in disposable draft, authentication through authorized account session |
| Game Engine | Workspace navigation | Scene tree, actor creation and selection, transform/inspector, grouping, terrain, physics, play/simulate/stop, each tool and starter |
| Model Studio | File, shading, six views, desktop detail captures, tool family entry | Native picker import/export and round trips, all nested tools, sculpt, selection, topology, transforms, history, dialogs, gestures |
| UV Editor | Existing open/expand/numbering smoke actions | UV island selection, edits, zoom/pan, export/import, material binding, mobile overlays |
| Rigging | Lab entry | Bone creation and hierarchy, selection, weight paint, pose, save/reload |
| Animation | Lab entry | Timeline, keys, clips, playback, pose, export |
| Particle Studio | Workspace and create control visibility | Create/edit emitter, preset, preview, burst, attachment, duplicate/delete in disposable project |
| Materials & Textures | Workspace and panel tabs | Create/edit material, texture import/paint, procedural controls, preview, assignment and export |
| VR | Not covered by current desktop/mobile Chromium profiles | Quest/controller interaction, readable panels, tools, locomotion, VR import/export |
| All surfaces | Independent capture/blocked receipts | Responsive layout, no overflow or overlap, hit targets, scrolling, focus/keyboard, touch, loading/error/empty states, menus, duplicate controls, readable hierarchy |

## Iteration contract
1. Verify exact live baseline and active deployments before writing.
2. Navigate using Playwright clicks, file chooser, pointer, scroll and keyboard
   on the same controls available to a person. Read-only introspection is
   supplementary, not an alternate route for user actions.
3. Capture actual UI at desktop and mobile sizes, inspect every relevant image,
   log observed problems, and prioritize concrete improvements. Missing control
   or blocked action is a defect or coverage gap, not a successful test.
4. Change the smallest correct owning layer. For ordinary model refinements,
   revise the independent model file rather than redeploying the engine.
5. Re-run affected interaction paths, inspect fresh screenshots, and regress
   adjacent controls. Keep accepted baseline, version and source receipts.
6. Publish only reviewed and tested changes through existing authorized gates,
   then navigate the live build and inspect screenshots again.
7. Repeat for remaining surfaces; report explicitly which surfaces are captured,
   blocked, visually approved or still untested. No blanket "finished" claims.

The candidate runner is not installed or executed on OVH. Its first-pass scope
is broad capture, not exhaustive behavior coverage. The existing root-owned
runner and 8 MiB / timeout constraints may require separately authorized
installation and smaller review batches. Never weaken isolation to get a pass.
