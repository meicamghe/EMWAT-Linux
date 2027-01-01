> **Status note — 2026-12-28:** This audit is a dated historical snapshot. For live branch/PR/CI/acceptance state, use [CURRENT-STATUS-2026-12-28.md](CURRENT-STATUS-2026-12-28.md). Do not reuse the 2026-12-15 branch counts, PR counts or workflow claims as current.

---

# EMWAT Linux — repository-wide audit

**Audit date:** 2026-12-15  
**Audited repository:** `meicamghe/EMWAT-Linux`  
**Default branch:** `main`  
**Integration reference:** `integration/reconcile-main-20261215` / Draft PR #47, based on current `main`; core stack through PR #36 plus selected follow-up branches reconciled.  
**Result:** engineering candidate; not approved for release.

This audit checks repository structure, branch/PR integration, issues, code paths, tests/CI, packaging, operational behavior, documentation, privacy and release readiness. It records source-level findings separately from user-observed acceptance. It does not merge PRs, delete branches/assets or claim target-machine verification.

## 1. Executive findings

| Severity | Finding | Status / tracking |
|---|---|---|
| Critical | Read-only/protected Almas metadata is parsed but ignored by the Writer open/update path; every document is opened with `ReadOnly=False` and fields may be written during open | **Release blocker — Issue #37** |
| Critical | Development is not integrated into `main`; the root PR is dirty and the current stack is thousands of commits ahead | Candidate integration branch `integration/reconcile-main-20261215` / Draft PR #47 created; combined-head CI and target acceptance pending — Issue #43 |
| Critical | Default `main` still contains the legacy service installer/unit with `TimeoutStopSec=10`, while the active package branch uses the packaged `packaging/` installer/unit | Reconciled in candidate PR #47 using the current package tree; verify only one installed service path in CI/Ubuntu acceptance — Issue #43 |
| High | The service process waited only for SIGTERM/SIGINT and did not observe a post-start bridge-thread failure | Corrected in candidate **PR #34**; 3/3 core CI workflows passed, VM validation pending |
| High | GTK systemd stop/restart commands timed out after 15 seconds while the service intentionally waits for open Writer documents | Corrected in candidate **PR #36**; 3/3 core CI workflows passed, VM validation pending |
| High | GTK status polling called synchronous systemd/HTTP health queries on the main context and could freeze the management window | Candidate correction **PR #40**; latest head CI still being verified, VM validation pending |
| High | Per-letter cleanup signaled only the Popen/oosplash PID and could leave a soffice.bin descendant after its launcher exited | Candidate correction **PR #42**; CI queued, VM validation pending |
| High | Post-reboot HTTP health does not prove UNO/Writer readiness; one real reboot incident needed a manual service restart | **Issue #24**, PRs #27/#29/#34 are partial hardening |
| High | Per-letter temporary LibreOffice profiles cause repeated first-run interface selection and do not preserve normal desktop preferences | **Issue #23**, architecture documented; implementation not done |
| High | Signature image data is not automatically decoded/staged/mapped in the normal Linux open path; `letterImages` grammar and Writer anchors remain incomplete | **Issue #31**, metadata-only tool in PR #32 |
| High | Current public repository includes large proprietary/extracted analysis materials despite project instructions against committing extracted proprietary assets | Provenance/visibility review required; no deletion made |
| Medium | 89 workflows, 204 docs and 4,154 Actions artifacts create substantial maintenance/CI noise | Candidate fix PR #46 / Issue #45 narrows deep-analysis triggers and sets 30-day retention; CI pending |
| Medium | Printer/scanner UI launches external system tools; native SANE backend is not wired into the production Almas method registry or an integrated scan workflow | Partial scope only; physical hardware acceptance open |
| Medium | Default Recovery storage is owner-only but plaintext; AES-GCM/Secret Service is optional and not enabled in the default deployment | Security/product decision required |
| Medium | No repository `LICENSE` or `SECURITY.md` is present; public repo tracks large proprietary analysis assets | Review provenance, license and security policy — Issue #44 |
| Medium | Several operational and status documents were stale or contradictory | Corrected in this documentation branch; review remaining historical notes |

