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

## Both connection directions

**Client-initiated:** use the appropriate client start command, review its
public approval code while signed in on the owner page, then finish in the
same client environment. The owner confirms the exact projects and scopes.

**Owner-initiated:** from Connected Agents, choose the recipient and
permissions, then create a one-time invitation. Enter the invitation into
the recipient's private interactive claim prompt, never into a conversation,
command argument, GitHub issue or workflow log. The invitation expires in
five minutes, is single-use, and can be cancelled before redemption. It
cannot be used for a general account login. Chromium remains temporary
and view-only; Codex can be persistent if explicitly selected.

Once the candidate is installed, the corresponding client commands are:

- `python3 scripts/forge_codex.py start --persistent` or
  `python3 scripts/forge_codex.py claim`
- `python3 scripts/forge_chromium_qa.py start` or
  `python3 scripts/forge_chromium_qa.py claim`
- After client-initiated approval, use the same client's `finish` command.
- Codex: use `status` and select an approved project when necessary.
- Chromium: its restricted inspection surface is not the full native editor.

These commands require the authorized client environment and the installed
v2 server routes. The existing production deployment does not yet provide
those routes.

## Release requirements
1. Validate capability policy, encrypted PostgreSQL adapter, migration and owner isolation in disposable DB. Existing temporary grants and account APIs must remain compatible.
2. Wire device approval, owner listing and revoke UI; distinguish temporary and persistent requests. Verify no privilege escalation by malicious request fields.
3. Implement projected QA routes and isolated authenticated Chromium client; prove server denies all write and ordinary account routes.
4. Integrate Codex renewal with private local state, single-flight rotation, durable crash-safe replacement and explicit selected project mapping. Test concurrent refresh, restart, expiry, revoke, scope and account deletion.
5. Run actual server Chromium in desktop and mobile with synthetic identities and forced-failure annotated screenshot checks; then release through existing guarded deployment and verify production.
6. Owner personally approves the real connection. Do not automatically create a standing grant or claim real login before approval.

## Release checkpoint

The earlier candidate workflow at run 46740335035 passed 34 tests.
The expanded run 46757860851 at commit 4005fd33608123cb4d774256476cfcedbba548c5
passed 40 tests: 10 policy/invitation, 10 client and 20 storage/HTTP/legacy
compatibility tests, including the station login and GitHub OAuth suites.
All four migrations ran in order, and migration 004 ran a second time.
Python compilation and JavaScript syntax checks also passed, including
the interface concurrency corrections. The PostgreSQL service was disposable;
no production migration or browser acceptance is implied. Browser visual verification remains outstanding; the attempted browser
fixture creation was blocked. Do not substitute syntax or HTTP tests for
a visual acceptance receipt.

The legacy installer is pinned to older runtime and UI hashes and expects
the original pre-agent baseline. Do not invoke it against this candidate,
remove those integrity assertions, or repurpose its old approval evidence.
A separate reviewed activation is needed, with exact live baseline and
candidate hashes, authorized database migration, existing account guards,
desktop/mobile verification, backup and rollback coverage. Migration must
not drop or modify existing account records.

This branch contains candidate code and tests; it does not install the
routes on OVH, perform the production migration, or issue real credentials.


## Live read-only baseline receipt

Run [46777128865](https://github.com/kaministrator999-ui/Swrlzkamico/actions/runs/46777128865) completed successfully using the existing account inspection gate. The live station fingerprint is `30ae2aa4f477c7842a9b6f9ee453904adf2c1dbc6c5eddbedfe25e60e1c8df3a`; both PostgreSQL and cryptography drivers are available. This differs from the old pinned installer baseline. The result establishes the current inspected source fingerprint, not approval to modify it. It does not prove migration 004 is applied, capture a browser acceptance receipt, or authorize new server commands. Candidate runs 46771583208 and 46771577759 passed the station registration and identity mapping regressions (42 tests). Production remains unchanged.
