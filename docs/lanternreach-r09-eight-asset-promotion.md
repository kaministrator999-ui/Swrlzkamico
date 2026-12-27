# Lanternreach R09 — held deployment preparation

Status: **review only, not staged, not deployed**. R09 source is exact held PR #619 commit `0202aa50c2b85c147241fb1d472b90a11d162f85`. Live SE636 is not changed by this PR.

## Why the administrator step is required

The installed root-owned static publisher historically accepts only five runtime files. R09 adds the exact two existing MIT-licensed Quest Touch model assets and their notice, so promotion requires all eight as one atomic directory transaction. The source package includes the files, but the existing restricted remote check does not attest their published bytes. The proposed helper reports the actual live hashes for the five core files and match/missing/mismatch for the three optional pinned assets.

No new SSH command, sudo permission, network access, service restart, authentication or web-server change is proposed. The helper accepts either the original five exact paths or those five plus **all three** fixed controller paths at their pinned sizes and SHA-256. It rejects unknown paths, partial controller packages, QA-only manifests, unmatched bytes and unapproved eight-file stages. The publisher checks physical staged/live bytes and receipts, preserves the entire old live directory, and verifies rollback before and after its atomic exchange. The authorized manual promotion workflow cross-checks all eight server readback lines and the actual installed receipt, verifies HTTPS still responds with Basic auth (401), and restores the prior directory if additional post-deploy verification fails after a confirmed changed R09 deploy.

## Exact administrator-only upgrade

On an OVH administrator shell, obtain both files at the **immutable reviewed commit**, never a mutable branch, and verify the supplied SHA-256 values before running anything. The deployment account cannot install root-owned software. Installer replaces only `/usr/local/sbin/swrlz-engine-publish`, accepts only the known previous helper hash, preserves a backup, and verifies the existing restricted `swrlz-engine-check` before/after. It refuses an unknown installed helper or unsafe file path and leaves the old helper intact.

- Prior expected helper SHA-256: `2f2a343996c2ab3097693152879ef43527aee94118d15fef6b419f56e7ecab9b`
- New helper SHA-256: `303f62e8c7e6ba531e5522c54429c60a60f40fdd1253583c99b7aaa946c1bbe4`
- Installer SHA-256: `5d28abd0dd16bf2a402545ba94905fd6d5a4f61a1d06aeefafefea5f42772336`

Expected success: `SWRLZ_ENGINE_RUNTIME_EIGHT_ASSET_GATE_INSTALLED`, plus `SWRLZ_ENGINE_RUNTIME_GATE_EIGHT_ASSETS_V1` and the live hash report. If the old hash differs, stop; do not force installation. This step does **not** deploy R09.

## Manual sequence after gate verification

1. Verify installed gate capability and the approved SE636 live five-file baseline. Existing three controllers may be absent or exact; unknown differing bytes stop the release.
2. Integrate the exact source stack and deployment adapter into canonical `main` **with ancestry preserved**, not squash/rebase. Keep production payload unchanged. Review-only CI and private native receipts are required.
3. Manually run `ovh-lanternreach-r09-stage-only.yml` on main with `prepare=true`. This reruns source tests, isolated root publisher transaction tests, the fresh public real starter/animation import and responsive menu regressions, then requires actual installed root gate proof and exact live baseline. It seals the exact eight-asset payload with approval and records a rollback pin. It does not deploy.
4. Confirm the sealed main commit, exact eight hashes, old five baseline, private native hero + VR evidence, and no unrelated changed production paths. Run existing `ovh-engine-runtime-promote.yml` manually with operation `deploy`.
5. Require exact source synchronization, eight server hash readbacks, root installed capability/readback and `SWRLZ_ENGINE_RUNTIME_DEPLOY_OK`, `SWRLZ_ENGINE_R09_EXACT_EIGHT_LIVE_VERIFIED` and `SWRLZ_ENGINE_HTTPS_AUTH_PRESERVED`. No claims of live completion without these receipts. Physical headset comfort remains unverified.

## Actual private QA, no private data in repository

The sanitized receipt contains exact eight runtime hashes, actual R09 Nyx and Aeloria B14 starter launches, movement, menu return, native project save and reopen/play in a separate browser process (schemas v26 and v27, both original native actors preserved), and the prior actual emulated stereoscopic headset interaction. The 103 town texture groups, 119 collision parts, exact controller assets, all four Menu/X hold actions, five ray clicks and restored movement passed. No private assets, IDs, or user credentials are committed. Public starter/animation and menu browser tests do not verify a signed-in live account or a physical VR headset.

