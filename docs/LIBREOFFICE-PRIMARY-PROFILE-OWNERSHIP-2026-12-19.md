# LibreOffice primary-profile ownership and lifecycle

Date: 2026-12-19

## Verified deployment wiring

The production bridge composition in `python/src/emwat_linux/application.py`
constructs `LibreOfficeAdapter(use_primary_profile=True)` in both the normal
and encrypted-recovery configurations. The adapter's class-level default is
`False`, but the application composition explicitly enables the primary
profile manager; do not infer production behavior from the adapter default.

The default primary profile root is the standard per-user location:

`$XDG_CONFIG_HOME/libreoffice/4`, or `~/.config/libreoffice/4` when
`XDG_CONFIG_HOME` is unset.

## Ownership model

- `probe_primary_profile()` is read-only. It checks the profile directory,
  user subdirectory, registry file, lock file and same-UID LibreOffice
  processes. It does not remove locks, change preferences or attach to a
  discovered process.
- An existing lock, an active process that may own the default profile, an
  incomplete profile, unsafe symlinks/permissions, or inability to inspect
  `/proc` fails closed. The manager does not kill or take over a desktop
  LibreOffice process.
- A per-profile, owner-only POSIX `flock` serializes startup between bridge
  processes. The manager starts one dedicated LibreOffice process group with
  the primary profile and a private loopback UNO listener.
- The process is started with `--norestore`, `--nodefault`,
  `--nofirststartwizard`, and `-env:UserInstallation=<primary-profile-url>`.
  The first-use profile is created by that same owned process; there is no
  terminate/relaunch handoff window.
- Multiple document sessions receive leases to the same UNO context and
  desktop. Closing one document releases only that document's lease.
- Bridge shutdown is registered as an application-server close callback.
  The manager refuses to stop while document leases remain and refuses to
  stop a process it does not own. A shutdown timeout preserves ownership
  metadata for a later retry.

## Important distinction

This design means the bridge owns a persistent LibreOffice process using the
user's primary profile. It does **not** mean the bridge safely attaches to an
already-running desktop LibreOffice process. If a normal desktop instance
already owns the profile, startup is intentionally rejected rather than
risking profile corruption or terminating the user's office session.

The current implementation shares one UNO desktop across bridge-managed
documents. It does not establish that arbitrary pre-existing desktop windows
are visible through the bridge's UNO context, nor that all user preferences
and extensions behave identically in every desktop launch scenario. Those
properties need target-machine verification.

## Acceptance matrix

| Scenario | Expected behavior | Evidence still required |
| --- | --- | --- |
| First bridge start with no profile | Owned process initializes the primary profile without first-start wizard | Clean Ubuntu 26.04 user account |
| Bridge start with an initialized, unlocked profile and no office process | Manager claims profile and starts one persistent process | Clean login session |
| Desktop LibreOffice already owns the profile | Bridge refuses startup; does not attach, kill or remove locks | Confirm diagnostic status and user-facing recovery |
| Two sequential or concurrent EMWAT documents | Both use the same owned UNO process; one close does not stop the other | Live multi-document test |
| One document closes while another remains open | Manager keeps process alive | Live close-order test |
| Bridge shuts down with no active documents | Manager stops only its owned process and releases ownership lock | Service stop/restart test |
| Bridge shutdown while a document remains open | Shutdown is refused/deferred; live document is not terminated | Recovery/close race test |
| Full desktop reboot and login | Session helper starts bridge and health endpoint becomes ready | Repeat full reboot acceptance |

## Related runtime acceptance

The user has already reported that, after a full Ubuntu reboot, the bridge
service started without a manual restart and a letter opened in Writer
successfully. This is positive target-machine evidence for that tested
installation, but it does not cover the multi-document and already-running
desktop conflict cases above.

For each clean-install acceptance run, capture:

- `systemctl --user is-active emwat-linux-bridge.service`
- `curl --fail http://127.0.0.1:1984/healthz`
- `curl --fail 'http://127.0.0.1:1984/?heartbeat'`
- the metadata-only primary-profile probe/diagnostic status
- one Almas open/edit/save/return workflow and a second sequential document

Do not publish profile paths, document contents, signer data or the Almas
origin in diagnostic reports.

## Implementation files

- `python/src/emwat_linux/application.py`: enables primary-profile mode in
  the deployed bridge composition and registers adapter shutdown.
- `python/src/emwat_linux/libreoffice_adapter.py`: acquires and releases
  per-document process leases.
- `python/src/emwat_linux/primary_profile_probe.py`: read-only profile and
  process probe.
- `python/src/emwat_linux/primary_profile_manager.py`: inter-process startup
  lock, owned process lifecycle and shared UNO context.
- `python/tests/test_primary_profile_probe.py` and
  `python/tests/test_primary_profile_manager.py`: unit coverage for
  fail-closed probing, ownership, multi-document leases and shutdown safety.

This document records the code contract and remaining acceptance gates; it
does not claim that every row in the matrix has passed.
