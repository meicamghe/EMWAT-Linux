# Systemd LibreOffice child-process cleanup — 2026-12-15

## Change

The user service previously used `KillMode=process`. The bridge launches LibreOffice through `oosplash`, which may create a separate `soffice.bin` descendant. With process-only kill semantics, stopping/restarting the bridge can leave office descendants alive in the user's session. Those stale processes can retain UNO listeners and profile locks and may interfere with the next Almas-to-Writer request.

The unit now uses:

- `KillMode=control-group`: systemd sends stop signals to all processes in the unit cgroup, including LibreOffice descendants.
- `TimeoutStopSec=infinity`: prevents systemd from force-killing the unit while an accepted Writer document is still being edited.

Contract tests assert the unit uses `KillMode=control-group` and `TimeoutStopSec=infinity`.

## Scope and limits

Systemd cgroup cleanup covers all processes remaining when the whole service unit stops/restarts. Per-letter close is a separate lifecycle: the adapter launches each office process with `start_new_session=True` and now signals only that EMWAT-owned process group (not the user's normal desktop LibreOffice process group), including when the Popen/oosplash parent has already exited. The adapter waits for group termination before removing the temporary profile.

This is a targeted lifecycle correction, not proof that the post-boot Almas-to-Writer issue is fully resolved; the Ubuntu target VM must verify first-request success after a clean reboot and repeated open/close/restart cycles.

This change does not resolve the separate first-run interface-mode dialog. The adapter still creates a fresh temporary LibreOffice profile per document. Reusing the primary desktop profile safely requires a separate design that accounts for profile locks and an already-running desktop LibreOffice instance; do not point concurrent processes at the same profile.

## Validation still required

- Run the new unit-contract test and the full Python test suite.
- Build/install the updated package on Ubuntu 26.04.
- Verify systemd reports `KillMode=control-group` and `TimeoutStopSec=infinity` for the installed unit.
- Open and close multiple letters while leaving the bridge active; verify no old EMWAT-owned process groups, `oosplash`/`soffice.bin` descendants, UNO listeners or temporary profiles remain.
- Open a letter through Almas, restart the bridge, and verify no old EMWAT-owned LibreOffice descendants remain.
- Reboot/login and verify the first Almas request opens Writer without a manual service restart.
- Confirm normal desktop LibreOffice settings and profile remain intact.

No production VM test or full-suite result is claimed by this commit.


## Active-document shutdown safety follow-up

A subsequent shutdown-path audit found that the bridge runtime's default five-second request-drain timeout was shorter than a normal Writer editing session. With `KillMode=control-group`, stopping the service during an open letter could otherwise time out the drain and eventually terminate the active Writer process.

The production deployment now constructs `BridgeRuntime(request_drain_timeout_seconds=None)`, which stops accepting new requests but waits for every already-accepted EditWordDocument request to finish before closing the server. The systemd unit uses `TimeoutStopSec=infinity` so systemd does not force-kill the cgroup while a user is still editing. After the user closes the document, the request completes and the adapter terminates the dedicated per-letter LibreOffice process group before removing its temporary profile; only then does the service exit and systemd finish cgroup cleanup.

A runtime integration test opens a blocking HTTP document request, requests shutdown, verifies shutdown remains pending, releases the request, and verifies the runtime exits cleanly. The Ubuntu offline workflow checks the infinite stop timeout.

This intentionally means `systemctl restart emwat-linux-bridge.service` can wait until active Writer letters are closed. That is safer than silently discarding unsaved edits. A hung Writer session can therefore block orderly service restart; recovery/force-stop policy remains an explicit operational decision, not an automatic kill.
