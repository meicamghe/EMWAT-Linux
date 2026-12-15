# EMWAT Linux — consolidated progress, user acceptance and open issues

**Updated:** 2026-12-13  
**Repository:** `meicamghe/EMWAT-Linux`  
**Documentation branch:** `fix/almas-role-refresh-and-registration-20261213`  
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
- **Architecture/design:** GTK 4 control UI and Recovery picker contracts are documented; recovery catalog/store/controller work has separate implementation notes and automated tests.
- **User-observed:** expected management window is missing after installation.
- **Candidate code in Draft PR #17:** the normal GTK entry point now receives a dedicated per-user systemd controller, so Start/Stop/status can operate on the existing unit without starting a second bridge or stopping it when the window closes. Unit and GTK runtime tests passed all four CI workflows on PR #17 head `c8ff1ca` (GTK smoke, Python bridge transport, Debian package, Ubuntu 26.04 offline installer). Target Ubuntu acceptance remains open.
- **Open:** verify installed desktop entry/launcher, actual window visibility and the real GTK/systemd control behavior on Ubuntu. PR #17 does not yet auto-open the window after install or prove the end-user installed launcher.
- **Required Recovery behavior:** preserve recoverable snapshots of latest edited letters; list them in the management window; allow explicit restore; never silently overwrite the original; retain snapshots until successful final save is established or user chooses deletion.
- **Candidate implementation in Draft PR #18:** the adapter now publishes the post-field-fill baseline immediately and refreshes the Recovery store after confirmed Writer saves; periodic dirty-state snapshots remain. Unit and real-UNO integration assertions were added.
- **Open:** prove automatic snapshot capture during real Writer/Almas editing and end-user restore from installed window. CI/UNO fixtures do not prove crash recovery or the installed GTK picker on the target VM.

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

- **Bridge heartbeat:** user reports `/?heartbeat` returned HTTP `200` with `TickTack`. Together with `enabled`/`active` and `/healthz` HTTP `200` (`{"status":"ok"}`), both bridge probes pass in the current session. Clean reboot/login readiness and a successful real Almas request remain open; U-01 stays open.

- **Bridge HTTP health:** user reports `/healthz` returned HTTP `200` with `{"status":"ok"}`. Together with `enabled` and `active`, this verifies service health in the current session only. Heartbeat, real Almas request and clean reboot/login readiness remain open; U-01 stays open.

- **Bridge service:** user reports `systemctl --user is-active emwat-linux-bridge.service` returned `active` and `systemctl --user is-enabled emwat-linux-bridge.service` returned `enabled`. This confirms the unit is enabled and active at check time. HTTP health/heartbeat, clean reboot/login readiness and successful Almas request remain unverified; U-01 stays open.


- **Letter workflow:** user reports opening a letter, saving it and closing LibreOffice are OK. Count this as one successful real-workflow smoke test only; do not close U-07 until repeated sessions and Save/Don't Save/Cancel plus Almas return/reopen persistence are verified.

- **Management window:** user reports “پنجره مدیریت ok”. This confirms the window itself is visible/working in the user's test. It does not by itself confirm service-state accuracy, Start/Stop controls, post-reboot auto-start, or Almas/Writer integration. U-02 is therefore partially verified, not fully closed.
- No merge or release approval follows from this single observation.

## Current user-reported issue register

