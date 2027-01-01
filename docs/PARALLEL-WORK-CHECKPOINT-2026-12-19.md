> **Historical checkpoint — 2026-12-19:** This work log records the state at its date. The current authoritative branch/PR/CI and open-issue state is in [CURRENT-STATUS-2026-12-28.md](CURRENT-STATUS-2026-12-28.md).

---

# Latest engineering checkpoint — 2026-12-19 (authoritative)

**State: integration candidate; not production-approved.** This section supersedes earlier head and test-status statements below.

- Repository: `meicamghe/EMWAT-Linux`
- Branch: `integration/reconcile-main-20261215`
- Implementation head remains `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`; subsequent commits in this sequence are documentation-only.
- Latest documentation records: three-letter lifecycle comparison and the user-confirmed finalization/signature-mode rule.
- `main` remains `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; unchanged.
- PR #47 remains open and Draft. No release approval.

## Latest Windows Word workflow clarification

- User-confirmed Almas behavior: when a letter is finalized, if its signature mode is image-based, the signature image is inserted and the letter becomes read-only.
- Thus image insertion requires the finalization state and image-signature mode; the presence of `SignOf...` fields alone is not sufficient.
- A finalized read-only letter without an image can be a valid outcome under a non-image signature mode/configuration. It must not automatically be classified as a missing-image defect.
- The third sample remains an unsigned, user-authored draft. The first and second are finalized/read-only outcomes; they differ in image presence and may have different signature modes/configurations.
- Keep finalization, signature mode, image insertion, and read-only/protection state as distinct but related dimensions in code and tests. Do not infer the Almas state from Word `ReadOnly` or `ProtectionType` alone.
- Exact request fields, image source, signer-to-image mapping, and actual EMWAT ingress/egress are still unobserved. The metadata-only comparison is in `docs/WINDOWS-WORD-THREE-LETTER-LIFECYCLE-COMPARISON-2026-12-19.md`.

---
- Repository: `meicamghe/EMWAT-Linux`
- Branch: `integration/reconcile-main-20261215`
- Current implementation head remains `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`; latest documentation-only commit records the three-letter lifecycle comparison.
- `main` remains `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; unchanged.
- PR #47 remains open and Draft. No release approval.
- New metadata-only evidence note: `docs/WINDOWS-WORD-THREE-LETTER-LIFECYCLE-COMPARISON-2026-12-19.md`.

## New Windows Word evidence — three lifecycle states

- The third captured letter was authored by the user and was **not finally signed** at capture time. It is a draft, not a finalized letter missing signature images.
- The three samples now classify separately: (A) finalized/read-only without signature images; (B) finalized/read-only with two inline signature images; (C) user-authored unsigned draft, with no registration number/date and no inline signature images.
- The presence of four `SignOf...` body fields is not sufficient to predict signature images: both B and C have those fields, but only B has images.
- Sample C has a footer letter identifier despite blank registration number/date. Keep letter identity separate from final registration metadata.
- Word `ReadOnly=False` and raw `ProtectionType` values do not independently establish Almas edit permissions or lifecycle state.
- The comparison is metadata-only; it does not contain document text, signature bytes, personal names, registration values, or document identifiers.
- The reports capture resulting Word state, not actual Almas-to-EMWAT ingress or EMWAT-to-Almas egress. Exact signing trigger and same-document image source/mapping remain unproven.
- Implementation/test matrix must keep three states distinct: unsigned draft; finalized read-only without signature images; finalized signed read-only with signature images. Do not insert images based solely on `SignOf...` fields or borrow registration/image state across documents.

## New evidence follow-up

1. Compare the same draft before and after its actual final-signing action to isolate the transition.
2. Correlate native image source, metadata, Word field/anchor and final Word graphic within the same signed document.
3. Instrument actual EMWAT request-handler ingress and response serialization; Word COM snapshots alone cannot reveal the round trip.

