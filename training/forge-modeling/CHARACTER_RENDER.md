# Native character drafts

Try `@render a slender duelist character named Lyra with lilac ponytail, purple armor, silver trim, unmasked, no cape, unarmed` in a new thread. For an existing model use its exact part IDs for edits. Bare rerenders and revisions keep their existing routes.

The resident coder chooses twelve fields with a constrained grammar. Explicit supported choices override suggestions. Three builds, three outfits, four hair shapes, skin and palette slots, mask, mantle, weapon and height vary independently. The compiler generates the surfaces locally. These are editable humanoid studies with a shared stance. They have no rig or animation. Requests for facial closeups, individual equipment and creatures belong to the general authoring path.

## Construction references

- Nyxen R05 Void Duelist and its procedural source informed the waist, rib and shoulder sections, anterior facial depth, neck transition and covered scalp reduction.
- Vesper R15 Meridian Regent informed the mask, collar, thigh guards and greave overlaps.
- Corvin Briar Oracle and the construction notes informed layered equipment, a separate focus and visible edge treatment.

Hollowing here means omitting hidden surfaces during generation. The cuirass replaces the covered torso. Arms and legs end inside cuffs and greaves. Panels turn at exposed edges without a solid interior. Hair hides selected rear scalp triangles. No process deletes faces from uploaded originals. This is an independent low-poly construction and does not import the reference meshes.

## Refinement

After capture, Vision can request a targeted correction. Re-render and compare before promoting a checkpoint. Pause and stop act at checkpoint boundaries. After four rejected attempts or an unavailable review, retain the verified model and recheck it with a delay of up to 60 seconds. An expired one-hour attempt can retry. There is no checkpoint or attempt count cutoff. A successful review completes the job. The stream still depends on a running worker and connection. Initial validation failures can occur before a checkpoint exists. Geometry inference allows 15 minutes of inactivity and refreshes on content. Corrections allow 2048 tokens each. Vision, memory, JSON size and renderer protections still apply.

Run native_authoring_job_v1.py for character and slow-stream fixtures, then native_autonomous_qa_v1.py for the checkpoint and control cases. The deployment probe stops after the first verified character packet and checks the requested inclusions and exclusions.

## First-pass portraits and materials

The R05 v7 facial study informed the arched brows, inset eye sockets, cheek and nose profiles, tapering jaw and shaped lips. The R04 painted body atlas informed placement of the skin gradients, eyelid shading, warm cheeks, vertical strands and navel. The generated meshes and indexed PNGs are independent of the source assets. Portraits use the native camera projection and current face vertices in the same renderer. The four full-body views remain intact.

Try `@render a slender duelist with tan skin, lilac hair in a ponytail with violet tips, silver trim, a bare midriff, violet eyes, unmasked and unarmed`. Supported palette words can select roots and tips independently. The abdomen replaces the covered waist only when exposed. The costume uses a shared vertical dye gradient. Mirrored parts share the same color ramp. These are low-poly stylized studies, with painted irises and sculpted features. They do not include facial rigs, simulation or high-resolution production skins.

## Detailed characters by default

A new full-body humanoid request uses smooth spline profiles, a dense face and separate curved hair locks. For the smaller build include "low-poly", "lower quality" or "performance mode" in the initial request. Rerenders retain the actual previous geometry. An existing low-poly draft is not silently replaced.

The crown's UVs converge at the gathering point. The asymmetric fringe, temple layers and ponytail have length-based UVs. Their 192 × 384 RGB paint follows each strand and the face uses a 512 × 256 skin map. Rolled seams, layered shoulder guards, individual glove fingers and a folded collar provide additional silhouette detail. The shared posture remains upright.

The model limit is 9,000,000 decoded bytes with up to 100,000 vertices and 64 parts. The message carries the complete compressed source, with a 2,600,000 byte packet limit. Native checks verify the geometry hash on restore and download. The browser acceptance test uses the detailed character for its JSON download. Large models use more bandwidth and storage, and each retained checkpoint includes its own geometry.


New original character builds sample a design once per request. Use seed 42 to repeat procedural choices with the same initial plan. The inferred plan can still vary. Named studies and reference prompts skip random styling. Explicit supported features take precedence. Bobs, braids, buns, waves and curls use mesh changes. Body proportions, garment panels and shoulder profiles share measurements. These are fitted templates with a finite palette. Automatic fitted corrections preserve component identities and UVs, then require a changed capture and a positive visual comparison. Restoring a prior model does not count as a new edit.

Elemental cues such as frost, fire, forest and ocean take precedence over class palettes. Shadow, solar, arcane and steel styles provide additional options. Each palette pairs garment colors, trim and hair gradients. UV borders follow the garment edge and use different grain for silk, matte leather and metal. Use plain or unadorned to omit patterned borders.
