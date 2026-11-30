# LibreOffice multi-document runtime architecture

**Status:** design decision / implementation plan  
**Branch:** `feat/writer-field-alignment-audit`  
**Date:** 2026-11-30

## Problem statement

The current `LibreOfficeAdapter` starts one `soffice` process for each EMWAT document. It also acquires a process-global profile lock for the lifetime of that document. The returned `_OfficeHandle` owns the process, and `_cleanup()` terminates it.

This arrangement avoids profile collisions and allows the desktop LibreOffice profile to be reused, but it does not provide Word-like multi-document behavior:

- an already-running standalone LibreOffice process is rejected;
- concurrent EMWAT document requests are serialized;
- cleanup of one document terminates its LibreOffice process.

A profile must have one LibreOffice process owner. Creating one process per document against the same profile, or bypassing the profile lock, is not an acceptable solution.

## Decision

Move process ownership out of the document handle and into a user-session LibreOffice supervisor.

The supervisor owns exactly one LibreOffice process, one UNO listener, one UNO component context, one Desktop instance, and the shared user profile. Each EMWAT request owns only its document-specific state.

### Ownership boundaries

| Resource | Owner | Lifetime |
|---|---|---|
| LibreOffice process | supervisor | supervisor lifetime |
| UNO listener / context / Desktop | supervisor | supervisor lifetime |
| User profile | supervisor/process | supervisor lifetime |
| UNO call serialization primitive | supervisor | supervisor lifetime |
| Writer document component | document handle | one EMWAT document |
| Source/output/scratch files | document handle | one EMWAT document |
| Close/modify/save listeners | document handle | one EMWAT document |
| Recovery session and recovery thread | document handle | one EMWAT document |
| Snapshot lock and final export | document handle | one EMWAT document |

A document handle must never terminate the supervisor's process.

## Required behavior

1. The first EMWAT request starts the supervisor with the normal desktop profile and a loopback-only UNO socket listener.
2. Later requests reuse the same supervisor and call `XDesktop.loadComponentFromURL(..., "_blank", ...)` to open another independent Writer document.
3. Every document has independent close, save, modify, snapshot, recovery, and final-export state.
4. Closing document A must not close document B or stop the shared LibreOffice process.
5. A failed document open must release only its own temporary files/recovery session and must not stop a healthy supervisor serving other documents.
6. The UNO endpoint must bind to `127.0.0.1`, use an ephemeral port, and never be exposed on a network interface.
7. The shared profile must never be used by a competing LibreOffice process. No `--nolockcheck`, profile copying, or per-document profile workaround is allowed.
8. The supervisor must expose an explicit, idempotent shutdown path for Bridge/service shutdown. Shutdown must not be triggered by document cleanup.
9. A supervisor crash must fail all attached document sessions deterministically; the adapter must not silently launch a second process against the same profile while old handles remain active.
10. Each close request must continue to use the existing evidence-bounded Save/Discard/Cancel and final-response contract. Multi-document work must not change those semantics.

## Existing standalone LibreOffice process

A LibreOffice process started normally from the desktop usually does not expose the UNO listener required by this adapter. Passing `--accept` to another `soffice` invocation does not reliably add a listener to an already-running process: the invocation may be forwarded to the existing process and exit without changing its startup configuration.

Therefore, the first implementation must keep the current fail-closed behavior when an unrelated LibreOffice process already owns the user profile. Do not claim that the adapter can attach to an arbitrary pre-existing process.

To achieve the full desktop parity requested by the user, evaluate a managed desktop-launch path in a separate phase:

- start the user-session supervisor before opening documents;
- make normal desktop launches and Almas launches reuse that same supervised instance;
- preserve the normal LibreOffice UI and profile settings;
- do not silently replace system desktop files or user launchers;
- provide a reversible, user-visible installation/uninstallation mechanism if a launcher integration is eventually selected.

If the user starts LibreOffice before the supervisor without the UNO listener, the initial implementation may still require closing that process before the first Almas document. This is a known transitional limitation, not the target behavior.

## Implementation phases

### Phase 1 — lifecycle separation

