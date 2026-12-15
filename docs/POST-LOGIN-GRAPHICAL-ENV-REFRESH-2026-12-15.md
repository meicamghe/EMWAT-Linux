# Refresh bridge graphical environment after login — 2026-12-15

## Observed failure

After a full reboot, the user observed that the EMWAT bridge could be `active` and answer both HTTP probes, while the first Almas request did not reliably display Writer. Restarting the bridge restored operation in the reported occurrence.

This proves that HTTP transport readiness is not sufficient evidence that the GUI launch path is ready. It does not by itself prove the root cause.

## Source-level lifecycle finding

The user unit is enabled under `default.target`, while the XDG autostart helper imports the live desktop variables (`DISPLAY`, `WAYLAND_DISPLAY`, `DBUS_SESSION_BUS_ADDRESS`, and related values) later in graphical login.

A systemd service inherits the manager environment when its process starts. Importing newer variables into the manager does not retroactively update an already-running bridge process. The previous helper treated a healthy `/healthz` response as sufficient and exited without checking the environment inherited by the running service.

This is a concrete, testable explanation for the reported pattern: HTTP can be healthy while the bridge process still has a stale or incomplete graphical session environment. It remains a hypothesis for the user's exact incident until target-machine reproduction confirms it.

## Candidate correction

The session helper now:

1. Waits for the user systemd manager and graphical display.
2. Imports the current graphical/DBus environment into the user manager.
3. Reads the active unit's `MainPID` and compares the relevant variables in `/proc/<pid>/environ` with the current login environment.
4. Keeps an active bridge only when both HTTP health and the process environment match.
5. Restarts only the named EMWAT unit when its environment is stale or its HTTP health check fails.
6. Verifies both HTTP health and inherited graphical environment after restart.

This works with PR #26's `KillMode=control-group` change, which ensures service-owned LibreOffice descendants are included in stop/restart cleanup. It does not kill arbitrary LibreOffice processes or restart a different listener occupying port 1984.

## Privacy and safety

- Only fixed environment-variable names and process metadata are inspected.
- No document text, Almas request body, signatures, passwords, or environment values are written to logs.
- The helper logs only whether the environment matched or required refresh.
- If the service process environment cannot be read, it is treated as not verified and the EMWAT unit is restarted.

## Validation still required

- CI shell syntax, unit tests, package build, and offline installation.
- On the Ubuntu 26.04 desktop: reboot without manual intervention, verify the helper's journal messages, then open a real letter through Almas and confirm Writer is visible.
- Repeat after a second reboot.
- Confirm a normal desktop LibreOffice session remains unaffected and no unrelated LibreOffice process is terminated.
- Confirm repeated Almas open/close requests do not accumulate orphaned `oosplash` or `soffice.bin` processes.

The candidate is not considered resolved until these target-machine checks pass.
