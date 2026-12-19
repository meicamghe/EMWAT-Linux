# GTK management window and systemd service controls — 2026-12-13

## Previous integration gap

The packaged desktop application launched GTK with `bridge_supervisor=None`. This correctly avoided starting a second HTTP listener, but it also left the management window's Start/Stop buttons disabled. The UI therefore did not control the real per-user systemd unit.

## Candidate correction in the systemd management branch

- Add `SystemdUserServiceController` as a management client for `emwat-linux-bridge.service`.
- Read the unit's systemd `ActiveState`, but report `running` only when the actual loopback `/healthz` endpoint also returns a successful JSON health status.
- Query systemd and HTTP health on a single background worker; the GTK main context only applies the returned state. Initial window rendering and periodic polling must remain responsive if systemd/HTTP is slow.
- Start and stop only the canonical per-user systemd unit; never construct another bridge listener from the GTK process.
- Keep service operations on GTK worker threads and refresh visible status.
- Closing the GTK window or application must not stop the systemd-owned bridge. The service lifetime is independent of the management window.
- Preserve the Recovery picker integration; its end-user snapshot/restore lifecycle remains a separate acceptance requirement.

## Test coverage added

- A unit test confirms that systemd `active` without a healthy HTTP endpoint is not considered `running`.
- Unit tests cover start, stop and invalid unit names.
- GTK runtime coverage checks that service controls are enabled with the external systemd controller and that closing the window leaves the service running.
- The normal desktop entry point is tested to inject the systemd controller, not the in-process bridge supervisor.

## Remaining acceptance

This code does not itself prove the application launcher is installed/visible or that the management window automatically appears after installation. Verify the actual Applications-menu launcher and open the window on Ubuntu 26.04. Then test Start, Stop, status refresh, close/reopen without service interruption, and the Recovery button against real retained snapshots.

The candidate branch is Draft and stacked on PR #16. CI and target Ubuntu acceptance are required; no production readiness is claimed.


## CI update — 2026-12-13

PR #17 head `c8ff1ca8607e20e0e551b66059d7d05fbe42bd18` passed the GTK smoke test, Python bridge transport, Linux application Debian package, and Ubuntu 26.04 offline installer workflows. This verifies the candidate controller wiring and package build in CI only; installed launcher and real systemd Start/Stop behavior still require target Ubuntu testing.