---
- Repository: `meicamghe/EMWAT-Linux`
- Branch: `integration/reconcile-main-20261215`
- Current code head before this documentation update: `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`
- `main` remains `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; unchanged.
- PR #47 remains open and Draft. No release approval.
- The previous recovery cleanup regression was corrected in `cd08a89553a3e2734147efd234bb01c725cbdf12`: a successful final export marks the recovery snapshot obsolete; failed/ambiguous close or export keeps recovery data. On that exact commit, all eight workflows completed successfully, including LibreOffice UNO integration and Ubuntu 26.04 offline installer.
- Subsequent protection hardening is newer than that 8/8 CI head and is awaiting its own exact-head workflow results. Do not transfer the earlier green status to the newer commits.

## New protection hardening

- `inspect_writer_protection` now considers protection state known only when all three independent Writer surfaces were successfully inspected: legacy `ProtectForm`, `InteropGrabBag`, and protected text sections.
- Added `protection_allows_automatic_writes`: only a positively inspected, unprotected document permits automatic WordConfig mutation.
- An unavailable or partially failing probe now fails closed. The adapter preserves original incoming Word bytes, skips automatic field writes, and does not start periodic Writer snapshots before a real user modification.
- Added regression coverage for completely unknown and partially unavailable protection inspection, plus positive unprotected and protected cases.
- Latest implementation commits include `ecc1f9e`, `0c53f8c`, `d03140b`, `46b808a`, `dd227fe`, `83e29c6`, `d53eee4`, `f13efaf`. The branch history is authoritative; short hashes here are for navigation only.

## Recovery cleanup regression correction

- The cross-process active-session override remains forbidden.
- Normal close releases the recovery lease only after document closure and office lease release.
- Partial-open failure releases the lease only after safe document/process cleanup; a valid recovery snapshot is retained.
- A successfully exported final document sets an explicit success flag. Only that confirmed path may remove the now-obsolete recovery snapshot. Failed or ambiguous paths retain it.
- Exact-head CI for `cd08a89553a3e2734147efd234bb01c725cbdf12`: all eight workflows succeeded, including real UNO roundtrip, offline installer, native image sanitizer, Debian package lifecycle, GTK, Python transport, preview checks and tree integrity.

## Next automated gates

1. Wait for and inspect every workflow on exact current code head `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`; do not claim pass until complete.
2. Continue static review of primary-profile ownership, recovery retention/discard races, and the same-document Word field/image evidence boundary.
3. Keep PR #47 Draft and `main` unchanged until full provenance review and the four target acceptance tracks are complete.


---

# EMWAT-Linux parallel work checkpoint — 2026-12-19

This checkpoint records the verified repository state after PR #78 was merged and the full integration-head CI was re-audited. It is an integration-only engineering checkpoint, not a production release approval.

## Repository state

- Repository: `meicamghe/EMWAT-Linux`
- Integration branch: `integration/reconcile-main-20261215`
- Latest code integration commit: `cd5cb24a2e4235a43fff912c276c283be0a5e543`
- Latest documentation-only branch commit: `a672cd034703a47a655cea118cbbb7742c5ea01c`
- Central integration PR #47 remains Draft and open.
- `main` remains at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; it has not been changed by this work.
- No installer is approved for production publication.

## Verified merges and CI

- PR #48 — LibreOffice lifecycle PID/process-group correlation and cleanup-failure evidence: merged.
- PR #69 — protected Word import handling and preservation of original bytes before user modification: merged after its five exact-head workflows passed.
- PR #75 — Library evidence reconciliation for Word fields and signature-image mapping: merged.
- PR #76 — cross-process active Recovery Session leases, store-level discard protection, GTK active-state handling and retention exclusion: merged after all five combined-head workflows passed. Its offline installer workflow installed in a clean container with networking disabled and verified supported UNO binding metadata. Earlier candidate artifact: `emwat-linux-offline-ubuntu-26.04-amd64`, artifact ID `17270480944`, 126,155,548 bytes.
- PR #78 — case-insensitive Writer DocInfo twin-marker presence inventory: merged as `cd5cb24a2e4235a43fff912c276c283be0a5e543`. Its own exact head `eee6a790bf2a689d5a2cb52cd32e1b535d61b2ff` passed Python bridge transport, Debian application package lifecycle, and Ubuntu 26.04 offline installer workflows.

### Full integration-head verification (new re-audit)

The exact integration code commit `cd5cb24a2e4235a43fff912c276c283be0a5e543` completed all **eight** workflows successfully on 2026-12-18:

| Workflow | Run ID | Result |
|---|---:|---|
| Integration tree integrity | 50396361181 | success |
| Ubuntu preview installer checks | 50396361111 | success |
| Python bridge transport | 50396361185 | success |
| GTK desktop smoke test | 50396361174 | success |
| Native image core | 50396361108 | success |
| Linux application Debian package | 50396361204 | success |
| LibreOffice UNO integration | 50396361277 | success |
| Ubuntu 26.04 offline installer | 50396361133 | success |

All jobs and steps in these runs completed successfully. The offline installer job additionally:
- built the dependency-complete Ubuntu 26.04 amd64 bundle;
- installed and exercised the package/service in a clean container with networking disabled;
- verified the installed `uno` module and supported UNO binding package metadata for LibreOffice 26.2.6.3 and 26.2.5.2;
- verified the installed service and management utilities, including printer/scanner command availability;
- uploaded artifact `emwat-linux-offline-ubuntu-26.04-amd64`, ID `17271540087`, size 126,158,698 bytes, SHA-256 `5113a04750edc84a0698345a9c730aab887f4146e9e76eaf0c331b4e8497cdb5`, with 30-day artifact retention.

This is strong hosted build/package/clean-container evidence. It does **not** establish the user's physical printer/scanner operation, live Almas workflows, persistent primary-profile preferences across reboot, or target-VM acceptance.

PR #77 contains the earlier duplicate of the PR #78 diagnostic change and is not the authoritative rebased integration result. Preserve its branch/history unless explicitly reviewed for cleanup.

## Track 1 — Integration and lifecycle

PR #48 is integrated. The lifecycle trace can now correlate an EMWAT-owned LibreOffice process group using PID/PGID and record a fixed `cleanup_failed` event. Failed teardown preserves the temporary profile rather than deleting it while a process may still use it.

PR #76 is integrated. Active recovery sessions are leased across processes; the GTK picker exposes active state and disables discard, while the store independently rejects deletion. Active sessions are excluded from retention. The real installed interrupted-session restore flow remains a target acceptance gate.

## Track 2 — LibreOffice primary-profile architecture

Production composition explicitly constructs `LibreOfficeAdapter(use_primary_profile=True)`. The primary-profile manager owns one persistent LibreOffice process using the standard per-user profile, a private loopback UNO listener and a per-profile inter-process startup lock. Document sessions lease the shared UNO context; closing one document does not terminate the shared process.

The read-only conflict probe fails closed when a desktop process/lock may already own the profile. The manager does not attach to, kill, or take over an unrelated desktop LibreOffice process.

Implemented code and unit/integration coverage do not yet prove every target scenario. Still required on the Ubuntu 26.04 VM:
1. First use with a clean profile and persistence of first-run/interface preferences.
2. Two sequential and two overlapping Almas documents; close one while the other remains open.
3. Start bridge while normal desktop LibreOffice already owns the profile; verify safe conflict reporting and no damage.
4. Stop/restart the bridge after all documents close; verify only the manager-owned process is stopped.
5. Repeat after a full reboot and verify no orphaned process/profile accumulation.

The user's successful post-reboot first Almas request remains valid evidence for one tested session, not full repeatability acceptance.

## Track 3 — Word fields and signature images

The field/image inventory now compares Writer custom-property names case-insensitively, matching the native Delphi `CompareText` behavior. The mixed-case regression is covered by PR #78.

Payload integrity checks from PR #73 validate declared image MIME against file signatures and reject malformed or ambiguous updates before UNO mutation. The native `signData` path remains distinct: decoded segments are path/string candidates consumed by ImageGear `IG_load_file(path)`, not raw image bytes. `letterImages` remains a separate unresolved JSON/list/TIFF route and must not be decoded using the signData rules.

No automatic signature insertion is enabled. The exact same-document crosswalk from native input/temporary source file to Word field and imported Writer graphic/anchor remains unproven. Do not map by image order, field index, signer slot, guessed graphic name, or data from another letter.

Required local evidence:
- Capture the complete signed letter and the unsigned/unregistered letter independently using the opt-in local capture facility.
- Keep raw payloads, documents and signature bytes local; share only metadata-only reports.
- Establish exact field/parameter IDs, segment and image metadata, native anchor, Writer graphic identity and final Windows output for the same document.
- Confirm the second letter stays without images/letter number when its own request has none; no cross-document state or cache may fill missing values.
- Separately complete exact date/registration/letter-number/recipient/signer field destinations and RTL layout checks.

Remember the field distinction: `letterId` is the upper-left final letter number; `LetterRegistrationNo` is a separate bottom-left identifier.

## Track 4 — Protection and Recovery

The merged protection guard detects Writer/OOXML/legacy protection metadata without reading or logging hashes or credentials. When protection is detected, automatic WordConfig writes are skipped and the original incoming Word bytes remain the baseline until a real user modification/save.

The current implementation preserves read-only letters without an open-time mutation. It does not yet prove the native Almas password-on-edit prompt/unlock/reprotect lifecycle for the supplied legacy `.doc` fixture. The user's invariant remains: view without a password, request a password only on an explicit edit attempt, and allow user-created letters to be edited.

Recovery active-session lease protection is merged and hosted CI-green. Installed Ubuntu restore UX, interrupted-session recovery, retention behavior and user acceptance remain open.

## User-side acceptance still needed

The next target-machine evidence should be limited to the four tracks above. On Ubuntu 26.04, run the primary-profile scenarios and repeat the first-request-after-reboot test. For Word semantics, provide sanitized metadata-only capture reports from the two independent Almas letters and test the read-only and user-created editable letter pair. Physical printer/scanner acceptance and other broader release checks remain separate; PDF-only printing and command availability do not prove operation of a physical device.

## Release decision

The integration candidate has substantial merged implementation and all eight hosted integration workflows passing on the exact code commit, but it is not production-approved. PR #47 remains Draft. Do not merge it to `main`, publish the offline installer, or claim signature-image/password-on-edit parity until the remaining target-machine and same-document evidence gates pass.

## 2026-12-19 — lifecycle/signature-mode implementation audit

The latest source review confirms the following boundaries on implementation head `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`:

- `WordDocumentConfig.is_editable` recognizes only the explicitly observed root attribute `status="edit"`; all other or missing values fail closed to read-only. This is an edit-permission gate, not a finalized/draft classifier.
- `parse_editword_request` retains `signData` and binds external parameters to exact `paramId` fields, but deliberately does not decode segments, stage image files, or insert Writer graphics.
- `letterImages` remains a separate opaque parameter; it is not decoded using the `signData` rules.
- `image_mapping.py` remains inventory/candidate-only. `word_assets.py` inventories inline image fields and supports only caller-supplied explicit graphic targets; neither provides a verified automatic signer-image destination map.
- No source evidence currently establishes a request field for finalization state or signature mode. Do not infer either from `SignOf...` fields, image count, registration metadata, Word `ReadOnly`, or Word `ProtectionType`.
- Therefore automatic signature insertion remains disabled. The correct next implementation gate is to identify the exact same-request finalization/signature-mode source and correlate it with the same document's image segment, Word field pair, Writer graphic/anchor, and returned document. Until that is proven, retain the current no-guess behavior.

### Exact-head CI recheck

For code head `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`, the latest pull-request workflow runs returned six successes and two cancellations: tree integrity, Python bridge transport, GTK desktop smoke, Debian package, Ubuntu 26.04 offline installer, and Ubuntu preview installer succeeded; Native image core and LibreOffice UNO integration were cancelled. The cancelled runs exposed no jobs to inspect or retry through the available GitHub job endpoint. This is **not** an 8/8 pass. The earlier 8/8 result on `cd08a895...` remains evidence for that older exact commit only.

The branch documentation head is `f87eff9a36ba8440da38622e29a4468cdc9a0fb6`; this audit is a documentation-only update. `main` remains unchanged and PR #47 remains Draft.

## 2026-12-19 — PR #47 first-pass scope/provenance audit

Created `docs/PR-47-PROVENANCE-AND-SCOPE-AUDIT-2026-12-19.md` at commit `1dc9df44cebd533353efc630b8a06d2301e6ca35`.

The GitHub PR API reports 442 changed files and 117 commits (100 + 17 pages). The diff spans the four active workstreams but also GTK/service, printer/scanner, native image, installer/packaging and a large reverse-engineering corpus. This is a first-pass scope audit, not a line-by-line review. PR #47 must remain Draft until all changed paths and commit provenance are reconciled and each affected subsystem has its own acceptance evidence.

At audited head `b51986cd3f1f10a258348d969dc351067be23f54`, PR checks were seven completed successes and the Ubuntu 26.04 offline installer still in progress. Do not claim 8/8 until that exact-head workflow completes successfully. The new documentation commits are not code changes; their own CI status must be checked separately.

Additional source audit confirms `WordDocumentConfig.is_editable` is currently derived only from exact root attribute `status=\"edit\"`; it is not a finalization or signature-mode classifier. The native request-schema evidence includes a captured `status=\"edit\"` sample but does not establish a finalization/signature-mode request key. Automatic signature-image insertion remains disabled. `signData` path segments and `letterImages` TIFF/file-list processing remain distinct.

