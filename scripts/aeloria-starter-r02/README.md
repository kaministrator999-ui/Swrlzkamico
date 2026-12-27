# Aeloria R02 held locomotion candidate
Source only; do not deploy directly. Build into a separate overlay from sealed live main, then validate on exact owner-private fixtures. Existing v27/legacy references remain immutable. R02 adds new v28 B14 starter, only this new variant uses new speed thresholds and facing-aligned acceleration. Other Aeloria variants and Nyx remain untouched. The new character asset is a separate owner-only native and GLB. No private assets, access tokens or Drive IDs are committed.

- Authored stance speeds: .9617494 / 2.4234361 / 2.8604639 m/s.
- Game targets: 1.02 / 2.70 / 3.65 m/s, phase-preserving 180ms blend, speed-driven animation cadence, turn before reverse translation.
- Live baseline .717 / 1.757 / 1.757 m/s; no sprint. Exact isolated game actual R01 and R02 B14 launch, keyboard and direct movement, collision and three native fixture reads, zero page errors. Native visual and GLB rig/skin review complete offline. No physical headset validation.
- Stable stance sampled median ankle drift (mm/s): baseline .206/.382/.400; R02 .106/.828/.224. This is not a continuous all-body collision certification. Native sample BVH verified zero staff vs nongrasp body and legs across 96 gait and 144 blended samples.
- Candidate module SHA f6a7466280b9faa38e15423542ce810a7db43a9cde4eabe4bd6e0d25562ee664 on exact live baseline. Builder separately tested with held Nyx R01 and R02 overlays.

Run `python scripts/aeloria-starter-r02/build_candidate.py --overlay <exact-overlay> --output <new-dir>`; actual game test requires private externally supplied fixture manifest per QA harness.
