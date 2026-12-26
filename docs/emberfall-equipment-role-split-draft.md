# Emberfall equipment-role split (draft scaffold, NOT a release)

Baseline: exact sealed SE635. Preserve current menu environments, profile storage, legacy saved project v1–v15, editor starter cards, landscape/portrait controls. This source cannot be composed without the final independently approved Aeloria level-one native asset descriptor; no unverified fallback is permitted.

## Identity and cache contract

- `showcase-nyx`: exact R11 legendary look, existing corrected menu-only idle and intro R02.
- `showcase-aeloria`: exact R35 legendary grounded-staff showcase, paired grounded idle R01 and intro R03 on the transient preview only. Required grounded idle must be verified; unavailable preview is explicit. An unavailable/mismatched intro leaves the verified grounded idle, not a side-carry idle.
- `starter-nyx`: exact level-one Nyx R03 native; approved authored locomotion clips preserved.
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

The source transform only patches the native provider, menu hero/paired preview animation, starter routing, new saved references, and existing exploration-only guard for the new variants. Actual world/sky/HUD, controls, and legacy paths unchanged. Current scaffold has passed source-anchor syntax and synthetic cache/reference fail-closed tests; no real Aeloria starter claim is made. Final release candidate must use immutable verified native assets and prove normal menu entry, both class showcase poses/animations, actual separate starter loads, existing profile compatibility, starter save/reopen, legacy save reopen, B11 and B09 routing, missing/mismatched pins preserving current editor state, no private ID/bytes in public source, and full resource cleanup in actual local Chromium. No deploy from scaffold.