## 2026-12-19 — primary-profile documentation correction

Updated the `LibreOfficeAdapter` class docstring in `python/src/emwat_linux/libreoffice_adapter.py` at commit `83208571483ada5c3e97eb767b35eb97d66746ab`. The old text incorrectly described only one isolated process/profile per document, while production composition explicitly enables a single bridge-owned primary-profile process shared through document leases. The new docstring now distinguishes the isolated default/test mode from production primary-profile mode. This is a documentation-only source change; the exact commit currently has no workflow runs/status checks visible through the GitHub API, so no test pass is claimed. The change does not alter runtime behavior.

## 2026-12-19 — current-head CI and PR metadata refresh

A fresh GitHub API read confirms the integration branch and PR #47 both point to
`01c80b00ac0f830c9385a1d6ed1e55e50d6f16a3`. The base `main` remains
`81414472e7b1a4e401e59d301d4b7c3d76841bdc`.

PR #47 is still open, Draft and reported mergeable. Its current GitHub metadata
reports **443 changed files and 121 commits**. Mergeability does not satisfy
review, provenance or release acceptance. The PR description's authoritative
status block was corrected to reflect this exact head and the current CI state.

Pull-request workflow state for exact head `01c80b0` at this check:
- Success (6): Python bridge transport; Integration tree integrity; Ubuntu
  preview installer checks; GTK desktop smoke; Linux application Debian
  package; LibreOffice UNO integration.
