# §C character work in §E

## In a conversation

Start a new character with a description, or attach reference images and start the message with `@render`. For example, try this text request.

> @render Create a slender athletic tall female assassin character with a silver ponytail, black fitted armor, silver trim, purple cape, purple scarf, violet eyes, unmasked, unarmed. Seed 5317

For a reference request, use a front and a side view in a neutral pose. Both should show the scalp and soles. Attached images with just `@render` target the primary subject. To specify what matters, try “@render the primary subject, teal cape and no weapons, unarmed”. A new image request starts a fresh model. An ordinary image question stays in image chat.

Once the editable model appears, keep working in that conversation. For a generated character with a cape and bracers, try these messages in order.

| Message | Expected behavior |
| --- | --- |
| Make the cape teal | Update both panels and report the count of unchanged parts. |
| Make it violet | Retain those two targets from the verified revision. |
| Make the bracer matte | Ask which side. |
| Both | Apply the prior finish request to both bracers. |
| Make the left bracer red | Change one part. |
| Continue | Reopen the last verified checkpoint for further review. |

Use **Compare with previous render** to inspect when the matching earlier model is present. Tap a preview to zoom. The expandable activity list preserves the work for review. The live timer measures time observed in this chat. A view is checked only when its capture event arrives. The worker can provide separate face and three-quarter detail events. A verified download confirms integrity and rendering. Check the separate Vision verdict before treating any draft as visually reviewed.

**Edit local copy** starts a device-side branch. A local JSON attachment also uses the device path. Inspect parts and use commands such as “move the left bracer down by 0.005”, “move it up by 0.005”, “undo” and “redo”. Rotation and scale require one part because group pivots vary. Download the edited JSON to move it to another device. A local edit does not revise the server checkpoint.

## Construction and boundaries

- `native_authoring_job_v1.py` routes the request, checks image observations, builds a constrained plan, validates the native document and tracks rendering and visual review. A complete text prompt can use the direct path. Vision provides observations and a separate set of numeric landmarks. Only the user's request supplies explicit overrides. The image route still depends on the resident services.
- `native_character_v1.py` joins the fitted collar to the jaw and nape after scaling and rounding. The throat reuses the two perimeter samples and stitches their differing counts with triangles. Preserve co-located seams when editing. Ear roots meet the same head surface. `native_limb_v1.py` shapes the arms and legs by cross section. `native_detail_v1.py` creates UV paint. Custom paint takes precedence over a recolor. Full shader support for every PBR channel is outside these checks.
- `native_landmarks_v1.py` accepts at most ten rows of the form `[1,"front","head",0.46,0,0.54,0.125]`. Images start at one. X is centered at 0.5. Both axes use the subject's height. Y runs down from the scalp. Front controls width and side controls depth. Head, shoulder, waist, hip and knee observations affect nearby surfaces with a common smooth displacement. Width and depth adjustments are limited to 9.5 percent and vertical offsets to 1.2 percent of stature. Exclude hidden, cropped or ambiguous measurements. Unreliable rows drop out. Low-poly requests skip fitting.
- `native_revision_v1.py` resolves narrow color and finish requests using known authored component IDs. A pronoun needs a preceding targeted revision in the same thread. Color changes refuse unmatched custom paint. Other modeling requests use the existing program and review path. The revision summary comes from validated part differences.
- `swrlz_native_worker.py` reports captures. `swrlz_native_job.py` verifies packet hashes and preserves renderer admission, timeout and memory checks. `native_upload.py` and `native_packet_ui_v1.js` present the current job and saved chat history. `native_upload.js` owns the local copy and browser storage.

## Design references and refinement

The original studies informed different parts of the builder. Nyxen R05 supplied rib and shoulder profiles, jaw and nape landmarks, facial planes and the waist transition. The earlier body atlas informed cheek shadows, skin gradients and hair strands. Vesper Meridian Regent informed the mask, collar, thigh guards and greave overlap. Corvin Briar Oracle informed layered equipment, a separate focus and edge treatment. These are independent meshes in a shared neutral stance without animation or rigging.

The planner chooses twelve fields including build, outfit, hairstyle, colors, mask, mantle, weapon and height. Supported text choices take priority. A fixed seed such as `seed 42` repeats procedural variation for the same input plan. The inferred plan itself can vary. Named studies and reference requests skip random styling. Elemental cues take precedence over class palettes. Shadow, solar, arcane and steel styles offer additional choices. Use “plain” to omit patterned trim.

Try `@render a slender duelist with tan skin, lilac hair in a ponytail with violet tips, silver trim, a bare midriff, violet eyes, unmasked and unarmed`. The exposed abdomen replaces the covered waist. Covered torso surfaces are omitted under the cuirass. Arms and legs end under the cuffs and greaves. Panels turn at exposed edges. The detailed skull remains complete with hair removed. Uploaded originals retain their surfaces.

The full-body default uses spline profiles, detailed ear and face surfaces and separate curved locks. Strand UVs follow their lengths. A typical ponytail map measures 192 × 384 and the face map measures 512 × 384. Rolled seams, guard layers, glove fingers and a folded collar provide silhouette detail. The camera derives portrait framing from the current head vertices. Ask for “low-poly”, “lower quality” or “performance mode” on a new model for smaller geometry. Rerendering preserves the original mesh.

The native authoring budget allows 64 parts and 100,000 vertices. Keep decoded JSON below 9,000,000 bytes and the compressed packet within 2,600,000 bytes. Each checkpoint carries its own complete document and views. These limits apply to generation. Device import uses a separate size budget.

