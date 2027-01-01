# Current release gate — 2026-12-28

**Decision: NOT production-approved.** The current authority is [CURRENT-STATUS-2026-12-28.md](CURRENT-STATUS-2026-12-28.md). All older dated matrices below are historical snapshots; do not reuse their code heads, CI totals, artifact IDs or PR states as current without rechecking GitHub.

- Main remains at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; integration branch is at `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`.
- PR #47 and PR #81 remain Draft/open/unmerged. PRs #79 and #80 remain Draft/open/unmerged. PR #48 is merged into the integration branch only.
- PR #81 head `12f251a8370e8d8969617670cbf1cc76998d2bc9`: signature contract, Python bridge, UNO and listed reverse-engineering workflows passed; the signature XML trace was still running at last poll; package workflows were intentionally skipped.
- Same-document signature segment-to-Word-to-Writer mapping and Linux rasterizer parity remain release blockers.
- Real target acceptance remains outstanding for primary-profile coexistence/preferences, repeatable reboot/Almas roundtrips, password-on-explicit-edit parity, Recovery restore after interruption, and any physical-device workflow claimed as supported.
- Do not build or publish a final Linux package/release until the user explicitly authorizes it.

---

# Latest code and acceptance checkpoint — 2026-12-19 (authoritative)

**Decision: integration candidate; NOT production-approved.** This section supersedes earlier code-head and CI-status claims below.

- Latest code head before this documentation update: `f13efaf077ba89b8dd9796dc0454f755b28d1ae6`
- The earlier recovery fix commit `cd08a89553a3e2734147efd234bb01c725cbdf12` passed all eight hosted workflows, including real UNO roundtrip and Ubuntu 26.04 offline installer.
- Protection fail-closed hardening was committed after that CI head. Its exact-head CI is pending; earlier 8/8 evidence must not be attributed to this newer code.
- The protection inspector requires successful inspection of legacy `ProtectForm`, `InteropGrabBag`, and protected text sections before declaring an editable document unprotected. Unknown/partially unavailable inspection blocks automatic WordConfig writes and preserves the incoming Word bytes.
- Regression tests cover unknown and partial-probe-failure states, as well as confirmed protected/unprotected states.
- Recovery cleanup now removes a snapshot only after successful final export; failure or ambiguous close retains recovery data.
- `main` remains `81414472e7b1a4e401e59d301d4b7c3d76841bdc`; PR #47 remains open Draft.
- No physical printer/scanner acceptance, repeatable reboot/Almas acceptance, native password-on-edit parity, or same-document signature-image mapping is claimed.

**Release gate:** do not merge PR #47 or publish a production installer until exact-head CI, PR provenance review, and remaining target acceptance are complete.

---

# Current release acceptance status — 2026-12-19 (authoritative)

**Decision: integration candidate; NOT production-approved.** This section supersedes every older status statement below it. Historical sections are retained as audit history and must not be interpreted as current implementation status.

## Repository and exact tested code

- Repository: `meicamghe/EMWAT-Linux`
- Integration branch: `integration/reconcile-main-20261215`
- Exact integration code commit: `cd5cb24a2e4235a43fff912c276c283be0a5e543`
- `main`: `81414472e7b1a4e401e59d301d4b7c3d76841bdc` (unchanged)
- PR #47: open, Draft, not merged.
- PR #78: merged into the integration branch.

## Exact-head hosted CI — 8/8 successful

All eight workflows ran against exact code commit `cd5cb24a2e4235a43fff912c276c283be0a5e543` and all jobs/steps completed successfully:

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

The Ubuntu 26.04 offline job built the dependency-complete amd64 bundle, installed and exercised the package/service in a clean container with networking disabled, verified the installed `uno` module, verified exact supported binding package metadata for LibreOffice 26.2.6.3 and 26.2.5.2, and checked that printer/scanner management commands are present. Command availability is not physical-device acceptance.

Offline artifact:
- Name: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `17271540087`
- Size: 126,158,698 bytes
- SHA-256: `5113a04750edc84a0698345a9c730aab887f4146e9e76eaf0c331b4e8497cdb5`
- Retention: 30 days (expires 2027-01-17)
- Run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/50396361133

Hosted CI is not equivalent to real Ubuntu VM, Almas, physical printer/scanner, or reboot-repeatability acceptance.

## Four active engineering tracks and remaining acceptance

1. **Integration/lifecycle:** PRs #48, #69, #75, #76 and #78 are merged into the integration candidate. PR #47 still needs full diff/provenance review and target acceptance. Do not merge based on green CI alone.
2. **LibreOffice primary profile:** production composition uses `LibreOfficeAdapter(use_primary_profile=True)`. One owned persistent LibreOffice process uses the real per-user profile, one private loopback UNO listener, an inter-process profile ownership lock, and per-document leases. The manager fails closed when another desktop process/lock may own the profile; it does not attach to or terminate an unrelated desktop instance. Still required on target Ubuntu 26.04: saved interface/menu/language/toolbars persistence, sequential and overlapping Almas documents, close-one-while-another-open, desktop-conflict behavior, bridge restart, and repeat reboot/first-request tests. Issue #23 remains open.
3. **Word fields/signature images:** PR #78 adds case-insensitive Writer twin-marker presence reporting. The normal open path still does not automatically decode/apply signData images. The separate letterImages schema/attachment route and same-document native field → Writer graphic/anchor crosswalk remain unresolved. Never infer mapping by order, signer slot, or guessed name. Keep raw captures/signature bytes local; obtain sanitized metadata-only reports for each letter independently. Issue #31 remains open.
4. **Protection/Recovery:** the protection guard preserves original Word bytes and avoids open-time mutation for non-editable/protected inputs. Native password-on-explicit-edit/unlock/reprotect parity is not yet proven. Cross-process active Recovery leases and retention/discard protection are implemented and hosted CI-green, but installed interrupted-session restore and real UI acceptance remain open. Issue #37 remains open.

Issue #24 also remains open: one successful first Almas request after reboot is user-verified, but repeat requests and a second reboot cycle are not yet accepted. Physical printer/scanner operation remains untested. Repository provenance/licensing review (#44) remains required before public release.

## Release gate