- In progress (2): Native image core; Ubuntu 26.04 offline installer.
- Native image core build/test and sanitizer jobs have passed, while its
  Debian package lifecycle job was still in progress at inspection time.
- The Ubuntu offline workflow had completed installer-script validation and
  bundle construction; it was preparing existing LibreOffice Writer ABI test
  images. Clean offline installation, UNO metadata verification and artifact
  upload had not yet run.
- Therefore this exact head is **6/8 completed workflows**, not 8/8. No new
  artifact or production release is approved. The previously recorded artifact
  ID `17271540087` belongs to the older exact code head `cd5cb24`, not this
  head.

The current branch head still contains the four active workstreams:
1. PR #47 integration/provenance review — Draft retained; no merge to main.
2. LibreOffice primary-profile ownership and document leases — implementation
   and hosted tests exist; target profile coexistence/persistence remains open.
3. Word fields/signature images — no proven same-document signer-to-graphic
   mapping or finalization/signature-mode request key; automatic insertion stays
   disabled.
4. Protection and Recovery — fail-closed protection and active-session lease
   safeguards are implemented; native password-on-explicit-edit parity and
   installed restore acceptance remain open.

No repeated Ubuntu target-VM test is requested by this checkpoint. Continue
with repository review and hosted validation until the two in-progress
workflows settle; keep `main` unchanged and PR #47 Draft.

## 2026-12-19 — final CI completion and artifact for exact integration head

A fresh GitHub check confirms that PR #47's exact head
`2a159b3a8bee9125c9fabd43dfe36a7351a3972d` completed all **8/8 pull-request
workflows successfully**:

