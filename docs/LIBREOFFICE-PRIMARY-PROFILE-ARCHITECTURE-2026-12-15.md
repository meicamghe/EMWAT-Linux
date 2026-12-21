# LibreOffice primary-profile session architecture — 2026-12-15

## User-visible requirement

LibreOffice opened by EMWAT must use the same persistent user profile as ordinary desktop LibreOffice. This includes the selected interface/menu mode, language, toolbars, appearance, and other user preferences. A fresh profile per letter is not acceptable, and copying a one-time settings snapshot is not equivalent to using the same profile.

## Confirmed current behavior

`LibreOfficeAdapter.open_document()` currently:

1. Creates a fresh `/tmp/emwat-lo-*/profile` directory for every request.
2. Chooses a fresh loopback UNO port.
3. Starts a separate `soffice` process with `--accept=...` and `-env:UserInstallation=<temporary-profile>`.
4. Loads one document and associates the process/profile with its `_OfficeHandle`.
5. Stops that process and deletes its work directory when the document session is exported/cleaned up.

This is why user-interface preferences are not persistent between EMWAT launches.

## Primary profile path

For standard Ubuntu/Debian LibreOffice packages, the expected user data directory is:

`${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4/user`

The corresponding `UserInstallation` bootstrap value points to the profile root one level above `user`:

`${XDG_CONFIG_HOME:-$HOME/.config}/libreoffice/4`

This distinction matters: the adapter's current `-env:UserInstallation=<path>` argument takes the root, not the inner `user` directory. The location is configurable and LibreOffice documents that distro-packaged builds may differ from upstream defaults, so implementation must confirm the actual path from the running installation/profile configuration rather than blindly assume it.

References:
- LibreOffice Paths help: https://help.libreoffice.org/latest/en-US/text/shared/optionen/01010300.html
- LibreOffice start parameters: https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html
- Document Foundation profile-location background: https://wiki.documentfoundation.org/UserProfile

## External interface facts

LibreOffice's official start-parameters documentation describes `--accept` as creating UNO acceptor threads, `--headless` as the API-oriented no-UI mode, and `--invisible` as a mode where the initial window is hidden but documents/dialogs can be controlled through the API:

- https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html

The EMWAT use case requires a visible Writer window, so `--headless` is not suitable for the user-facing session.

## Decision direction

The architecture to validate is **one persistent, visible LibreOffice process per logged-in desktop user**, launched with the actual primary profile and a loopback-only UNO acceptor. Individual Almas letters become documents/windows inside that process; closing one letter must not terminate the shared office process or remove the primary profile.

The bridge must own a single session manager responsible for:
- locating the actual LibreOffice user profile for the active desktop user;
- starting or attaching to exactly one known UNO listener;
- recording the listener endpoint and process identity in memory (not exposing it to HTTP clients);
- opening/closing individual documents and retaining per-document recovery/export state;
- serializing or otherwise safely coordinating UNO operations across concurrent HTTP requests;
- stopping only the EMWAT-owned LibreOffice process during orderly service shutdown, and only after active document sessions are safely closed or explicitly reported as unresolved.

## Required coexistence policy

The primary profile must never be used by two independent LibreOffice processes at once.

At first implementation, use a conservative policy:
1. If no LibreOffice process owns the primary profile, EMWAT may start the persistent process with the primary profile and UNO listener.
2. If a running LibreOffice instance is found, attach only if its UNO listener can be positively identified and authenticated as the expected local listener.
3. If a normal desktop instance is already running without a usable listener, do not launch a second process against that profile, do not delete locks, and do not silently fall back to a temporary profile. Return a clear local diagnostic telling the user that the existing LibreOffice session must be closed before EMWAT can take ownership. Revisit an extension-based attach mechanism separately if simultaneous pre-existing desktop sessions become a hard requirement.

This is deliberately fail-safe. It preserves the user's profile and settings rather than risking corruption or claiming false profile reuse.

## Shutdown and restart safety

A long-lived office process changes the existing cleanup contract. PR #26 changes systemd to `KillMode=control-group`, which is appropriate for cleaning service-owned descendants after a confirmed stop, but it also means a bridge restart can terminate Writer windows owned by that service.

Before enabling the shared-process design:
- add an explicit graceful-shutdown protocol between service and office session manager;
- refuse or defer service shutdown while active user documents remain open, unless the user has explicitly chosen to abandon them;
- ensure the service's stop timeout is sufficient for orderly close;
- keep crash recovery snapshots and the last confirmed-saved document separate per letter;
- never kill an unrelated LibreOffice process or remove the user's profile lock.

A hard process crash remains recoverable through the existing per-document RecoverySnapshotStore, but this must be verified with a real UNO process before release.

## Office-process ownership boundary

