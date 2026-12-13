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