- Ubuntu preview installer checks — success.
- Integration tree integrity — success.
- GTK desktop smoke test — success.
- Python bridge transport — success.
- LibreOffice UNO integration — success.
- Linux application Debian package — success.
- Native image core — success, including build/test, sanitizer and Debian
  package lifecycle jobs.
- Ubuntu 26.04 offline installer — success, single
  `build-and-install-offline` job.

The Ubuntu 26.04 run produced a fresh CI artifact:
- Name: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `17295993417`
- Size: `126,156,379` bytes
- SHA-256: `d44c51833c6c60167761bd4ba16d1accdb6e489e74fc0ecaf79979e86884732b`
- Workflow run: `50454560824`
- Tested head: `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`
- Artifact expiry: 2027-01-18.

This is a CI-generated candidate artifact, not a production release. The
workflow's successful installation in its clean/offline CI environment does
not close target Ubuntu/Almas acceptance, profile coexistence, Recovery restore,
physical printer/scanner or provenance/licensing gates.

## 2026-12-19 — second-pass PR #47 scope inventory

The live PR files API returned 443 changed paths. The current top-level
distribution is:

- 206 documentation files.
- 80 GitHub Actions workflow files.
- 49 Python source files and 55 Python test files.
- 19 reverse-engineering/tool files and 2 scripts.
- 17 packaging files.
- 10 native source/header/test files.
- 5 other/root files.

The workflow inventory includes many analysis/reverse-engineering lanes as
well as the eight product CI workflows. Sampled analysis workflows declare
`contents: read`, use `push` path filters and/or manual dispatch, and upload
analysis artifacts; sampled product workflows also declare read-only contents
permissions. No `pull_request_target` trigger or write-token permission was
found in the sampled workflow files. This is a sampled review, not yet a
complete security audit of all 80 workflow files.

This inventory explains why PR #47's broad file count is not a direct measure
of runtime feature scope. It still requires a full path/provenance and
workflow-scope review before merge. PR #47 remains Draft; `main` is unchanged.

## 2026-12-19 — current four-track status after exact-head CI

1. **PR/integration:** 8/8 hosted workflows green at the exact head; PR #47
   stays Draft pending full provenance and scope review.
2. **LibreOffice primary profile:** production wiring and ownership/lease
   lifecycle are present; hosted UNO tests pass. Real desktop-profile
   coexistence, persistent user preferences and repeated reboot acceptance
   remain outside hosted CI.
3. **Word fields/signature images:** finalization and signature mode remain
   separate state variables. No verified request key or same-document
   signer-to-image mapping has been established; automatic insertion remains
   disabled.
4. **Protection/Recovery:** fail-closed protection and active-session lease
   protections are present; hosted tests pass. Installed crash-recovery restore
   acceptance and native password-on-explicit-edit parity remain open.

No repeated target-VM test is requested here. Continue static/source review,
workflow audit and automated regression work; do not merge or publish solely
because hosted CI is green.

## 2026-12-19 — documentation consolidation after 8/8 CI

The code/integration head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`
completed 8/8 PR workflows successfully and produced offline CI candidate
artifact `17295993417` (126,156,379 bytes,
SHA-256 `d44c51833c6c60167761bd4ba16d1accdb6e489e74fc0ecaf79979e86884732b`).
The artifact is tied to that exact code head, not later documentation commits.

The second-pass PR audit and release matrix were updated in commits
`e84840b40bd16453f6ae2bc164cbb51946d1dbd5` and
`0a004560be2b8451f2cc3ba5a3ab0bfe31e8874d`. The branch head at this
checkpoint is `0a004560be2b8451f2cc3ba5a3ab0bfe31e8874d`, PR #47 still
Draft, 443 files / 125 commits, and `main` unchanged at
`81414472e7b1a4e401e59d301d4b7c3d76841bdc`.

The documentation-only updates triggered a fresh PR workflow cycle on this
newer head. At checkpoint time: Integration tree integrity and Ubuntu 26.04
offline installer were queued; Linux application Debian package, Ubuntu
preview installer checks, Python bridge transport and GTK desktop smoke were
in progress; Native image core and LibreOffice UNO integration were pending.
These results are not inherited from the earlier 8/8 code head. Recheck exact
head workflows before stating the current CI result.

PR #47 remains open and Draft. No merge or production release is authorized.

## 2026-12-19 — complete PR workflow configuration scan

All 80 changed GitHub Actions workflow files were statically scanned:
- no `pull_request_target` or `workflow_run` trigger;
- no explicit write permission or `write-all`;
- one `secrets.GITHUB_TOKEN` reference, paired with read-only
  `contents: read` and `actions: read` for artifact download;
- 72 workflows upload artifacts; 9 explicitly set retention days and 63
  inherit the repository default;
- one mutable action reference `dtolnay/rust-toolchain@stable` in
  `delphi-rtti-probe.yml`; the other observed action references use major
  version tags.

This did not reveal a direct high-privilege trigger/write-token defect. It did
identify a consistency gap against the documented 30-day artifact-retention
objective: 63 artifact-producing workflows have no local retention override.
The audit records this as a pre-merge decision, not an automatic mass edit.
The moving Rust toolchain action reference should also be pinned to a reviewed
immutable revision before approval.

The latest audit update is commit
`0d4d365486a7a9c1491c694d1cce18e10c86dff8`. All changes since the tested
product-code head `2a159b3` remain documentation-only. PR #47 stays Draft;
`main` remains unchanged.


## 2026-12-19 — continued parallel source review and exact-head refresh

Fresh GitHub verification after the preceding checkpoint:
- Integration branch and PR #47 head: `8d711d9318100068e54eec068537dbae73d2375c`.
- PR #47 remains open and Draft; GitHub reports 443 changed files, 130 commits, and mergeable=true. It has not been merged.
- `main` remains `81414472e7b1a4e401e59d301d4b7c3d76841bdc`.
- The exact current-head push workflow `Integration tree integrity`, run `50455598625`, completed successfully. This is the current documentation-head result; it does not replace the 8/8 result attached to product-code head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`.

