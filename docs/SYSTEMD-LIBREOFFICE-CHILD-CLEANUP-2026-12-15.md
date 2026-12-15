# Systemd LibreOffice child-process cleanup — 2026-12-15

## Change

The user service previously used `KillMode=process`. The bridge launches LibreOffice through `oosplash`, which may create a separate `soffice.bin` descendant. With process-only kill semantics, stopping/restarting the bridge can leave office descendants alive in the user's session. Those stale processes can retain UNO listeners and profile locks and may interfere with the next Almas-to-Writer request.

The unit now uses:

- `KillMode=control-group`: systemd sends stop signals to all processes in the unit cgroup, including LibreOffice descendants.
- `TimeoutStopSec=30`: allows the bridge and active office session more time to close cleanly before systemd escalates termination.

A contract test asserts the unit does not regress to process-only cleanup.

## Scope and limits

This is a targeted lifecycle correction for bridge stop/restart and orphaned LibreOffice descendants. It is not proof that the post-boot Almas-to-Writer issue is fully resolved; the Ubuntu target VM must verify first-request success after a clean reboot and repeated open/close/restart cycles.

This change does not resolve the separate first-run interface-mode dialog. The adapter still creates a fresh temporary LibreOffice profile per document. Reusing the primary desktop profile safely requires a separate design that accounts for profile locks and an already-running desktop LibreOffice instance; do not point concurrent processes at the same profile.

## Validation still required

- Run the new unit-contract test and the full Python test suite.
- Build/install the updated package on Ubuntu 26.04.
- Verify systemd reports `KillMode=control-group` for the installed unit.
- Open a letter through Almas, restart the bridge, and verify no old EMWAT-owned LibreOffice descendants remain.
- Reboot/login and verify the first Almas request opens Writer without a manual service restart.
- Confirm normal desktop LibreOffice settings and profile remain intact.

No production VM test or full-suite result is claimed by this commit.
