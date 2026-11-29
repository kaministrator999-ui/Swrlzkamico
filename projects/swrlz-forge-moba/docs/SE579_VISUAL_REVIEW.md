# SE579 — native UI visual-review runner (candidate, not installed)

The previous root-installed QA runner is a bounded smoke test. It opens Projects
with direct DOM mutation and verifies only starter load and UV-number overlays.
This candidate retains its sandbox, blocked networking, read-only exact assets,
receipt hashes, fixed CLI, and existing screenshot keys. It adds actual
Playwright clicks, orientation controls, Material shading, panel/bounds
dismissal, pointer zoom/pan, six full-view screenshots and desktop close-ups.
No engine JS is injected and no model data is modified. Diagnostic evaluate
calls are read-only.

The new `visualScreenshots` receipt field and `review/*.jpg` ZIP members
are additional evidence, not automatic proof of quality. Each needs inspection.
Close-up framing, touch/mobile behavior, the precise Settings toggle, and
the installed server's receipt-size budget are unverified until run on OVH.
If a control fails, capture the actual failure and correct the workflow/UI;
do not bypass the user interface.

## Release boundary

Concurrent SE577 is using the shared main candidate payload. This branch
does not modify that payload or publish anything. The installed
`/usr/local/libexec/swrlz-engine-browser-qa.py` is root-owned; the existing
deployment SSH command cannot replace it. The administrator can review this
new source and use the existing authorized installer for a later upgrade.
Keep the existing fixed runner and gate as rollback. Do not authorize
arbitrary commands or network access. Existing smoke-test workflows can
ignore the separate review image entries. A dedicated evidence extractor
should verify their SHA-256 receipts and extract the new review folder.

## Current visual defects observed in SE576/SE577 Chromium evidence
- Waist: distorted, doubled gold piping across the front/rear hip seam.
- Boots: noisy gold strokes and uneven-looking sole transition.
- Upper body and head: full-frame renders are too small to assess face,
  hands, joint continuity, and material finish. Inspect actual close-ups.
- Hip plate: lateral placement is improved in the SE577 candidate; retain
  this change, and check clearances from front, rear and both sides.
- UI: settings and selection overlays obscure geometry during inspection.

Next candidate: derive a revised native asset from the actual accepted latest
geometry and UVs. Retain the model's palette, remove distorted paint strokes,
evaluate seams and accessory clearance, and use the real import menu for
each file revision. Publish only the exact visually reviewed asset and
repeat on live. No claim of acceptance until that evidence exists.