Vision can request corrections after capture. The worker compares a changed capture with the retained version before promoting an automatic refinement. Pause and stop apply at checkpoint boundaries. Initial validation can fail before a saved draft exists. Repeated rejected attempts or an unavailable review can leave the last verified model available while the worker waits and retries. The refinement loop depends on the connection and a running worker. Inference allows 15 minutes without content and corrections use a 2,048-token generation budget. Renderer, memory and packet limits still apply.

## Matching a painted character sheet

Attach one painted sheet and its optional wireframe for the same figure. Use PNG or JPEG bytes with a matching extension. Attach the images separately after unpacking an archive. A useful test is “@render Reconstruct the main character in these two views of the same subject. Match the worn outfit, plate colors, trim and cape. Use the wireframe for proportions. Unmasked, unarmed.” Use a separate request for a different character. For several named subjects specify the name or image numbers.

The activity list distinguishes observed colors, estimates and silhouette measurements. A full standing front view works best. A cropped portrait, ambiguous pose or wide drape can prevent measurement. The build can continue using inferred choices. A measured shoulder width does not imply a measured waist or side depth. Inspect the first verified views and the review verdict separately.

### Implementation and checks

1. Read the primary outfit and validate fields against the allowed styles and color roles in `native_reference_v1.py`. Resolve the subject before sampling. Ignore grayscale sheets for color. Supplied front bounds are hints checked against the image. On hosts without Pillow the worker can read transient RGBA pixels using the existing sandboxed, offline browser.
2. `native_landmarks_v1.py` checks standing silhouettes, separating candidate panels by their background and row spans. Use bilateral front samples only where there is support on both sides. Preserve the Vision estimate for uncertain color regions. Median colors and bounded quartile ranges temper reflection, background and shadow outliers. User-specified part colors override corresponding observations.
3. `native_character_v1.py` builds the hollow shells and overlapping sections. The reference path assigns the chest, shoulders, bracers, greaves, boots, belt and underlayer independently. A contrasting plate inset can be supplied directly or located on both sides of the ribcage with a compatible lining estimate. The front drape (split, short, long or absent), hip plates (tiered, single or absent), shoulder layers and relief are separate choices. The two courses of overlapping tassets follow the fitted cloth surface with turned edges. The fit grid can be removed for equipment without drapes. `native_detail_v1.py` uses the sampled tones, native material presets, UVs, selected finish and motif family to generate paint. The group records the recipe so scoped edits can regenerate affected paint. These maps approximate surface appearance. There is no recovered source UV atlas or measured physical roughness from a sheet.
4. Verify in §E using the wireframe, material captures, texture receipt and visual review. Compare the dominant shapes, color boundaries, trim, garment contrast and glints. Automatic geometry repairs protect the palette. Use a targeted chat edit for a color or finish change. A successful import and a positive likeness verdict are separate checks.

Run `python native_reference_v1.py`, `python native_landmarks_v1.py`, `python native_authoring_job_v1.py` and `python native_revision_v1.py` for local checks. The deployment test uses synthetic inputs. Keep private reference art and any derived models outside source control.

## Optional private reference library

Build the index on the machine that has access to the source models. Use a local manifest like this.

```json
{"assets":[{"path":"/private/model.json","category":"character"}],"revisions":[]}
```

Run the following inside `training/forge-modeling`. Keep both files private and give the service account read access to the index. The default index location is `~/.local/state/swrlz-model-library/index.json`. For another location set `SWRLZ_MODEL_LIBRARY_INDEX` in the service environment.

```sh
python native_model_library_v1.py --manifest /private/manifest.json --output /private/index.json
```

The loader accepts raw Model Forge documents and a single File menu wrapper. The planner receives category summaries and bounded numeric examples. Bounds overlap can flag proximity but cannot prove surface contact. With no local index, built-in construction knowledge remains available. Keep source models, private indexes, images and render packets out of Git.

## Repeat the checks

Use Python 3.11 or later with Pillow. Browser checks also require Playwright and Chromium at `/usr/bin/chromium`. Run from this directory.

```sh
set -e
python native_model_library_v1.py --selftest
python native_landmarks_v1.py
python native_limb_v1.py
python native_authoring_v1.py
python native_authoring_job_v1.py
python native_revision_v1.py
python swrlz_native_job.py
python swrlz_native_route.py
python native_autonomous_qa_v1.py
node --check native_upload.js
node --check native_packet_ui_v1.js
python native_upload_qa.py --local-revisions
```

For a verified production-format packet generated by the native worker, also run `python native_packet_ui_qa.py native_packet_ui_v1.js < packet.json`. The input must contain the compressed JSON, previews and receipts. A raw Model Forge download alone lacks these fields.

For a hosted acceptance pass, exercise text, two genuine uploaded views, a side clarification and one follow-up. Check matched parent hashes, unchanged topology on recolor, actual material uploads, all four views, Vision review, cancellation, thread switching and comparison on a phone. Use the renderer lock. Two simultaneous direct captures on a small CPU host can exceed the 150-second worker budget. Keep the live project unchanged during preview.

### Rear silhouette and fabric checks

When long hair and a cape overlap in the neutral pose, inspect the back and side together. The high-detail generator finds the exposed back of both cape leaves after scaling. It projects all corners of the hanging hair triangles against that surface, moves the locks together along Z, then tapers the offset to zero below the crown. The UVs, tip widths and roots stay fixed relative to their strand. This is a bind-pose fit. Recheck motion separately after rigging.

On heraldic cloth, check for negative space within the crest and between strokes at normal viewing size. Newly generated fabric uses an open pattern marked `heraldic2` in the paint recipe. The earlier `heraldic` recipe stays available for edits to existing pieces. Use `python -m unittest test_native_costume test_native_texture_upload` to check clearance, fabric recipes and texture readiness without external services.
