# Current acceptance register — 2026-12-28

**Authoritative status:** [Current consolidated status](CURRENT-STATUS-2026-12-28.md). This dated register below is retained as historical acceptance evidence; old “latest” labels, heads and CI claims are superseded by the 2026-12-28 checkpoint unless explicitly reaffirmed there.

---

# EMWAT Linux — consolidated progress, user acceptance and open issues

**Updated:** 2026-12-15  
**Repository:** `meicamghe/EMWAT-Linux`  
**Documentation branch:** `docs/repository-wide-audit-20261215`  
**Status:** engineering candidate; not a production release.

## Purpose and evidence labels

This is the consolidated current reference for implementation progress, automated evidence, user-reported live behavior and remaining release blockers. Historical investigation notes remain in their focused documents. Do not interpret old branch heads or CI snapshots as current.

- **Implemented:** code exists; no implication of acceptance.
- **Automated-test verified:** a named test passed.
- **CI verified:** a workflow passed on an exact commit SHA.
- **User-observed:** reported from a real target-system/Almas test; retain the exact scope.
- **Open/unverified:** evidence is insufficient.

## Project goal and architecture
- Native Linux implementation; Wine is not part of the final product.
- Ubuntu 26.04 LTS amd64 offline installation target.
- LibreOffice Writer is the document editor through UNO; it is not bundled in the offline package.
- GTK 4 + Python/PyGObject is the intended lightweight control/management UI; it is not the document editor.
- Local per-user bridge listens on loopback at `127.0.0.1:1984`; do not expose it to the LAN.
- User-supplied optional fonts may be installed from a sibling `fonts/` folder; do not download or bundle fonts.
- Read-only Almas letters must remain protected; only user-created editable letters may be edited.

## Progress and evidence to date

### Bridge, protocol and service
- **Implemented / CI-covered:** local HTTP bridge, heartbeat and health routes, request validation, XML dispatch, bounded request/response sizes, parent-origin validation, user-level systemd unit, doctor diagnostics and private metadata-only Writer diagnostics.
- **Security invariant:** retain the explicit parent-origin allowlist and loopback-only listener. Do not weaken origin validation to hide initialization failures.
- **User-observed, readiness still failing:** after install and full restart, service appears to run but bridge does not work correctly until manual restart of `emwat-linux-bridge.service`.
- **Open:** reproduce startup race/environment/session ordering and make the bridge ready automatically after boot/login without manual restart.

### Offline packaging
- **CI verified on recorded historical exact heads:** archive construction, checksum verification, clean-container installation without network, UNO ABI metadata checks and executable installer mode.
- LibreOffice and fonts are intentionally excluded; optional user fonts are supported.
- Historical artifact IDs/checksums are candidates only, not current release approval.
- **Open:** reproduce target desktop install and investigate `Local: 13: Syntax error: end of file unexpected (expecting "fi")` and its possible relation to missing UI/startup integration.

### GTK management window and Recovery
- **User-observed:** the user confirmed on 2026-12-15 that the management window is visible and opens. This supersedes the earlier missing-window report for the tested installation.
- **Implemented / CI-covered:** the installed GTK entry point injects `SystemdUserServiceController` to operate the existing per-user unit; it does not create a second listener and closing the window does not stop the service.
- **Still open:** verify accurate live service state, Start/Stop, Stop while a real Writer document is open, and close-with-service-running on Ubuntu 26.04. PR #36 removes the controller's short timeout for stop/restart jobs that wait for active documents; latest-head CI and target acceptance are required.
- **Device UI boundary:** the printer button launches `system-config-printer` and the scan button launches `simple-scan`. The native SANE backend and parser are not yet wired into the production Almas method registry or an integrated EMWAT scan workflow. This is external desktop-tool integration, not full scanner feature parity.
- **Required Recovery behavior:** preserve recoverable snapshots of latest edited letters; list them in the management window; allow explicit restore; never silently overwrite the original; retain snapshots until successful final save is established or user chooses deletion.
- **Implemented / automated-test evidence:** the adapter publishes the initial baseline and refreshes Recovery after confirmed Writer saves. Real crash recovery, installed picker restore and user-visible retention behavior remain unverified on the target VM.

