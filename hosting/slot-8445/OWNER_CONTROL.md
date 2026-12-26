# OVH slot 8445: owner-only inference restart

The existing private HTTPS dashboard remains deployed via the pinned OVH
dashboard-only path. The control is **disabled until separately provisioned**.
No sudoers grant, arbitrary command endpoint, automatic inference restart,
other hosting provider, or change to the dashboard's NoNewPrivileges setting
is needed. A root-installed broker accepts just status and the fixed restart
operation for swrlz-inference.service; the dashboard only forwards an
explicit same-origin POST and the owner's token. Root checks the Unix peer
UID, token, service state, local model activity, and exclusive deployment, CPU and vision leases.
It holds all three leases until the systemd restart job completes and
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
  .cpu-inference.lock inode (text and vision) or .inference.lock inode
  (isolated native pixel review). The pinned deployment checkout.lock also
  excludes legacy deployment probes. Confirm the live deployment and any
  local direct callers respect these leases. Do not provision if uncoordinated
  clients can admit work. All three locks are nonblocking, inode-checked,
  and never reopened through dashboard telemetry.
* Coder metrics must report zero active and queued work. Vision normally
  must also report zero. The sole exception is explicit connection refusal
  on the authenticated Vision metrics endpoint plus a fresh (<=60 seconds)
  capacity-wait diagnostic with no error and less than 7.125 GiB available,
  explicit idle CPU state, absent ready/unhealthy markers, two listener-refusal and two process
  checks, and exactly one recognized llama-server process: the inference
  unit MainPID on coder port 16947. Any unknown, busy, stale, inaccessible,
  malformed or unexpected state rejects. This is not an exception for
  timeout, authorization failure, or a loaded but unresponsive Vision model.
  Confirm the live coder executable and service MainPID match this contract.
  The checkout lock must be root:swrlz-deploy mode 0660 and all runtime
  private files must match the configured peer UID.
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

## Optional Coder tuning extension

Before enabling SWRLZ_ENABLE_CODER_TUNING=1 in peer.env, install the reviewed tuning_*.py runtime modules (not tests) in /usr/local/libexec/swrlz-tuning, root:root, directory 0755, files 0644. Create the fixed drop-in directory /etc/systemd/system/swrlz-inference.service.d root:root 0755. Capture the original reviewed systemd ExecStart argument array in /etc/swrlz-owner-control/coder-factory-argv.json, root:root 0600, before any tuning override exists. Do not capture an untrusted process command or an already tuned configuration. Confirm it matches the actual MainPID command line and original swap policy. An empty profile removes only the owner tuning drop-in and restores the original unit policy. The root service's writable path is limited to that drop-in directory. Review existing drop-ins and confirm the original unit remains unchanged across deployments. Restart only the broker when idle to activate the extension. Do not enable until these checks pass.

### Coder-first dashboard release checkpoint

Publish this revision through the dashboard-only port 8445 route. PR #574 introduced the tuning panel; Vision authorization remains disabled. Root-owned Coder tuning provisioning is separate from dashboard publication. Verify the dashboard-only, telemetry and desktop/mobile browser receipts before enabling tuning.

### RAM tuning extension
Reinstall the reviewed root-owned broker and tuning modules before enabling RAM tuning. The new ram_mib setting is a MemoryMax ceiling, not a reservation. It is verified after restart and capped at host RAM minus the greater of 2 GiB or 20%. Factory argument values are exposed through the peer-authorized status response; finite factory limits are read only without the tuning drop-in. Unlimited or unavailable limits must not be represented as numeric factory limits. Vision RAM tuning remains disabled.

The owner override uses 99-owner-tuning.conf so the existing 95-metrics.conf remains intact and factory reset restores its arguments. Do not install over an existing legacy 90-owner-tuning.conf without migration review.

### Slow 30B cold-start timeout release

The previous 60-second Coder health window caused the broker to reject a
configuration while the 30B model was still loading (247 seconds observed).
The reviewed tuning_owner.py now waits at most 600 seconds for health and
re-verifies running arguments. The dashboard client waits up to 1,500
seconds for apply (including a possible 600-second rollback), and the
ordinary restart API waits up to 750 seconds. The existing deploy workflow
publishes the **unprivileged** dashboard/client files only; it does not
install or overwrite root-owned broker modules.

After the pinned dashboard-only release succeeds, the administrator must
check the new source's Git blob hash against the reviewed revision, install
only tuning_owner.py root:root mode 0644 into
/usr/local/libexec/swrlz-tuning/tuning_owner.py, and restart **only**
swrlz-owner-restart.service while there is no broker operation active. Do
not replace /etc/swrlz-owner-control/token, peer.env, coder-factory-argv.json
or 95-metrics.conf; do not restart swrlz-inference.service during
provisioning. Confirm the inference MainPID stayed unchanged and inspect
journalctl -u swrlz-owner-restart.service, then GET /api/control/status.
The root-owned tuning_owner.py Git blob SHA for this update is
a50b4f0b6005fd59952828501f804e65caadf8c9.

Tests: GitHub Actions inference tuning regression run 51911165646 succeeded
for the corrected slow-start tests. This is source/CI verification, not an
observed production startup of the new configuration. Manual profile apply
and benchmark require an idle engine and owner token after provisioning.
