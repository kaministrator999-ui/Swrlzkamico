# OVH revision transactions — staged design
The old sequence syncs current main in one SSH session and deploys in another. The chat dispatcher branches on HEAD's changed files, so accepting a newer unrelated commit would change the selected operation. Do not remove revision verification.

The proposed administrator-installed wrapper serializes existing forced-command calls using one host lock. Pinned actions fetch main using the existing gate, verify the requested commit is an ancestor of the synchronized main, check out that exact revision while locked, invoke the existing fixed action, then restore the synchronized checkout even on action failure. The wrapper runs as the deployment account, not root; the existing engine publisher and sudo allowlist remain unchanged.

Rollout: validate fixtures, install root-owned wrapper with administrator approval during a quiet deployment window, check capabilities, update chat workflow to use one pinned transaction, then migrate engine candidate and publish workflows individually. Old two-call workflows remain supported but their own inter-call race is not fixed until migrated. Do not enable pinned workflow calls until the capability receipt is confirmed. No forced reset, no permission expansion, no arbitrary command argument. A dirty source aborts and requires inspection.

A repository-wide durable FIFO is not provided by GitHub concurrency (pending jobs can be replaced); server locking protects each transaction, not queue fairness. Long-running browser QA can hold the lock, so retain bounded workflow deadlines.

V1 hardening: reject an older pinned action if the current main tip changes its own enumerated component inputs; unrelated changes remain accepted. Child processes inherit the locked file descriptor, so terminating the parent alone does not release the lock while a direct legacy command still holds it. An uncatchable interruption can still leave a detached checkout; the next run fails closed unless the existing source sync safely restores main. Installation requires a quiet window because already-running legacy processes cannot retroactively be locked.

## Verified rollout checkpoints (2026-11-30)
- Installed V1 gate and verified pinned chat transactions: Actions run 46459886892.
- Verified persistent chat startup, native coder metrics and protected service health: 46465584941.
- Dashboard-only pinned deployment and desktop/mobile monitor browser acceptance: 46466398819. Browser data fixture is synthetic; live feed audited separately.
- Cross-component two-process isolated checkout contention: 46467400992. This is not a production engine deployment.
- Remaining legacy paths include UI35 review, SE608 clean review and release, and runtime staging. Do not consider engine cutover or a production concurrency test complete until their exact revision receipts and existing release checks pass.
- Read-only live feed audit revision: 28366c0046eb02832540c3cdc29d06fe4b8134ff. A later docs-only revision must not invalidate this pinned audit.
