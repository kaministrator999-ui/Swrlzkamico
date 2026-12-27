# R12 — unrestricted testing catalog

The review manifest explicitly uses `testing-all-class-skills-at-start`: all eight skills per class are available at rank one immediately, for both new characters and migrated R01–R05 profiles. No first defeat, character level, point expenditure, or quest prerequisite is required to select, assign, or cast an ability.

- Normal mana cost, cooldown, class ownership, collision/target validation and safe-zone restrictions remain active.
- Skill XP remains tied to confirmed use. Rank advancements and tier choices retain their original mastery/skill-point requirements, so these can still be tested independently.
- Migration is explicit and monotonic: only previously locked rank-zero records become available rank-one records; pre-existing rank/XP, cast ledger, tier choices, assignments, level, quest and defeat evidence remain intact. The first real defeat no longer resets existing unlocked skills or generates duplicate unlock rewards.
- Old manifests retain their original first-defeat policy for regression coverage. This new policy applies only to the opt-in Act I review, not the older live game or other projects.
- A separate ability arena is being developed independently: passive immortal mobs by default, optional attack/mortality toggles, no normal progression contamination.
