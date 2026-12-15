# Bridge / LibreOffice child-process lifecycle fix — 2026-12-15

## Change

The user unit previously configured:

```ini
KillMode=process
TimeoutStopSec=10
```

With `KillMode=process`, systemd signals only the bridge's main process. LibreOffice processes spawned by the bridge can outlive a service stop/restart. The adapter starts each office process as a child of the bridge service and gives it a private UNO listener/profile. Orphaned `soffice` processes and listeners can therefore survive a bridge restart and interfere with later sessions.

The candidate changes the unit to:

```ini
TimeoutStopSec=30
KillMode=control-group
KillSignal=SIGTERM
SendSIGKILL=yes
```

This makes systemd stop all processes in this service's cgroup, including only the LibreOffice instances launched by EMWAT. A normal desktop LibreOffice process launched independently by the user is not in this unit cgroup and is not targeted.

## Regression coverage

`python/tests/test_bridge_systemd_lifecycle.py` asserts that the installed unit uses control-group cleanup and does not regress to process-only cleanup.

## What this fixes / what it does not prove

- Fixes the service-unit lifecycle defect that could leave EMWAT-owned LibreOffice/UNO child processes behind after stop/restart.
- Does not by itself prove why the first Almas request after a cold boot failed.
- Does not establish that the UNO listener is reachable or Writer visibly opens the requested document after reboot.
- Does not resolve Issue #23 (reuse of the primary LibreOffice profile and preferences).
- Does not authorize killing a user's independently launched desktop LibreOffice process.

## Required validation

1. Run the Python unit test and systemd unit verification in CI.
2. Install this exact candidate on Ubuntu 26.04.
3. Open and close multiple Almas letters; inspect the service cgroup and confirm no EMWAT-owned office processes remain after completed sessions.
4. Restart the service during a controlled test and confirm all service-owned child processes exit.
5. Perform two full reboot/login tests. Without manually restarting the service, the first Almas request must visibly open Writer and repeated requests must work.
6. Confirm a separately launched desktop LibreOffice session remains open and its profile/settings remain intact.

Issue #24 remains open until the cold-boot and real Almas acceptance tests pass. This is a targeted lifecycle correction, not a declaration that the complete post-reboot problem is solved.
