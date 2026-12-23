# OVH inference owner control — activation contract

The dedicated OVH dashboard at slot 8445 has an authenticated, **fail-closed** restart control for exactly `swrlz-inference.service`. The new control is disabled until the OVH administrator provisions both credentials and an exact sudo policy. The `swrlz-deploy` GitHub Actions identity must **not** be granted this privilege by default. GitHub source updates alone cannot configure privileged host permissions.

## One-time OVH administrator setup

1. Generate a unique random 32+ character owner control token. Provision it on the **dashboard service's** private systemd environment as `SWRLZ_OWNER_CONTROL_TOKEN`. Do not commit it to Git, inject it into frontend code, or publish it in workflow logs. Restart only the dashboard service to load this configuration.
2. After reviewing the systemd unit and service-account identity, grant that **specific dashboard service account** the sole passwordless sudo permission to execute the **exact argv** `/usr/bin/systemctl restart swrlz-inference.service`, with no broader `systemctl`, shell, editor, environment, or root grants. Use a root-owned `/etc/sudoers.d/` file validated by `visudo -cf`. Do not reuse the deploy account as an owner interface principal without an explicit privilege review.
3. Keep existing HTTPS authentication at the OVH gateway. The endpoint additionally verifies the owner token, a same-origin `Origin` header, and strict JSON input. The control token is never saved in browser storage.
4. Verify the dashboard displays the control as provisioned. First test missing/wrong token, unknown activity metrics, running requests, and occupied inference lock: all must reject. Only then try a manually approved idle restart and independently check `/health`, `/metrics`, chat health, and post-restart RAM.
5. Observe `service-operations.jsonl` in the dashboard service user's `~/.local/share/swrlz-hosting/8445/` directory. This log intentionally contains no tokens or model prompts.

## Operating boundary

No automatic restarts or idle unload are implemented. The only mutable operation is an owner-initiated restart of the fixed inference unit. When lock or either vision/coder active+queued metric is unavailable, the operation **fails closed**. A 120-second cooldown limits repeated restarts. An idle check and file lock reduce the risk of interrupting a job, but they cannot guarantee that external clients that ignore this lock cannot race. The operator must confirm system idleness before activating.

This is a source change, **not** evidence of live installation or privileged permission provisioning. The existing read-only dashboard, static publisher and chat/inference deployment workflows remain otherwise unchanged.