### Word / LibreOffice Writer / Almas
- **Implemented / automated-test evidence:** UNO document open/save/export lifecycle, confirmed-saved-state handling, conservative custom-property updates, exact Writer `Field.Result.Text` update primitive for verified `DocInfo.Custom` anchors, and save/reopen fixtures for the mappings included in those fixtures.
- **CI verified on recorded exact commits:** Python bridge, LibreOffice UNO, GTK desktop, Debian package and Ubuntu offline installer workflows passed on named historical heads in status/acceptance documents. This is not live Almas acceptance.
- **User-observed positives:** recipient display was reported correct in a tested candidate; editing a user-created letter and registering/saving its changes was reported to persist correctly. Do not generalize beyond those cases.
- **Field distinction:** `letterId` is the upper-left letter number shown after final signing/registration; `LetterRegistrationNo` is the separate bottom-left identifier. The user currently says the bottom-left field appears correct; retain as a regression check, not a confirmed defect.
- **Open:** date and upper-left number placement/order after save; unexpected line break/spacing after date/number; recipient wrapping/layout across different letters; refresh of producer/recipient/signer/actioner/sender selections; LibreOffice close/exit behavior; preservation of Word fields/formatting over repeated edits/saves; complete real Almas return/reopen persistence.
- **Read-only invariant:** read-only letters open without password, remain uneditable, and request password only on edit attempt. Never bypass protection or apply writes that circumvent it. Only user-created editable letters are eligible for editing.
- **Images/signatures:** prior diagnostics did not establish a verified non-empty payload and exact signer-image target. Do not assume `Image1` or a generic image object is a signature. Keep signature rendering independently gated until paired sanitized payload/DOCX evidence and save/reopen tests exist.

### Printer and scanner
- Reverse-engineering, protocol analysis and some native Linux component work are documented; print-to-PDF was previously observed working.
- **Lower priority:** physical printer/scanner discovery, driver behavior and device-specific acceptance remain open. Do not let this displace Word/Writer, service readiness, management UI or Recovery.

## User acceptance update — 2026-12-15

The following observations were reported by the user on the target Ubuntu desktop. They are intentionally limited to the exact tests performed.

- **Management window:** visible and opens successfully. U-02 is partially verified; accurate live service state, Start/Stop behavior, stop while Writer is open, and close-with-service-running still need acceptance.
- **One letter session:** a real letter opened, saved, and LibreOffice closed successfully once. U-07 is partially verified; repeated sessions, Save/Don't Save/Cancel, and Almas return/reopen persistence remain open.
- **Service state:** `systemctl --user is-active emwat-linux-bridge.service` returned `active`, and `is-enabled` returned `enabled` in the checked session.
- **HTTP probes:** `/healthz` returned HTTP 200 with `{"status":"ok"}`; `/?heartbeat` returned HTTP 200 with `TickTack` in that session.
- **Post-reboot Almas/Writer behavior:** on one full reboot/login, service state and HTTP probes were healthy, but the first Almas request did not reliably open Writer. A manual service restart restored operation in that occurrence. This remains open under Issue #24; no root cause is claimed.
- **LibreOffice first-run UI:** the interface/menu-mode selection dialog reappears on EMWAT launches because each letter currently receives a fresh temporary LibreOffice profile. Reusing the real primary profile safely remains open under Issue #23.
- **No release approval:** these observations do not satisfy the full Almas end-to-end, profile coexistence, protected-letter, signature or physical-device gates.

## Current user-reported issue register

