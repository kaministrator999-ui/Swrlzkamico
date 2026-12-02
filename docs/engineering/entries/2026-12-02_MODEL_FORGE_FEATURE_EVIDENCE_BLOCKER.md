# Model Forge feature evidence — 2026-12-02

- Candidate review run: 46849811092; source cb0d3ee84ec463259c9ca60db93a151abcce7d15.
- Python and JavaScript compilation passed, isolated candidate staged, sealed production payload restored (9880ac06f).
- Artifact 15588856888 contains desktop and mobile receipts and capture-blocker JSON, not Forge screenshots.
- Both receipts report `ok: true` with the previous UV-only checks and `native-uv-numbered.png`, not `swrlz-feature-evidence-v1`. This confirms the installed browser program was not updated. No visual approval or production promotion is supported by these receipts.
- Repository runner blob: 15d377601f0da21b792f5a0b353b77b31d3b7468 (`scripts/ovh_engine_browser_qa.py`).
- Existing root-owned browser bridge installer: `scripts/ovh_engine_install_desktop_browser.sh`. After syncing source and reviewing the installer and runner, an authorized server administrator can run the existing installer with the updated runner file as its single argument. No new SSH command, permission widening, sandbox changes, or access bypass is needed.
- Then rerun the isolated feature capture and inspect each tagged screenshot. Interaction success is not visual approval. Preserve failure evidence and iterate on actual issues before production promotion.