## 2. GitHub repository and integration audit

### 2.1 Default branch versus development branch

The GitHub API reported these tree sizes at audit time. The latest commit on `main` was dated 2026-12-13; newer pushes were to development branches:

| Metric | `main` | Active development reference |
|---|---:|---:|
| Total tracked files | 224 | 526 |
| Python source files | 22 | 52 |
| Python test files | 21 | 57 |
| Markdown docs | 49 | 204 |
| GitHub Actions workflows | 39 | 89 |

A normal clone of `main` therefore does not contain much of the current application, packaging, test and documentation work. Draft PR #47 is the candidate that reconciles that tree onto current `main`; it has not been merged.

### 2.2 Branches and pull requests

### 2.3 Clean integration candidate — PR #47

The branch `integration/reconcile-main-20261215` was created directly from current `main` commit `81414472e7b1a4e401e59d301d4b7c3d76841bdc`. The core development tree through PR #36 was reconciled against the common ancestor, preserving current-main-only paths and taking the newer development versions of the overlapping status documents. Parallel follow-ups #27/#28/#29/#30/#38/#40/#42/#46 and the legacy root-probe compatibility change #10 were then layered by changed-file scope. PR #29's lifecycle instrumentation was manually combined with PR #42's overlapping LibreOffice adapter/process-group cleanup and tests.

The integration candidate is currently Draft and GitHub reports it mergeable. Its combined-head workflows were queued at the last check; they have not yet passed. The candidate must be reviewed for conflict-sensitive behavior and run through full Ubuntu 26.04/Almas acceptance. Old PRs and branches remain open as rollback/reference material. Do not merge or delete them until the candidate is verified.