Do not merge PR #47 to `main`, publish the offline installer as a production release, close acceptance issues, or claim complete Almas parity until the remaining target-machine and same-document evidence gates pass. Preserve the current `main` branch and user LibreOffice profile.

---

# Latest exact-head verification — 2026-12-16 13:48 +03:30

This section supersedes earlier head/CI status statements below.

- Integration branch: `integration/reconcile-main-20261215`
- Exact current PR #47 head: `d2404cceec84f7e3e1215ffff7b795abed61f6fe`
- Base/main: `81414472e7b1a4e401e59d301d4b7c3d76841bdc`
- PR #47: open, Draft, mergeable; not merged.
- PR #48: closed and merged into the integration branch (merge commit `4078dfdc0da4203bb1c4c4146fd433da8a7a7815`).
- Exact-head GitHub check-runs: **12/12 completed successfully**, zero failures and zero pending:
  sanitizer-test; deb-package-lifecycle; application-package-lifecycle;
  shell-and-package-check (22.04); build-and-install-offline; build-test;
  gtk-activation; shell-and-package-check (24.04); uno-roundtrip; test;
  required-source-tree (two runs).
- The CI evidence above is for the exact `d2404cce` commit, not an earlier parent.
- User target evidence: after reboot, the enabled EMWAT service auto-started and
  the first tested Almas letter opened in Writer without a manual service
  restart. This is one observed cycle only; repeatability remains unverified.

## Current four engineering tracks

1. **PR #48 integration / PR #47 review:** #48 is already merged into the
   integration branch. #47 still needs full diff/provenance review and target
   acceptance; do not merge merely because CI is green.
2. **LibreOffice profile ownership:** current adapter still creates a fresh
   `/tmp/emwat-lo-*/profile` and starts one dedicated office process per
   document. The read-only primary-profile probe does not attach to an existing
   process. Shared primary-profile ownership and safe coexistence remain
   unimplemented.
3. **Word fields and images:** exact text/property mapping is conservative and
   identifier-driven. Image inventory and candidate mapping are diagnostic;
   normal open does not yet decode/apply signData images automatically, and
   letterImages remains a separate unresolved format. Do not guess mappings.
4. **Protection and Recovery:** only explicit `status="edit"` is treated as
   editable; read-only open avoids WordConfig mutation and preserves original
   bytes. Native Almas password-on-edit parity remains unproven. GTK recovery
   picker/controller/store are implemented; installed interrupted-session
   recovery, restore UX, retention policy acceptance and default encryption
   remain open. Encryption is opt-in, not the default.

**Release decision:** CI-green integration candidate, not production-approved.
Keep PR #47 Draft. No release blocker is waived by hosted CI.

---

# Latest integration integrity and user-acceptance checkpoint — 2026-12-16

- Current integration head: `0392ba2d25eae870a3c4c6c36111882e7364af02`.
- A tree-integrity audit caught an accidental docs-only tree at the preceding
  integration commit. The full source tree was restored in
  `a9a262f82903f2bfcab7eb9d35d4963c37b7522f`; verification found 548
  existing project entries and confirmed the LibreOffice adapter, WordConfig,
  Recovery and native image sources were present again.
- The net source-tree restoration preserved the three updated acceptance
  reports. A new `.github/workflows/integration-tree-integrity.yml` guard
  checks required source paths and a minimum tracked-file count on integration
  pushes and PRs to main.
- The guard workflow was queued when this checkpoint was written; no passing
  result is claimed yet. The new head must complete its applicable CI before
  it is treated as CI-green.
- User-observed Issue #24 progress: after an Ubuntu reboot, the service
  auto-started without a manual restart and the first tested Almas letter
  opened in Writer. This verifies acceptance items 1–3 for that one session.
  Repeated letter opens, owned-process/profile leak checks, and a second
  reboot/first-request cycle remain outstanding.
- PR #47 remains open and Draft; `main` is unchanged. Do not merge or publish
  based on this checkpoint.

---

## 2026-12-16 target Ubuntu installation evidence

The user's installed Ubuntu 26.04.1 LTS x86_64 VM produced a diagnostic
report timestamped 2026-12-13 17:55 +03:30. The full interpretation and
follow-up checklist are recorded in
[UBUNTU-26.04-TARGET-INSTALL-REPORT-2026-12-16.md](UBUNTU-26.04-TARGET-INSTALL-REPORT-2026-12-16.md).

Observed on the target VM:
- `emwat-linux 0.1.0`, Python 3.14.4, LibreOffice/Writer 26.2.5.2,
  Python UNO and GTK 4 dependencies are installed.
- `emwat-linux-doctor` reports required dependencies present, the user
  bridge service active, and the primary-profile discovery probe initialized
  and unlocked with no owner detected at that instant.
- The per-user service is enabled/active and TCP listener
  `127.0.0.1:1984` exists.
- CUPS scheduler is active, but no printer destination/default is configured;
  SANE detected no scanner.
- EMWAT font files are present. Fontconfig resolves Times New Roman, but bare
  aliases `Nazanin` and `Titr` fall back to Noto Sans and Noto Serif,
  respectively; exact family matching needs investigation.
- HTTP probes did not run because `curl` is absent. This is untested, not a
  failed HTTP endpoint.

Evidence limits:
- The doctor profile result is discovery only; it does not prove persistent
  use of the user's real LibreOffice primary profile. Issue #23 remains open.
- No live Almas request, reboot-first-request test, Writer roundtrip,
  protected/editable letter test, Recovery restore, or physical printer/scanner
  test was included. Issues #24, #31 and #37 and the other acceptance gates
  remain open.
- No release gate is waived by this report. PR #47 remains Draft; do not merge
  or publish the candidate as production.

# Current repository-wide checkpoint — 2026-12-16

**Overall status: CI-green integration candidate; NOT approved for production release.**
This dated checkpoint supersedes the older PR #47 queued/pending wording below.

## Exact combined head and CI

