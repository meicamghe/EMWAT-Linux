# Primary LibreOffice session owner — implementation workstream (2026-12-16)

## Scope

This workstream resolves issue #23 without changing the existing isolated-process adapter until a shared-session implementation has passed its lifecycle and coexistence tests.

## Verified baseline at integration/reconcile-main-20261215

- Current integration head: `9db95e905b3df7444b300328afe1bb96cef8aebb`.
- `LibreOfficeAdapter.open_document()` creates a fresh `/tmp/emwat-lo-*/profile` for every letter, starts one `soffice` process and one loopback UNO listener per letter, and ties process cleanup to that letter's `_OfficeHandle`.
- `primary_profile_probe.py` is read-only. It detects a standard profile root, lock/symlink states and possible process ownership; it does not prove that an existing process has an attachable UNO listener.
- The user has confirmed that after an Ubuntu reboot the bridge starts automatically and a letter opens in Writer. That confirms the current isolated-profile startup path, not reuse of the desktop profile.
- CI on the current integration head reports successful LibreOffice UNO integration, native image core, package and installer workflows. Those tests do not establish primary-profile persistence.

## Parallel implementation decision

Do not replace the per-letter process with a shared process by changing only the `UserInstallation` argument. That would create unsafe ownership and shutdown behavior.

The implementation must introduce a separate per-user office-session owner with these lifetimes:

1. One office process, one primary profile, one loopback UNO listener.
2. Many independent document sessions, each with its own recovery session, last-saved payload, close listener and export result.
3. Bridge restarts must not kill the office process or ordinary desktop Writer windows.
4. Closing one letter must close only that document, not the shared office process.
5. UNO operations must be dispatched/serialized safely; never hold a global UNO lock while waiting for a user to close a window.

## Required state machine

- `STOPPED`: no EMWAT-owned session process.
- `STARTING`: validate desktop session and profile ownership, then launch with the actual profile and a loopback-only UNO acceptor.
- `READY`: listener identity and process ownership positively verified.
- `DRAINING`: reject new documents; finish or explicitly report active sessions.
- `FAILED`: preserve user profile and recovery snapshots; do not delete locks or kill unrelated office processes.

An existing LibreOffice process without a positively identified listener is a hard conflict. Do not start a second process against the same profile and do not silently fall back to a temporary profile.

## Implementation slices

### P1 — session-owner primitive

- Create a dedicated per-user office-session manager, separate from `LibreOfficeAdapter` and the HTTP bridge.
- Own the primary-profile process and UNO endpoint.
- Expose an in-process API to open/close documents; do not expose UNO port or process identifiers to HTTP callers.
- Use an explicit allowlisted executable/profile check and loopback-only listener.
- Keep one lock for manager state and a dedicated UNO dispatcher; per-document recovery locks remain independent.

### P2 — adapter migration

- Replace `_OfficeHandle.process` ownership with a reference to the shared manager plus document-specific state.
- Change cleanup to close/export the document only.
- Ensure bridge stop does not terminate the office-session owner.
- Keep the current isolated adapter available as a test-only fallback until migration acceptance is complete; never use fallback silently in production.

### P3 — lifecycle and coexistence tests

- Open two letters in one office process; save and close them in reverse order.
- Close one letter and verify the other remains usable.
- Restart the bridge while a Writer document is open; verify Writer remains alive and recovery/export state remains independent.
- Start normal LibreOffice before EMWAT: verify safe conflict behavior if it has no known listener.
- Start EMWAT first, then open a normal desktop document: verify the same profile and process are reused.
- End the graphical session and verify orderly drain without deleting profile locks.
- Configure a user preference once and verify it persists across multiple letters and bridge restarts.

## Release gate

Do not close issue #23 or claim the primary-profile issue fixed until P1–P3 and the Ubuntu 26.04 target-VM acceptance checks pass. The current successful reboot/Writer smoke test remains valid but is not evidence of shared-profile reuse.