- Introduce a supervisor/runtime object that owns process startup, UNO connection, Desktop, and shutdown.
- Change `_OfficeHandle` to reference the shared runtime but not own or terminate its process.
- Keep document-specific listeners, files, recovery session, and snapshots on the handle.
- Make `_cleanup(handle)` close/release only the document resources.
- Add adapter/service shutdown and ensure it is called during orderly Bridge shutdown.
- Keep startup fail-closed if an unrelated LibreOffice process is already running.

### Phase 2 — concurrent document sessions

- Remove the lifetime profile lock that currently serializes complete document sessions.
- Protect supervisor initialization/refcount/state transitions with a supervisor lock.
- Serialize UNO remote calls through a dedicated UNO-call lock where required by PyUNO/thread-safety behavior.
- Do not hold the supervisor lock while waiting for a user to close a document.
- Ensure recovery operations for separate documents cannot overwrite each other's scratch paths or snapshots.
- Verify that a failed open does not tear down a runtime with active handles.

### Phase 3 — desktop instance reuse

- Prototype a managed user-session launcher/supervisor that both desktop and Almas launches can reuse.
- Verify behavior for LibreOffice started first, Almas started first, and repeated open/close cycles.
- Only ship launcher integration after reversible install/uninstall and profile-ownership tests pass.

## Acceptance tests

### Unit / fake UNO tests

- Two calls to `open_document` on one adapter start exactly one process and perform two independent document loads.
- The two handles reference the same supervisor but have different document components, work directories, output paths, recovery IDs, and listeners.
- Closing/exporting handle A does not terminate the process or mark handle B closed.
- Closing/exporting handle B does not affect an unrelated Writer document opened through the same Desktop.
- A failed second document open does not terminate the supervisor while the first handle is active.
- A supervisor startup failure releases the startup lock and leaves no partial runtime registered.
- Explicit adapter shutdown is idempotent and terminates the owned process once.
- A detected unrelated LibreOffice process remains a fail-closed condition.
- A simulated supervisor process exit is propagated to all active handles without starting a competing process.

### Runtime tests on the target Linux desktop

1. Start the Bridge and open letter A from Almas.
2. While A remains open, open a normal ODT/DOCX file from the desktop; confirm it opens in the same LibreOffice instance.
3. While A remains open, open letter B from Almas.
4. Edit both letters and verify their contents and windows remain independent.
5. Close A using each verified close disposition; confirm B and the unrelated document remain open.
6. Close B; confirm the unrelated document remains open and the Bridge can accept another request.
7. Repeat with B closed before A.
8. Restart the Bridge and verify clean supervisor startup and shutdown.
9. Test LibreOffice already open before Bridge startup. Until managed desktop-launch integration is implemented, the expected result is the documented fail-closed diagnostic, not a second process against the same profile.

## Non-goals / safety constraints

- Do not use `--nolockcheck`.
- Do not launch multiple `soffice` processes against the same profile.
- Do not create a separate profile for each Almas document.
- Do not terminate the shared process from per-document cleanup.
- Do not change the recovered Almas wire response or claim Save/Discard/Cancel parity based only on UNO behavior.
- Do not close unrelated user documents during Bridge shutdown without an explicit, separately designed policy.

## Implementation progress — 2026-11-30

### Phase 1 and the first part of Phase 2 implemented in code

- Added an adapter-owned runtime supervisor. It starts one LibreOffice process and one UNO Desktop lazily, then reuses that Desktop for subsequent Almas document requests.
- Each request still gets its own Writer component, work directory, output path, recovery session, close listener, modify listener, and save listener.
- Each handle references the shared runtime. Per-document cleanup removes only that handle and its files; it no longer terminates the LibreOffice process.
- Shared UNO operations are serialized with a runtime-level re-entrant lock, including document loading, periodic recovery snapshots, final close snapshots, inspection, and property updates.
- Bridge composition exposes the adapter lifecycle to the service. Service shutdown requests supervisor shutdown; if EMWAT handles remain, termination is deferred.
- Before terminating the process, the adapter checks the shared Desktop component collection. If an unrelated desktop document is still open, shutdown is refused. If UNO cannot prove the desktop is empty, the process is preserved (fail-safe).
- Added fake-UNO unit tests for two independent Almas documents sharing one process, per-document cleanup isolation, pre-existing unmanaged-process rejection, and safe shutdown with an unrelated open desktop document.
- Added an optional real-UNO integration test that opens two Almas documents plus an unrelated desktop document in the shared Desktop, closes the Almas documents independently, and verifies the unrelated document remains usable.
- Corrected close-timeout ownership: a timeout now means only that the bridge caller stopped waiting. It no longer removes the Writer document's work directory or drops its runtime handle while the document is still open. The close listener schedules deferred cleanup after actual UNO disposal; cleanup is guarded against duplicate execution.
- Added a fake-UNO regression test that verifies the work directory, recovery session, and runtime handle survive timeout and are released only after a real close callback.

