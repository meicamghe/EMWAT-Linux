# LibreOffice primary-profile session manager — implementation design (2026-12-16)

## Current verified source behavior

The current `LibreOfficeAdapter.open_document()` creates a fresh `/tmp/emwat-lo-*/profile` for every document, starts a new `soffice` process with a private UNO socket, and closes that process with the document session. This isolates sessions but also explains why first-run UI choices and user preferences are not persistent across EMWAT launches.

`primary_profile_probe.py` is read-only. It detects profile initialization, lock/symlink conditions, and likely process ownership. It does not establish that an existing process has a reachable UNO listener, nor does it provide a lock/lease or a safe attach operation.

## Required architecture

Replace per-document process ownership with one service-owned office-session manager:

- One manager owns the user's standard LibreOffice profile for the lifetime of the bridge service.
- One UNO connection/desktop is shared by multiple document sessions.
- Each opened document retains its own recovery session, listeners, close state, and save callbacks.
- Closing a document releases only that document session; it must not terminate the shared office process while other documents remain open.
- Bridge shutdown closes only a process explicitly started and owned by this manager, and only after its managed documents have been handled.
- User preferences are never copied from, overwritten, reset, or seeded into another profile.

## Safe startup and ownership states

The manager should expose explicit states rather than interpreting a missing lock as proof of availability:

| State | Meaning | Permitted action |
|---|---|---|
| `UNINITIALIZED` | Standard profile does not exist or lacks its initialized user registry | Do not silently create/reset it; report a setup requirement or use a deliberate first-run flow |
| `AVAILABLE` | Initialized profile, no lock, and no matching office process | Manager may start one office process with the primary profile and UNO accept endpoint |
| `OWNED_BY_MANAGER` | Process identity and profile ownership match the manager's persisted in-memory lease | Reuse the manager's existing UNO connection |
| `OWNED_EXTERNALLY` | A desktop LibreOffice process owns the profile but no verified UNO endpoint is available | Never start a second process against that profile; return a typed busy/unattachable result |
| `ATTACHABLE_EXTERNAL` | A separately verified UNO endpoint is reachable and process/profile ownership is confirmed | Attach only after validating endpoint identity and profile ownership |
| `LOCKED_OR_STALE` | Lock exists, but live ownership cannot be proven | Fail closed; never delete the lock automatically |
| `UNSAFE` | Symlink or unsafe profile path detected | Refuse profile reuse |
| `INSPECTION_UNAVAILABLE` | Process/lock inspection failed | Fail closed; do not assume availability |

The current probe can inform these states but is not itself a synchronization primitive. The manager must serialize startup with an inter-process lock in EMWAT's own state directory, validate the primary profile path and UID, and verify process identity before reusing or shutting down a process.

## UNO connection and document lifecycle

- Allocate one loopback-only UNO accept endpoint per manager, not per document.
- Connect once and retain the remote component context and Desktop.
- Load each document into a distinct frame/component through the shared Desktop.
- Register per-document modify, save-complete, and close listeners exactly as today.
- Keep per-document recovery snapshots and session IDs independent.
- Guard all manager state transitions with a lock; do not hold it while waiting indefinitely for UNO or a user dialog.
- If the office process exits, mark every associated document session as office-lost, preserve the last confirmed recovery snapshot, and reject new opens until a controlled restart succeeds.
- Do not automatically restart against the primary profile until lock ownership has been re-evaluated.

## Desktop coexistence constraint

LibreOffice's profile lock is authoritative. A process found using the standard profile is not automatically attachable: the current read-only probe does not show that it has an UNO listener. Do not guess a port, signal the process, remove its lock, or start a second `soffice` against the same profile.

The first implementation milestone must prove both cases independently:

1. EMWAT starts the profile-owning process first; multiple EMWAT documents and a subsequent normal desktop launch use the same persistent profile without resetting preferences.
2. A normal desktop LibreOffice process starts first; EMWAT detects the external owner and either attaches through a verified supported endpoint or returns a typed non-destructive conflict. It must not corrupt the profile or terminate the desktop process.

