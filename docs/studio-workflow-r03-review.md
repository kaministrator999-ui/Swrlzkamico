# Studio Workflow R03 (source-only review)

Preserves R02b at 681e1b61bb4b879d06042cb7d6b8701355cf006a. Adds manual Model Studio file-import parity for direct native `swyrl-model-atelier-v1` JSON as well as existing wrapped form, using the same existing validators. Reuses native Frame All after a successful import, without changing asset data. Aeloria starter is a private fixture and is not committed.

Browser test: `CHROMIUM_EXECUTABLE=<path> node scripts/test_studio_workflow_r03_browser.cjs <generated-overlay> <output-dir> <private-native-model.json>`. Actual local route isolation; no production, login or deployment. Validation in progress; final receipt follows.