| ID | Issue | Current status | Acceptance evidence required |
|---|---|---|---|
| U-01 | Bridge not ready after install/reboot until manual restart | **Partially user-verified (2026-12-15):** unit reports `enabled` and `active`; `/healthz` returns HTTP `200` with `{"status":"ok"}`; `/?heartbeat` returns HTTP `200` with `TickTack` in the current session. Clean reboot/login readiness and a successful real Almas request remain open. PR #16 and #22 CI evidence is supporting automation only. | Clean boot/login, no manual command, health + heartbeat + successful real Almas request |
| U-02 | EMWAT management window absent after install | **Partially user-verified (2026-12-15):** user reports management window is OK; count only window launch/visibility as passed. Accurate live service status, Start/Stop behavior and close-with-service-running remain open. | Verify displayed status against systemd; test Start/Stop and confirm closing the window leaves the service running |
| U-03 | Recovery of latest edited letters from management UI | PR #18 adds immediate baseline and confirmed-save capture; PR #18 head `86ca87b` passed all four CI workflows (UNO integration, Python transport, Debian package, Ubuntu 26.04 offline installer). Installed UI and failure/restore acceptance remain open | Snapshot during edit/failure, visible list, restore, original preserved |
| U-04 | Word/Writer post-save date and upper-left number layout/order | Open | Real Almas before/after render and saved/reopened DOCX comparison |
| U-05 | Unexpected line break/spacing after date and number | Open | Anchor/paragraph/run evidence across write, save/export and Almas reopen |
| U-06 | Role changes not reflected after save/subsequent selection | Partial automated evidence: PR #15 UNO fixture passes a second changed WordConfig after save/reopen for mapped recipient/CC/date/registration/producer/letterId fields; PR #20 adds controlled capture of real Almas requests; live-session role events remain open | Paired Almas requests; determine second request vs live-session event and verify sender/actioner/signer mappings |
| U-07 | LibreOffice does not always close/exit correctly | **Partially user-verified (2026-12-15):** user reports letter open, save and LibreOffice close are OK in the tested workflow. PR #21 also has CI process-exit assertions. Repeated-session stability, Save/Don't Save/Cancel paths and role-refresh-triggered close remain open. | Repeat real Almas sessions; test Save, Don't Save and Cancel; verify final returned document and process exit |
| U-08 | Recipient wrapping/layout varies between letters | Open pending reproducible case | Same sanitized DOCX and before/after render |
| U-09 | Signature/image display | Open pending exact payload/target proof | Non-empty sanitized payload, signer mapping, staging, render, save/reopen |
| U-10 | Bottom-left `LetterRegistrationNo` | Appears correct per latest user clarification; regression check only | Verify after final save, close and reopen |
| U-11 | Read-only/password behavior | Required invariant; acceptance open | Read-only opens without password; edit prompts; remains protected; user-created letter editable |
| U-12 | Installer shell parse error and possible missing UI/startup impact | PR #19 extracted nested setup into a standalone shell helper; PR #22 passed all four CI workflows on `0df252c`. Exact historical `Local: 13` root cause and clean-VM reproduction remain unverified | Reproduce exact installer script and shell line on clean target |

## Release and package gate

The user explicitly requires that no new Linux package be provided until at least 50% of the user-listed issues are fixed and verified by actual tests. Count only issues with meaningful acceptance evidence; docs, static analysis and CI-only results do not count as live issue fixes. Keep artifacts labelled candidate/test-only. Do not merge the stacked PR chain or declare production readiness as a shortcut.

## Branch and PR caution

At this documentation update, PR #15 is Draft/open and stacked on PR #14; PR #14 is Draft/open. Keep dependency ancestry intact. This documentation update does not merge either PR, alter runtime code, or validate the current target machine.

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

Static analysis has confirmed the native `signData` split/decode rules and the 1,024-byte minimum image-segment threshold. The Linux code can bind `paramId` references and decode segments explicitly, inventory signer slots 0..19, and inspect conservative Writer graphic candidates. However, the normal request path does **not yet** invoke the signData decoder and image insertion automatically; the target map is still explicit/evidence-backed. The separate `letterImages` parameter has a confirmed JSON-array/list staging route through `LoadDocument` → `SeparteImages` → `CreateImageFile` → `PrintWordDoc`; the staging path uses `&`, `.jpg`, and TIFF output. The exact JSON item schema, nested delimiter semantics, byte encoding, temporary-file ownership, and final attachment/anchor operation remain unresolved. It is not safe to treat it as a base64 blob or apply the `signData` decoder.

Therefore signature image parity remains open. Do not claim that a complete letter's signature is supported merely because a synthetic fixture or static trace passes. Issue #31 tracks local-only capture of both distinct letters, metadata-only comparison, verified anchor mapping, per-request image insertion, and signed/unsigned cross-session isolation tests. Capture stays opt-in and raw payloads must never be committed or sent to CI.


### Signature and letter-field evidence
- `open-20261210T114934-f10c07954644.json` reports sender-signature and sign-image field pairs as image fields with Base64 encoding, but the signature payload metadata reports `payload_length_bytes=0` and `payload_present=false`. Field markers alone do not prove an actual signature image was supplied.
- `open-20261201T140549-21efc58fc77f.json` reports no `letterImages` parameter, an 8-character `letterId` target value, and empty `LetterRegistrationNo` and `LetterRegistrationDate` targets.
- These two diagnostics omit actual WordConfig values and image bytes. They are useful structural evidence but do not yet establish a definitive full-letter/half-letter visual comparison or exact signature payload mapping. Keep signature rendering open until a capture proves non-empty payload bytes and the corresponding Writer target.
- Keep the user's field distinction: `letterId` is the upper-left final letter number; `LetterRegistrationNo` is the separate bottom-left field and currently appears correct, so it remains a regression check only.
