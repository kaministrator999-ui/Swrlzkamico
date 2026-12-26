# Emberfall equipment-role split (draft scaffold, NOT a release)

Baseline: exact sealed SE635. Preserve current menu environments, profile storage, legacy saved project v1–v15, editor starter cards, landscape/portrait controls. This source review requires explicit immutable descriptors for all showcase and starter roles. It remains qaOnly and has no staging or deployment job; the R05-R3 gameplay starter is approved for isolated review, not production.

## Identity and cache contract

- `showcase-nyx`: independent R11-derived Showcase Visual R04 native, with corrected menu-only idle R04 and exact final intro R04-R3. All three must verify the new source base and compatible endpoints atomically before model materialization. Intro media is prefetched for compatibility; playback remains explicit-only and disabled for reduced motion. The original R11 pin remains an unchanged legacy gameplay/archive role.
- `showcase-aeloria`: exact R35 legendary grounded-staff showcase, paired grounded idle R01 and intro R03 on the transient preview only. Required grounded idle must be verified; unavailable preview is explicit. An unavailable/mismatched intro leaves the verified grounded idle, not a side-carry idle.
- `starter-nyx`: current exact R05-R3 controlled-test pin supersedes the held R03/R04-R2 descriptors. Independently validated locomotion and all active clips remain.
- `starter-aeloria`: final verified level-one native pin supplied after actual QA. No placeholder or implicit R34/R35 role is allowed.
- Legacy roles `character`, `aeloria`, `guardian` and all existing saved references remain exact and available through existing editor/movement-test routes.
- Only active menu showcase requests can use a role+SHA keyed in-memory cache. New Start Game releases that cache before any gameplay asset load; starter and legacy requests cannot read it. Wrong purpose, missing pin, authorization or checksum errors fail closed. No raw owner model bytes persist in local profile data.
- Profile format does not change; existing named profiles simply preview their class's showcase and use the newly verified class's starter loadout when starting a **new** exploration. Existing saved projects reopen their own exact prior assets without migration.

## Versioned save references

| Variant | Schema |
|---|---|
| nyx-b09-starter | swyrl-lanternreach-assets-v16 |
| aeloria-b09-starter | swyrl-lanternreach-assets-v17 |
| nyx-b11-starter | swyrl-lanternreach-assets-v18 |
| aeloria-b11-starter | swyrl-lanternreach-assets-v19 |

v8–v15 remain reserved for already prepared independent civic/B13/B14 work; v20–v21 reserved for future B14 starter references after integration. Each new ref has exact starter asset name/hash/size and level-one loadout identity. Mixed refs, changed hash, duplicate or missing actor, extra keys, and incorrect actor roles are rejected. This is visual equipment selection, not inventory/progression, stats, combat or an item-ownership system.

## Scope and proof

The source transform only patches the native provider, menu hero/paired preview animation, starter routing, new saved references, and existing exploration-only guard for the new variants. Actual world/sky/HUD, controls, and legacy paths unchanged. Current review has passed source-anchor syntax, synthetic cache/reference/atomic pair fail-closed tests, and source-only CI. Real Aeloria starter native and GLB have independent validation. Final release candidate must use immutable verified final Nyx starter and all showcase native assets and prove normal menu entry, both class showcase poses/animations, actual separate starter loads, existing profile compatibility, starter save/reopen, legacy save reopen, B11 and B09 routing, missing/mismatched pins preserving current editor state, no private ID/bytes in public source, and full resource cleanup in actual local Chromium. No deploy from scaffold.

## Exact controlled B11 proof (R05-R3 starter candidate)

Review runtime JS SHA-256 `ba3fe09b324ac75c863486671efbe26ea9211be9dee678d9f6b9fa17e8f636f0`, paired HTML `7e97e3943372b7ef4cb4d12992919e81d51d9a5373fd484b30c619843c958873`; source-review workflow 52017996698 success. Isolated mobile landscape Chromium fixture authorization; optional showcase/stage media deliberately withheld. Each normal menu profile creation and Start Game requested exactly B11, the chosen starter and collision media; no legendary media, and no cross-role cache. Exact native refs v18 Nyx and v19 Aeloria with two actors, profile and spawn [0,0,150] validated. Each actual joystick walked, ran, returned to idle with actor position change. Nyx clips: idle_armed_main_r02 → walk_armed_refined_r01 → run_sprint_armed_refined_r02 → idle; Aeloria clips: idle_regal_main → walk_regal_staff → run_regal_staff → idle. Separate fresh desktop browser per character reopened the native snapshot from file input, verified exact same three media and actor positions/profile. All four sessions passed with zero page and shader errors. This certifies controlled B11 starter routes, not production, full legendary menu visual proof, B09/B14 integration, old-save browser verification, or combat. Final revised legendary Nyx preview is certified separately below.


## Exact final corrected showcase proof

Final review runtime JS `eecc9391aa86eaef491459e77eb1d48732f307af8cb171898a04de3a42e3f1e0`, paired HTML `573e9c7a3616af3cdd1d357191e36d051c9d67bf4bc48f9ef3c089506d1f76df`; source-only CI 52018666147 success. The only difference from the prior controlled starter-tested runtime is the Nyx showcase/idle/intro exact pins and matching transient intro rig base hash (three HTML lines, one runtime JS line). Separate actual isolated mobile Chromium sessions for both class selections each loaded full native weathered Hollow Sun R02 title and Lanternreach square R03, actual legendary native hero and actual exact menu idle/intro wrappers (5 media requests, 0 starter media). Nyx default authored idle, explicit intro and return to authored idle verified; Aeloria explicit grounded staff intro, return to grounded staff authored idle verified. Each created a profile, captured actual portrait and 915×412 landscape views, retained editor scene unchanged, closed the menu and verified renderer/hero/stage create-dispose counters and cache bytes zero; no page or shader errors. No production deployment, no B14 or gameplay panels composition yet. Final combined release must repeat exact user entry tests on its final runtime hash.
