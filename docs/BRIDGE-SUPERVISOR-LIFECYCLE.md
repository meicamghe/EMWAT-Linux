# Bridge supervisor lifecycle

> This document describes the in-process Python `BridgeSupervisor` state machine, not the persistent Ubuntu systemd user service. For login startup, unit installation, recovery, upgrade and removal, see [EMWAT systemd service operations](EMWAT-SYSTEMD-SERVICE-OPERATIONS.md).

`BridgeSupervisor` is the application-level owner for starting and stopping
the local HTTP bridge. It is intentionally separate from GTK and from Almas
protocol configuration.

## Configuration boundary

A deployment injects a `server_factory` that returns a fully configured
`BridgeHTTPServer` (or compatible server). The factory is responsible for
providing the verified browser Origin allowlist, parent-page Origin allowlist,
method registry, and captured response contracts. The supervisor does not
supply defaults for these values and must not be wired to guessed Almas origins
or guessed Cancel/Discard responses.

## Lifecycle

- `IDLE` → `STARTING` → `RUNNING`: a fresh server and one-shot
  `BridgeRuntime` are created and started.
- Calling `start()` while running returns the current runtime; it does not
  create a second listener.
- `stop()` closes the runtime and reaches `STOPPED`.
- Starting after a successful stop asks the factory for a new server because a
  closed `HTTPServer` cannot be restarted.
- A failed start or stop is surfaced as `FAILED`. A failed cleanup must be
  retried with `stop()` before a new start is allowed. The supervisor
  never hides a potentially live serving thread by silently replacing it.
- An unexpected serving-loop exit is reflected as `FAILED` when the
  supervisor's `state` or `failure` property is next read.
- The headless systemd entry point polls the supervisor state while waiting
  for SIGTERM/SIGINT. If the runtime becomes `FAILED`, the service attempts
  orderly cleanup and exits non-zero. This allows systemd's existing
  `Restart=on-failure` policy to recover a dead serving loop instead of
  leaving a live Python process waiting indefinitely behind a failed bridge.
- Once `stop()` confirms cleanup, an in-process caller may start a fresh
  server; the previous runtime failure remains available diagnostically until
  that next start clears it. The systemd service deliberately exits instead
  of restarting the listener inside the same process.
- `stop()` before the first start is safe and idempotent.

## GTK control boundary

The installed GTK entry point injects `SystemdUserServiceController` through
the legacy `bridge_supervisor` parameter. It controls the existing per-user
systemd unit and never creates a second listener. Start/Stop/status operations
run on worker threads.

The GTK main context only schedules status refreshes. The systemd/HTTP health
query runs on a single background worker; widget updates return through
`GLib.idle_add`. A slow systemd manager or health endpoint must not block
initial window construction or periodic GTK event processing. Only one status
query may be active at a time, and late results must not update a hidden or
destroyed window.

The default management window does not stop the systemd-owned bridge when it
closes. The user confirmed that the window is visible on 2026-12-15; accurate
status, Start/Stop, stop while a real Writer document is open, and close-with-
service-running still require target Ubuntu acceptance.