### Remaining work / limitations

- Unit and optional real-UNO integration tests have been added but have not been executed in this environment. The visible target Linux desktop runtime tests remain pending.
- The current implementation still intentionally fails closed if an unrelated standalone LibreOffice process was started before the Bridge service without our UNO listener. It does not inject a listener into an already-running process. The normal intended order is: desktop login starts the Bridge/supervisor first, then desktop LibreOffice and Almas both reuse it. If LibreOffice was already open before service startup, close it once and restart the Bridge service.
- Normal desktop launches will reuse the supervised instance if the supervisor is already running and owns the user's normal profile. A reversible desktop-launch integration is still required to make the supervisor start before a user's first independent LibreOffice launch.
- If the bridge service is stopped while document requests are active, the supervisor shutdown is deferred. If the service process itself is forcibly terminated before those requests finish, the LibreOffice process may remain alive to protect open documents; close it normally before restarting the bridge.
- The full acceptance matrix above, especially A/B/independent-document close isolation and both launch orders, must pass on the user's target desktop before claiming Windows-like parity.

This is an implementation checkpoint, not a test pass or a claim that the pre-existing-standalone-instance case is solved.

- Additional cleanup race hardening: if a recovery snapshot worker is still inside a potentially blocking UNO call after the short join window, cleanup now defers resource deletion to a daemon waiter. The work directory and runtime handle remain owned until that worker actually exits; this prevents the recovery loop's temporary snapshot path from racing with directory removal. A focused regression test covers the deferred path; it has not been run.

## Follow-up for the 2026-11-30 desktop test report

The user reported three visible symptoms on the target Ubuntu desktop: the Writer menu/tabs at the top of the window are absent, the document does not close, and the LibreOffice splash logo appears after login without a document window.

A focused corrective change was added:

- The supervised `soffice` command now includes `--nologo`. The supervisor still starts at login and exposes its UNO listener, but should no longer display the startup splash.
- After loading an Almas document, the adapter explicitly makes the frame/container window visible and asks the frame layout manager to show `private:resource/menubar/menubar`, creating the resource if it is not already available. LibreOffice retains its normal UI-state persistence behavior.
- The document event listener now treats the UNO `OnUnload` document event as an additional close-confirmation path, alongside the close-listener disposal callback. This is intended to avoid relying on only one callback route when a user closes the visible Writer window.

Regression tests were added for the menu-bar visibility request, `OnUnload` dispatch, and `--nologo` startup argument. They have **not** been executed. The user's actual desktop must still confirm that the menu appears and the window closes normally. If close still hangs, capture the service journal and determine whether the UI is blocked inside the final `storeToURL` snapshot in `queryClosing`; do not disable the final snapshot or silently return an older recovery copy.

### Close callback correction after UNO API review

The close listener now treats `XCloseListener.notifyClosing` as the primary confirmation that the document is really closing, and signals the waiting bridge from that callback. `disposing` and the document `OnUnload` event remain independent fallback notifications. The previous implementation left `notifyClosing` empty and waited for later disposal, which could leave the bridge waiting even after LibreOffice had accepted the close. The regression test now exercises the actual UNO interface method. This is a code-level correction; tests and the user's real desktop close flow have not yet been run.
The implementation was checked against the LibreOffice SDK: `XLayoutManager.showElement()` exposes a UI element by its `private:resource/...` URL, and `createElement()` is available when the resource must first be instantiated. See the [XLayoutManager API](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1frame_1_1XLayoutManager.html).