### Primary-profile lifecycle source review

Reviewed `primary_profile_manager.py`, its unit tests, production composition in `application.py`, the runtime/supervisor shutdown path, and the adapter's primary-profile lease handling.

- Production composition explicitly enables `use_primary_profile=True` and registers adapter shutdown as the HTTP server close callback.
- The manager starts one dedicated process group, retains a per-profile inter-process lock, and issues one lease per open document over the same UNO context/Desktop.
- Individual document release does not stop the shared office process. Manager shutdown rejects active leases and only signals its own process group; it does not escalate to SIGKILL and retains ownership state if shutdown times out.
- The bridge runtime drains accepted request workers before `server_close()`; only then does the registered adapter shutdown callback run. This ordering prevents normal service shutdown from stopping LibreOffice while an accepted document request is still executing.
- Unit coverage inspected includes multi-document shared process/context, independent lease release, active-session shutdown refusal, inter-process ownership exclusion, external-profile conflict refusal, first-use bootstrap, unsafe profile permissions, and startup cleanup timeout.
- This source review does not prove desktop-first attachment (not supported), preference persistence across an installed reboot, or operator recovery from a deliberately retained lease after an unconfirmed close. Those remain explicit acceptance/operations gates.

### Word image and lifecycle boundary review

- `word_assets.py` validates inline image payload type/signature and supports explicit caller-supplied Writer graphic names only.
- `image_mapping.py` reports conservative exact/case-folded/anchor candidates and ambiguity; it does not apply mappings.
- `signData` and `letterImages` remain separate opaque inputs. No production finalization/signature-mode key or same-document native-source-to-Writer-anchor mapping was found in the reviewed sources.
- No automatic signature insertion was enabled. The user's confirmed rule remains: finalization makes a letter read-only; an image is inserted only for image-based signature mode. Finalized non-image signatures legitimately have no signature image.

### Recovery review

The store enforces active-session protection independently of the GTK UI, including cross-process leases and rejection of the historical `allow_active=True` bypass. Adapter cleanup releases the recovery lease only after confirmed document closure and office-lease release; snapshots are retained on ambiguous or failed cleanup. Installed interruption/restore acceptance is still outstanding.

### Current decision

No source-code mutation was justified by this review pass; changing behavior without the missing Almas protocol evidence would create guesswork. Continue with PR provenance/independent review, current-head workflow recheck, and evidence collection for finalization/signature mode and recovery restore. Keep PR #47 Draft and `main` unchanged. No repeated target-VM test is requested in this checkpoint.


## 2026-12-19 — PR #47 commit-attribution and live CI second refresh