| ID | Issue | Current status | Acceptance evidence required |
|---|---|---|---|
| U-01 | Bridge not ready after install/reboot until manual restart | **Open:** enabled/active and HTTP probes were observed in one session, but after a full reboot the first Almas request did not reliably open Writer; one manual service restart restored operation. Issues #24 and #33; PR #27 adds session-environment refresh, PR #34 adds runtime-failure exit supervision. | Two clean reboots, first Almas request opens Writer without manual intervention, repeated requests remain healthy |
| U-02 | EMWAT management window absent after install | **Partially user-verified:** user confirmed the window is visible. Accurate status, Start/Stop, stop while Writer is open and close-with-service-running remain open. PR #36 passed three core workflows; PR #40's latest head passed GTK activation and the Python suite (441 tests, 5 skipped), with one unrelated deep-analysis lane still running. | Verify displayed status against systemd; delay health queries and confirm UI remains responsive; stop with a real Writer letter open; close window without stopping service |
| U-03 | Recovery of latest edited letters from management UI | PR #18 adds immediate baseline and confirmed-save capture; PR #18 head `86ca87b` passed all four CI workflows (UNO integration, Python transport, Debian package, Ubuntu 26.04 offline installer). Installed UI and failure/restore acceptance remain open | Snapshot during edit/failure, visible list, restore, original preserved |
| U-04 | Word/Writer post-save date and upper-left number layout/order | Open | Real Almas before/after render and saved/reopened DOCX comparison |
| U-05 | Unexpected line break/spacing after date and number | Open | Anchor/paragraph/run evidence across write, save/export and Almas reopen |
| U-06 | Role changes not reflected after save/subsequent selection | Partial automated evidence: PR #15 UNO fixture passes a second changed WordConfig after save/reopen for mapped recipient/CC/date/registration/producer/letterId fields; PR #20 adds controlled capture of real Almas requests; live-session role events remain open | Paired Almas requests; determine second request vs live-session event and verify sender/actioner/signer mappings |
| U-07 | LibreOffice does not always close/exit correctly | **Partially user-verified (2026-12-15):** user reports letter open, save and LibreOffice close are OK in the tested workflow. PR #21 also has CI process-exit assertions. Repeated-session stability, Save/Don't Save/Cancel paths and role-refresh-triggered close remain open. | Repeat real Almas sessions; test Save, Don't Save and Cancel; verify final returned document and process exit |
| U-08 | Recipient wrapping/layout varies between letters | Open pending reproducible case | Same sanitized DOCX and before/after render |
| U-09 | Signature/image display | **Open / release blocker:** Issue #31; PR #32 adds a metadata-only local comparison report, but normal open path still does not automatically decode/apply signature images. | Two distinct real letters captured locally; evidence-backed mapping; signed and unsigned save/reopen with no cross-document leakage |
| U-10 | Bottom-left `LetterRegistrationNo` | Appears correct per latest user clarification; regression check only | Verify after final save, close and reopen |
| U-11 | Read-only/password behavior | **Open / release blocker:** Issue #37. Current adapter opens with `ReadOnly=False` and applies fields without classifying the parsed status/permission/settings metadata. | Paired read-only and user-created editable samples; password-free read-only view, protected edit attempt, no open-time mutation, editable user-created letter |
| U-12 | Installer shell parse error and possible missing UI/startup impact | PR #19 extracted nested setup into a standalone shell helper; PR #22 passed all four CI workflows on `0df252c`. Exact historical `Local: 13` root cause and clean-VM reproduction remain unverified | Reproduce exact installer script and shell line on clean target |
| U-13 | LibreOffice child-process/profile cleanup | **Open:** Issue #41. PR #42's latest head passed Python (443 tests, 5 skipped), UNO roundtrip, Debian package lifecycle and offline bundle; four deep-analysis lanes remained in progress at the last check. Real repeated open/close acceptance is pending. | Open/close multiple letters while bridge stays active; verify no old EMWAT-owned oosplash/soffice.bin or UNO listeners remain and normal desktop LibreOffice is untouched |

## Release and package gate

The user explicitly requires that no new Linux package be provided until at least 50% of the user-listed issues are fixed and verified by actual tests. Count only issues with meaningful acceptance evidence; docs, static analysis and CI-only results do not count as live issue fixes. Keep artifacts labelled candidate/test-only. Do not merge the stacked PR chain or declare production readiness as a shortcut.

## Branch and PR caution — 2026-12-15

