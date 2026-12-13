# Desktop session startup readiness — 2026-12-13

## User-observed failure

After installation and a full Ubuntu restart, the per-user service may appear active while the bridge is not actually ready for Almas requests. A manual restart has restored functionality. A systemd `ActiveState=active` result is therefore not sufficient acceptance evidence.

## Change proposed in PR #16

The session helper now:

1. Retries access to the per-user systemd manager instead of silently exiting on an early XDG-autostart race.
2. Waits for the graphical desktop session and imports its current display/DBus environment.
3. Leaves an already healthy bridge running rather than restarting it on every login.
4. Preserves the port 1984 ownership guard and never takes over an unknown/legacy listener.
5. Restarts an unhealthy/inactive bridge and polls the actual loopback `/healthz` endpoint for up to 30 seconds.
6. Logs a specific failure and exits non-zero if the health endpoint never becomes ready.

## What this does not prove or fix

- A passing shell/CI test does not prove the user's actual reboot/login path.
- `/healthz` readiness does not prove the Almas origin/parent-origin contract or a successful EditWordDocument round trip.
- This change does not make the GTK management window appear automatically. The application launcher, visible management window and Recovery workflow remain separate acceptance items.
- It does not explain the reported installer message `Local: 13: Syntax error: end of file unexpected (expecting "fi")`; that must be reproduced from the exact installer invocation and log before a root cause is claimed.

## Required target-machine acceptance

After installing the candidate and performing a full shutdown/start:

- Do not manually restart the service.
- Confirm the helper ran and inspect its journal tag `emwat-linux-session-start`.
- Confirm `systemctl --user is-active emwat-linux-bridge.service`.
- Confirm `curl --fail http://127.0.0.1:1984/healthz` returns `{"status":"ok"}`.
- Confirm `curl --fail http://127.0.0.1:1984/?heartbeat` returns `TickTack`.
- Run one real Almas open/edit/save/return workflow and confirm the response is accepted.
- Repeat after another full reboot to rule out a one-time timing success.

PR #16 is Draft and stacked on PR #15. Do not treat it as merged or production-accepted until CI and the target-machine acceptance above pass.

## Installer helper isolation and management-window launch — Draft PR #19

- The previous offline installer embedded the entire per-user service/autostart setup in a long nested `sh -c` string. The candidate extracts this into the standalone `packaging/install-user-session.sh`, includes it in the offline archive, and syntax-checks it independently.
- The helper installs the per-user unit, compatibility symlinks, bridge environment, metadata-only diagnostics default (preserving an explicit user choice), and XDG autostart entry.
- After the unit is enabled and verified active, the installer reads the user systemd session environment and requests launch of `/usr/bin/emwat-linux` when DISPLAY or WAYLAND_DISPLAY is available. The process writes to the user's `management-window.log`. If no graphical session is available, the Applications-menu launcher remains installed and the installer reports that automatic launch was skipped.
- This is a candidate correction for the user's reported post-install shell error and missing management window. It does not prove the exact origin of the prior `Local: 13` message; CI must validate the extracted helper, then the same offline bundle must be tested on a clean Ubuntu 26.04 desktop.


## CI update — PR #19

The extracted user-session installer helper and management-window launch path passed all four CI workflows on code head `976f3e256be42c61e01f5744ab0373659222295f`, including shell validation and clean offline-container install. The actual user desktop session and GTK window still require target-machine acceptance.