- PR: [#47 — integration/reconcile-main-20261215](https://github.com/meicamghe/EMWAT-Linux/pull/47)
- Exact tested head: `ee3d99286f633b25f8adbd2444e655f27fb805a3`
- Current `main`: `81414472e7b1a4e401e59d301d4b7c3d76841bdc` (unchanged).
- PR #48 is merged into the integration branch; PR #47 remains open and Draft.
- All seven workflows completed successfully on the exact combined head:
  - [Python bridge transport](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634303702)
  - [LibreOffice UNO integration](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634304595)
  - [Native image core](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634303753)
  - [Linux application Debian package](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634303777)
  - [Ubuntu 26.04 offline installer](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634303770)
  - [Ubuntu preview installer checks](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634303801)
  - [GTK desktop smoke test](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49634308942)

The offline workflow produced artifact `emwat-linux-offline-ubuntu-26.04-amd64`
(artifact ID `16924164315`, 126,141,931 bytes). It installed in a clean
container with networking disabled. This is a CI artifact, not a production
release package; retain it as a candidate until all acceptance gates pass.

## 2026-12-16 engineering changes

- Added a read-only primary-profile probe and surfaced it as an optional
  `emwat-linux-doctor` check. It never launches LibreOffice, changes profile
  settings, removes locks, or attaches to an UNO listener. This completes
  profile discovery only; persistent primary-profile session ownership remains
  unimplemented.
- Added a real UNO probe showing that changing a synthetic Writer Input-field
  `Content` changes the visible text, but the Input-field service is flattened
  after the legacy Word save/reopen roundtrip. This path is not production-safe.
- Clarified the two supplied letter reports independently: empty registration
  values and empty signature bindings in the unsigned/unregistered sample must
  not be diagnosed as rendering failures; no values or images may be copied
  between letters.
- Added corresponding tests and architecture/evidence notes.

## Still release-blocking — do not merge or publish yet

1. **Issue #23:** persistent visible LibreOffice session using the actual primary
   profile, safe coexistence with normal desktop LibreOffice, independent
   process ownership, concurrency and preference persistence are not yet
   implemented or target-tested.
2. **Issue #24:** a real Ubuntu 26.04 reboot/login followed by the first Almas
   request must open Writer without a manual service restart.
3. **Issue #31:** real per-letter `signData`/image decoding, field-to-image
   mapping, correct placement and isolation need a same-request fixture and
   live Almas verification.
4. **Issue #37:** protected/read-only letter behavior must be verified with
   sanitized protected fixtures and real Almas semantics. Viewing must not
   request a password; edit attempts must preserve the expected protection.
5. **Recovery:** CI verifies the store baseline/save lifecycle, but installed
   GTK picker, interrupted session, restore-to-new-path and retention behavior
   still need target-VM acceptance.
6. **Word field parity:** date/registration/number anchors, RTL receiver layout,
   signature images and letter identifier placement need same-document
   fixtures and actual Almas roundtrips. The synthetic Input-field approach
   has explicitly been rejected as non-durable.
7. **Physical printer/scanner:** PDF printing is not physical-device acceptance.
8. **Repository provenance:** Issue #44's review of proprietary analysis
   assets, license and publication rights must be completed before public
   release.

No user-side Ubuntu/Almas/physical-device acceptance has been performed by
these hosted CI runs. Do not mark the project complete, close these issues,
merge PR #47, or publish the artifact based on CI alone.

---
# Current repository-wide checkpoint — 2026-12-15

**Overall status: engineering candidate; not a production release.** This section supersedes earlier dated checkpoints for current status. Older sections below are historical evidence and must not be read as the current branch or current CI result.

## Current hosted CI evidence

| PR | Exact tested head | Hosted CI result | What it proves |
|---|---|---|---|
| [#26](https://github.com/meicamghe/EMWAT-Linux/pull/26) | `a9c4a0a6bff85e8a93e9df790efbe201906b5477` | 4/4 core workflows passed | Python, GTK smoke, Debian package, Ubuntu 26.04 offline bundle |
| [#27](https://github.com/meicamghe/EMWAT-Linux/pull/27) | `bc9dddc424282aa744b3a3ae7c4d2a9c90e04b18` | 4/4 core workflows passed | Session environment refresh and clean offline install |
| [#29](https://github.com/meicamghe/EMWAT-Linux/pull/29) | `b198180bd438baa7a4c7db9d9af432cd2f84595f` | 11/11 listed workflows passed | 440 Python tests (5 skipped), UNO roundtrip, package/offline install, native/legacy lanes |
| [#32](https://github.com/meicamghe/EMWAT-Linux/pull/32) | `9fbf4040381e0069b1fd01da699d202d76caf614` | 11/11 listed workflows passed | 440 Python tests (5 skipped), metadata-only capture report, package/offline install, native/legacy lanes |
| [#34](https://github.com/meicamghe/EMWAT-Linux/pull/34) | `6fa43398a605920d6ee7776b9659af8b54b29020` | 3/3 core workflows passed; 441 Python tests (5 skipped) | Runtime-failure detection in the systemd service |
| [#36](https://github.com/meicamghe/EMWAT-Linux/pull/36) | `a4744f14c6bb53917048a1ba9f0bc0bf34b89793` | 3/3 core workflows passed; 441 Python tests (5 skipped) | GTK stop/restart waits for active Writer drain |
| [#40](https://github.com/meicamghe/EMWAT-Linux/pull/40) | `60617652238db2455f654cbe6d571539e821cb48` | 4/4 core workflows passed; 10/11 total checks passed, 1 deep lane in progress; 441 Python tests (5 skipped) | GTK status polling moved off the main thread |
| [#42](https://github.com/meicamghe/EMWAT-Linux/pull/42) | `7c46c477b760742118a966ad937829e2d540050d` | 4/4 core workflows passed; 7/11 total checks passed, 4 deep lanes in progress; 443 Python tests (5 skipped) | Per-letter EMWAT-owned LibreOffice process-group cleanup |
| [#47](https://github.com/meicamghe/EMWAT-Linux/pull/47) | Current PR head (see linked PR) | 7 combined-head workflows queued/pending at last check; no combined-head result yet | Reconciled integration candidate based on current `main`; includes core stack and selected follow-ups |

The latest PR #32 offline artifact is a CI candidate, not a release. The Ubuntu workflow built a dependency-complete archive and installed it in a clean container with networking disabled. This still does not exercise a real graphical login, a real Almas request, a protected letter, or a physical device.

## User-observed target-system evidence

- The GTK management window is visible; the user confirmed it opens.
- One real letter open/save/LibreOffice-close smoke test succeeded.
- In one checked session the user observed systemd `enabled`/`active`, `/healthz` HTTP 200 and `/?heartbeat` HTTP 200.
- After one full reboot/login, the first Almas request did not reliably show Writer; a manual bridge restart restored operation in that occurrence.
- Repeated Almas sessions, Save/Don't Save/Cancel, Almas return persistence, primary-profile reuse, protected-letter behavior, signature images and physical devices are not accepted yet.

## Current release blockers

- **Issue #23:** use the real LibreOffice primary profile safely; the per-letter temporary profile explains the repeated first-run interface dialog.
- **Issue #24:** first Almas-to-Writer request after reboot must succeed without manual restart.
- **Issue #31:** automatically decode/apply evidence-backed signature images and keep the two distinct letter requests isolated.
- **Issue #33:** the systemd service must exit non-zero if its supervised HTTP serving thread fails after startup.
- **Issue #35:** GTK stop/restart must wait for active Writer request drain without a short client timeout.
- **Issue #39:** GTK must not synchronously query systemd/HTTP health on the main context; PR #40 adds a single background status worker.
- **Issue #41:** per-letter cleanup must terminate the full EMWAT-owned LibreOffice process group, not just the Popen launcher; PR #42 adds group signaling and regression coverage.
- **Issue #37:** read-only/protected letters must open without a password, remain unmodified/uneditable, and prompt only on an explicit edit attempt; user-created letters must remain editable.
- **Issue #43:** a clean integration branch now exists as Draft PR #47 (`integration/reconcile-main-20261215`). Its combined-head CI and Ubuntu 26.04 acceptance must pass before merging; old stacked PRs remain open until then.
- **Issue #44:** confirm public/private intent, provenance and publication rights for tracked proprietary analysis assets; decide license/security policy and ensure documentation exports exclude user-supplied raw assets.
- **Issue #3:** legacy LZW reverse-engineering remains a separate research backlog item; determine whether the Linux image workflow actually needs it before treating it as a release blocker.

Other open items include actual Recovery restore acceptance, complete field/date/number/layout parity, Almas cancellation response parity, physical printer/scanner acceptance and unsupported duplex ADF.

## Repository integration and maintenance findings

- Default branch is `main`; it has 22 Python source files, 21 Python test files, 49 Markdown docs and 39 workflows. The active development branch has 52 source files, 57 test files, 204 Markdown docs and 89 workflows.
- Initial inventory: 23 open Draft PRs and 74 branches. Five audit follow-up PRs were then opened. Latest snapshot: 29 open PRs (all Draft), 80 branches, 51 refs not currently the head of an open PR.
- Root PR #2 is 1,517 commits ahead and 21 behind `main`, with 262 changed files and GitHub reports `mergeable=false` / `dirty`. The current PR #26 chain compares as 2,866 commits ahead and 21 behind `main`. Do not merge this stack directly; create a clean integration branch from current `main` and reconcile only required changes.
- Main's latest commit is dated 2026-12-13. It still contains the legacy `service/` installer/unit with `TimeoutStopSec=10`; the active candidate uses the packaged `packaging/` unit with `TimeoutStopSec=infinity` and explicit cgroup cleanup. The 21 main-only commits and installer path migration must be reconciled, not discarded.
- Only PR #7 is merged. PRs #1/#4/#5/#25 are closed without merge; #25 was superseded by #26. No branch was reported as protected by the GitHub branch list.
- Integration is tracked in [Issue #43](https://github.com/meicamghe/EMWAT-Linux/issues/43).
- Latest snapshot: 89 workflows, 10,010 workflow runs and 4,203 Actions artifacts. Issue #45 / Draft PR #46 removes broad `python/**` and `native/**` triggers from the two static reverse-engineering workflows, preserves manual dispatch, and sets 30-day artifact retention. CI is pending; existing artifacts are not deleted.
- The public repository has no detected `LICENSE` or `SECURITY.md`. Decide whether the repository is intended to be public source, private engineering workspace or mixed; do not imply third-party reuse rights without a license.
- The repository tracks `EMWAT_Extracted.zip` (~24 MB), `analysis-input/EmwatMethods.bpl1` (~11 MB), and large extracted string reports. These are legacy/proprietary analysis materials, while project instructions prohibit committing proprietary extracted assets. Do not delete them without approval; review provenance, permission and whether they should remain in a public repository or move to a private evidence store.

## Release decision

No final package, release or production-ready claim is approved. The user issue register has 13 items; at this checkpoint none is fully closed with complete target-system acceptance, while U-02 and U-07 are only partially user-verified. The user's gate remains: at least half of the user-listed issues (at least 7 of 13) must be fixed and verified by actual target-system tests. Hosted CI, static analysis and documentation progress do not count as live acceptance.

---

## Latest verified engineering checkpoint — 2026-12-12

- Tested code/test head: `5101f17c6b4dad1d7392e21cc47e34b188009c46`; documentation-only updates follow the tested code head.
- Python bridge [48987495582](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495582): **404 tests, 4 skipped**.
- LibreOffice UNO [48987495535](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495535): success.
- GTK desktop [48987495559](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495559): success.
- Debian application package [48987495605](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495605): success.
- Ubuntu 26.04 offline installer [48987495631](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48987495631): success; clean-container install with networking disabled.
- Latest offline artifact `16622865355`: 145,669,118-byte ZIP; SHA-256 `27122c303f4c231dc110d521c70447e6d13cf2749599591fcd3af1bb5abe1e4e`. All 236 inner `SHA256SUMS` entries passed independent verification.
- The package contains the per-user service, 229 DEB files and three supported UNO bindings; it excludes LibreOffice and bundled fonts. Optional user-supplied fonts are supported.
- Word custom-property matching is exact/unique only. The UNO range-write primitive has a real save/reopen test but is not yet connected to a fixture-backed Almas field registry. Signature placement and live Almas persistence remain open.
- PR #12 remains Draft/open and stacked. This matrix does not approve merge or production release.

# EMWAT Linux release acceptance matrix

Status: engineering checklist; this document does not declare a release.
Last reviewed: 2026-12-15 (historical body below is retained for traceability)
Current development is spread across a stacked Draft PR chain; see the current checkpoint above. Do not treat the historical branch name below as current.

This matrix separates automated evidence, manually observed component behavior,
and product-level acceptance. A green unit/CI run must never be presented as
proof of live Almas compatibility.

## Acceptance layers

| Layer | What is covered | Evidence / current status | Release interpretation |
|---|---|---|---|
| Python bridge and protocol | HTTP loopback transport, Origin/Host validation, XML dispatch, EditWord parsing/serialization, recovery and doctor tests | Python CI on `4c43ae3c836f845751b4e9d8c462758ab6a1a2c1`: **292 tests run, 289 passed, 3 optional skips**. Local full suite on 2026-11-24 with `EMWAT_RUN_LIBREOFFICE_INTEGRATION=1`: **326/326 passed**, including a synthetic HTTP → real Writer UNO → HTTP response roundtrip. | Automated component evidence only; not live Almas acceptance |
| Native core | CMake build, native tests, sanitizer checks, Debian development-package lifecycle | Code/test head `4c43ae3c836f845751b4e9d8c462758ab6a1a2c1`: Native workflow `45195106435` succeeded; build/CTest **4/4**, ASan/UBSan **4/4**, staged install and Debian package lifecycle passed | Native library/package evidence only; not complete application package |
| LibreOffice UNO | UNO runtime checks and Writer roundtrip integration | UNO workflow `45194019476` succeeded with **25 tests** on parent head `4c521f0de592bf1a9e5fab2fabf85699e70bfa65`. Local gated integration on 2026-11-24 passed **4/4**, including the synthetic loopback HTTP → actual LibreOffice UNO → `response-word` return. | Does not prove Almas browser integration |
| Writer close decisions | Save, Don't Save and Cancel behavior in a real Writer session | Manual acceptance on 2026-11-23: saved marker persisted; discarded marker did not; Cancel left Writer open and pending until a later close | Confirms the observed Writer close boundary, not Almas response semantics |
| Runtime doctor | Installed `emwat-linux-doctor` console entrypoint and help invocation | Verified in Python workflow `45184251311`; package install and `emwat-linux-doctor --help` passed | Dependency preflight only; not a bridge launcher |
| GTK desktop shell and Recovery | Real GTK 4 runtime, recovery picker, injected supervisor controls, shutdown ordering, and per-user launcher lifecycle | GTK workflow `45195106572` on `4c43ae3` succeeded with **7/7 smoke tests**; installer path-with-spaces, desktop-file validation, install and uninstall passed | UI component evidence only; default entry point still has no production supervisor configuration |
| Physical scanner | SANE discovery/options, planar RGB frame assembly, bounded simplex ADF batching and cleanup/resource limits | Automated tests cover bounded batch sequencing, feeder-empty/error cleanup, planar RGB interleaving/metadata validation; no physical device fixture | Physical USB/network scanner acceptance remains open; duplex source labels are deliberately excluded from batch mode |
| Word-to-Writer semantic mapping | Candidate field audit and indexed signer catalog | Read-only audit tooling; no authoritative sanitized Word + WordConfig fixture | No automatic mapping should be enabled from candidates alone |
| Almas end-to-end | Real browser Origin, init, heartbeat, request, Writer lifecycle and returned response | Not yet accepted; requires controlled test account and sanitized complete request/response fixtures | Release blocker |
| Cancel / discard wire response | Exact response envelope Almas expects for each non-success close decision | Not yet established; factory intentionally remains injected | Release blocker; do not invent the response |
| Windows `.easz` interoperability | Archive creation/opening and password/error behavior | Static trace only; no validated interoperability fixture | Not implemented/verified |
| Desktop packaging and supervision | Python bridge Debian package and Ubuntu 26.04 offline bundle; per-user systemd unit, desktop-login helper and doctor command; CI clean-container install | Package/service installation is CI-verified; target desktop session, live Almas discovery and operational upgrade acceptance remain open | Not final release acceptance |

## Required Almas acceptance fixture

Use a controlled test account and synthetic document content. Capture only what
is necessary to establish the protocol contract. Before storing a fixture:

- Replace session cookies, authorization values, user identifiers and personal
  data with deterministic placeholders.
- Replace letter text, signer details, signature images and attachments with
  synthetic values.
- Preserve XML element order, parameter names, encoding declarations, empty
  values, delimiters, and byte lengths only where those details are part of the
  behavior being tested.
- Include the full outer request envelope and the complete expected response;
  a partial XML fragment is insufficient.
- Keep separate expected outcomes for Save, Don't Save and application-level
  Cancel if Almas exposes those decisions differently.
- Do not commit HAR files, browser profiles, tokens, private documents or
  production customer data.

Minimum fixture set:

1. Successful editable-letter request with matching expected response bytes.
2. Save path, with a known changed document and expected returned payload.
3. Don't Save path, with an unsaved marker that must not appear in returned data.
4. Cancel path, including the exact browser-facing behavior and whether the
   request remains pending or is completed with a non-success response.
5. Field-mapping sample with synthetic Word custom properties, WordConfig,
   indexed signer fields, non-ASCII text, empty values and delimiter collisions.
6. If image/signature support is in scope for the tested workflow, synthetic
   image bytes and the exact expected `signData` transformation.

## Parallel work that can proceed without those fixtures

- Continue protocol and transport hardening with synthetic regression cases.
- Keep recovery storage, retention, key custody and scanner input validation
  isolated from the Almas response contract.
- Improve read-only diagnostics, packaging metadata and headless testability.
- Extend field catalog and mapping audit reports without enabling guessed
  Word-to-Writer mappings.
- Maintain Linux-only GTK 4 + Python/PyGObject control UI and LibreOffice UNO
  document editing boundaries.

## Release gate

Do not mark the project production-ready until all release blockers above have
either passed acceptance with recorded evidence or been explicitly removed from
the product scope by a documented decision. Keep the pull request Draft until
the live integration contract, user-facing runtime and packaging are reviewed.

## Latest bridge regression run — 2026-11-23

The Python bridge workflow on commit
`d3f2333dc24e38c706415b14d0be4cff8d195a9e` completed successfully:
242 tests passed, 2 skipped. This run includes strict Host-header rejection
cases and runtime-doctor minimum-Python / missing-dependency JSON cases. The
installed package console-entrypoint check also passed. This remains automated
component evidence, not live Almas end-to-end acceptance.

## Latest runtime-safety regressions

- Recovery store operations are serialized by a process-local reentrant lock shared by store instances using the same canonical root. Concurrent writer regression passed in Python workflow `45144581638` (244 tests, 2 optional skips). This is not an inter-process lock; do not share one recovery root across multiple EMWAT processes yet.
- HTTP request worker threads are non-daemon so `shutdown()` followed by `server_close()` waits for in-flight requests. The active-request shutdown regression passed in Python workflow `45144669416`.
- Neither change provides a production daemon, launcher, or Almas end-to-end acceptance.


## Verified PR head — 2026-11-23 (80fa1ec)

The current pull-request head was rechecked against GitHub's commit check-runs
API. All six checks attached to this exact commit completed successfully:

| Check | Result |
|---|---|
| Python bridge test | Success |
| GTK activation smoke test | Success |
| LibreOffice UNO roundtrip | Success |
| Native build/test | Success |
| Native ASan/UBSan | Success |
| Debian package lifecycle | Success |

Workflow runs:
- Python bridge: [45163915417](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45163915417)
- GTK desktop: [45163915499](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45163915499)
- LibreOffice UNO: [45163915318](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45163915318)
- Native build, sanitizer and package lifecycle: [45163915407](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45163915407)

This verification applies to commit `80fa1ec256f98622b80bc86d5b32425213e8b807`
only. It does not change the release blockers in this matrix: live Almas
integration, verified WordConfig semantic mapping, physical scanner/ADF/duplex,
Windows `.easz` interoperability, and complete desktop runtime packaging.
PR #2 remains open, Draft and unmerged.


## Printer subsystem evidence and acceptance boundary — 2026-11-24

- User-supplied reverse-engineering evidence identifies `GetPrinterIndex` and `SetPrinterIndex` in `EmwatMethods.bpl`, Windows Spooler calls (`OpenPrinterW`, `EnumPrintersW`, `GetPrinterW`) in `EmwatAgent.exe`, and `GAMPrinterSetup.exe` as an InstallShield installer.
- These clues establish a printer-management path worth implementing, but the exact BPL/EXE versions, callsites, structure levels, index semantics, installer custom actions, and runtime sequence have not yet been independently validated against the binaries in this repository.
- Linux printer discovery, stable identity selection, default-printer persistence, and print-job submission must be separate capabilities. A Windows-style index may be translated only against a single captured enumeration snapshot; it must not be persisted as the printer identity.
- Printer compatibility is not implemented or accepted yet. See [PRINTER-COMPATIBILITY-PLAN.md](PRINTER-COMPATIBILITY-PLAN.md) for the evidence boundary, Linux mapping strategy, and required tests.


## Current release acceptance checkpoint — 2026-12-13

The latest tested code/test head is `9bde5eacf92ecd59045f313be7ffa0ae59fe2a06`. All five GitHub Actions workflows passed on that exact head: Python bridge transport, LibreOffice UNO integration, GTK desktop smoke test, Debian package lifecycle, and Ubuntu 26.04 offline installer. The offline workflow validated the extracted installer's executable mode, installed the bundle in a clean container with networking disabled, and verified the supported UNO ABI metadata.

The fresh offline test artifact is `emwat-linux-offline-ubuntu-26.04-amd64`, artifact ID `16667865354`, ZIP SHA-256 `0c379be2b44c72dba36be7fb52eb4eb289b2ee0e5b6d5d04a73d5b3d9bf6036b`, inner TAR.GZ SHA-256 `3419c37aa53c2fc4ac921b9dd8ace7bab83c56c4d2c5d2e2b5ce3cb7ed4a6f15`. Independent inspection verified all 236 checksums, 229 DEB packages, no LibreOffice packages, no bundled fonts, and installer mode `0755`.

### Additional blockers — do not waive

- **Read-only/password behavior:** the current adapter loads Writer with `ReadOnly=false` and applies WordConfig fields unconditionally during open. The Writer inventory does not yet establish document password/protection state or a native-equivalent field lock state. A real read-only Almas letter must open without a password, remain unchanged and uneditable, and request a password only on an edit attempt. A user-created editable letter must still receive intended field updates. No password bypass or forced unlocking is allowed.
- **Real Almas documents:** validate the supplied full/half letter cases through import, display, editable/read-only handling, save, close, reopen, and return-to-Almas persistence.
- **Signature rendering:** obtain a non-empty sanitized `signData` fixture and prove segment-to-native-field-pair-to-Writer-target mapping, staging, caption rasterization, and save/reopen persistence. `Image1` is not a proven signature target.
- **Physical devices:** validate a physical printer and scanner. CUPS/SANE packages and print-to-PDF do not constitute physical-device acceptance; duplex ADF remains unsupported.
- **Safe integration:** PR #14 remains Draft and stacked on PR #13 and earlier PRs. Do not merge the chain directly into `main`; build and test a clean integration branch from current `main` first.

The artifact and CI results are candidate engineering evidence only. They do not constitute production acceptance.

## User-reported acceptance update — 2026-12-13 (latest clarification)

This section records the user's latest clarifications after earlier live-test notes. It supersedes conflicting interpretations above without deleting historical observations.

### Service startup and readiness — OPEN
- After installation and a full system restart, the service appears to run, but the EMWAT/Almas bridge is not operational/ready immediately.
- Manually running `systemctl --user restart emwat-linux-bridge.service` makes it work correctly.
- This is not simply an inactive-unit issue. Acceptance must verify actual bridge readiness and a successful Almas-facing request after boot/login, not just `Active (running)` or an open port.
- Investigate user-session/DBus environment import, XDG autostart ordering, systemd user-manager activation and startup races. Do not enable lingering or run the bridge as root as a shortcut.

### Management window and recovery — OPEN / NOT ACCEPTED
- The user expects the Linux EMWAT management window, but reports it is absent after installation. The user suspects an installer error; causation is not confirmed.
- A supplied installation log showed `Local: 13: Syntax error: end of file unexpected (expecting "fi")`. Reproduce the exact script/helper and correlate it with the missing launcher/window before attributing cause.
- The management window must expose service status/operations and a recovery list for recent edited letters.
- Recovery must preserve copies of recent edited letters when final save fails, list recoveries, allow explicit restore, avoid silently overwriting the original, and retain snapshots until successful final save is established or the user explicitly discards them.
- Existing recovery store/controller and picker UX documents do not prove the installed window or end-user recovery flow is present.

### Word/Writer field clarification
- `letterId` is the upper-left letter number, shown after final signing/registration according to the user's workflow.
- `LetterRegistrationNo` is a different identifier displayed at the bottom-left. Never treat it as an alias for `letterId`.
- The user now says bottom-left `LetterRegistrationNo` currently appears correct, subject to final save/reopen verification. Do not list it as a confirmed defect; retain it as a regression check.
- Other concerns remain open unless individually confirmed: date and upper-left number placement/order after save; unexpected line break/spacing after date/number; recipient wrapping/layout; refresh of producer/recipient/signer/actioner/sender selections; LibreOffice close/exit behavior; preservation of Word field anchors and formatting.
- Keep role-refresh and LibreOffice-not-closing symptoms separate. The latest role-refresh run was described as a test of role refresh; it does not resolve or explain the separate close/exit report.
- Read-only letters must open without a password, remain uneditable, and request a password only when the user attempts an edit. Do not bypass protection or make read-only letters editable.
- Signature/image behavior remains separate. Earlier diagnostics did not prove a non-empty image payload or exact signer-to-image mapping; do not infer a signature from a generic Writer image object.

### Product priority and delivery gate
1. Word/Writer correctness and real Almas round-trip are highest priority.
2. Service readiness after boot/login and the management/recovery window are release-critical.
3. Printer/scanner work is lower priority.
4. Do not provide another Linux package until at least half of the user-listed issues are fixed and verified by actual tests. CI-only, docs-only or static-analysis progress does not count.
5. Keep candidate packages and stacked PRs non-production; do not merge/publish as a substitute for manual acceptance.

### Evidence discipline
Classify every item as implemented, automated-test verified, CI verified on an exact commit, user-observed in a live Almas session, or open/unverified. A synthetic Writer test is not live Almas acceptance. `Active` is not bridge readiness. A designed picker is not an installed management window.

## PR #16 startup-readiness candidate and repeated Writer fixture — 2026-12-13

- PR #15's repeated WordConfig update/save/reopen LibreOffice fixture passed on commit `b609626e7c201337deb26b5277a08485d6884e8b` ([UNO workflow](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49107714001)). Scope is limited to the exact mapped fixture fields; live Almas requests, sender/actioner/signer mapping and live-session role changes remain unverified.
- Draft PR #16 adds manager-bus retries, session environment import, health-checked service recovery and a readiness failure log to the XDG session helper. CI is running on its updated branch head.
- PR #16 does not yet resolve the missing installed management window or prove Recovery. The installer parse-error report remains untriaged pending exact reproduction.
- Do not mark U-01/U-02/U-03 accepted until the clean reboot/login, installed GTK window, Recovery restore and real Almas workflow are verified on the target Ubuntu VM.


## Opt-in payload capture — PR #20

- Full request/final Word capture is separate from metadata-only diagnostics and disabled by default.
- Controlled capture must prove the actual differences between the user's two letter samples, including `letterId`, bottom-left `LetterRegistrationNo`, date fields, and non-empty decoded signature image segments.
- Do not accept signature mapping based solely on field markers, Base64 encoding labels, or a generic Writer graphic object.


## CI update — PR #18/#19

- PR #18 head `86ca87b91ad858d00c8d2c895c91e5a8c228bb`: all four workflows passed, including LibreOffice UNO integration.
- PR #19 code head `976f3e256be42c61e01f5744ab0373659222295f`: all four workflows passed, including the offline installer with the extracted user-session helper.
- Both remain Draft. CI success is not a target Ubuntu GUI/reboot/Almas acceptance result.


## Installer manager readiness — PR #22

The installer must wait for the user systemd manager to respond, then enable/start and poll the unit. It must not abort before launching the management window merely because startup is temporarily delayed. Target acceptance still requires active state, health, heartbeat and a real Almas request after a clean install and reboot.


## LibreOffice process exit — PR #21

The real-UNO integration workflow passed with explicit process-exit assertions after final export and after a fresh reopen/round-trip. Keep the user-observed interactive role-refresh close behavior open until reproduced on the target Ubuntu desktop.


## Opt-in payload capture — PR #20 CI

All four CI workflows passed on head `cd4504568454228411ff9f04b51e5ae3c4bc1430`. Target acceptance remains required: enable capture for the two real letters, verify non-empty signature payload segments and compare final returned Word documents.


## PR #21/#22 CI refresh — 2026-12-15

- PR #21 head `6e411e9acee539ed202708ba8c64958021dc002e`: LibreOffice UNO integration, Python bridge transport and Ubuntu 26.04 offline-installer workflows all passed. The test asserts the isolated LibreOffice process exits after final export and after a fresh reopen/round-trip. Interactive desktop close during a real Almas role-refresh remains unverified.
- PR #22 current head `0df252ca8d6c6d28441c928ff8e8b192bc216caa`: GTK desktop smoke, Ubuntu 26.04 offline installer, Python bridge transport and Debian package workflows all passed. The installer retries user-systemd manager readiness and polls the service active state. A clean Ubuntu 26.04 desktop install, automatic management-window launch/status, full reboot without manual restart, and successful real Almas request remain required.
- PR #19's extracted user-session helper passed all four workflows on code head `976f3e256be42c61e01f5744ab0373659222295f`; the historical `Local: 13` failure has not yet been reproduced against the exact old installer or proven absent on a clean target VM.


## 2026-12-16 — read-only request guard (code checkpoint, not final acceptance)

The request model now treats only the explicitly observed root state
`status="edit"` as editable. Missing, unknown, `view`, `readonly`, and
`protected` states fail closed to a read-only Writer load. Permission flags
such as `allowSave`, `allowCopy`, and `allowPrint` are not used as
editability signals because they represent separate capabilities.

For non-editable/unknown requests:
- Writer is opened with the UNO `ReadOnly=true` load property;
- open-time WordConfig field updates are skipped;
- the original incoming Word bytes are retained as the return baseline rather
  than re-serialized through Writer;
- periodic Writer recovery snapshots are not started; the original payload is
  retained as the session recovery baseline.

This is a defensive, non-mutating safeguard based on the one observed
user-editable sample (`status="edit"`). It does **not** yet prove that
LibreOffice's read-only UI is equivalent to Almas/Word's password-on-edit
protection. A sanitized real read-only request and a user-created editable
request are still required to verify the exact native status/permission
contract, password prompt timing, and whether the imported document carries
additional Writer-level protection. Issue #37 remains open until that test
passes. No password is bypassed or guessed.

The change is in integration head
`dbf6cefc524426b982c8ed239a342fe43dde01c2`; its seven hosted workflows are
running. Do not treat queued/running CI as a pass.


## 2026-12-16 — per-letter image evidence re-audit

Only structural metadata was inspected from the two existing committed reports; no field values or image/signature bytes were read into the audit output.

- `full.json`: 73 WordConfig fields and 24 `image/*` declarations. Its asset inventory is unavailable with `unsupported_image_payload_format`; the report has no verified Writer graphic target candidate or complete signature field-pair anchor.
- `half.json`: 180 WordConfig fields and 24 `image/*` declarations. The `signData` binding is present but has zero characters and decodes to zero segments; the remaining image fields are empty or have no external binding.
- `letterImages` is absent from both reports.

These reports are different letters, not two captures of one letter. Neither currently proves a usable signature payload together with a verified Writer destination. The normal open path must therefore remain fail-closed for image insertion; no `Image1`, field-order, or signer-slot guess is permitted, and no data may be copied between letters.

Issue #31 needs a new opt-in local capture of the actual signed/complete letter while Almas supplies non-empty `signData` (and `letterImages` if that path is used). Generate and review only the metadata-only report; raw captures, document bytes and signatures must stay local.


## 2026-12-16 — hosted validation result for protection checkpoint

Code head `ee694a30ffac617a2341c8005e2c91473acef3b3` completed all seven hosted
workflows successfully:
- Python bridge transport
- LibreOffice UNO integration (including the new read-only byte-preservation regression)
- Native image core
- Linux application Debian package
- Ubuntu 26.04 offline installer
- Ubuntu preview installer checks
- GTK desktop smoke test

The Ubuntu 26.04 offline installer was installed in a clean container with
networking disabled and passed the supported UNO binding metadata check.
Artifact: `emwat-linux-offline-ubuntu-26.04-amd64`, ID
`16965506067`, size 126,138,126 bytes. This is a CI candidate, not final
production acceptance.

The branch then received documentation-only evidence updates. The current PR
head is therefore newer than the tested code head; verify the exact head before
any merge. PR #47 remains Draft. Hosted CI does not replace the real Ubuntu
cold-boot, primary-profile coexistence, live Almas password semantics, or
per-letter signature payload acceptance gates.


## 2026-12-16 — exact current integration-head verification

The current integration branch head was re-read from GitHub as
`1ccbddb934140d6c6704a2cb439ff75647e8f7e9` (parent
`f93d1962775ef0ad855af32990725a9862457e0b`). All seven pull-request
workflows have now completed successfully on this exact HEAD:

- [Python bridge transport](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724689257)
- [LibreOffice UNO integration](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724687097)
- [GTK desktop smoke test](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724687102)
- [Linux application Debian package](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724687006)
- [Native image core](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724686997)
- [Ubuntu 26.04 offline installer](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724687030)
- [Ubuntu preview installer checks](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49724687058)

This supersedes the earlier statement that the latest integration head was
newer than the last verified CI code head: the current branch HEAD itself is
now CI-green (7/7). This still proves hosted automated checks only. It does
not close Issues #23, #24, #31 or #37, and does not replace live Ubuntu 26.04,
Almas, primary-profile coexistence, recovery-restore, or physical-device
acceptance. PR #47 remains Draft and must not be merged or published yet.


## User reboot confirmation — 2026-12-16 (supersedes Issue #24 wording above)

The user subsequently reported that after rebooting the Ubuntu VM, the EMWAT
service started and ran without an error, and no manual restart of
`emwat-linux-bridge.service` was needed. This is new target-system,
user-observed evidence that the per-user service auto-started successfully
after reboot. It supersedes the earlier observation that a manual restart was
needed for service startup in that tested occurrence.

**Acceptance boundary:** the user confirmed service startup, not explicitly
the first post-reboot Almas request opening Writer and completing a document
roundtrip. Therefore Issue #24 is **partially user-verified, not closed**;
record the next Almas-first-request result separately. Do not infer root cause
or claim complete cold-boot Almas readiness from service state alone.

No change to the other release gates or release decision. PR #47 remains Draft;
no merge or production release is authorized by this evidence alone.


## First post-reboot Almas request confirmed — 2026-12-16

The user now confirms the complete first-request startup check after reboot:
without manually restarting the EMWAT service, they opened Almas, selected a
letter, and the intended LibreOffice Writer document opened without an error.
This verifies acceptance items 1–3 of Issue #24 for this reboot/session:
no manual restart, and the first Almas request visibly opens Writer.

**Remaining Issue #24 checks:** repeat multiple subsequent letter requests,
verify no orphaned EMWAT-owned LibreOffice processes/profiles accumulate, and
repeat the same first-request test after a second full reboot. Therefore Issue
#24 is substantially advanced / partially user-verified, but is not closed.
No claim is made about document save/reopen roundtrip or other release gates.

## 2026-12-19 — exact integration-head CI candidate

Integration head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d` completed all
eight pull-request workflows successfully. The successful set includes
Python bridge, LibreOffice UNO, GTK desktop, Native image core (build/test,
sanitizer and Debian package lifecycle), Linux application Debian package,
Ubuntu preview installer, integration tree integrity and Ubuntu 26.04 offline
installer.

The exact-head Ubuntu 26.04 workflow generated candidate artifact
`emwat-linux-offline-ubuntu-26.04-amd64`:
- Artifact ID: `17295993417`
- Size: 126,156,379 bytes
- SHA-256: `d44c51833c6c60167761bd4ba16d1accdb6e489e74fc0ecaf79979e86884732b`
- Workflow run: `50454560824`
- Exact tested head: `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`
- Expires: 2027-01-18.

This artifact is a CI preview candidate only. It does not authorize production
release and does not replace acceptance on the target Ubuntu installation,
including real Almas first/subsequent requests, primary-profile preference
persistence/coexistence, Recovery restore after interruption, or physical
printer/scanner devices. PR #47 remains Draft and `main` remains unchanged.