If case 2 cannot be made attachable through a supported LibreOffice mechanism, document the limitation explicitly and keep the safe conflict behavior. Do not claim full coexistence acceptance.

## Migration plan

1. Introduce a manager abstraction and fake-process/UNO tests without changing production launch behavior.
2. Add deterministic tests for one process across multiple document opens, independent document close, concurrent opens, process exit, bridge shutdown, and stale lock handling.
3. Add a real UNO integration test on Ubuntu 26.04 using a temporary HOME/profile to verify preference persistence across two bridge document sessions and a bridge restart.
4. Add desktop-first conflict testing and prove that the manual office PID, profile files, and lock remain untouched.
5. Switch production to the manager only after all lifecycle tests pass; remove per-document temp-profile launch only in the same tested change.
6. Retain the original Word bytes for read-only sessions and preserve existing recovery semantics.

## Non-goals and prohibited shortcuts

- Do not merely add `--nofirststartwizard` or copy `registrymodifications.xcu` into each temporary profile; that does not reuse the user's profile.
- Do not kill unrelated `soffice` / `oosplash` processes.
- Do not delete `.lock` or other profile lock files.
- Do not start a second process against a profile reported locked or externally owned.
- Do not bundle LibreOffice or change the offline installer dependency contract.

## Acceptance checklist

- [ ] Existing menu/interface mode and first-run state persist across repeated Almas opens.
- [ ] Other user preferences remain unchanged.
- [ ] Multiple letters can be open simultaneously through one managed office process.
- [ ] Closing one letter does not close other letters or the manager process.
- [ ] Bridge restart does not reset profile settings.
- [ ] Desktop-first ownership is detected without lock removal, process termination, or profile corruption.
- [ ] Recovery, confirmed-save capture, and protected read-only behavior remain unchanged.
- [ ] Ubuntu 26.04 installed-target integration tests pass.


## Implementation update — 2026-12-16

The adapter integration is implemented on draft PR
[#56](https://github.com/meicamghe/EMWAT-Linux/pull/56).

Implemented in the current branch:

- One production adapter-owned manager, with one UNO context and Desktop.
- Independent per-document leases; closing a document releases its lease but
  leaves the shared office process running.
- A per-profile inter-process `flock` in the user's private EMWAT state
  directory prevents two bridge service processes from claiming the profile.
- Profile probe plus owner-UID, file-type, symlink, and world-writable checks
  before starting LibreOffice.
- Process-group liveness checks, so the manager does not confuse an exited
  launcher with a still-running `soffice.bin` child.
- Manager shutdown sends SIGTERM only to its own process group, waits for all
  live group members, and preserves ownership/lock state on timeout; no
  SIGKILL escalation.
- The HTTP server closes the manager only after the bridge runtime drains
  accepted request workers.
- Unconfirmed document close preserves the lease and per-document work
  directory instead of permitting unsafe service shutdown.

Still outside this implementation:

- Safe attachment to an already-running desktop LibreOffice process is not
  supported; the manager returns a non-destructive conflict.
- A timed-out document whose close remains unconfirmed deliberately retains
  its lease. This blocks shutdown rather than risking a live document, but a
  separate operator recovery path for such a retained lease is still needed.
- Real installed Ubuntu 26.04 / Almas acceptance is not replaced by CI.
- WordConfig semantic mapping, signature-image insertion, and protected-letter
  behavior remain independent evidence-driven workstreams.

CI on commit `983972fb5f332a56435b2d7287b63e7b16292618` passed all four
workflows: Python bridge tests, real LibreOffice UNO roundtrip (including the
two-document shared-primary-profile test), Debian application package
lifecycle, and Ubuntu 26.04 offline installation with networking disabled.
The current PR head adds documentation-only commits after that tested code
commit. No local test run is claimed.
