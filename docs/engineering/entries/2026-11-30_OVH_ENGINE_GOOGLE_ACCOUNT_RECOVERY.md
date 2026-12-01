# OVH §E account connection recovery — 2026-11-30

Status: live contract inspected; Google login and delegated Codex access not yet restored. No authentication changes deployed.

## Observed source and runtime

- Existing account startup and Chat-origin bridge: `projects/swrlz-forge-moba/runtime/engine_account_start_delivery_v11_553.js`, `engine_account_bridge_recovery_v11_552.js`, and `chat_account_panel_v1.js`.
- Current static OVH delivery intentionally excludes the old HF-only credentialed iframe, as recorded in `.deploy/engine-runtime/BUILD.json`. Existing isolated Chromium browser checks explicitly expect no iframe and therefore do not establish account acceptance.
- Intended production origins: Engine `https://swrlz-engine.duckdns.org`; Chat `https://swrlz-chat.duckdns.org:8443`. Validate DNS, trusted TLS, and the exact Google Web client JavaScript origin before enabling the bridge.
- Read-only live server inspection: workflow run 46559151943, commit 711b08289d354d9921f8f89641ef54c8305af48e. Station is active and contains GET /api/account/status, GET /api/account/me, POST /api/account/google, POST /api/account/logout.
- The inspected deployed modules `forge_embed.py`, `forge_project_store.py` and `account_profile_store.py` are absent. Neither their historical source nor the historical embed frontend was found on the current GitHub main trees. Restore or port the original contract from an authorized source; do not silently replace account ownership, stored projects, or the account service.
- Direct server connector currently unavailable (HTTP 429). The existing account-inspection gate is read-only. No permission changes or alternate privileged transport attempted.

## Two independent user experiences

### Ordinary Google login

Use the existing verified Google principal and Chat-origin session. A normal §E Sign in with Google click opens the legitimate account connection and requires only the user's Google authentication/explicit connection approval, not a typed Codex code. Preserve the ordinary opener handshake, PKCE and exact origin/channel checks. If a mobile browser detaches a popup, an optional recovery proof can recover that specific pending connection only; it is not the Codex grant.

Do not send Google ID tokens, account cookies, embed bearer credentials, or recovery proof to the §E parent. Local-workspace continuation must remain available.

### Optional Codex connection

Separate account control: Connect Codex. A registered agent initiates an app-specific, single-use pending grant, displaying a temporary code. The user signs in normally on their own device and enters that code in the first-party account approval page. Display the requesting agent, selected project scope, requested operations, and expiration before explicit approval. No account impersonation or reusable master code. The grant is independent of the ordinary login; denying or revoking it must not prevent Google sign-in.

Use a bounded pending lifetime (proposed five minutes), cryptographic challenge binding, rate-limited attempts, atomic single-use consumption, verified owner binding from the existing session (never a client-supplied owner), and independently expiring/revocable project-scoped agent authorization. Start with explicitly selected project read access; editing requires a separately selected scope and existing operation authorization. Do not grant Google, GitHub, account settings, arbitrary shell, or other project access by default. No grant secrets in URLs, logs, screenshots, commits, or chat history. Keep ordinary account cookies and agent grants distinct. Sign-out and explicit agent revocation must invalidate the applicable delegated authority.

## Release requirements

1. Reopen authoritative Chat-origin pairing/frontend source and project persistence implementation. Confirm exact current Station adapter and owner namespace. Confirm the existing authorized deployment lane can install these modules; do not modify the restricted browser or deployment gate to work around missing access.
2. Restore exact-origin pairing and account bridge; preserve verified Google identity, existing project revisions and local startup behavior. Google login must succeed without agent authorization.
3. Implement optional user-approved agent grant separately; reject unknown, expired, wrong, consumed, revoked, cross-owner and out-of-scope grants. Test simultaneous redemption atomically. Reject untrusted origins, invalid Google credentials, stale sessions and unauthorized project operations.
4. Run real server Chromium guest UI checks and controlled account fixtures, including local fallback, denial, normal sign-in without a code, optional grant approval, logout and revocation. Keep mock identity tests distinct from genuine Google acceptance.
5. Complete real Google authentication in the owner's browser, then confirm §E account identity, cloud project listing, save/load receipts and a separately authorized Codex connection. Do not ask the user to transmit their Google credentials or session cookies. Do not mark the feature live until production verification succeeds.

Historical contract: `docs/engineering/CHAT_FORGE_EMBEDDING.md` and `docs/runbooks/GOOGLE_OAUTH_CHAT_AUTH_RUNBOOK.md`. Those documents describe the original HF flow; they are not evidence of an installed OVH pairing service.