A persistent process using the primary profile may also become the process that ordinary desktop launches reuse. In that case it is no longer safe to make the bridge service the lifecycle owner: stopping/restarting `emwat-linux-bridge.service` must not kill a Writer process that the user is also using for ordinary desktop documents.

The preferred ownership candidate is a separate per-user `emwat-libreoffice-session.service` (or equivalent dedicated office-session manager) that:
- owns the single primary-profile UNO process in its own systemd cgroup;
- starts on demand after the graphical session environment is ready;
- exposes only a loopback UNO acceptor to the bridge;
- remains alive across bridge restarts so ordinary desktop LibreOffice continues to use the same process/profile;
- stops at graphical-session end, with an orderly document-close/drain policy and no automatic force-kill timeout.

The bridge service then owns only HTTP request handling and per-letter state. Its `KillMode=control-group` restart cleans bridge-owned workers but cannot kill the separate office-session unit. The office-session unit must not be stopped merely because the bridge is restarted.

This is a candidate boundary, not yet an implementation decision. Validate the systemd user-session target lifecycle, logout behavior, profile lock ownership, and normal desktop launch forwarding on Ubuntu 26.04 before adopting it. If this separate-unit model proves unsuitable, choose another explicit process owner; do not silently make a shared desktop process a child of the bridge.

## Concurrency model

The HTTP bridge can process requests concurrently. A shared UNO process must therefore not inherit the current assumption that each request owns a completely isolated office process.

The implementation must define and test:
- a single process/session owner;
- document-handle registry keyed by EMWAT session ID;
- a lock/dispatcher for UNO operations that are not safe to invoke concurrently;
- per-document recovery locks (no global lock held while waiting for a user to close a window);
- isolation of close/save callbacks so one letter cannot complete another request;
- bounded behavior when one UNO call stalls.

Do not simply share one `process` field among current `_OfficeHandle` objects. The process/session owner and per-document handle need separate lifetimes.

## Implementation stages

1. **Profile discovery and ownership probe:** identify the profile path from the running desktop installation, detect process/profile ownership, and prove that the profile can be opened without changing settings.
2. **Persistent UNO process prototype:** start one visible process with the primary profile and a loopback listener; open and close two documents sequentially without restarting the process.
3. **Concurrency and lifecycle:** open two documents, save/close them independently, exercise bridge stop/restart, and prove no cross-session callback or recovery mix-up.
4. **Coexistence:** test normal LibreOffice started before EMWAT and after EMWAT. Existing-instance-without-listener must fail safely until a supported attach mechanism exists.
5. **Preference persistence:** configure menu/interface mode and language once in normal LibreOffice, open letters repeatedly through Almas, restart the bridge, and verify those exact settings persist.
6. **Regression and packaging:** run all Python/UNO tests, offline Ubuntu 26.04 install, repeated-session smoke tests, and target-VM acceptance.

## Explicit non-goals

- Do not use Wine.
- Do not bundle LibreOffice.
- Do not download fonts.
- Do not clone/copy profile preferences as the final implementation.
- Do not disable profile locks.
- Do not expose the UNO acceptor beyond loopback.
- Do not treat HTTP `/healthz` as proof that UNO or Writer is ready.

## Release gate

Issue #23 remains open until the user can configure LibreOffice once, then use EMWAT repeatedly with the same profile and no recurring first-run dialog, while ordinary LibreOffice remains uncorrupted and the service can restart without losing active user work.

## 2026-12-15 implementation checkpoint — read-only ownership probe

Stage 1 now has a read-only implementation in
`python/src/emwat_linux/primary_profile_probe.py`, exposed by
`emwat-linux-doctor` as the optional `libreoffice_primary_profile` check.

The probe:
- derives the standard profile root from `XDG_CONFIG_HOME` (or
  `~/.config`) without creating directories;
- checks for the profile's `user/registrymodifications.xcu` and lock file;
- inspects only this user's `/proc` entries for LibreOffice processes and
  compares an explicit `-env:UserInstallation` argument to the expected
  profile root; a process without an explicit profile is conservatively
  treated as a possible default-profile owner;
- reports only a fixed state code, not process IDs, command lines, document
  paths, or profile contents;
- fails closed when profile paths/lock metadata are symlinked or ownership
  inspection is unavailable.

It never starts LibreOffice, connects to UNO, edits settings, removes locks,
or changes the active adapter. A `locked_or_stale` result is intentionally
ambiguous: a lock is not deleted or assumed stale. A `process_detected`
result is not proof of a usable UNO listener and does not authorize attaching.

Unit coverage includes missing/uninitialized/available profiles, lock and
symlink safety, default and explicit profile process ownership, a different
temporary profile, and unavailable `/proc` inspection. This completes a
non-destructive discovery prerequisite only; the persistent UNO process,
separate office-session ownership, coexistence, and preference-persistence
stages remain unimplemented and release-blocking.