- The current development chain remains unmerged into `main`; the active release candidate is stacked through PR #2 and later PRs.
- All 23 open PRs were Draft at audit time. PR #26/#27/#29/#32 have green hosted CI on exact heads, but target Ubuntu/Almas acceptance remains open.
- PR #34 tracks service exit on runtime-thread failure; PR #36 tracks stop/restart waiting for active Writer drain. Their CI must be checked on the latest heads.
- The root PR #2 is 1,517 commits ahead and 21 behind `main`, reports `mergeable=false` / `dirty`; the current PR #26 chain compares as 2,866 commits ahead and 21 behind `main`. Do not merge this stack directly. Build a clean integration branch from current `main` and select/reconcile the required changes.
- This document update does not merge any PR or constitute target-machine acceptance.

## Focused references
- [Engineering status](PROJECT-STATUS.md)
- [Release acceptance matrix](RELEASE-ACCEPTANCE-MATRIX.md)
- [Latest live Almas test report](REAL-ALMAS-USER-TEST-2026-12-13.md)
- [Almas end-to-end acceptance gate](ALMAS-LIVE-END-TO-END-ACCEPTANCE.md)
- [Systemd service operations](EMWAT-SYSTEMD-SERVICE-OPERATIONS.md)
- [Recovery picker UX](RECOVERY-PICKER-UX.md)
- [Recovery retention contract](RECOVERY-RETENTION.md)
- [Writer result-text implementation](WORDCONFIG-RESULT-TEXT-UPDATE-2026-12-13.md)
- [Role refresh and final registration investigation](ALMAS-ROLE-REFRESH-AND-FINAL-REGISTRATION-INVESTIGATION-2026-12-13.md)
- [Desktop session startup readiness candidate](DESKTOP-SESSION-STARTUP-READINESS-2026-12-13.md)
- [GTK management window and systemd control candidate](GTK-MANAGEMENT-WINDOW-AND-SYSTEMD-CONTROL-2026-12-13.md)
- [Immediate Recovery baseline and confirmed-save capture](RECOVERY-IMMEDIATE-BASELINE-AND-SAVE-CAPTURE-2026-12-13.md)
- [PR #18 — Recovery baseline/save capture](https://github.com/meicamghe/EMWAT-Linux/pull/18)
- [PR #19 — isolate installer helper and launch management UI](https://github.com/meicamghe/EMWAT-Linux/pull/19)
- [PR #20 — opt-in local Word/signature payload capture](https://github.com/meicamghe/EMWAT-Linux/pull/20)
- [PR #22 — installer user-manager readiness](https://github.com/meicamghe/EMWAT-Linux/pull/22)
- [PR #17 — GTK/systemd management controls](https://github.com/meicamghe/EMWAT-Linux/pull/17)
- [PR #16 — health-verified startup helper](https://github.com/meicamghe/EMWAT-Linux/pull/16)

## New evidence recovered from the user's 2026-12-13 Library captures

### Installer/startup failure
- The captured terminal log shows package installation completing, followed immediately by `Local: 13: Syntax error: end of file unexpected (expecting "fi")`.
- The same log shows `emwat-linux-doctor` reporting the unit installed but not active; the user then manually ran `systemctl --user restart emwat-linux-bridge.service`, after which systemd reported the unit running.
- The captured user journal shows the installer invocation at 17:27 and the bridge start only later at 17:32, consistent with the service not being started by the installer path.
- This narrows the failure to the post-package user-service setup/start phase. It does **not** identify the exact shell source of the `Local: 13` message. The outer installer passes a nested `sh -c` program, which is not checked by a simple `sh -n install-offline-bundle.sh`; isolate/refactor that script and add direct syntax/integration tests before claiming the parse error fixed.

### Distinct-letter comparison clarification — user report 2026-12-13

The user clarified that the two Almas letters under comparison are **different letters**, not two versions of the same letter:
- one sample is complete and includes signature image(s) and its upper-left final letter number;
- the other sample does not include signature image(s) or the upper-left letter number.

Do not use the first letter's signature payload or `letterId` as the expected value for the second letter. Do not copy missing fields from one request/document to another. Treat each letter's WordConfig and image payload independently.

This clarification means the absence of a signature or upper-left `letterId` in the second sample is not, by itself, evidence of a Linux rendering bug. The actual expected state of that second letter (e.g. whether it is unsigned/not finally registered) must be established from its own Almas request and DOCX. The bottom-left `LetterRegistrationNo` remains a separate field and must be checked independently.

For paired acceptance evidence, record both documents as separate cases with their own request/session IDs, field values, signature payload presence/length, and before/after Writer output. Only require a signature to render when that same letter's request contains a non-empty signature payload and a verified target mapping.

### Signature image pipeline status — Issue #31

Static analysis has confirmed the native `signData` split/decode rules and the 1,024-byte minimum image-segment threshold. The Linux code can bind `paramId` references and decode segments explicitly, inventory signer slots 0..19, and inspect conservative Writer graphic candidates. However, the normal request path does **not yet** invoke the signData decoder and image insertion automatically; the target map is still explicit/evidence-backed. The separate `letterImages` parameter remains opaque until its native file-list/TIFF grammar and ownership rules are proven.

Therefore signature image parity remains open. Do not claim that a complete letter's signature is supported merely because a synthetic fixture or static trace passes. Issue #31 tracks local-only capture of both distinct letters, metadata-only comparison, verified anchor mapping, per-request image insertion, and signed/unsigned cross-session isolation tests. Capture stays opt-in and raw payloads must never be committed or sent to CI.


### Signature and letter-field evidence
- `open-20261210T114934-f10c07954644.json` reports sender-signature and sign-image field pairs as image fields with Base64 encoding, but the signature payload metadata reports `payload_length_bytes=0` and `payload_present=false`. Field markers alone do not prove an actual signature image was supplied.
- `open-20261201T140549-21efc58fc77f.json` reports no `letterImages` parameter, an 8-character `letterId` target value, and empty `LetterRegistrationNo` and `LetterRegistrationDate` targets.
- These two diagnostics omit actual WordConfig values and image bytes. They are useful structural evidence but do not yet establish a definitive full-letter/half-letter visual comparison or exact signature payload mapping. Keep signature rendering open until a capture proves non-empty payload bytes and the corresponding Writer target.
- Keep the user's field distinction: `letterId` is the upper-left final letter number; `LetterRegistrationNo` is the separate bottom-left field and currently appears correct, so it remains a regression check only.


## User acceptance addendum — 2026-12-16: service survives reboot

The user reports that after rebooting the Ubuntu system, the EMWAT service
started and ran without an error; they did not need to manually restart
`emwat-linux-bridge.service`. This supersedes the earlier service-startup
observation in the 2026-12-15 post-reboot bullet above for the latest test.

- **User-observed:** per-user EMWAT service auto-started successfully after
  reboot; no manual restart was required.
- **Issue #24 / U-01:** partially verified. The service-startup portion is now
  confirmed by the user's latest report. The user has not explicitly confirmed
  that the first Almas request after reboot opened Writer and completed the
  expected document flow, so the full acceptance gate remains open.
- **No release approval:** primary-profile reuse (#23), image/signature mapping
  (#31), protected/editable letter behavior (#37), Recovery restore,
  roundtrip persistence, and other listed gates remain unchanged.


## User acceptance addendum — 2026-12-16: first Almas request after reboot

Following the previously recorded service auto-start confirmation, the user
reports that after rebooting Ubuntu they opened Almas and opened a letter;
LibreOffice Writer opened the letter without an error and without any manual
service restart.

- **User-observed:** service auto-started after reboot and the first tested
  Almas letter request visibly opened Writer successfully.
- **Issue #24 / U-01:** acceptance items 1–3 are confirmed for this reboot
  session. The issue remains open pending repeated subsequent letter requests,
  process/profile leak checks, and a second full reboot followed by the same
  first-request test. No document roundtrip/save persistence is inferred.
- **Other gates:** primary-profile reuse (#23), image/signature mapping (#31),
  protected/editable letter behavior (#37), Recovery restore and remaining
  acceptance tests are unchanged.
