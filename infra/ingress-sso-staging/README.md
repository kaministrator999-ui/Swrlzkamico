# Separate authentication update: isolated OVH ingress staging candidate

**DO NOT DEPLOY TO LIVE OVH.** This is runnable staging code and a real browser/network test, not a production ingress change. It refuses non-loopback/non-reserved test hosts, binds local addresses, requires a staging-only flag and synthetic credentials, and does not modify Nginx, TLS, public DNS, §E/§C, Google OAuth, Drive, inference or the R10/R03 sealed release. The legacy Basic Auth routes remain protected and unchanged.

## Why two prompts

Canonical §E uses `https://swrlz-engine.duckdns.org` and embeds §C at `https://swrlz-chat.duckdns.org:8443`. Their HTTP Basic protection spaces differ by host/port; equal realms do not merge browser auth. The canonical Google OAuth/Chat auth runbook intentionally keeps host-only app sessions separate. Exact live Nginx server blocks/realms are not committed and were not verified; never share or print `htpasswd`, OAuth secrets, headers containing authorization or real session tokens.

## Run the isolated test

From `infra/ingress-sso-staging` on an isolated Linux staging or CI host, with Python 3.12+, OpenSSL and Chromium:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
LOOPBACK_IP=1 CHROMIUM="$(python -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path);p.stop()')" python test_gateway.py
```

`python test_gateway.py` (without CHROMIUM) executes real TLS client/network, private backchannel, SQLite restart, HTTP and WebSocket tests; it prints BROWSER_SKIPPED and must not be described as browser verification. The optional browser test uses generated disposable TLS certs and Playwright `ignore_https_errors=True` **only** for reserved loopback hosts. No external network or production login is contacted during tests. No actual credentials are emitted. The synthetic fixture currently uses loopback TCP private exchange because the cloud sandbox denies Unix socket creation; Unix socket transport is implemented, but requires independent execution on a normal staging server. A production trust certificate, DNS and TLS policy must be separately reviewed.

## Standalone staging service

Start two *synthetic or approved isolated* upstream applications bound to `127.0.0.1` on distinct ports (no production paths). Generate a fresh private directory and test configuration; do not provide a production password:

```sh
python create_stage_config.py ./stage-private --engine-upstream-port 19001 --chat-upstream-port 19002
python gateway.py --config ./stage-private/stage.json
```

Open `https://127.0.0.1:18443/` in an isolated Chromium profile, sign in to the synthetic gateway at `https://127.0.0.3:18445`, then visit `https://127.0.0.2:18444/`. The generator supports `--loopback-tcp-backchannel` only for environments that restrict Unix sockets, and `--experimental-embed` to permit only Engine→Chat staging embed. The latter is default-off; use `/_sso/embed-demo` on the authorized Engine origin to test the synthetic embed launcher. Self-issued TLS warnings are expected in the isolated fixture; do not disable cert checks in production or trust a staging cert globally. Stop the local service to roll back staging; no live configuration changed. Private directory is 0700, config/DB 0600; do not commit its contents, keys, logs or password hashes.

## Mechanics and boundaries