- Initial inventory: 74 branches and 23 open PRs, all Draft.
- During the audit, six follow-up PRs were opened to track concrete findings (#34, #36, #38, #40, #42, #46).
- At the pre-integration snapshot there were 79 branches and 28 open Draft PRs. Integration PR #47 was then opened; at the current check there are 30 open PRs. Old branches are intentionally retained until PR #47 passes validation and is merged.
- Only PR #7 is merged. PRs #1, #4, #5 and #25 are closed without merge; PR #25 was superseded by PR #26.
- The branch API reports no protected branch refs. Add protection/required checks to the eventual clean integration branch and `main` after the integration strategy is approved.
- Root PR #2 (`feature/recovery-retention-policy`) is 1,517 commits ahead and 21 behind `main`, changes 262 files, and GitHub reports `mergeable=false` / `mergeable_state=dirty`.
- The current PR #26 chain compares as 2,866 commits ahead and 21 behind `main`.
- The 21 main-only commits add/modify `service/emwat-linux-bridge.service`, `service/install-user-service.sh`, `service/emwat-linux-session-start.sh`, README/status docs and the sanitized `full.json`/`half.json` metadata reports. These changes must be reviewed, not discarded.
- Main's service unit uses `TimeoutStopSec=10` and the old `service/` venv installer. The active development branch uses `packaging/systemd/emwat-linux-bridge.service` with `TimeoutStopSec=infinity`, explicit `KillMode=control-group`, and the packaged Debian/offline installer path. A clean integration must select one authoritative unit/installer and ensure it is the one covered by CI.
- Main's README still says no `EditWordDocument` handler is registered, while the active development branch has a native EditWordDocument handler and Writer/UNO path. Cloning `main` is therefore not equivalent to testing the active candidate.
- Main's README says Wine is not part of the final solution, but its `AGENTS.md` still calls Wine 11 the current target. The audit branch corrects AGENTS; until the stack is integrated, this instruction mismatch remains on default `main`.
- PRs #26–#32 are stacked on earlier branches; PRs #34, #36, #40 and #42 continue the stack.
- Integration is tracked in Issue #43.

**Decision:** do not merge the current stack directly into `main`. Create a clean integration branch from current `main`, cherry-pick or port only the required feature commits in dependency order, then run the full package/test matrix on that integration head. Preserve original branches until the integration result is reviewed.

### 2.3 Independent legacy codec research — Issue #3

Issue #3 tracks static reverse engineering of the Windows ImageGear LZW export and a possible native Linux codec. It is not automatically a product release blocker: first determine whether the confirmed Linux TIFF/image workflow actually requires this decoder. The issue description was updated during this audit to state explicitly that Wine is not part of the final product; any existing Wine 11 prefix is only a legacy comparison resource. No proprietary DLL or raw extracted asset should be added to Git. The issue also records that existing tracked analysis assets need separate provenance/permission review.

### 2.4 Historical CI failures

Older PR #20/#21 native-regression runs failed because a test expected the old diagnostics-install path. The diagnostics installer had been extracted into a session helper. The shared later base updates the test contract; current PR #26 and subsequent core workflows pass. Treat the old failures as historical, not current-head failures, but retain them in the regression history.

## 3. Code and runtime audit

### 3.1 Service process supervision — Issue #33 / PR #34

**Confirmed defect:** `service.py::run_service()` started the supervisor and then waited indefinitely for SIGTERM/SIGINT. `BridgeRuntime` can transition to FAILED when the serving thread exits, and `BridgeSupervisor.state` can observe it, but the service main thread did not read that state. systemd could therefore keep seeing a live main process and never apply `Restart=on-failure` to a dead HTTP server.

**Candidate correction:** PR #34 polls the supervisor state, attempts orderly cleanup and exits non-zero after runtime failure. It retains graceful signal shutdown and active-document drain. CI and a controlled Ubuntu systemd fault-injection test remain required.

### 3.2 Graceful drain and GTK timeout — Issue #35 / PR #36

The production runtime uses `request_drain_timeout_seconds=None` and the systemd unit uses `TimeoutStopSec=infinity` so an open Writer document is not force-killed during orderly shutdown.

**Confirmed mismatch:** `SystemdUserServiceController` used a 15-second `subprocess.run` timeout for synchronous `systemctl stop` and unhealthy-service `restart`. Those jobs can legitimately wait longer than 15 seconds while an accepted Writer request is open. The GTK controller could report TimeoutExpired while systemd was still processing the stop job.

**Candidate correction:** PR #36 removes the client timeout for stop/restart while keeping ordinary start bounded. Verify on the target VM with a real open letter and confirm the GTK window remains responsive.



### 3.3 GTK status polling — Issue #39 / PR #40

**Confirmed UI responsiveness defect:** the installed GTK controller's `state` property synchronously calls `systemctl --user show` and may call the loopback health endpoint. The GTK main context previously read it while building the initial window and during periodic status refresh, allowing up to approximately 5.5 seconds of UI blocking when the systemd manager or HTTP endpoint was slow.

**Candidate correction:** PR #40 moves status reads to one background worker at a time and applies snapshots through `GLib.idle_add`. Initial rendering shows a checking state and keeps buttons disabled until the first snapshot. A blocking-controller GTK test verifies that the main context continues processing callbacks and overlapping polls are prevented. The first two GTK runs exposed test/ordering defects; the latest head `60617652238db2455f654cbe6d571539e821cb48` passed all four core workflows and GTK activation, with 10/11 total checks green and one deep-analysis lane still running. The Python suite passed 441 tests (5 skipped). Target Ubuntu acceptance remains required.

### 3.4 Reboot readiness — Issue #24

The user's evidence distinguishes three states:
1. systemd unit active/enabled;
2. HTTP health/heartbeat responding;
3. Almas request successfully opening the intended Writer document.

The first two passed in one post-reboot session; the third did not reliably pass until a manual bridge restart. HTTP health is transport readiness only. PR #27 checks whether the running service process inherited the current graphical session environment. PR #29 adds metadata-only office lifecycle events. PR #34 covers a serving-thread failure that previously could leave the process alive. None proves the exact incident root cause yet.

Acceptance requires two full reboot/login cycles, first real Almas request without manual intervention, repeated letters, no orphaned office processes and no damage to normal desktop LibreOffice.

### 3.5 LibreOffice profile lifecycle — Issue #23

The current adapter creates a new `/tmp/emwat-lo-*/profile` and a new LibreOffice process for each letter. This is the confirmed cause of repeated first-run interface/menu-mode prompts and loss of normal desktop profile preferences between EMWAT launches.

A naive change to use the user's primary profile in each concurrent per-letter process risks profile locking, forwarding to a desktop process without the expected UNO listener, or profile corruption. PR #28 documents a candidate persistent office-session architecture with a separate process-ownership boundary. No runtime implementation exists yet.

Acceptance requires real primary-profile reuse, normal LibreOffice coexistence in both startup orders, repeated/multiple documents, bridge restart, saved preferences and no profile lock/corruption.

### 3.6 Read-only/protected letters — Issue #37

**Confirmed gap:**
- `word_config.py` parses root `status`, `<permission>` attributes and `<setting>` entries.
- `LibreOfficeAdapter.open_document()` opens all documents with `ReadOnly=False`.
- It calls `apply_exact_word_config_fields()` during open.
- `word_config_apply.py` does not inspect `config.permissions`, `config.settings` or root status before mutating Writer custom properties/field results.
- The repository contains an observed editable sample (`status="edit"`, `allowSave="true"`), but not a verified paired read-only request proving the exact values for `view`, `readonly` and `protected`.

This does not prove that the Windows password/protection feature is bypassed in every document, but it proves that the Linux application does not currently enforce the required classification before its open-time writes. It is a release blocker.

Required next step: capture metadata for one read-only letter and one user-created editable letter locally, identify the exact native metadata/permission semantics, then implement a fail-safe classification. Do not infer read-only solely from `allowSave`; that flag may not represent view/edit protection. Never prompt for a password merely to view and never write to a read-only document.

### 3.7 Word fields and letter identity

The field distinction is retained:
- `letterId`: upper-left final letter number, shown after final signing/registration.
- `LetterRegistrationNo`: separate bottom-left identifier.

The production apply path is conservative: it updates exact/unique DocInfo custom-property candidates and refreshes corresponding Writer fields. It does not infer arbitrary text-range targets or invent a missing Writer field. The lower-level Writer range-write primitive is not yet connected to a fixture-backed Almas field registry. Native date transformation is deliberately disabled (`native_gate=False`), so the supplied date string is passed through unchanged rather than applying the old Windows separator reversal. This avoids corrupting dates but does not prove that the correct visible Writer field is populated.

The bottom-left `LetterRegistrationNo` was reported correct and must remain a regression check. The upper-left `letterId` remains unverified/partially missing in the user's sample; its exact Writer target and post-final-signing visibility require a real paired sample and save/reopen acceptance. Full date, letter-number, role-refresh and layout parity remain open.

### 3.8 Signature and image path — Issue #31 / PR #32

Confirmed:
- `signData` and `letterImages` are separate parameters.
- Static analysis documents signData separator/encoding rules and a native 1,024-byte segment threshold.
- `letterImages` follows a JSON-array/list staging path through legacy image/TIFF helpers; its exact item schema and ownership remain unresolved.
- The normal Linux open path does not yet invoke the external signData decode/image insertion pipeline automatically.
- Writer graphic update APIs require explicit evidence-backed target maps; no generic `Image1` target is proven.

PR #32 adds a local metadata-only comparison command. It does not capture real samples on behalf of the user and does not implement image rendering. The two letters are different documents: do not copy signatures or `letterId` values between them. The real two-letter captures must remain local; share only the sanitized metadata report.

### 3.9 Cancel/discard response contract

The exact Windows/Almas response for an explicit operation-level discard is not yet recovered. The default deployment uses a documented local fail-closed 409 text response, not claimed as Windows parity. A close-prompt Cancel is a vetoed close attempt that leaves Writer open and the request pending; it is not the same as an explicit discard. Live Almas response acceptance remains open.



### 3.11 Per-letter LibreOffice process-group cleanup — Issue #41 / PR #42

**Confirmed gap:** the adapter starts LibreOffice with `start_new_session=True`, but its prior `_stop_process()` terminated only the Popen PID and returned immediately if that parent had exited. The private process group could still contain a `soffice.bin` descendant. Systemd `KillMode=control-group` protects whole-unit shutdown, not per-letter close while the bridge remains active.

**Candidate correction:** PR #42 sends SIGTERM to the dedicated EMWAT-owned process group, waits for the grace period, escalates to SIGKILL only for that same group, and does not early-return merely because the launcher exited. A Linux parent-exits/child-survives regression test was added. Latest head `7c46c477b760742118a966ad937829e2d540050d` passed all four core workflows (Python 443 tests, 5 skipped; UNO roundtrip; Debian package; offline bundle). Seven of eleven total checks passed, with four deep-analysis lanes still running. Verify repeated real open/close cycles on Ubuntu and prove the user's normal desktop LibreOffice is untouched.

### 3.10 Recovery and data protection

The default Recovery store uses owner-only local files and atomic snapshots, but the default deployment does not enable AES-GCM encryption. Encryption requires explicit Secret Service key setup and is not the production default. The release/security decision must explicitly accept or change this behavior.

Opt-in raw payload capture is disabled by default, owner-only, size-bounded and limited to the newest ten capture folders. It stores raw document/request/signature material in plaintext locally while enabled. Do not enable it on production customer letters without explicit user consent; never commit raw captures or upload them to CI.

## 4. Printer and scanner scope

- The GTK printer button launches `system-config-printer`; the scanner button launches `simple-scan`.
- The application package depends on CUPS/IPP and SANE tools/libraries.
- A native SANE backend exists and has fake-backend tests for page/frame handling and bounded simplex ADF behavior.
- The default production deployment registers the EditWordDocument handler; the SANE backend/parser are not yet wired as a production Almas scan method or integrated EMWAT scan UI.
- Duplex ADF is explicitly rejected; physical scanner and printer models have not been accepted.

This is partial Linux device tooling, not full GAM/GEAR/ImageEn parity. Keep the scope statement accurate and do not prioritize this ahead of Word/Writer, read-only safety, profile reuse and boot readiness.

## 5. Packaging and CI audit

- PR #26 and PR #32 offline bundle workflows pass clean-container installation with networking disabled.
- The candidate package excludes LibreOffice and bundled fonts as required.
- The previously inspected PR #26 candidate contained 213 DEB packages and 221 checksum entries; PR #32 produced a later 126 MB artifact. These are CI artifacts, not published releases.
- Python bridge jobs skip GTK/PyGObject and LibreOffice integration tests when those dependencies are absent; separate GTK and UNO workflows cover those layers. The skip counts must remain visible when reporting the Python suite.
- A green container install does not validate real desktop-session DBus activation, actual Almas discovery, Writer GUI interactions, protected letters or physical hardware.

## 6. Workflow and artifact maintenance

At the first audit snapshot the repository reported 9,924 workflow runs and 4,117 Actions artifacts; the latest snapshot after follow-up PRs reported 9,988 runs and 4,154 artifacts. The two parallel reverse-engineering workflows had broad `push.paths` filters that included `python/**` and `native/**`, so ordinary application changes triggered static binary-analysis lanes and uploaded more artifacts. Their concurrency group includes the commit SHA and intentionally does not cancel previous runs.

Issue #45 / Draft PR #46 is the candidate correction:
1. Restrict static reverse-engineering triggers to `analysis-input/**`, the exact scripts used by the workflows, and their workflow definitions.
2. Keep application CI on PR/push paths that affect the product.
3. Set explicit 30-day retention on the deep-analysis artifacts; existing artifacts are not deleted.
4. Keep manual `workflow_dispatch` available for intentional deep-analysis reruns.
5. Periodically review artifact storage and remove only expired/redundant artifacts under a documented policy.

PR #46's Python trigger/retention contract test and the two push-triggered analysis runs are still being validated on its exact head.

## 7. Documentation, licensing and repository hygiene

- Root `AGENTS.md` incorrectly described the project as primarily Wine-based and selected Wine 11 as the target. This directly contradicted the native Linux product scope. It is corrected in this audit documentation branch.
- README, the acceptance register, the GTK supervisor document, systemd operations and release matrix contained stale dates/branches or contradictory status statements. This branch refreshes the current status and keeps historical checkpoints labeled.
- The repository has no `LICENSE` and no `SECURITY.md`; repository metadata also reports no license. Decide whether this is a public open-source project or a private engineering workspace before inviting external use.
- The repository tracks `EMWAT_Extracted.zip` (~24 MB), `analysis-input/EmwatMethods.bpl1` (~11 MB), and large string reports. Some may be user-supplied/proprietary analysis materials. Their provenance and permission to remain in a public repository must be confirmed. No assets were deleted in this audit.
- This is tracked in Issue #44. The user's prior export rule explicitly excludes the supplied `EMWAT_Extracted.zip` from documentation ZIPs. No dedicated documentation-ZIP export script was found in the active tree, so the exclusion is not currently enforced by an automated repository script; add it to any future export workflow.
- The sanitized `full.json` and `half.json` metadata reports declare that document text, request payloads, image bytes, signature values and property values are not included. They contain field IDs and structural metadata, not raw letter payloads.
- README relative links were checked against the active tree; the 53 local links resolved. This does not constitute a complete link audit across all 204 docs.
- The active branch contains 204 Markdown documents. Several are long chronological logs; a concise canonical status and acceptance register should remain authoritative, with historical traces retained as supporting evidence rather than duplicated status summaries.

## 8. Recommended execution order

1. **Integrate safely (Issue #43):** create a clean integration branch from current `main`; compare all selected PR diffs, preserve the 21 main-only commits, remove duplicated changes, reconcile the `service/` versus `packaging/` installer migration, then run CI on the integrated result.
2. **Finish PR #34/#36/#40/#42:** verify latest-head CI and run controlled Ubuntu tests for runtime failure/restart, stop while a real Writer letter is open, delayed status queries without UI freezing, and per-letter process-group cleanup.
3. **Close the read-only safety gap:** capture one read-only and one user-created editable letter; map native `view/readonly/protected` behavior; prevent all open-time mutation on protected documents.
4. **Fix profile architecture:** implement a persistent, safely owned UNO office session using the real primary LibreOffice profile.
5. **Complete the actual letter path:** use two separate local captures; prove `letterId`, `LetterRegistrationNo`, dates, signData segments, letterImages item grammar and evidence-backed Writer image anchors.
6. **Validate Almas end-to-end:** first request after two clean reboots, repeated sessions, Save/Don't Save/Cancel, Almas return persistence and Recovery restore.
7. **Decide security posture:** plaintext Recovery default versus Secret Service encryption; capture opt-in warning/retention; repository public/private and license/security files.
8. **Reduce CI noise:** narrow reverse-engineering workflow triggers and define artifact retention.
9. **Confirm device scope:** decide whether launching system-config-printer/simple-scan is sufficient or whether integrated scanner/print handlers are required; test physical devices.
10. **Release only after the user's actual-test gate is met.**

## 9. User issue gate calculation

The user acceptance register contains 13 items (U-01 through U-13). At this audit checkpoint:
- **0 items are fully closed with complete target-system acceptance.**
- U-02 (management window visible) and U-07 (one real letter open/save/close) are partially user-verified only.
- U-03, U-06 and U-12 have useful automated/CI evidence but still lack complete installed-target acceptance.
- U-10 (`LetterRegistrationNo`) appears correct per user clarification and remains a regression check; final save/reopen acceptance is still required.
- The remaining items are open, including post-boot readiness, date/upper-left letter number, layout, roles, signature images, read-only/password behavior and process cleanup.

The release gate requires at least half of the user-listed items to be fixed **and verified by actual tests**. Seven of thirteen is the minimum whole-number threshold; the current evidence does not meet it. Do not treat PR CI, static reverse engineering or partial smoke tests as closed user issues.

## 10. Changes made during this audit

This audit documentation branch:
- corrects `AGENTS.md` to the native Linux / no-Wine final-product scope;
- updates README current status and release blockers;
- corrects GTK control documentation to distinguish the in-process BridgeSupervisor from the installed systemd controller;
- consolidates contradictory 2026-12-15 user acceptance statements;
- marks PROJECT-STATUS and SESSION-HANDOFF as historical logs with current-status pointers;
- updates systemd boot-readiness guidance;
- adds the current CI/integration/release checkpoint to the release matrix;
- tracks concrete code defects separately in Issues #33, #35, #37, #39, #41 and #43 and candidate fixes in PRs #34, #36, #40 and #42.

No PR was merged, no branch or binary was deleted, no production release was created, and no claim of target-machine acceptance was added.

## 2026-12-15 — integration-head CI and PR #48 refresh

This addendum supersedes the earlier CI-pending statements above.

- PR #48, **Correlate LibreOffice lifecycle traces with owned process groups**, was merged into `integration/reconcile-main-20261215` at merge commit `4078dfdc0da4203bb1c4c4146fd433da8a7a7815` (2026-12-15 11:52:31 UTC). It adds optional PID/process-group metadata to private lifecycle traces, records cleanup failure, preserves the temporary profile when teardown fails, and adds regression tests.
- The PR #48 head CI completed successfully: Ubuntu 26.04 offline installer, Python bridge transport, LibreOffice UNO integration, and Linux Debian package lifecycle (4/4).
- The updated integration head `4078dfdc0da4203bb1c4c4146fd433da8a7a7815` then completed all seven PR #47 combined-head workflows successfully: Ubuntu preview installer checks, Python bridge transport, LibreOffice UNO integration, Native image core, GTK desktop smoke test, Linux application Debian package, and Ubuntu 26.04 offline installer (7/7). This is CI evidence for that exact head, not target-machine acceptance.
- PR #47 remains **open and Draft**, targeting `main`; GitHub reports it mergeable. It currently changes 416 files (+52,516 / -1,237). The default branch remains unchanged at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`. Do not describe the project as merged to `main`.
- Release approval remains blocked by target acceptance and unresolved product semantics: primary-profile LibreOffice reuse/coexistence (Issue #23); reliable first Almas request after reboot without a manual service restart (Issue #24); automatic signature/image insertion and evidence-backed Writer target mapping (Issue #31); and correct read-only/protected letter behavior (Issue #37). The field audit also keeps `letterId` distinct from `LetterRegistrationNo`; date transformation must not be enabled globally without proof of the native gate and a real fixture.
- Recovery baseline/save-capture has unit and UNO CI coverage, but installed GTK Recovery discovery/restore after an interrupted real Almas session remains a target acceptance gate. The default store's encryption is not enabled; this remains an explicit security/product decision.
- Therefore the integration candidate is **CI-green, not release-accepted**. Keep PR #47 Draft until the complete diff is reviewed and the outstanding Ubuntu 26.04/Almas acceptance cases are demonstrated. Preserve the existing branches and evidence; no destructive cleanup is implied by this addendum.

## 2026-12-15 — paired full/half diagnostic evidence clarification

The checked-in sanitized `full.json` and `half.json` are two different letters, not two captures of one letter. Their metadata must not be combined or used to fill one another's missing values.

- `full.json`: `LetterRegistrationDate` is present (10 characters) and `LetterRegistrationNo` is present (11 characters). Both IDs appear in `word_config_apply_report.updated_field_ids`. This is evidence that those values reached the existing exact custom-property update path for this letter; it is not a live Almas return/save acceptance.
- `half.json`: `LetterRegistrationDate` and `LetterRegistrationNo` are both absent/empty in the incoming WordConfig (zero characters). Their blank Writer anchors therefore cannot be classified as a rendering failure for this request. `ProduceDate` is present (10 characters), and `letterId` is present (8 characters) and appears in `updated_field_ids`. Keep `letterId` distinct from `LetterRegistrationNo`.
- `half.json` has a `signData` binding but its value length is zero, with zero decoded segments. Its signature-image field bindings are missing and its signer-image slots are empty. No signature image should be expected from that request.
- `full.json` reports `unsupported_image_payload_format` for asset inventory and has no complete signature field pairs in its sanitized metadata. It does not establish a usable non-empty signature payload or a verified Writer image destination.

This evidence narrows the interpretation of the supplied reports: the blank registration date/number in `half.json` are explained by absent source values, while image/signature parity remains unproven for both reports. Do not copy values or images between the two letters. A fresh same-request capture is required if a later real Almas test shows non-empty date/number inputs still missing after Writer application.
