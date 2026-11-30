# OVH revision transactions — staged design
The old sequence syncs current main in one SSH session and deploys in another. The chat dispatcher branches on HEAD's changed files, so accepting a newer unrelated commit would change the selected operation. Do not remove revision verification.

The proposed administrator-installed wrapper serializes existing forced-command calls using one host lock. Pinned actions fetch main using the existing gate, verify the requested commit is an ancestor of the synchronized main, check out that exact revision while locked, invoke the existing fixed action, then restore the synchronized checkout even on action failure. The wrapper runs as the deployment account, not root; the existing engine publisher and sudo allowlist remain unchanged.

Rollout: validate fixtures, install root-owned wrapper with administrator approval during a quiet deployment window, check capabilities, update chat workflow to use one pinned transaction, then migrate engine candidate and publish workflows individually. Old two-call workflows remain supported but their own inter-call race is not fixed until migrated. Do not enable pinned workflow calls until the capability receipt is confirmed. No forced reset, no permission expansion, no arbitrary command argument. A dirty source aborts and requires inspection.

A repository-wide durable FIFO is not provided by GitHub concurrency (pending jobs can be replaced); server locking protects each transaction, not queue fairness. Long-running browser QA can hold the lock, so retain bounded workflow deadlines.
