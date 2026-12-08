# §C → §E model production v1 — candidate

Status: source candidate only. No deployment, model-weight training, render receipt or live editor acceptance claimed.

## Source and design

Owner supplied Corvin Production Workflow, Model Generation Master Prompt, SC-SE Integration Plan, and Ashen Solstice render boards. The documents teach model-production techniques, not a dependency on the external renderer used in the historical workflow. The owner explicitly requires native §E rendering and inline §C previews. No external DCC, coordinate conversion or separate renderer. The referenced original source and native asset JSON were not attached; a native test asset is needed for visual acceptance, not for defining the architecture.

The previous modeling curriculum remains intact. The common OVH prefill adapter adds bounded model-production guidance to relevant turns, including regular chat and integrated chat. Verify both actual routes on the deployed revision; the repository contains the deployment patch, not the complete active inference engine.

## Candidate tools

- model_production_v1.py: shared lesson and exact-anchor, idempotent runtime adapter. Run with Python for synthetic positive/negative and source-drift checks.
- native_preview_v1.cjs: capture candidate for an isolated, source-pinned §E Model Studio browser. Loads native JSON through existing renderer validation and scratch loader, checks mesh IDs, uses native camera presets, captures actual viewport images, records hashes. The caller must boot a fresh local scratch browser with no account or project state. Do not use a live editor for capture. No external rendering software. Run the worker with bounded CPU/memory/time and cancellation; never execute arbitrary chat-generated code on the application host.

## Required shared runtime tool contract (not implemented yet)

Use one owner-scoped production service for both chat surfaces. Expose typed build, inspect, render, compare, revise, cancel and verify_forge operations; allowlisted recipes only, isolated worker, bounded queue and resource budget. Accept approved source artifact IDs/hashes, locked IDs, theme, parts, intended views and revision. Return immutable candidate artifact ID/hash, manifest, metrics, actual PNG view references and errors. Keep geometry/paint out of the language-model context. Give the visual reviewer image pixels plus named part references; record observation → source edit → rerender. The authoring generator, native browser worker bootstrap, visual reasoning call, durable queue, authenticated artifact store and inline chat preview UI are separate integration steps. Both chat surfaces must use the same §E renderer. Inline preview may show native captured frames and optionally mount an interactive isolated §E viewer with orbit/zoom; never build a second scene renderer.

Chat displays genuine rendered image cards (front/side/rear/three-quarter, later detail sheets), status from actual worker events, and native JSON download. For revision, keep earlier versions; show failure without replacing the last good preview. Never substitute generated concept imagery.

## §E handoff

The existing native loader is exposed as SWYRL_ENGINE_WORKSPACES.loadStandaloneModel in the candidate browser review. The current Model Forge Import JSON → Apply scene is the initial acceptance oracle. Do not expose an unrestricted direct loader or add whole model files to the current language-model typed command batch.

Regular §C: user chooses Open in §E, navigates to Model Studio and retrieves an owner-bound staged artifact by ID and SHA-256. If no authenticated active target exists, offer download/manual import rather than guess.

Integrated §C: use existing authenticated host MessagePort/presence infrastructure. Bind preview to account/session/thread/project/version and active Model Studio. Proposed typed host actions: stage_model_preview, apply_model_revision, cancel_model_preview. Stage has no scene mutation. Recheck hash, project, version, visibility and authorization after asynchronous operations. Explicit Apply replaces the intended scene through native Forge validation/load path; use existing recovery/undo semantics and preserve current scene on rejection. Component swap is a separate operation with dependency checks. Refresh pose chooser after apply. Return actual target revision, loaded mesh IDs, groups and source/display paint dimensions.

## Acceptance before release

1. Execute synthetic tests and compile candidate scripts; run against source-pinned actual inference source.
2. Run an actual native asset and malformed envelope, duplicate IDs, bad indices and UV fixtures through native validation. Capture a known native scene and compare real front/rear/profile/hero frames. Test texture readiness and memory, camera fit and part alignment. Validate group/pose references, degenerate triangles and shell-specific topology. Do not claim visual parity from static checks.
3. Prove regular chat and embedded chat both route relevant requests to shared context; unrelated requests remain unchanged. Test actual model responses, not merely lesson insertion.
4. Prove actual worker builds a held-out prop and produces real chat render cards; revise a named defect and verify unaffected identity hashes.
5. Prove the exact artifact through the current native Forge import/apply in an isolated Model Studio; then verify active-project handoff, stale project, cross-account denial, cancellation, undo, no duplicates and failure preservation on mobile and desktop.
6. Measure source bytes, decode cost and actual frame performance before selecting 4K/8K delivery. Do not conflate estimated decoded RGBA with GPU residency. Keep original 8K authoring files separate if device limits require.
7. No release until source, test, deployment and live receipts exist. Do not alter sealed engine versions for this teaching-only candidate.

The Ashen Solstice reference illustrates the target art direction: coherent ivory/crimson/violet armor, layered feather shoulders and cape, open-cage reliquary focus and a matching phoenix. Teach the technique and module coherence, not copying this silhouette into every generated asset.


## Native production placement policy (2026-12-07)

The same actual generated native model and capture receipt serve both surfaces.
- Standalone §C: render inline, provide exact JSON, no live editor access or mutation.
- Embedded §C: render the same artifact inline, then stage it for §E using the existing authenticated host lease and typed native operation. The isolated render scratch is not the user's active project.
- A new model may be placed automatically only when the authenticated, visible, bound model workspace is actually empty, clean, in Edit, has no active preview or transaction, and its state still matches the request snapshot.
- Occupied or dirty workspace: ask whether to create a separate workspace, append or replace; show current project/model and part counts. Cancel leaves everything unchanged. Append requires stable collision-free part/group identifiers and native transaction/undo; replacement requires a committed recovery snapshot. Do not substitute a whole-project load for model-only placement.
- Existing-model revisions require an explicitly identified native target and a review of the proposed changes; never treat a fresh asset as a revision. Approval is bound to the artifact SHA-256, account, thread, generation, lease, project/workspace identity and current native revision. Revalidate after approval and consume approval once.
- Closed/detached host, changed target, expired lease, play/simulate, active edit preview, failed recovery, or stale revision: keep the chat artifact, pause editor mutation, report the reason, and request fresh context if the user wants to proceed.
- Report editor placement only after native transaction success and actual host receipt. Chat render success is not an editor-apply receipt.

Reference decision fixtures: `native_handoff_policy_v1.py`. The pure policy is not an authority or deployed editor operation. OVH's published account-only install blocks editor operations; integration must enable the existing server-owned generation/lease protocol through reviewed §C and §E releases, add the bounded exact-model operation to both allowlists, and verify it in authenticated host tests. Do not bypass account-only mode, pass raw code to the host, or infer capabilities from a URL/iframe flag.
