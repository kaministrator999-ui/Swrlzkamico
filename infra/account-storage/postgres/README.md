# OVH PostgreSQL account-store candidate

Status: source candidate only; not wired to the live OVH applications. This
fresh-storage design does not import, overwrite, or delete Upstash data.

The existing Google Web OAuth client and verified provider subject remain the
identity authority. The existing Nginx Basic Auth ingress, TLS certificates,
and private dashboard remain unchanged.

## Candidate contents
- 001_account_store.sql: dedicated schema, stable Google identity mapping,
  record ownership and forced row-level security, hashed opaque login sessions.
- account_store.py: server-only identity, AES-256-GCM record encryption with
  owner/collection/record/version/key binding, conditional writes, and session
  creation, lookup and revocation.
- test_account_store.sql and test_account_store.py: synthetic CI tests.
- .github/workflows/ovh-account-storage-postgres.yml: disposable PostgreSQL CI.

## Required live integration gates
1. Recover the exact deployed OVH account, profile, project and embed interfaces
   (including their imports and runtime environment) before adapting call sites.
   The historical Vercel Redis store is not proof of the live contract.
2. Provision a loopback/private-socket PostgreSQL service and dedicated
   non-superuser role without BYPASSRLS. Keep secrets out of the repository,
   CI logs and public artifacts. Store the encryption key separately from the
   database; configure encrypted backup and verified restore of both.
   The existing restricted deployment SSH account is not a root package manager.
3. Implement the complete route-facing adapter, including list/index behavior,
   atomic multi-record updates, pairing/PKCE, root-session revocation, bounded
   project storage and restart semantics. The current primitives do not provide
   multi-record transactions, key cleanup/retention, or versioned deletion
   tombstones; do not cut over until these requirements are resolved.
4. Bind Engine and Chat to the exact new HTTPS origins and retain server-side
   Google signature, audience, issuer, and expiry verification. Derive owner
   scope from verified sessions, never from client-supplied identifiers.
5. Stage and test the complete adapter against disposable data, then validate
   backend account status, real owner login, project/history persistence,
   two-account isolation, reload, revocation and backup restore. Use the
   existing OVH Chromium QA route and actual owner-controlled Google browser.
6. Promote only after acceptance; preserve rollback and existing application
   access. No dashboard or inference changes are required.

The candidate encrypts record payloads, not all metadata (identity subject,
record identifiers and timestamps). Do not describe the schema alone as a
complete secure storage system or claim live authentication from CI results.
