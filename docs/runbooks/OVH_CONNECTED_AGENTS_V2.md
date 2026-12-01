# Connected Agents v2 — owner approval contract

Status: isolated candidate, not deployed. Preserve the verified r5 production paths and the existing temporary Codex grant.

## Chromium QA
- Owner approves a new, separate device request in first-party Google-authenticated §C.
- Start with view-only, one-hour grant. No refresh credential. Read-only is a server-side route allowlist, not a browser convention.
- Inspect account summary and explicitly selected projects via dedicated QA projections. No normal Google session, account mutations, chat generation, ordinary account API, provider credentials, or deployment privileges.
- Enforce scope in each handler, revalidate project ownership, reject every non-allowlisted operation; never forward arbitrary paths. An isolated browser context must not inherit an ordinary account cookie or authorization header.
- Capture screenshots only of the approved surfaces; redact private account content and credentials before any artifact leaves the server. Synthetic regression tests remain default.

## Codex persistent connection
- Keep one-hour temporary project grants. Add opt-in persistent approval of explicitly selected owned projects with separate read and write scopes; read-only by default.
- A durable owner-scoped grant is independent of a particular Google browser session, never a Google login. Rotate a separate refresh credential for short-lived access automatically in the authorized client environment. Refresh tokens are never shown in chat or logs. Store hashes, not raw tokens, on the server; use a private credential store in the client.
- Grant survives service restart. Candidate defaults: one-hour access, 90-day unused refresh cutoff, immediate owner revocation for subsequent requests. No blanket future-project permission, GitHub authority, or ordinary account endpoints. Revalidate before publication and retain exact revision checks.
- Lost client credentials, explicit revocation, expired idle period or scope changes require fresh owner consent.

## Release requirements
1. Validate capability policy, encrypted PostgreSQL adapter, migration and owner isolation in disposable DB. Existing temporary grants and account APIs must remain compatible.
2. Wire device approval, owner listing and revoke UI; distinguish temporary and persistent requests. Verify no privilege escalation by malicious request fields.
3. Implement projected QA routes and isolated authenticated Chromium client; prove server denies all write and ordinary account routes.
4. Integrate Codex renewal with private local state, single-flight rotation, durable crash-safe replacement and explicit selected project mapping. Test concurrent refresh, restart, expiry, revoke, scope and account deletion.
5. Run actual server Chromium in desktop and mobile with synthetic identities and forced-failure annotated screenshot checks; then release through existing guarded deployment and verify production.
6. Owner personally approves the real connection. Do not automatically create a standing grant or claim real login before approval.

This branch contains policy and storage candidates; it does not install these routes, perform the migration, or issue any real account credentials.
