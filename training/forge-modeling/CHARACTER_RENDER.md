# Native character drafts

Try `@render a slender duelist character named Lyra with lilac ponytail, purple armor, silver trim, unmasked, no cape, unarmed` in a new thread. For an existing model use its exact part IDs for edits. Bare rerenders and revisions keep their existing routes.

The resident coder chooses twelve fields with a constrained grammar. Explicit supported choices override suggestions. Three builds, three outfits, four hair shapes, skin and palette slots, mask, mantle, weapon and height vary independently. The compiler generates the surfaces locally. These are editable humanoid studies with a shared stance. They have no rig or animation. Requests for facial closeups, individual equipment and creatures belong to the general authoring path.

## Construction references

- Nyxen R05 Void Duelist and its procedural source informed the waist, rib and shoulder sections, anterior facial depth, neck transition and covered scalp reduction.
- Vesper R15 Meridian Regent informed the mask, collar, thigh guards and greave overlaps.
- Corvin Briar Oracle and the construction notes informed layered equipment, a separate focus and visible edge treatment.

Hollowing here means omitting hidden surfaces during generation. The cuirass replaces the covered torso. Arms and legs end inside cuffs and greaves. Panels turn at exposed edges without a solid interior. Hair hides selected rear scalp triangles. No process deletes faces from uploaded originals. This is an independent low-poly construction and does not import the reference meshes.

## Refinement

After capture, Vision can request a targeted correction. Re-render and compare before promoting a checkpoint. Pause and stop act at checkpoint boundaries. If review is unavailable, retain the draft and report its status. A response allows 12 checkpoints, 16 attempts overall and four attempts per checkpoint. The one-hour refinement window resets after promotion. Geometry inference allows 15 minutes of inactivity and refreshes on content. Corrections allow 2048 tokens each. Vision, memory, JSON size and renderer protections still apply.

Run native_authoring_job_v1.py for character and slow-stream fixtures, then native_autonomous_qa_v1.py for the checkpoint and control cases. The deployment probe stops after the first verified character packet and checks the requested inclusions and exclusions.
