# Installer user-systemd manager readiness — 2026-12-13

## Observed failure

The user's install log shows the unit files installed but `emwat-linux-doctor` reporting the bridge inactive. A later manual `systemctl --user restart` starts the bridge. The session bus socket can exist before the user systemd manager is ready to answer commands.

## Candidate correction in PR #22

The offline installer now:

1. Defines one user-scoped `systemctl --user` helper with explicit HOME, XDG_RUNTIME_DIR and DBus address.
2. Waits up to 30 seconds for `systemctl --user show-environment` to succeed before daemon-reload/enable/start.
3. Treats a failed start as a recoverable warning instead of aborting before the management window can be launched.
4. Polls `is-active` for up to 30 seconds and reports the actual outcome; it does not claim success merely because the unit file exists.
5. Still installs the XDG session helper, which independently retries and verifies `/healthz` at desktop login.

## CI result — 2026-12-15

All four PR #22 workflows passed on head `0df252ca8d6c6d28441c928ff8e8b192bc216caa`: GTK desktop smoke, Ubuntu 26.04 offline installer, Python bridge transport and Debian package. This is CI evidence only; it does not simulate a graphical Ubuntu desktop login/reboot or a real Almas request.

## Acceptance

- CI shell validation and clean offline-container installation: passed on the exact head above.
- On a clean Ubuntu 26.04 VM, run the installer from a graphical desktop terminal and confirm the unit becomes active without a manual command.
- Confirm the management window opens and shows accurate status.
- Reboot, log in, and verify service health/heartbeat and a real Almas request without manual restart.

This does not prove the historical `Local: 13` error's exact origin; PR #19 separately removed the long nested shell setup program and directly tests its replacement.
