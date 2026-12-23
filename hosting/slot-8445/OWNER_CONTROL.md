# OVH slot 8445: owner-only inference restart

The existing private HTTPS dashboard remains deployed via the pinned OVH
dashboard-only path. The control is **disabled until separately provisioned**.
No sudoers grant, arbitrary command endpoint, automatic inference restart,
other hosting provider, or change to the dashboard's NoNewPrivileges setting
is needed. A root-installed broker accepts just status and the fixed restart
operation for swrlz-inference.service; the dashboard only forwards an
explicit same-origin POST and the owner's token. Root checks the Unix peer
UID, token, service state, both local model metrics, and exclusive shared
CPU lease. It holds the lease until the systemd restart job completes and
checks active state before releasing it. Concurrent requests are rejected,
and the broker enforces a 120-second cooldown after each attempted restart.
A broker process restart resets its in-memory cooldown.

## Root provisioning (not performed by GitHub deployment)

An OVH administrator must review the exact merged revision and install the
broker independently; the deployment identity must not receive sudo or
permission to modify the root-installed script, service, or configuration.

* Confirm the actual dashboard process UID/GID and the actual inference
  lock/key owner. The default source assumes those share the same nonroot UID,
  as required by the existing telemetry private-file guards. Verify this on
  host before provisioning. The Unix socket is root-owned, group-restricted,
  and independently verifies the configured peer UID. If the dashboard runs
  as the deploy UID, that UID is already trusted to change dashboard code;
  the token is still mandatory and stored only in root configuration.
  Do not enable if that shared trust boundary is unacceptable; isolate the
  dashboard identity and review the runtime file ownership contract first.
* Confirm that all relevant inference admission paths use the same stable
  .cpu-inference.lock inode and that no direct, uncoordinated inference clients
  can admit new work during the restart. Do not provision until that is true.
  Missing lock, changed inode, inaccessible vision key, unavailable metrics,
  active/queued work, or unstable systemd state all reject the operation.
  The broker does not acquire a second lock to inspect telemetry.
* From a **root-controlled reviewed copy** (not the deploy-writable checkout),
  install restart_broker.py as /usr/local/libexec/swrlz-owner-restart.py
  root:root mode 0755, and swrlz-owner-restart.service as
  /etc/systemd/system/swrlz-owner-restart.service root:root mode 0644.
  Create /etc/swrlz-owner-control root:root mode 0700. Create peer.env therein
  root:root mode 0600 with SWRLZ_DASHBOARD_UID and SWRLZ_DASHBOARD_GID set to
  the verified numeric values. Generate a unique random URL-safe token
  (32–128 characters) in /etc/swrlz-owner-control/token root:root mode 0600.
  Deliver it privately to the owner; never put it in GitHub, command logs,
  dashboard environment or browser storage. Review any legacy dashboard
  token/sudo configuration and remove it if present.
* Run systemctl daemon-reload and systemctl enable --now
  swrlz-owner-restart.service as root. This starts only the broker, not
  inference. Verify the broker journal, peer socket, and GET
  /api/control/status (configured true). Keep gateway HTTPS Basic auth.
  Never use a real restart as a deployment or browser QA check.
* A separately authorized owner may initiate a restart when idle. Check
  resulting service health and model memory. The broker journal records
  outcomes without tokens or prompts. Stop/upgrade the broker only when
  no operation is in progress.

Source validation:
`python -m unittest discover -s hosting/slot-8445 -p test_owner_control.py -v`
and `node --check hosting/slot-8445/dashboard.js`. Tests use real process
and thread locks and local socket/HTTP calls, but substitute the restart
function. The existing server Chromium QA checks the control read-only.

Revision scope: SERVER dashboard/tooling only. No client app, model,
inference configuration or transport change. Root installation and
live privileged restart are distinct from source and dashboard deployment.
