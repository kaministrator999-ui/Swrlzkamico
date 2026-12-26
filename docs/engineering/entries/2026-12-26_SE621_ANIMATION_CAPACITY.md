# §E SE621 animation capacity (candidate, not deployed)

Owner request: move the native character animation bank from 8 to 128 clips, each from 32 to 1,024 authored skeletal pose keys; expand Google Drive native JSON transport/catalog/save limit from 32 MiB to 200 MiB. Retain integrity validation and mobile responsiveness.

- The shipped native cloth-skin schema remains identical. Full bank validation is strict at import and rejects malformed inactive clips, 129 clips and 1,025 keys. Hand authoring and native Lab/key edit gates consistently permit 1,024.
- Animation playback validates the working clip at activation, reads only the selected timeline, and binary searches its keys. Pose Lab creates labels without sampling all inactive midpoints; the game actor caches only its selected frame array. Existing key pose, interpolation, editor timing, and skeleton rotation bounds remain unchanged. Dense active clips avoid rebuilding all key labels every frame.
- Existing native JSON is still a single document: parsing and integrity validation read the whole document once, not a range-fetchable binary clip container. Editing/saving may still serialize authoring state, and a 200 MiB maximum is not a promise that every mobile device can render any 200 MiB model. The existing format and memory/resource safeguards remain.
- Drive allocates one bounded buffer at the server-declared size, rejecting overflow/short reads and changed revision/checksum. OAuth, read-only scope, checksum verification, authorization, existing archive limits and the 8K/geometry limits remain intact.

## Verification
Locally built exact SE620 overlay candidate, syntax pass. Actual extracted validator accepted 128 × 1,024, rejected overflow and malformed inactive data. Instrumented 600 animation frames: one selected validation, zero inactive timeline reads. Drive transport streamed, SHA-256 verified, and parsed a real 209,715,200-byte synthetic JSON; >200 MiB and inconsistent transfer/revision were rejected.

Local headless Chromium at mobile viewport, routed only to candidate bytes and synthetic Google Drive responses: imported 34 MiB (35,651,584-byte) model, 128 clips × 1,024 keys, selected final clip via Animation Lab and played/stopped. No actual account credentials or live deployment. CI repeats this and the unchanged original starter card, preserving screenshots and exact response hashes.

## Delivery
`ovh-animation-capacity-se621.yml` runs offline QA on PR. On main, manual dispatch with `prepare=true` runs the same QA and stages **only** the verified five-file payload, against exact unchanged baseline with a fresh Starter Card receipt. It does not contact OVH or deploy. Existing `ovh-engine-runtime-promote.yml` restricted manual promotion remains the publisher; no BUILD/PROMOTE request marker, source seal, root allowlist, or §C hosting path is modified. An independent real device/Google account acceptance remains pending. Never launch legacy stage workflow for SE621 because it rebuilds the older sealed source rather than applying this candidate.
