---
name: swrlz-forge-account
description: Connect Codex to a user-approved saved §E project, inspect or retrieve that native project, and publish an explicitly approved revision. Use only when the user requests this connection or project access.
---

Use the repository's `scripts/forge_codex.py` client. This is the OVH §E project grant, not Google authentication, GitHub OAuth, or the historical §wyrlz node connector.

1. Run `python3 scripts/forge_codex.py start` from the repository root when the user requests a connection. Use `--write` only if they explicitly request write access. Network access must be permitted by the Codex environment. If the private ingress requires credentials, have the owner configure the existing `SWRLZ_INGRESS_USER` and `SWRLZ_INGRESS_PASSWORD` environment variables privately, outside the conversation. Never ask for Google credentials, cookies, or pasted ingress passwords. Do not disable TLS or bypass ingress.
2. Show only the returned short user code and verification page to the owner. The client stores the private device code outside the repo. The owner selects a saved project and approves scopes at https://swrlz-chat.duckdns.org:8443/forge/agent. Normal Google login remains independent.
3. Once the owner confirms approval, run `python3 scripts/forge_codex.py finish`. If pending, wait for owner approval and respect the server's polling interval. Do not make or approve a grant on their behalf.
4. Use `python3 scripts/forge_codex.py status` and `python3 scripts/forge_codex.py pull new-project.swyrl.json` for authorized inspection. The pull prints a verified revision and checksum. Do not overwrite a local file.
5. Only for a user-approved publication with write scope, use `python3 scripts/forge_codex.py push edited.swyrl.json --revision N --confirm`, where N is the actual revision read, not a guessed one. Stop on conflicts and preserve the local project. Do not automatically retry an uncertain publication.
6. Use the first-party authorization page to revoke access. `forget` only removes the local session; it does not revoke the server grant. Grants expire after one hour or service restart. A new project requires fresh approval.

Never print, commit, or inspect the private device or access token. This grant does not authorize other projects, Chat history, Google services, GitHub actions or infrastructure. Do not treat the presence of this skill as user approval.
