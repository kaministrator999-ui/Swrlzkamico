# OVH ingress: one login without weakening the Engine–Chat boundary

**Design review only.** Related to the owner’s report of two HTTP Basic username/password challenges when using §E, sometimes again on other server pages. The studio-context R01 candidate does not change Nginx, TLS, Basic Auth, OAuth, the Chat broker, or saved account data.

## Current evidence

- §E: `https://swrlz-engine.duckdns.org` (HTTPS default port 443).
- §C: `https://swrlz-chat.duckdns.org:8443`, including the §E embedded iframe path `/?forgeEmbed=1` and account connection popup `/forge/login`.
- Exact sealed R09 engine runtime uses those separate origins; `docs/runbooks/GOOGLE_OAUTH_CHAT_AUTH_RUNBOOK.md` intentionally prefers distinct origins for host-only cookie isolation and retains Basic Auth. The shared-account verification in `infra/account-storage/postgres/forge_account_activate.py` checks unauthenticated HTTPS 401 on both origins. R09 engine promotion preserved HTTPS authentication. No live nginx vhost configuration is committed to this review source.
- Different scheme/host/port and realm/protection spaces may require separate browser Basic authentication. In particular, the main Engine document and embedded Chat are on different hostnames and ports even if their configured realm names and passwords match. Equal realm text alone does **not** create single sign-on. The owner's “twice” report is consistent with this design. A third or same-origin repeat could instead involve a different realm, redirects, browser credential retention, password rejection or proxies; it has not been diagnosed yet.
- The cloud read-only HEAD probes to the above endpoints could not resolve/reach the server. Live realm strings, redirect chains and exact vhost rules therefore still need owner-side readback.
- Google account cookies, scoped §E↔§C account link and Drive grants are different authentication domains. Existing documented §C pairing uses exact origin and PKCE/nonce binding, with a memory-only, short-lived Chat-origin embed session; no secret may enter §E, URL, local storage or logs. The secure connect window can reuse a valid Google login without another Google credential prompt.

## Read-only diagnostic (owner)

From Termux or a trusted client, no credentials required. Report only status, challenge realm, and redirect location; do not post credentials or cookie contents.

```sh
for u in https://swrlz-engine.duckdns.org/ \
  https://swrlz-engine.duckdns.org/modeler.html \
  https://swrlz-engine.duckdns.org/swrlz-engine-v11.552.js \
  'https://swrlz-chat.duckdns.org:8443/?forgeEmbed=1' \
  https://swrlz-chat.duckdns.org:8443/forge/login; do
  printf '\n%s\n' "$u"
  curl -sSI --max-time 12 "$u" | grep -Ei '^(HTTP/|WWW-Authenticate:|Location:)'
done
```

If a location redirects, inspect its exact destination separately; never forward Basic credentials to a different origin. In an existing **administrator SSH terminal on OVH** (not local phone shell), get the active Nginx listen/host/Basic directive names only:

```sh
sudo nginx -T 2>/dev/null | grep -E '^[[:space:]]*(listen|server_name|auth_basic)[[:space:]]'
```

Review locally before sharing; do not print `htpasswd` contents, secrets, private keys, full config, or session headers. Compare the rules by vhost/path in a private administrator review. Short-term: keep ordinary Chrome/Quest tabs rather than incognito when suitable, use the device's trusted password manager if it supports the native HTTP Basic dialog, and open both protected origins once in their normal browser profile. It may cache each one for that browser session, but device support and persistence are not guaranteed; never insert username/password into links, JavaScript or shell history.

## Preferred separate implementation: authenticated ingress gateway

1. Preserve current distinct HTTPS application origins, existing TLS/Google OAuth allowlists, durable Google owner mapping, least-privilege editor grant and Drive rules. Keep unrelated dashboard, inference and administrative access untouched.
2. Add a dedicated TLS login origin that owns an **opaque, server-generated, short-lived, Secure/HttpOnly host-only session**. Authenticate the owner using a reviewed server-side mechanism (existing owner identity or independent protected gateway credentials, as explicitly chosen); never make a public or unauthenticated application path. Separate app account/permissions still apply. Prevent brute force and CSRF; require verified server-side session on every protected request.
3. When an application origin has no active ingress session, redirect top-level navigation through exact allowlisted login + return paths. Gateway confirms its existing session, returns a brief one-time authorization code with state/nonce and audience/redirect binding; the app server exchanges it **server-to-server** and sets its own opaque Secure/HttpOnly host-only session cookie. No Basic password or bearer credential in JavaScript, URLs or logs; the one-time code expires immediately after consumption, and its exchange must resist replay. For §C embedded access, securely establish the Chat host session in a controlled first-party navigation/window or explicit verified broker handshake if browser policy blocks third-party cookies. Do not claim universal automatic iframe login before real Chrome and Quest validation.
4. Gate all existing application paths, static assets, WebSocket/connect streams and API routes via the same server-side authorization check. Protect root and sensitive paths fail-closed; preserve existing Basic protection until the replacement is verified, avoiding a mixed transition that causes duplicate prompts. Keep restricted administrator-only rollback/inspection access.
5. Define session expiration, renewal, account switch and coordinated revocation/logout; no stale Google identity, explicit OAuth/Drive grants remain independent and editor mutations still require the scoped native authority. Session cookies scoped to each existing origin and protected CSRF/Origin rules; no wildcard credentialed CORS or broad parent-domain cookies. Do not persist current memory-only embed bearer; any future cross-reload resume needs separately approved server-controlled bound capability.

Alternative: one single HTTPS origin with disjoint `/engine/` and `/chat/` paths and consistent Basic realm could remove a second native challenge. It also collapses the presently deliberate browser-origin boundary, requires auditing API/static/stream path routing, cookies, OAuth allowed origins, frame origin checks and client trust. Merely reverse-proxying Chat under the Engine host without redesign is **not** an acceptable shortcut. Prefer the distinct-origin gateway/SSO flow above; if a simple one-origin route is chosen, explicitly scope and audit both apps' authority before migration.

## Stage, acceptance and rollback

- Required separate owner authorization for the root-owned nginx/gateway configuration and identity/session architecture. Review active host/port configuration, certificates, existing identity authority, session secrets and required paths in a private server environment; source-only restricted deployment account must not gain root/general command execution.
- Stage on an isolated protected route with disposable data. Test missing/wrong/expired session rejection, exact return allowlist, CSRF/replay/session fixation, logout + account switch revocation, protected static/JSON/assets/API/stream/WS, Google account separation, Drive scope, existing §C/§E pairing, no bypass by direct IP, no cross-host cookies or credentials. Confirm original HTTPS auth remains protected in parallel.
- Owner tests the actual Android Chrome and physical Quest browser: fresh §E boot, same app refresh, §C tab/embedded frame, cross-page navigation, expiration/logout, saved project and game load. Count gateway logins and real browser prompts separately from app-specific Google/Drive consent. A simulated browser alone is not physical acceptance.
- Preserve old root-owned nginx and auth config, exact previous runtime release, existing allowlists and service data. Validate changed configuration (`nginx -t`) before a controlled reload; rollback means restoring known-good protected vhosts/session-gate config and verifying HTTPS challenge, both application reachability and project/account state. Never disable protection as a troubleshooting shortcut.

This note is a proposed follow-up design, not approval of implementation or promotion. No production service or authentication rule is changed by the held studio patch.
