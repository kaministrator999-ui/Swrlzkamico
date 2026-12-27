## Studio Shell R02 — viewport-first and availability follow-up

Actual R01 Chromium review exposed two legacy issues: the old Game Engine header occupied nearly the entire short landscape view, and legacy animation shortcuts appeared actionable without an armature. R02 puts the existing §wyvel launcher into the world editor's workspace navigation row, makes seven quick actions a single row on short landscape, gives portrait actions readable four-column layout, and collapses the obsolete topbar only while it contains no visible native interactive control. It reopens the row automatically when an eligible control appears. All native menus and quick actions keep their IDs and handlers.

A setup-aware tool availability check now disables genuinely armature-dependent rig/pose/animation commands, visibly identifies why, and adds the existing Open Rigging route when it is useful. Native Create Rig, lab controls, project import/open and valid editing actions are retained. Two exact preexisting literal newline text tokens are removed from style boundaries. The short-landscape directory places its three workflow groups side by side.

Build R02 *after* R01: `python scripts/patch_studio_shell_r02.py --source <r01-overlay> --output <r02-overlay>`. Review only; no stage, merge or deploy.
