# SE startup/template library R01 — review candidate

**Scope:** overlay-only. No change to engine JS, save/import format, authentication or server, studio shell, game or VR. Built and reviewed independently against held #603; no deployment or merge.

## Checklist
- [x] Inspect real startup controller, template categories, and local project controls.
- [x] Separate explicit starter and saved-project routes while preserving native continue, open, Google sign-in, recovery and optional saved default controls.
- [x] Focus and search the real starter catalog. Retain original entries and group navigation; graceful empty search and clear.
- [x] Responsive welcome and catalog styles; keep loading, status and error announcements.
- [x] Exact anchor and output verification on SE636, #603 and provisional integrated overlay; original engine JS unchanged.
- [x] Script syntax smoke check.
- [x] Supply isolated Chromium harness.
- [ ] Execute Chromium desktop/mobile with native project open and screenshots on writable isolated workspace; no production data.
- [ ] Review integrated studio patch and hand off to root for approval and separate deployment process.

## Design rationale

The welcome is a task-oriented launch surface, not a new authentication mechanism. "Browse starter projects" and "Browse my projects" invoke the existing explicit local continuation control and then open the real project library and selected tab. No automatic opening, no new storage/default writes, no fabricated catalog content. Existing starter cards and permission gates remain intact. The search operates on actual catalog children, retaining native actions and categories and showing a count for the selected category. Original visual direction: clear deep navy panels, restrained teal emphasis, readable labels, low-visual-noise hierarchy.

Reference research (general interaction concepts only):
- [Unreal Engine: Creating a New Project](https://dev.epicgames.com/documentation/unreal-engine/creating-a-new-project-in-unreal-engine?lang=en-US) — choose a purpose/template before creating.
- [Blender: Splash Screen](https://docs.blender.org/manual/en/latest/interface/window_system/splash.html) — separate new-file and previously saved-file actions.

## Compile
```sh
python scripts/patch_startup_templates_r01.py --source qa/candidate/overlay --output qa/startup-r01/overlay
node --check scripts/startup_templates_r01.js
CHROMIUM_BIN=/tmp/chromium node scripts/test_startup_templates_r01_browser.cjs qa/startup-r01/overlay qa/startup-r01/evidence
```

The script requires Python 3, Node, Playwright and a supported Chromium. The browser test serves the desktop overlay on loopback and uses fresh isolated contexts. The native saved library is intentionally enabled only on the canonical engine origin; the mobile saved-library test emulates that document origin by fulfilling only five exact local static paths from the candidate overlay before navigation (both HTML entrypoints, engine JS and two UV modules). Every other HTTP request and all WebSockets are blocked; no production endpoint is contacted, no account/Drive credentials or cookies are used, and no origin gate is changed. The IndexedDB fixture uses only a clean native scene in that disposable context. The harness observes the actual splash fade before screenshot, drives visible native starter and saved-project controls, and records screenshots, stage checkpoints, intercepted request counts, exact hashes and failure diagnostics. It does not use any external models or private asset IDs. Materialize the candidate overlay separately; the source-only branch does not embed or replace production binaries.

## Deterministic patch receipts (pre-composition)

| Input overlay | Patched index/modeler SHA256 | Engine JS |
|---|---|---|
| SE636 base | a1cffd80996dcf187befd01b5458e78b35e211712b60daffe76ae2fdbc6374b4 | unchanged |
| Held #603 | 1bb205e21fb44fc5111b835881329d04f3ce352d8ec20de333b8967bbd8f59e2 | unchanged |
| Previous provisional integrated R01 | 033524e2df38b4bb36dd2ae1e1b00323c068459a259c67585b9cb7e19d498da5 | unchanged |

Exact #603 base 6b386d025e541364f89ad709cb83d7fce51592fd. A new integrated output hash is expected after other agents' independently authorized source changes. Browser behavior is not certified by source checks alone.

