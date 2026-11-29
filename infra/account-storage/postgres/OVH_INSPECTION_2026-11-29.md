# OVH account storage bootstrap and live interface receipt — 2026-11-29

Status: DATABASE_PROVISIONED; ACCOUNT_CONTRACT_INSPECTED; APPLICATION_CUTOVER_PENDING.

The administrator terminal showed successful schema transaction commit,
`SWRLZ_POSTGRES_BOOTSTRAP_OK`, `SWRLZ_POSTGRES_UNIX_SOCKET_ONLY`, and
`SWRLZ_ACCOUNT_KEY_CREATED_ROOT_ONLY`. PostgreSQL 15, dedicated cluster
`swrlzaccounts`, Unix socket port 55432. No application service was switched.

GitHub [inspection run 46241061627](https://github.com/kaministrator999-ui/Swrlzkamico/actions/runs/46241061627)
completed successfully through the fixed unprivileged inspection gate.

Live station.py SHA-256:
`33858db58f2bbb0485a7b085eb5156cae92fcbca6ef3d13df673b55b51a83408`.

Live account_chat_store.py SHA-256:
`a40364a679c9748065dbb8b1528fe3d576447f2e7ae6cc870b036f4acdc21c52`.

Observed account routes:
- GET /api/account/status
- GET /api/account/me
- POST /api/account/google
- POST /api/account/logout

Observed storage entry points: configured(), save_login(sid,user),
load_login(sid), revoke_login(sid), load_chat(owner),
save_chat(owner,state,expected_revision). The signatures alone do not prove
return shapes, TTL, owner mapping, revision semantics, or failure behavior.

account_profile_store.py, forge_embed.py, forge_project_store.py were absent
at the inspected top-level paths. No Forge routes were reported in station.py.
Do not claim full Engine account/project integration is already present.

Chat virtual environment inspection: cryptography available; psycopg absent.

## Integration gates

1. Obtain the exact account-route and storage semantics from live source
   using a bounded reviewed diagnostic, without publishing credentials or
   private account data. Verify Google ID token checks and cookie behavior.
2. Install a compatible PostgreSQL driver into the Chat runtime environment;
   use the actual PostgreSQL 15 cluster for synthetic integration validation.
3. Deliver the existing root-only record encryption key to the intended
   runtime via a narrowly scoped service credential, not repository text,
   CI output, or a publicly accessible file. Note the current Chat service
   and deployment bridge share the swrlz-deploy OS identity. This is not
   independent privilege isolation; evaluate a dedicated runtime identity
   before claiming isolation from deployment processes.
4. Implement the exact compatible account storage adapter, preserve guest
   behavior, and use guarded rollback. Verify durable login and session
   rejection before enabling cross-application pairing.
5. Restore the Engine/Chat pairing and native project contract as a separate
   tested integration, bound to the new exact HTTPS origins.
6. Complete real owner-browser Google login, persistence, logout, two-owner
   isolation, and backup/restore testing.

No actual Google sign-in, application cutover or authenticated Chromium
acceptance has been established by this inspection.