- One manually submitted form (PBKDF2-SHA256 hash; no real account). Login and logout explicit Origin + one-time server-held CSRF, rate limit; forms use strict-origin to preserve real browser Origin; callback/continuation uses no-referrer. A first-party completion document precedes continuation because Chromium may omit fresh Lax cookies within cross-site POST redirect chains.
- Root session and app sessions are separately scoped Secure/HttpOnly/host-only/Lax cookies; opaque digests persisted in SQLite. Exact callback and audience, browser attempt cookie/state, short-lived code, authenticated private adapter exchange, atomic consumption, expiry, global revocation, retired attempts cleanup. Distinct adapter secrets never enter browser; private Unix socket preferred; explicit loopback TCP staging fallback. Config and upstream host are allowlisted; no public listener. Stage password is never sent to any app; ingress cookies and cached legacy Basic Authorization are stripped by proxy, while app-level bearer Authorization/custom §C headers and app cookies are preserved. No raw password/access credentials in logs, query, local/sessionStorage; one-use opaque callback code/state is present in the redirect query briefly, then removed; a POST-only one-use embed grant can appear in trusted staging HTML, never a reusable session credential.
- All app paths default protected, including static/media/API, HTTP unsafe methods exact Origin, WebSocket handshake exact Origin and session, periodic revocation closes in-progress WS; streamed proxy response rechecks session. Auth and app error paths fail closed. No unauthenticated static bypass. Existing user OAuth callback with sensitive URL parameters cannot be persisted as a login return path; if ingress expired, authenticate separately before restarting app OAuth. App-specific cross-origin APIs or existing legitimate programmatic requests must be inventoried before integration; exact Origin checks are restrictive staging defaults, not assumed compatible with every existing flow. Already-authorized app jobs may continue upstream after connection revocation; do not interrupt inference as part of migration.
- Cross-site iframe needs more than Lax cookies. Experimental default-off grant is parent/target/root/source-session-bound, short-lived, atomically consumed; separate Secure/HttpOnly `SameSite=None; Partitioned` cookie and exact parent frame-ancestors, strict fetch metadata, no top-level fallback on embedded session. Actual Chromium third-party-cookie phaseout test demonstrated CDP partition key, protected frame/API/WS, wrong-parent 401 and no top-level embed cookie. Browser with unsupported/blocked partitioned cookies must stop and use first-party/top-level Chat authorization; do not relax cookie or frame scope. Actual §C app integration requires a small reviewed Engine broker handoff to replace the synthetic launcher and verify existing frame CSP, parent-origin validation, Google/Drive and application identity. No assumptions about Quest Browser support. User still may need one explicit workspace connection, not a repeated password; subsequent supported embed reuses proper partitioned session.

## Live migration prerequisites and rollback (administrator approval required)

Read-only inventory on actual OVH: `sudo nginx -T 2>/dev/null | grep -E '^[[:space:]]*(listen|server_name|auth_basic)[[:space:]]'` and unauthenticated HTTPS header-only checks on actual routes. Do not copy full config, credential files, logs, or secrets. Inventory every public and internal upstream (including websocket upgrades, static/media, APIs, alternate ports/hosts), origins, existing auth/cookie/CORS/CSP, and exact production rollback block. Confirm current live Basic Auth 401 behavior for all protected routes. Preserve Google OAuth callback origins, account-link state and Drive authorization independently.

A security reviewer and admin must choose a proper login hostname/TLS and hardened service manager; implement actual isolated Nginx stage vhosts with distinct domains + verified certificate and no public upstream exposure; use existing admin-approved identity backend or secure password-store migration, dedicated service user, private socket, secret provisioning/rotation, durable backup and availability policy, bounded audit logs/rate limit and independent penetration review. **Do not copy staging identity or DB into production.** Production code must have robust streaming timeout and capacity/load tests, verify all actual Engine/Chat HTTP, WS, Drive, Google OAuth, real mobile and Quest (including third-party-cookie policy), and verify every unauthenticated route remains blocked. Existing protected Basic routes must remain usable during staging. No `auth_basic off` on a live location, no forwarding Basic credentials, no public bypass. A cutover requires explicit approval, versioned backup of Nginx/service configs, `nginx -t`, staged canary, and rollback rehearsed. Rollback is restore backed-up original Basic-protected vhosts + prior routes and trusted certs, `nginx -t`, controlled reload, close staging gateway, verify positive authenticated and negative unauthenticated 401 (including WS) again. Live admin config is not available here: do not invent or apply it. Review #623/#624 for earlier UI and protocol design.

## Verified result (local staging, 2026-12-27 UTC)

- Actual TLS client: unauthenticated/rejected Origin HTTP and WS; one form identity across distinct hosts; app bearer/cookie preservation and ingress Basic/cookie stripping; atomic scoped exchange and replay rejection, CSRF and code expiry; service stop/restart with durable sessions; root/app independent expiration, logout revokes both apps and embedded session and closes live WebSocket; no raw reusable root/app token/password in DB rows.
- Actual Chromium 123 using distinct loopback hosts (not intercepted requests), third-party cookie phaseout test flag, real TLS/HTTP/WS: one synthetic manual login, automatic top-level two-origin authorization; host-only secure HttpOnly separate cookies, no JS session/localStorage token; partitioned embedded Chat API + WS no second login, fourth-origin wrong parent denied, top-level Chat never consumed embedded session, global logout returns to login. Browser cert was disposable self-issued (test ignore only). Domain-mapped `.test` Chromium networking failed in this cloud; actual distinct IP hosts passed. No physical Quest or actual canonical app identity/Google/Drive integration was exercised.