The complete PR commits endpoint was fetched in both pages (100 + 31), then identities and parent counts were aggregated:
- 131/131 commit records report GitHub author login `meicamghe`.
- Committer login: `meicamghe` on 110 and `web-flow` on 21.
- Exactly one commit in the 131 has multiple parents: `cd5cb24a2e`, titled `Merge PR #78: case-insensitive Writer image twin markers`.
- Only seven commit subjects explicitly mention PR numbers (#60, #61, #62, #63, #65, #66, #78). Other PR-to-commit attribution must be reconstructed from PR head/base/merge metadata and ancestry, not inferred from subject text.
- PR #47 has zero formal reviews and zero inline review comments at this refresh.

This confirms the earlier attribution limitation more precisely: the branch history is predominantly linear and authored under one GitHub account, with web-flow used as committer on 21 records. That does not prove the changes are incorrect, but it does not provide independent authorship/review evidence either. Preserve the Draft state until independent review and origin-PR reconciliation are completed.

### Live workflow refresh for exact PR head `869cfa8917acb16d6d3fb111ab60f709c2c48330`

A second query of the live Actions API shows **7/8 PR workflows successful, 1/8 in progress**:
- Success: integration tree integrity (`50455837061`), Ubuntu preview installer (`50455837071`), Python bridge transport (`50455837095`), LibreOffice UNO integration (`50455837030`), GTK desktop smoke (`50455837020`), Linux application Debian package (`50455837048`), Native image core (`50455837080`).
- In progress: Ubuntu 26.04 offline installer (`50455837017`). Script validation has passed; dependency-complete bundle build is still in progress. Clean offline install, UNO metadata checks and artifact upload have not yet completed.
- The Debian package job has now completed successfully; the earlier 6/8 snapshot is superseded by this 7/8 refresh.
- A separate push tree-integrity run (`50455832725`) also succeeded.

No new offline artifact is claimed for this head. The older candidate artifact remains tied only to code head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`. The current head's nine commits since that code head are documentation-only across three files; no runtime source or test change was introduced by them.

### Decision

Continue monitoring the one outstanding offline-installer workflow, reconcile all merged and abandoned source PRs against the 131-commit ancestry, and obtain an independent review. No merge to `main`, no production release, and no new target-VM test request.


## 2026-12-19 — current-head CI completion and source-PR ancestry reconciliation

### Exact current-head validation

The live GitHub branch and PR #47 now point to `b0f0cbd27f7c0d472fd3fcc84d56f26451f17636`. All eight pull-request workflows completed successfully on this exact head:

| Workflow | Run ID | Result |
|---|---:|---|
| Ubuntu 26.04 offline installer | 50455974849 | success |
| Integration tree integrity | 50455974876 | success |
| LibreOffice UNO integration | 50455974884 | success |
| GTK desktop smoke test | 50455974903 | success |
| Ubuntu preview installer checks | 50455974848 | success |
| Python bridge transport | 50455974898 | success |
| Linux application Debian package | 50455974869 | success |
| Native image core | 50455974846 | success |

The offline installer job completed all steps, including dependency-complete bundle construction, clean-container installation with networking disabled, supported Ubuntu 26.04 UNO binding metadata verification, and artifact upload. Exact-head candidate artifact:
- Name: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `17296797764`
- Size: `126,156,357` bytes
- SHA-256: `da4c25ea425674dd772bde02adc9d6dda674b723d69ae967504993d40f29c5a2`
- Workflow run: `50455974849`
- Expiry: 2027-01-18.

This artifact is a hosted CI candidate, not a production release. The exact current head is documentation-only relative to the tested product-code head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`; the compare API reports ten commits ahead and changes in only three documentation files. No runtime source, tests, packaging, native code or workflows changed in that interval. The current head's own 8/8 PR workflows nevertheless now provide fresh exact-head validation.

### Source-PR ancestry reconciliation

The PR #47 commit endpoint returned all 132 commits (100 + 32). The closed-PR list targeting `integration/reconcile-main-20261215` returned 30 source PRs (#48–#78, excluding gaps). Comparing their GitHub merge commit SHAs with the exact 132-commit PR #47 history produced:
- **21 merged source PRs:** every one of their recorded merge commit SHAs is present in PR #47's commit history. These are #48, #54, #56–#63, #65–#66, and #69–#78 (with the precise set #48, #54, #56, #57, #58, #59, #60, #61, #62, #63, #65, #66, #69, #70, #71, #72, #73, #74, #75, #76, #78).
- **9 closed without merge:** #49, #50, #51, #52, #53, #55, #64, #67, #68. Neither their PR head SHA nor their reported merge-commit field appears in the PR #47 commit list. Their work must not be assumed included merely because a similarly titled PR was closed.
- The 132 commit records still map to one GitHub author login (`meicamghe`); 21 use `web-flow` as committer. Only one commit has multiple parents: the PR #78 merge commit. The remaining integrated PR merge commits are represented as single-parent commits in the consolidated history.

This materially closes the source-PR reconciliation for the 30 PRs created against the current integration branch. It does **not** fully attribute every direct integration commit in the 132-commit chain to a separately reviewed patch or prove independent authorship. PR #47 still has zero submitted formal reviews and zero inline review comments. Independent formal review remains a merge gate.

### Live disposition

- PR #47: open, Draft, 443 changed files, 132 commits, GitHub reports mergeable.
- `main`: unchanged at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`.
- No production release approval. Keep Draft pending independent review, final workflow-retention/action-pin decisions, remaining target acceptance, and licensing/provenance checks.


## 2026-12-19 — Recovery privacy review and focused picker correction

### Recovery snapshot confidentiality decision

A production-composition review found an important distinction between filesystem privacy and encryption at rest:
- `create_libreoffice_bridge_server` defaults `encrypt_recovery=False`; `deployment.create_default_bridge_supervisor` does not override it.
- The default `RecoverySnapshotStore` therefore writes plaintext document snapshots. The store protects the recovery root/session directories with owner-only `0700` permissions and snapshot/manifest files with `0600`; SHA-256 provides integrity checking, not confidentiality.
- AES-256-GCM support exists behind the explicit `encrypt_recovery=True` option and a strict freedesktop Secret Service key provider. The keyring dependency is optional and plaintext keyring backends are rejected.
- The default GTK picker currently constructs its own plain `RecoverySnapshotStore()`. Enabling encryption only in the bridge service would make the picker unable to read the encrypted catalog unless both compositions obtain the same stable Secret Service key.

No automatic configuration change was made. Before production approval, explicitly decide whether owner-only plaintext recovery is acceptable or whether encryption is mandatory. If encryption is selected, wire the same key provider into both service and GTK recovery composition and prove key persistence plus service/picker behavior when Secret Service is locked, unavailable, or first initialized. Do not silently fail over to plaintext.

### Recovery restore-picker defect and PR #79

Static review found that `RecoverySnapshotStore.restore_snapshot` converts destination collisions into `RecoveryStoreError("recovery_restore_destination_exists")`, while GTK caught `FileExistsError`. The specific collision message was therefore unreachable and users received only the generic restore error. A focused Draft fix is in [PR #79](https://github.com/meicamghe/EMWAT-Linux/pull/79): it maps the store's stable error codes for existing destination, extension mismatch and missing directory to actionable Persian messages, with headless regression tests. On PR #79 head `c69f01c`, Python bridge, GTK smoke and Debian package workflows succeeded; the Ubuntu 26.04 offline installer was still running at this checkpoint. No merge is claimed.

### Latest exact integration-head validation

The integration branch / PR #47 head remains `74dd161d2ec1cdce868119d6d4ea76d017569d56`, with 443 changed files and 134 commits. All eight PR workflows succeeded on this exact head (runs 50464874034, 50464874060, 50464874093, 50464874026, 50464874051, 50464874018, 50464874011, 50464874045). The exact-head Ubuntu 26.04 workflow produced:
- Artifact ID: `17300472275`
- Size: `126,156,434` bytes
- SHA-256: `68842a67f7c7b4727c33e28547bce56b5d02674affcb52e42eebeca5832a2ef3`
- Workflow run: `50464874034`
- Expiry: 2027-01-18.

This is a CI preview artifact, not a production release. The 12 commits since product-code head `2a159b3` modify only the three existing documentation files. PR #47 remains Draft; `main` remains unchanged at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`.


## 2026-12-19 — latest parallel-work refresh (supersedes earlier status blocks)

### PR #80 — value-free WordConfig and capture-report privacy

Draft PR [#80](https://github.com/meicamghe/EMWAT-Linux/pull/80) is at exact head `196d829015b87f5ea4477161e59f0c68436bf5f3`. It extends metadata-only capture reports with WordConfig root/status/permission/setting structure while redacting unknown setting and external-parameter names. A second privacy review found deterministic hashes in external-parameter metadata and captured-file metadata could enable offline guessing or correlate private documents/signatures. The report now omits those hashes and retains only file presence and size for this comparison surface. Regression coverage was added for unknown parameter-name redaction and for absence of external-parameter and payload-file hashes.

All three exact-head workflows passed:
- Python bridge transport: run `50473270181`.
- Debian package lifecycle: run `50473270157`.
- Ubuntu 26.04 offline installer: run `50473270169`.

Exact-head CI preview artifact:
- ID `17303573571`, `emwat-linux-offline-ubuntu-26.04-amd64`
- Size `126157495` bytes
- SHA-256 `034407c8e733dd7d246a6d056321b1033a324c0326952d40b21f5a839d1482bf`
- Expires 2027-01-18.

This artifact is not a production release. PR #80 remains Draft and separate from PR #47.

### PR #79 — recovery restore picker

Draft PR [#79](https://github.com/meicamghe/EMWAT-Linux/pull/79), head `c69f01c08950e66c3d721ff4a89c3f0885752a5f`, passed all four affected workflows: Python bridge transport, GTK desktop smoke, Debian package, and Ubuntu 26.04 offline installer. The fix maps the recovery store's stable destination-exists, extension-mismatch, and missing-directory errors to actionable Persian UI messages. Its CI artifact is a preview only; PR #79 remains unmerged.

### Primary LibreOffice profile and shutdown

A focused source review rechecked the persistent primary-profile manager, its per-document leases, inter-process ownership lock, process-group ownership, and fail-closed refusal to stop unowned processes. The production service unit has `TimeoutStopSec=infinity` and the runtime drains accepted document requests before invoking the manager's shutdown callback. The systemd unit also keeps LibreOffice descendants inside the service cgroup. This supports graceful shutdown while a document request remains active; it does not replace target-VM coexistence and preference-persistence acceptance.

### Word fields, signature images, and Recovery boundaries

No new same-document evidence was obtained for the mapping from Almas `signData`/`letterImages` inputs to Writer graphic anchors. The implementation therefore continues to avoid guessed signer order, field index, graphic name, or automatic image insertion. The confirmed lifecycle remains three distinct cases: editable unsigned draft; finalized image-signature letter with image and read-only state; finalized non-image-signature letter without image and read-only state. Date transformation remains disabled until the native gate is directly evidenced.

Recovery snapshots still default to owner-only plaintext (`0700` directories, `0600` files). AES-256-GCM/Secret Service support is explicit opt-in and not yet composed through one shared key provider in both the bridge and GTK picker. No silent plaintext fallback or default-policy change was made; the project still needs an explicit confidentiality decision.

### Integration and release disposition

- PR #47 remains open and Draft. This checkpoint refresh is included in the integration branch and receives its own fresh eight-workflow PR validation; use the PR #47 checks for the exact current head.
- PR #79 and PR #80 remain Draft and unmerged.
- `main` remains unchanged at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`.
- No production release is approved. Independent review, Recovery confidentiality decision, target-VM/Almas acceptance, real image roundtrips, physical printer/scanner validation, and provenance/licensing checks remain release gates.
