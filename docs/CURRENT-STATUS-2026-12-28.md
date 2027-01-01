# EMWAT Linux — current consolidated status

**Updated:** 2026-12-31  
**Repository:** `meicamghe/EMWAT-Linux`  
**Status:** engineering candidate; not production-approved. This document is the current status authority for the documentation state on branch `fix/signature-sign-data-path-contract-20261219`. It does not claim that this branch is merged into `main`. Older dated snapshots below are historical; use the 2026-12-31 continuation checkpoint immediately below for the latest PR #81 state.

## Latest continuation checkpoint — 2026-12-31

- PR #81 branch: `fix/signature-sign-data-path-contract-20261219`; current PR documentation HEAD is tracked by live PR #81 metadata; latest verified code/test head is `5da875ab526d53b6744c190e25e6f29c35a9940a`; open, Draft, unmerged, mergeable; target `integration/reconcile-main-20261215` at base SHA `ee422b65ee2eb40d9b71846826fb84aa8c908b26`.
- Current code/test head remains `5da875ab526d53b6744c190e25e6f29c35a9940a`. Comparing it with PR HEAD shows changes confined to four documentation files; implementation and tests are unchanged.
- Latest PR-triggered validation on that unchanged code/test tree: signature/image contract **147 passed** (run `52930008240`); Python bridge **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52930008262`); LibreOffice UNO **56 tests passed** (run `52930008184`).
- Newly completed traces: WordXP COM helper (run `52930008252`, 10/10); TWordViewer VMT (run `52930008287`, 9/9); WordXP document dispatch (run `52930008176`, 10/10); Word field refresh (run `52930008260`, 12/12); explicit FieldId contract (run `52930008326`, 9/9). All artifact payloads remain uninspected; logs and metadata only.
- Word field-refresh trace now reports bounded direct-call evidence for `GetXmlFieldInfo` (3), `FillImageField` (2), `FillTwinFields` (1), `GetDocFieldIndex` (1), `FillMSWFields` (4), `AddImagesToDoc` (1), and `GetCaptionItemFont` (1). Collection/result/document dispatch inventories report 151/271/15 callsites. This narrows the native call graph but does not prove SignData-to-Word InlineShape-to-Writer anchor identity.
- XML field trace run `52930008274` is now **37/37 successful**. It generated a 1,550,249-byte `emwat-signature-xml-trace` artifact (`18315387806`) plus the earlier 29,607-byte intermediate VMT snapshot (`18314273764`). The workflow logs confirm completion of the bounded interface-field, Range/AddPicture, and SetFieldValue encoding trace collection. Artifact payloads were not downloaded or inspected; therefore the generated procedure reports and raw constant dump are not yet independently reviewed. ImageEnIO run `52930008206` **21/21 success** and StrToAlign/Range run `52930008208` **12/12 success**. The native `0x00403220` masks are ASCII letters and ASCII letters-plus-digits-plus-space; the caller passes a UTF-16 code unit to the byte helper, so low-byte misclassification is established, while downstream Persian/Arabic line-break and shaping effects remain unverified. Python's 1024-byte filter remains a proxy for the native UTF-16 code-unit `0x400` gate.
- Decoder parity is a blocker: native `urlencoded` uses AnsiString conversion → percent/form decode → UnicodeString → Trim → AnsiString → UTF8Decode → final UnicodeString. Python currently only percent-decodes bytes. The native `base64` selector does not show the known Base64Decode wrapper at the SignData callsite, while Python currently calls `base64.b64decode`. ANSI code page, Base64-marked SignData semantics and UnicodeString-to-file-byte conversion remain unresolved; do not change the decoder yet.
- SignData staging remains private per-session input staging only; no native captioned JPEG parity or automatic Writer graphic mutation. `letterImages` remains a separate route.
- Synthetic Writer twin-field and two-signer tests verify anchor-preserving replacement and save/reopen mechanics, but not a real native SignData occurrence join. RTL shaping, fonts, DPI/JPEG parity and exact same-document mapping remain open.
- Issue #31 was updated with the implementation/test boundary. See [image pipeline cross-route reconciliation](IMAGE-PIPELINE-CROSSROUTE-RECONCILIATION-2026-12-31.md) for the bounded trace evidence and unresolved items.
- Debian package and Ubuntu 26.04 offline installer workflows remain skipped by design. No package, installer, merge, or Release was created.

## Repository and branch truth

- Default branch `main`: `81414472e7b1a4e401e59d301d4b7c3d76841bdc` (unchanged at this checkpoint).
- Integration branch `integration/reconcile-main-20261215`: `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`.
- PR #47 is the open Draft integration candidate targeting `main`; it is not merged.
- PR #81 is open Draft and targets `integration/reconcile-main-20261215`. At the latest read its base SHA is `ee422b65ee2eb40d9b71846826fb84aa8c908b26`; consult live PR metadata for its current documentation-only head. Treat the PR's current exact head and base relationship as a review/integration item, not as merged product state.
- PR #79 (head `c69f01c08950e66c3d721ff4a89c3f0885752a5f`) and PR #80 (head `196d829015b87f5ea4477670cbf1cc76998d2bc9`) are open Draft follow-ups targeting the integration branch.
- PR #48 is merged into the integration branch. This does not mean the integration branch itself is merged into `main`.

## Evidence vocabulary

- **Implemented:** code exists; no acceptance claim.
- **Test verified:** a named test passed.
- **CI verified:** a named workflow passed on the exact SHA stated.
- **User-observed:** the user confirmed the described behavior on a target system; do not generalize beyond that scenario.
- **Open / unverified:** evidence is insufficient or required target acceptance is outstanding.
- Historical reports and older workflow runs remain useful evidence, but must not be presented as current-head validation.

## Latest PR #81 validation wave — 2026-12-31

The current PR documentation HEAD is tracked by live PR #81 metadata; the implementation/test tree remains identical to code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a` (documentation-only continuation).

**Completed successfully**
- Signature image contract — run `52930008240`, 147 passed.
- Python bridge transport — run `52930008262`, 576 tests, 20 skipped; 18 diagnostics passed.
- LibreOffice UNO integration — run `52930008184`, 56 tests passed.
- WordXP COM helper — run `52930008252`, 10/10 steps.
- TWordViewer VMT — run `52930008287`, 9/9 steps.
- WordXP document dispatch — run `52930008176`, 10/10 steps.
- Word field print-refresh — run `52930008260`, 12/12 steps.
- Explicit FieldId contract — run `52930008326`, 9/9 steps.
- FieldId DOM crosswalk — run `52930008170`, success.

**Still running at latest poll**
- XML field trace — run `52930008274`, **37/37 success**, artifact `18315387806` (metadata/logs only; payload not inspected).

**Additional completed traces**
- ImageEnIO helper crosswalk — run `52930008206`, 21/21 steps.
- StrToAlign / Word Range trace — run `52930008208`, 12/12 steps.

**Intentionally skipped**
- Linux application Debian package.
- Ubuntu 26.04 offline installer.

Older exact-head CI records below are historical snapshots, not current PR-head status. The skipped packaging workflows are intentional; no package or release is authorized.

## Current product and acceptance status

### Signature and images — highest active engineering priority

**Open / release blocker — Issue #31 and PR #81.**

- Linux stages eligible decoded `signData` segments in a private office-session directory using the configured separator and encoding contract, with size and filesystem safety checks.
- `signData` and `letterImages` are independent input paths. The latter's encoding/serialization grammar is not established by the signData trace.
- Windows native evidence now establishes the Word `Range.InlineShapes` → `InlineShapes.AddPicture` → `InlineShape.Select` call sequence in `GetXmlFieldInfo`.
- The native caption rasterization path uses ImageEnIO creation, attached bitmap, DPI assignment and `SaveToFileJpeg`. This is evidence for Windows JPEG production, not proof of Linux rasterizer parity.
- The accepted `signData` segment index, source segment index, XML child index, compact caption index, Word Fields ordinal and Writer graphic identity are distinct index domains. None may be substituted for signer identity.
- No exact same-document mapping from segment + signer metadata + Word field/range/InlineShape to the corresponding Writer graphic anchor has been proven.
- Linux does not yet have a production rasterizer producing the separate validated rasterized output required by the guarded Writer update path.
- Therefore automatic Writer image replacement/insertion remains deliberately disabled. No mapping may be inferred from order, image enumeration, payload size, visual position, or guessed signer slots.

Primary trace documents:
- [Native Word picture insertion and signData Range trace](WORD-NATIVE-PICTURE-INSERTION-AND-SIGNDATA-RANGE-TRACE-2026-12-28.md)
- [CaptionItem signText nested selection trace](WORD-CAPTIONITEM-SIGNTEXT-NESTED-SELECTION-TRACE-2026-12-28.md)
- [ProcessWords signData-to-JPEG trace](WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md)
- [ImageEnIO and letterImages path separation](WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md)
- [Signature implementation workstream](WORD-FIELD-SIGNATURE-IMAGE-INTEGRATION-WORKSTREAM-2026-12-16.md)

### Word fields, formatting and letter presentation

**Open / acceptance not established.** Required fixture-backed checks remain:
- correct date and upper-left final letter number placement/order after save;
- keep `letterId` distinct from bottom-left `LetterRegistrationNo` (the latter was reported correct in a tested case and remains a regression check);
- recipient and signer RTL layout without unintended wrapping;
- correct role/recipient/sender/actioner/signer refresh;
- one- and two-signer cases, including signer names without images;
- save/export/reopen persistence and preservation of field anchors/formatting.

Do not convert old symptoms into confirmed current defects unless reproduced. The current docs do not establish that all letter templates behave identically.

### Protection and Recovery

**Open / partially implemented.**
- Read-only/unknown requests fail closed: only exact root `status="edit"` is treated as editable; other states load read-only and skip open-time WordConfig writes while preserving incoming Word bytes.
- This is a defensive safety boundary, not proof of native password-on-explicit-edit parity. User acceptance still requires read-only letters to open without a password, remain uneditable, and request a password only on an explicit edit attempt; user-created editable letters must remain editable.
- Recovery baseline/save-capture and retention safeguards exist in code/tests. Installed picker restore, interrupted-session recovery, retention/discard behavior and target-VM acceptance remain open.
- PR #79 adds actionable Recovery restore errors but is still Draft/unmerged.

### LibreOffice profile and boot readiness

**Open / partially user-observed.**
- Issue #23 remains open: safely reusing the user's primary LibreOffice profile/settings, including saved interface mode, language and toolbars, requires target acceptance; do not replace this with a disposable profile or a dialog-suppression workaround.
- Issue #24 remains open but partially user-verified: the user reported one reboot after which the EMWAT service auto-started and the first tested Almas letter opened in Writer without manual service restart. Repeated letter requests, process/profile leak checks and a second reboot/first-request cycle remain outstanding.
- Service management UI, status reporting and orderly drain/stop must be tested on the installed Ubuntu desktop; do not confuse HTTP health with Writer/Almas readiness.

### Printer and scanner

**Partial implementation; hardware acceptance open.**
- The UI launches desktop printer/scanner tools; that is not integrated native SANE workflow parity.
- Native SANE/scan pipeline and printer compatibility work have separate contracts. Physical printer, scanner, duplex ADF and complete Almas method-registry acceptance are not claimed.
- Print-to-PDF is sufficient for the currently agreed non-hardware print acceptance; no physical device is required to proceed with core letter work.

## GitHub issue register — audited 2026-12-28

The repository has **10 open issues** and **2 recently closed issues** at this checkpoint. None of the open issues below is silently considered complete merely because related code or a PR exists.

### Open — product/release and user acceptance
- [#31 — per-letter signData and letterImages pipeline](https://github.com/meicamghe/EMWAT-Linux/issues/31): active signature/image release blocker. New native AddPicture and ImageEnIO findings narrow the Windows path, but Linux rasterization, same-document segment→Word→Writer anchor mapping and letterImages parsing remain incomplete.
- [#37 — read-only/protected letter semantics](https://github.com/meicamghe/EMWAT-Linux/issues/37): partially implemented fail-closed read-only gate; password-on-explicit-edit parity and paired fixture acceptance remain open.
- [#23 — primary LibreOffice profile/settings](https://github.com/meicamghe/EMWAT-Linux/issues/23): open; temporary per-letter profile still does not satisfy safe reuse of the user's real profile and saved preferences.
- [#24 — reboot/first-request repeatability](https://github.com/meicamghe/EMWAT-Linux/issues/24): one successful reboot/first-letter cycle is user-observed; repeat requests, leak checks and another reboot cycle remain outstanding.
- [#44 — public repository licensing/security/proprietary asset provenance](https://github.com/meicamghe/EMWAT-Linux/issues/44): open governance/security concern. No license or security contact should be invented; public asset rights and history-aware cleanup require explicit review.

### Open — runtime lifecycle and desktop responsiveness
- [#33 — exit systemd service after supervised bridge runtime failure](https://github.com/meicamghe/EMWAT-Linux/issues/33): source-audit finding remains open until the service supervisor failure path and exact-head tests are revalidated.
- [#35 — GTK stop/restart timeouts and graceful Writer drain](https://github.com/meicamghe/EMWAT-Linux/issues/35): open; stop/restart may wait for active documents and must not report a false timeout.
- [#39 — move systemd health/status polling off GTK main thread](https://github.com/meicamghe/EMWAT-Linux/issues/39): open; background polling and responsive UI acceptance are not recorded as complete.
- [#41 — terminate the complete EMWAT-owned LibreOffice process group](https://github.com/meicamghe/EMWAT-Linux/issues/41): open; per-document descendant/process-group cleanup is not proven.

### Open — separate research track
- [#3 — IGLZW32S TIFF LZW ABI/native decoder research](https://github.com/meicamghe/EMWAT-Linux/issues/3): open research track; explicitly not a release blocker unless the confirmed Linux image workflow requires this codec.

### Closed
- [#43 — clean integration branch and stacked PR reconciliation](https://github.com/meicamghe/EMWAT-Linux/issues/43): closed as completed on 2026-12-16. This closes the branch-creation/reconciliation task, not the integration PR or release gate.
- [#45 — narrow static reverse-engineering workflow triggers/artifact retention](https://github.com/meicamghe/EMWAT-Linux/issues/45): closed as completed on 2026-12-16.

**Issue hygiene finding:** all 10 open issues have no labels and no assignees in the current GitHub listing. The state split is coherent, but triage metadata is incomplete. Do not bulk-close issues #33/#35/#39/#41 based only on age; first verify the current source and acceptance evidence. The open issues were last updated between 2026-12-15 and 2026-12-18, so #24 and #31 in particular need a dated progress update reflecting the 2026-12-28 user test and native signature trace.


## Non-negotiable project constraints

- Native Linux product; no Wine runtime dependency.
- Never weaken loopback-only binding, parent-origin validation, session ownership or private staging permissions to hide a failure.
- Never infer signer identity or mutate an ambiguous Writer graphic.
- Do not leak document bodies, signature bytes, external parameter values or Almas origin into logs or public docs.
- Do not bundle LibreOffice or user fonts in the final offline package.
- Do not build/publish a final Linux package or release until the user explicitly authorizes it.
- Hosted CI, static reverse engineering and synthetic Writer fixtures do not substitute for real Almas/Ubuntu acceptance.

## Documentation authority

This document is the current consolidated status. `README.md`, `docs/PROJECT-STATUS.md`, `docs/SESSION-HANDOFF.md`, `docs/USER-ACCEPTANCE-AND-OPEN-ISSUES-2026-12-13.md`, and `docs/RELEASE-ACCEPTANCE-MATRIX.md` should link here and retain older dated material as history. Focused trace documents remain authoritative only for their specific technical evidence. Re-check GitHub before changing branch, PR, workflow or issue status.


## Documentation reconciliation validation — 2026-12-28 (latest update)

The documentation reconciliation was committed as docs-only changes on PR #81 branch head `9152ab2122777cfc70460ac9764c8ff9c873e1cd`. The previous code/evidence checkpoint remains `12f251a8370e8d8969617670cbf1cc76998d2bc9`; the reconciliation changed documentation files only and did not modify runtime source, tests, native code, workflows or packaging.

A fresh pull-request workflow cycle was triggered for the documentation head. At the latest poll, the signature contract, Python bridge, UNO and reverse-engineering trace workflows were queued; Debian package and Ubuntu offline-installer workflows were intentionally skipped. Do not claim the documentation head's fresh CI is green until those queued workflows finish. The earlier completed workflow evidence listed above applies to code head `12f251a8370e8d8969617670cbf1cc76998d2bc9`, not automatically to the newer docs head.

The new current-status document's internal Markdown links were checked against the branch tree; all five linked technical/workstream documents exist. The refreshed branch remains PR #81, Draft/open/unmerged. The integration branch and `main` were not modified by this documentation commit.


## Follow-on documentation commit and exact-head validation — 2026-12-28

The documentation reconciliation was extended after the initial commit `9152ab2122777cfc70460ac9764c8ff9c873e1cd`. The branch head immediately before this addendum was `f6c051055f46f6d781c61a55f209783964acf387`. The intervening commits only edited Markdown documentation; no runtime source, tests, native code, workflow definitions or packaging files were changed.

A fresh pull-request workflow cycle was present on that pre-addendum head:
- In progress: FieldId DOM crosswalk (`52266184597`), explicit FieldId trace (`52266184646`), signature XML trace (`52266184648`), ImageEnIO helper crosswalk (`52266184754`).
- Queued: WordXP COM helper (`52266184655`), Python bridge (`52266184657`), signData Range-bound trace (`52266184684`), signature contract tests (`52266184693`), Word print-refresh trace (`52266184729`), WordXP document dispatch (`52266184709`).
- Pending: LibreOffice UNO integration (`52266184628`).
- Intentionally skipped: Debian package (`52266184682`) and Ubuntu offline installer (`52266184605`).

These are not completed results. The latest documentation edit is also docs-only; re-query the PR head and Actions before attributing any workflow conclusion to it. The PR remains Draft/open/unmerged and no package was built.



## Runtime issue source re-audit — 2026-12-28 (supersedes earlier triage note)

The four runtime-lifecycle issues #33, #35, #39 and #41 were rechecked against the current `integration/reconcile-main-20261215` tree at `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`. This is integration-branch evidence, not proof that the changes are on `main`.

### #33 — supervised runtime failure
- Integration source `python/src/emwat_linux/service.py` contains a supervisor-state monitor and raises a non-zero runtime failure after the supervisor enters FAILED, while attempting orderly stop and restoring signal handlers.
- `python/tests/test_service.py` includes post-start failure and cleanup coverage.
- Python bridge transport workflow passed on the integration candidate SHA (pull-request event run queried on 2026-12-28).
- Remaining acceptance: controlled Ubuntu 26.04 serving-thread failure must prove systemd actually restarts the service. Keep issue open until release-branch integration and target acceptance.

### #35 — graceful Writer drain
- Integration source `python/src/emwat_linux/systemd_user_service.py` gives Stop and unhealthy-active Restart no client-side subprocess timeout; ordinary Start retains a bounded timeout.
- `python/tests/test_systemd_user_service.py` asserts these timeout contracts.
- GTK desktop smoke workflow passed on the integration candidate SHA.
- Remaining acceptance: live Ubuntu 26.04 test with an open Writer document must show responsive management UI and a successful Stop/Restart only after the document drains. Keep issue open.

### #39 — GTK background status polling
- Integration source `python/src/emwat_linux/gtk_desktop.py` queries controller state in a background worker, prevents overlapping polls, dispatches snapshots through `GLib.idle_add`, and gates widget updates on window lifetime.
- `python/tests/test_gtk_desktop.py` does not yet include focused tests for a deliberately blocked state query, single-flight polling, or suppression of late results after window close.
- GTK desktop smoke workflow passed on the integration candidate SHA, but this does not replace those targeted concurrency/lifetime tests.
- Keep issue open; add the focused tests before considering resolution.

### #41 — owned LibreOffice process-group cleanup
- Integration source `python/src/emwat_linux/libreoffice_adapter.py` launches a private session and signals only the Popen-owned process group, waits for descendants, escalates SIGTERM to SIGKILL when required, and retains a single-process fallback for injected factories.
- `python/tests/test_libreoffice_adapter.py` includes cleanup after the launcher exits while a child remains, SIGKILL escalation, and process/group ID correlation tests.
- LibreOffice UNO integration workflow passed on the integration candidate SHA.
- Remaining acceptance: repeated Ubuntu 26.04 document open/close must leave no EMWAT-owned descendants or UNO listeners and must not affect an unrelated desktop LibreOffice process. Keep issue open.

### Integration-candidate CI snapshot
For integration SHA `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`, the latest pull-request-event query returned successful runs for Python bridge transport, GTK desktop smoke test, LibreOffice UNO integration, native image core, and related integration checks. The push-event query returned Integration tree integrity success. Ubuntu 26.04 offline installer workflow failed; application Debian package workflow succeeded. These package workflow outcomes are historical CI facts only: **no final package or release is authorized**, and no package is to be built as part of this issue audit.

### GitHub issue comments
Dated source/test findings were posted to #33 (comment 8145899936), #35 (8145900627), #39 (8145901347), and #41 (8145902065). None of these issues was closed. This supersedes the earlier triage sentence that said their source implementations had not yet been revalidated; the target-VM acceptance gates above remain open.

The four focused fix branches are not to be merged blindly: they are historical/diverged work branches. The audited implementation is present in the integration tree; validate current PR ancestry and release-branch CI before any merge or closure decision.


## Exact PR-head correction — 2026-12-28 (supersedes earlier head snapshots above)

A fresh GitHub PR read after the later documentation corrections reports PR #81 at head `48eaa2a88b153cd0332c1e3184616cf248c59f7c`, base `integration/reconcile-main-20261215`, state open, Draft, unmerged, and `mergeable=true`. This supersedes the older PR head values and workflow snapshots earlier in this document. The immediately preceding head `df6c23a1fb2d6973088518948fe9d1e786ff5897` had 11 pull-request workflows queued/pending and both package-producing workflows intentionally skipped; those queued results are not validation of the newer documentation-only head. The exact-head workflow query for `48eaa2a88b153cd0332c1e3184616cf248c59f7c` returned no runs at the time of this update. Do not claim exact-head CI green until fresh runs complete. No package or release was built.

The 2026-12-28 native signData raster trace was also corrected: `ProcessWords` invokes ImageEn `TImageEnIO.LoadFromFileAuto` (dynamic method ID -20) after attaching the newly created TBitmap and before caption drawing/JPEG output. The accepted source image is therefore loaded before caption rendering. This supersedes earlier notes that source-pixel loading was not identified. It does not close Linux rasterizer parity or the accepted-path occurrence → Word InlineShape → Writer graphic-anchor mapping. Automatic Writer mutation remains disabled.

## Late 2026-12-28 parallel-trace checkpoint

- Latest docs/workflow head at this checkpoint: dbb56b68f550177401ebe77a183750cff8041364 (feature branch fix/signature-sign-data-path-contract-20261219).
- PR #81 remains open, Draft, unmerged, and GitHub currently reports mergeable=true. No merge was performed.
- The native signData path is now closed at the file/list/Word API boundary: accepted segment → temporary path → ImageEn LoadFromFileAuto → caption overlay → SaveToFileJpeg to same path → same accepted-path TStringList → Word Document.Range / Range.Get_InlineShapes / InlineShapes.AddPicture. This does not close Linux rasterization parity, exact successful Range bounds for each image, or the same-document Word InlineShape → Writer graphic anchor join.
- The separate letterImages producer now yields an object consistent with IXMLFieldsType and is passed to root TXMLWorddocumentType +0x68. Root Get_Fields is independently known at +0xBC, making +0x68 a strong setter candidate; helper 0x0044B568 still requires exact XMLRTL contract confirmation. Viewer +0x38 and filename-list consumer join remain open.
- Three further native trace documents were corrected to supersede stale no-loader/no-picture-consumer conclusions. The TWordViewer VMT workflow was changed to run on PR events and extended to trace helper 0x0044B568; its push-triggered run 52284449539 is queued on the immediately preceding docs/workflow head 5a07d73b7a77fcecfb35d61102f7a3c4aacabfa4. It has not yet produced an artifact.
- Exact-head CI for dbb56b68f550177401ebe77a183750cff8041364 has no runs at checkpoint time. Earlier workflows for head 7357c4e34c6b8be144911faa11903065e57c5a62 remained queued/pending; UNO run 52284197998 was cancelled. Do not claim current CI green.
- Debian package and Ubuntu offline-installer workflows were skipped on the earlier code head; no package, offline installer, or final release was created. Package creation remains prohibited until explicit user authorization.
- Production Writer graphic mutation remains disabled and signer identity is never inferred from order/index/size/technical labels.


## Live GitHub checkpoint — 2026-12-28 (later refresh)

- GitHub PR #81 currently reports head `cc11c9fe73a7afb5899ade387edd6f21263887c6`, base `integration/reconcile-main-20261215`, state open, Draft, unmerged, and mergeable=true. This supersedes the older SHA recorded in the earlier late-parallel checkpoint above.
- Fresh pull_request workflows for this exact head are queued/pending across signature contract tests, Python bridge transport, native Word/XML traces, and the TWordViewer VMT trace. LibreOffice UNO integration is pending. No exact-head success is claimed at this checkpoint.
- On this exact head, Ubuntu 26.04 offline installer run `52284849797` and Debian package run `52284849935` are both skipped. No package or release was created.
- The prior queued VMT run `52284449539` belongs to an earlier head and has no artifact yet; it is not evidence for the current head.
- The earlier source-load-negative paragraph in `WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md` is now explicitly marked superseded by the exact `LoadFromFileAuto` trace. No application code was changed in this checkpoint; production Writer graphic mutation remains disabled.


## Live exact-head checkpoint — 2026-12-28 (subsequent parallel refresh)

- A fresh GitHub read reports PR #81 head `48737a3b6eb1dda447b426d30d3345fa35a39802`, open, Draft, unmerged, and mergeable=true. This supersedes the older SHA values above.
- Exact-head pull_request workflows are queued: LibreOffice UNO integration, signature contract tests, Python bridge transport, and native traces for Word/XML/FieldId/StrToAlign/ImageEnIO/TWordViewer. The current poll does not provide successful conclusions for these runs; do not call the exact head CI-green.
- Debian package and Ubuntu offline-installer workflows are skipped on this head. No package or release was built.
- A review of the Range-bound source notes found an inaccurate summary bullet claiming both bounds were based on the same Field.Result.End. That wording is corrected in `WORD-GETXMLFIELDINFO-FIELD-RESULT-END-RANGE-ORIGIN-2026-12-28.md`: only the Start bound is traced to Field.Result.End + 1; the End bound comes from a separate interface path with a -0x2A adjustment and unresolved semantics.
- No runtime code was changed in this checkpoint. The Writer image-update path remains fail-closed; no signer identity is inferred from list order, image order, or technical indices.


## Exact-head parallel checkpoint — 2026-12-28 (after VMT workflow correction)

- Fresh PR #81 read: head `ae31163c48fb1f835d5f60304cd2fee07e779ac2`, base `integration/reconcile-main-20261215`, open, Draft, unmerged, and mergeable=true. No merge was performed.
- The VMT workflow was corrected in this head. The previous workflow traced the unrelated address `0x004C31F0` for the `+0x38` slot. The static candidate report records raw `+0x38 = 0x0F7C0000`; the workflow now traces that exact raw value with both TD32 procedure-range and PE-boundary tools. This does not validate the candidate VMT; the VMT self/class/parent and slot mapping remain subject to artifact inspection.
- Exact-head PR workflows currently include queued VMT, Python transport, FieldId DOM, Word print-refresh, StrToAlign/Range, ImageEnIO, WordXP dispatch/helpers, signature XML, and signature contract tests; UNO integration is pending. No completed success for these exact-head jobs was available in the poll. Do not claim CI green.
- Debian package and Ubuntu offline-installer workflows completed with conclusion `skipped`. No package or release was created.
- Re-read of `image_mapping.py` and its tests confirms range-based twin matching remains an inventory/review candidate only. Production adapter still does not apply staged signature graphics without a separate rasterized output and approved exact mapping. No signer identity is inferred from list order, image order, or technical indices.
- No runtime code was changed in this checkpoint; only the VMT analysis workflow changed. No package was built.


## 2026-12-29 follow-up — signData path, wrap selector, and VMT

Source branch: `fix/signature-sign-data-path-contract-20261219`  
PR: #81 (open, Draft)  
Code/test head for the CI results below: `22ece6c215cf49d5ab370207428bf11906d6ab54`  
Subsequent commits through `e5f17a65623ec1ce227ad228e4a32e8ce0269281` are documentation/comment-only; the latest PR head is `e5f17a65623ec1ce227ad228e4a32e8ce0269281`.

### Signature path identity closed at the native filename boundary

The corrected caller/callee stack map proves that `GetCaptionItemFont` passes the same `TStringList` it populated with accepted signData temporary paths to `GetXmlFieldInfo` as `[EBP+0x10]`. Each list item is fetched and converted to the AddPicture FileName. The current item from the same list is separately passed to `ProcessWords`, which saves its JPEG output to that path.

Proven static chain:

`accepted signData segment → temporary path list → ProcessWords → SaveToFileJpeg(same path) → GetXmlFieldInfo(same list) → Range.Get_InlineShapes → InlineShapes.AddPicture(FileName)`.

This supersedes the earlier claim that the ProcessWords path and AddPicture path were distinct/unmatched. It closes file-path identity, not Word Range normalization, Word InlineShape-to-Writer graphic identity, or signer identity. See `WORD-NATIVE-PICTURE-INSERTION-AND-SIGNDATA-RANGE-TRACE-2026-12-28.md`.

### Wrap-record selector is not proven to be TDirection

The exact `WrapText` producer trace (run `52470527233`, artifact `18123617748`) shows byte values `1` and `2` written into the first byte of eight-byte-stride fragment entries. `ProcessWords` reads that byte and passes it to `GetCaptionItems`, which compares it with `2`. Therefore that selector is wrap-record metadata, not established raw `TDirection`. The Delphi RTTI enum remains Unknown=0, RTL=1, LTR=2; the conversion between the enum and the fragment selector remains open. The resolver was not behaviorally changed; its docstring now explicitly distinguishes the two values.

### TWordViwer class metadata and Destroy target

The follow-up VMT trace (run `52472958899`, artifact `18125135446`) corroborates the concrete class reference and `Create` target. The method table names `0x004D1148` as `Destroy`; its body releases/clears owned fields and subobjects, supporting destructor semantics despite a conflicting TD32 symbol label. Positive slot `+0x38` remains unmapped, and the root Fields setter remains unresolved. See `WORDVIEWER-VMT-AND-ROOT-FIELDS-SETTER-RECHECK-2026-12-29.md`.

### Latest CI at this checkpoint

On head `22ece6c215cf49d5ab370207428bf11906d6ab54`:

- Signature image contract tests: success.
- Python bridge transport: success.
- TWordViewer VMT slot trace: success.
- WordXP document dispatch trace: success.
- Explicit FieldId contract trace: success.
- FieldId DOM crosswalk: success.
- Word field print-refresh trace: success.
- StrToAlign/Range-bound trace: success.
- ImageEnIO helper crosswalk: success.
- WordXP COM helper trace: success.
- Signature XML field trace: completed successfully (run `52930008274`, 37/37 steps); artifact metadata is available, but payload content has not been inspected.
- LibreOffice UNO integration: cancelled before a job was created (no test result).
- Debian package and Ubuntu 26.04 offline installer: skipped.

No merge, rebase, Debian package, offline installer, or Release was performed. The PR compare remains diverged (ahead 1089, behind 1); do not merge or rebase automatically.


### Follow-up CI refresh

The ImageEnIO helper crosswalk and WordXP COM helper trace subsequently completed successfully (runs `52473939823` and `52473939909`). The StrToAlign/Range-bound trace also completed successfully (run `52473940028`). The XML field trace remains in progress (run `52473940144`). LibreOffice UNO integration run `52473939860` was cancelled before a job was created, so it has no pass/fail result. PR #81 remains open Draft; latest head `e5f17a65623ec1ce227ad228e4a32e8ce0269281`, compare status diverged, ahead 1092 / behind 1, GitHub currently reports mergeable=true. No rebase or merge was performed.


## 2026-12-29 latest follow-up — GetXmlFieldInfo ABI and root XML interface

Latest PR #81 head: `7074708dd1fcc1a3bf74dce309739e393bbf57b8` (Draft/open). The documentation and trace-workflow changes after code/test head `2eb2c4d403123736a138e715057aab63a9f724fc` do not modify runtime source or tests.

### Correct native call-frame map

The completed XML trace at run `52473940144`, artifact `18126085911`, confirms the existing accepted-path-list identity:

- `GetXmlFieldInfo [EBP+0x8]` / `[EBP+0xC]`: Delphi open-array bound/data pair.
- `GetXmlFieldInfo [EBP+0x10]`: accepted-path `TStringList`, enumerated for AddPicture FileName.
- ECX saved at `[EBP-0x8]`: WordXP `Field` interface used by the `Field.Get_Result → Range.Get_End` bound chain.
- `[EBP+0x1C]`: separate `IXMLFieldType` stack interface.
- EDX saved at `[EBP-0x4]`: WordXP document interface.

The earlier caution about a possible wrong list offset was a temporary call-frame misread and is withdrawn. The original path-list proof remains valid: the same accepted-path list in `GetCaptionItemFont [EBP-0x24]` supplies the current `ProcessWords` input and is passed as `GetXmlFieldInfo [EBP+0x10]`, whose indexed item becomes the AddPicture FileName.

### Root document XML interface

The GUID at `LoadDocument 0x004B8348` resolves to IID `12f16c52-65a9-4a8d-b52b-8b9945407aa3`, `IXMLWorddocumentType` in `WordConfigRequestXML`, implemented by `TXMLWorddocumentType` (VMT `0x00474074`, interface VTable `0x00473F28`, IOffset `0x50`). This identifies `TWordViwer +0x40` as the root document interface. The methods behind slots `+0xAC` through `+0xCC` are now being traced from their adjustment-thunk targets; no property names are assigned until those bodies are verified.

### CI and integration state

- Signature image contract tests passed on code/test head `2eb2c4d403123736a138e715057aab63a9f724fc` (run `52481448825`).
- LibreOffice UNO integration passed on the same code/test head (run `52481448902`).
- Python bridge transport and native XML trace on that head were still in progress at the last poll.
- A fresh XML trace is queued/running for the newer trace workflow definition (run `52481991917`); it includes PE thunk-target tracing and TD32 body traces for the root-interface methods.
- Debian package and Ubuntu offline-installer jobs are skipped; no package or Release was built.
- PR #81 remains Draft/open. Latest comparison with `integration/reconcile-main-20261215` is diverged, ahead 1103 / behind 1; GitHub currently reports mergeable=true. No rebase or merge was performed.

Production Writer graphic mutation remains disabled until the same-document Word Range/InlineShape to Writer graphic anchor association is proven. The Linux rasterizer parity work remains open.


## 2026-12-29 exact-head crosswalk update (documentation head 90adea2c)

- Exact code/test head analyzed: `3e816112285e8a2d89685c768c17c650a26e42e4`.
- ImageEnIO/VCL crosswalk run `52482196614` completed successfully; artifact `18129260662`. It resolves `TCanvas.SetFont`, `TCustomCanvas.TextWidth`, `TCustomCanvas.TextHeight`, `TBitmap.GetCanvas`, and `TBitmap.Create` at the native import-thunk boundary. It did not resolve the `TImageEnIO` dynamic selector `SI=0xFFEC` or the canvas drawing VMT slot `+0x90`; no usable TBitmap/TCanvas/TFont/TStringList VMT candidate was recovered from the supplied PE image.
- Word Range-bound trace run `52482196729` completed successfully; artifact `18128956418`. It confirms distinct no-argument, one-argument, and two-argument wrappers for the document Range dispatch. Semantic Start/End order at `GetXmlFieldInfo` remains unproven; do not change offset/reversal behavior based on wrapper evidence alone.
- Signature image contract tests run `52482196635`: success. LibreOffice UNO roundtrip run `52482196728`: success.
- XML field contract run `52482196783` remains in progress. Steps 1–24 completed; step 25 (active Word field-name lookup and image-list consumer) is in progress. The currently available artifact is only the intermediate XML VMT-head snapshot `18128855619`; no final XML trace artifact yet.
- Debian package and Ubuntu offline-installer workflows are skipped. No package or Release was built.
- PR #81 remains Draft/open/unmerged. The two documentation-only commits `6b606b15ac5c344f4722968c8bc3900a6cdbdf96` and `90adea2c11241bc758b1fa43eff7198daf534826` record the exact-head findings; no production Writer graphic mutation was enabled.

The signature-image defect is **not yet closed**. The Linux adapter remains fail-closed until the dynamic ImageEnIO load method, canvas drawing method, Word Range bound semantics, and same-document Word InlineShape-to-Writer graphic anchor association are proven and regression-tested.


## Latest follow-up poll (2026-12-29 08:42 UTC)

- XML field contract run `52482196783`: steps 1–25 completed; step 26 (generic XML DOM thunks and actual `IXMLFieldType` accessors) is in progress. No final artifact yet.
- The Range diagnostic script `tools/trace_word_reversed_range.ps1` is intentionally diagnostic-only: without an independently observed XML End bound it uses a synthetic control and labels it as such. It does not claim that `n-42` is the native End formula and does not open/save any existing document.
- Latest documentation commit before this note: `cdabf63b8c129642652037250f31611f43f2a22d`. Branch comparison against `integration/reconcile-main-20261215` reports diverged, ahead 1107 / behind 1. No rebase or merge.


## 2026-12-31 follow-up — active XML trace and decoder test-gap audit

### Exact-head CI refresh

- PR #81 remains open/Draft/unmerged at head `f97e2ad0015bea7cdf089d293c14ea79f1cbf06a` at the time of this checkpoint.
- XML trace run `52936071410`, job `163890436956`, advanced to **27/36 steps**. Step 27, “Trace WordConfig and WordRequest XML field/collection methods”, is active; remaining work includes Word-side image-field dispatch/COM slots, TWordViwer XML field assignment, Range/AddPicture argument preparation, SetFieldValue conversion helpers, and raw XML/tokenizer constant layouts. Job log retrieval currently returns BlobNotFound, so this checkpoint uses job-step metadata only. Do not claim a trace result or artifact until upload/final completion is observed.
- Signature contract tests: 147 passed (run `52936071356`). Dedicated LibreOffice UNO lane: 56 tests passed (run `52936071255`). Python bridge: 576 tests, 20 skipped because optional GTK/LibreOffice integration dependencies are absent in that lane; diagnostics: 18 passed (run `52936071354`). ImageEnIO helper crosswalk: successful (run `52936071324`). Package and offline-installer jobs were skipped.

### Source/test audit — decoder parity remains an explicit coverage gap

Read-only inspection of `word_external_parameters.py` and `test_word_external_parameters.py` confirms the current implementation:

- Base64 mode uses Python `base64.b64decode(..., validate=True)`.
- URL mode uses `unquote_to_bytes(raw_segment.replace("+", " "))`, returning opaque bytes.
- The URL test covers only the ASCII example `A%2BB+C%20D → A+B C D`; the Base64 test covers ASCII payload bytes and 1024/1023-byte thresholds.
- There are no tests in this focused module for Persian/non-ASCII conversion, active ANSI code-page behavior, malformed UTF-8, malformed percent sequences, UnicodeString UTF-16 code-unit threshold boundaries, or the exact native UnicodeString→AnsiString→UTF8Decode conversion chain.

This is a test-coverage observation, not proof that Python's behavior is wrong for every payload. Native helper-body evidence at `0x004735D0` and the distinct `0x004735C4` wrapper still needs same-binary/input-provenance reconciliation. Do not change decoder or threshold based on this audit alone. Add differential fixtures only after the native byte/character conversion is independently resolved.

### Writer/signature safety boundary

The source still keeps raw staged SignData bytes distinct from a rasterized output path; the staged raw file is not accepted as a Writer graphic. The helper requires a distinct `rasterized_path`, and production mapping remains fail-closed pending a same-document ledger across raw split ordinal, accepted path, raster output, Word InlineShape/range, and Writer graphic anchor. `letterImages` remains a separate route. No raw document body or image bytes were inspected.

No runtime source or tests were changed. No package, installer, merge, rebase, or Release was created.


### Parallel trace follow-up — WordXP dispatch and TWordViewer VMT (2026-12-31)

- WordXP document dispatch run `52937681906`, job `163895797401`, completed **10/10**. Logs report 89 bounded GetXml/document-property slot callsites, 26 module-wide document-slot callsites, and 451 direct callsites for selected target `0x0042ABA0`. Selected `0x0042B55C`, `0x0042CA50`, `0x00431454`, and `0x004314D0` each returned zero direct callers in the bounded scan. These are callsite inventories, not semantic proof of the field consumer or image insertion mapping.
- TWordViewer VMT inspection run `52937681893`, job `163895797129`, completed **9/9**. Candidate slot +0x38 targets `0x0F7C0000` and rebased `0x00632DBA` had zero TD32 procedure matches; root-fields helper `0x0044B568` had zero direct callers in the bounded scan. Do not label these as a setter or image insertion method.
- These reports were reviewed through workflow logs only; artifact payloads were not downloaded or inspected. The current XML trace run `52937681869` remains active at 5/36 steps in the latest poll; the earlier run `52936071410` had reached 29/36. No new SignData-to-Writer identity proof is established.


## Exact-HEAD parallel CI continuation — 2026-12-31

This section supersedes earlier current-run status statements above. PR #81 HEAD `73780df64836027f2a303155bc20c0bd14f4f649` remains open, Draft and unmerged. On that exact HEAD:

- Signature image contract tests: 147 passed (run `52937980090`).
- Python bridge: 576 tests, 20 optional LibreOffice-dependent skips; diagnostics 18 passed (run `52937980119`).
- ImageEnIO, StrToAlign/Range, WordXP COM, WordXP document dispatch, Word field refresh, TWordViewer VMT, explicit FieldId, and FieldId DOM crosswalk workflows all completed successfully (runs `52937980132`, `52937980070`, `52937980152`, `52937980083`, `52937980105`, `52937980065`, `52937980176`, `52937980133`). These are bounded traces/crosswalks, not proof of the SignData-to-Writer graphic identity.
- XML trace run `52937980112`, job `163896793142`, is still active at “Trace generic XML DOM thunks and actual IXMLFieldType accessors”; subsequent XML/Word/Range/AddPicture/SetFieldValue steps remain pending.
- Dedicated UNO run `52937980081`, job `163902103284`, has installed Writer/Draw/Python UNO and verified the runtime; adapter unit and real UNO roundtrip tests remain active. No UNO pass count is claimed yet.
- Package and offline-installer jobs are skipped by design.

Active-job log retrieval returns BlobNotFound; state is based on GitHub job metadata only. No artifact payloads were downloaded. Keep Writer graphic mutation fail-closed and `letterImages` separate. No runtime code/test change, merge, package, installer, or Release was made.


## Dedicated UNO roundtrip result — 2026-12-31

The exact-head dedicated LibreOffice UNO run `52937980081`, job `163902103284`, completed successfully: **56 tests passed in 20.464s** after installing Writer, Draw and Python UNO and verifying the UNO runtime. Passing cases include RTL-caption Draw rasterization, real UNO bookmark range updates, legacy form-protection detection, loopback bridge document flow, independent two-signer cached INCLUDEPICTURE anchor mapping, and fail-closed multi-segment RTL mapping. Scope is Writer/UNO mechanics and test fixtures; it is not live Almas SignData→Word InlineShape→Writer anchor proof or pixel parity.

XML trace `52937980112` / job `163896793142` has 26 successful steps and is currently active at WordConfig/WordRequest XML field/collection methods. Remaining Word image dispatch, TWordViwer assignment, Range/AddPicture, SetFieldValue conversion and XML/tokenizer steps are not yet complete. Active log fetch returns BlobNotFound; status is based on step metadata only. Generic Python bridge remains 576 tests with 20 optional LO-dependent skips plus 18 diagnostics tests. Do not combine those counts with the separate 56-test UNO lane.

No artifact payloads were inspected. Writer graphic mutation remains fail-closed; no runtime source/test change, merge, package, installer, or Release was made.


### XML trace metadata refresh — 2026-12-31

XML run `52937980112`, job `163896793142`, now reports **27/36 successful steps**; WordConfig/WordRequest XML field/collection tracing remains active. The remaining steps cover Word-side image dispatch/COM, TWordViwer assignment, Range/AddPicture, SetFieldValue conversion and raw XML/tokenizer layouts. Active logs return BlobNotFound; this is step metadata only, not a completed semantic finding. The prior exact-head dedicated UNO result remains 56/56 passed. A new CI round has been triggered by documentation commits on the updated PR head; core tests and bounded traces are queued at the latest poll. No source changes or release/package actions.



### Current exact-head validation refresh — 2026-12-31

On PR #81 HEAD `386a51d4c82f1f46af9103422e0aa34a4759b10b`:

- Focused signature image contract workflow `52939977957`: successful.
- Dedicated LibreOffice Writer/Draw/UNO integration `52939977942`: **56 tests passed in 18.531s**. This is a fixture/mechanics result, not live Almas SignData-to-Writer graphic identity or pixel parity.
- Python bridge `52939977912`: 576 tests, 20 optional LibreOffice-dependent skips; diagnostics 18 passed.
- Word field refresh, WordXP dispatch/COM, ImageEnIO, StrToAlign/Range, and both FieldId trace workflows completed successfully. They provide bounded static inventories; do not interpret zero direct-callsite counts or candidate VMTs as proof of absence or semantic method identity.
- XML field trace `52939977915` remains active at 15/36 steps. No completed XML trace conclusion is claimed.
- Package and offline-installer workflows remain skipped by design.

The docs-only range is 45 commits ahead of code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a`, zero behind; only documentation files changed. No runtime code/test changes, artifact payload inspection, document body/image bytes, merge, package, installer, or Release. Writer graphic mutation remains fail-closed; `letterImages` remains separate.


### Exact-head CI and parallel trace refresh — 2026-12-31 (HEAD 7604a581)

PR #81 was rechecked at HEAD `7604a581e7d19d9181455362dd0ad0c12a1b5be1`; it remains open, Draft and unmerged.

- Focused signature image/Writer mapping contract suite: **147 passed** (run `52943611822`).
- Python bridge: **576 tests passed with 20 optional LibreOffice-dependent skips**; diagnostics **18 passed** (run `52943611843`). These skipped tests are not counted as a dedicated UNO result.
- WordXP COM helper, Word field print-refresh, TWordViewer VMT, WordXP document dispatch, explicit FieldId and FieldId DOM crosswalk runs completed successfully: `52943611846`, `52943611864`, `52943611794`, `52943611802`, `52943611764`, `52943611815`.
- XML field trace `52943611830` is active at XML interface helper import resolution; ImageEnIO crosswalk `52943611845` is active at ImageEnIO construction/processing helpers; StrToAlign/Range trace `52943611800` is active at ProcessWords text measurement/placement. No new semantic result is claimed from these in-progress runs.
- Dedicated UNO run `52943611829` has no job record yet; no result is claimed. Debian package and Ubuntu 26.04 offline-installer workflows `52943611823` and `52943611836` are skipped by design.
- The preceding ImageEnIO/VCL crosswalk `52941974498` completed 20/20 and uploaded artifact `18321026070`. Its bounded VCL230 candidate VMT target sweep did not identify TD32 method names or establish argument semantics, rasterizer pixel parity, or the same-document SignData-to-Writer anchor join. Logs and artifact metadata only were reviewed; payload was not downloaded or inspected.

Production Writer graphic mutation remains fail-closed; `letterImages` remains separate from SignData. The same-document privacy-safe ordinal ledger and real fixture/pixel-parity proof remain open. No runtime source/test change, merge, rebase, package, installer, or Release was made.


### Exact-head parallel trace refresh — 2026-12-31 (HEAD 6b02434b)

PR #81 remains open, Draft and unmerged at HEAD 6b02434bbe325697b0c77bf6666f332c195ed2f0 at the time of this checkpoint.

- Focused signature image/Writer mapping contract tests: **147 passed** (run 52943896132).
- Python bridge: **576 passed, 20 optional LibreOffice-dependent skips**; diagnostics **18 passed** (run 52943896159). The skipped tests are not a dedicated UNO result.
- StrToAlign/ProcessWords text measurement and placement trace completed successfully (run 52943896102, job 163916616150); all 12 reported steps completed. Artifact metadata: 18320762324 (806,974 bytes). Payload not downloaded or inspected; no additional rasterizer semantic or pixel-parity claim is made.
- ImageEnIO/VCL trace run 52943896143, job 163916615148, has 15 completed steps and is active at resolving ImageEnIO/VCL package VMTs from original BPLs. Its separate letterImages producer and the native signText/letterImages decoder crosswalk steps have completed, but no new output-format, page-order, or attachment conclusion is claimed.
- XML trace run 52943896067, job 163916615892, has 16 completed steps and is active at the native Word field-to-InlineShape update pipeline. Remaining steps include Word field update methods, InlineShapes consumers, AddPicture calls, the signData segment-to-temp-file helper, Range bounds and SetFieldValue conversion. No end-to-end mapping conclusion is claimed.
- Dedicated UNO run 52943896157 has no job record; no new UNO result is claimed. Package and Ubuntu offline-installer workflows are skipped by design.
- Active job log retrieval returns BlobNotFound; this checkpoint relies on step metadata. No artifact payload, document body, or image bytes were inspected.

The letterImages route remains separate from signData. Production Writer graphic mutation remains fail-closed pending the same-document raw-split → accepted-path → native raster output → Word InlineShape/range → Writer graphic-anchor identity ledger and real Almas fixture/pixel-parity proof. No runtime source/test changes, merge, rebase, package, installer, or Release were made.

### Follow-on exact-head poll — 2026-12-31 (HEAD 9417c5dd)

PR #81 is still open, Draft and unmerged at HEAD 9417c5dd6bca9c3148d82f0b2e3962ba6766f989.

- The exact-head focused signature contract suite completed: **147 passed** (run 52944648304).
- The exact-head Python bridge completed: **576 passed, 20 optional LibreOffice-dependent skips**; diagnostics **18 passed** (run 52944648248; diagnostic artifact 18322125700).
- WordXP document-dispatch trace completed (run 52944648266): bounded counts include 89 GetXml/document-property slot callsites, 26 module-wide document-slot callsites, and 451 direct references for target 0x0042ABA0. Other selected wrapper targets had zero direct callers in the bounded scan. This is inventory only; zero bounded callers does not establish semantic absence.
- TWordViewer VMT trace completed (run 52944648257): candidate parent slot +0x38 targets had zero TD32 procedure matches; no setter or image insertion method is identified. WordXP COM helper trace completed (run 52944648169); artifact metadata only, no semantic conclusion from aggregate candidate counts.
- Word field print-refresh trace completed (run 52944648244); artifact metadata only. It reports bounded collection/field-result/document dispatch inventories; it does not prove the live SignData-to-Writer anchor join.
- New exact-head XML trace run 52944648190 is at 6/36 completed steps, resolving XML interface helper imports. New ImageEnIO trace run 52944648197 is at 7/20, processing ImageEnIO helpers. New StrToAlign/Range trace run 52944648240 is at 5/11, measuring ProcessWords text. These are active and no conclusions are claimed from unfinished steps.
- The preceding XML trace run 52943896067 has advanced to 25/36 completed steps and is active at the Word field-name lookup/image-list consumer. Active log retrieval returns BlobNotFound; progress is based on job-step metadata only.
- Dedicated UNO run 52944648198 has no job record; no result is claimed. Debian package and Ubuntu offline-installer workflows are skipped by design.

Keep the completed ImageEnIO package-local VMT finding bounded: target addresses are resolved, but TD32 method names and argument/pixel semantics remain unavailable. Keep letterImages separate from signData, Writer mutation fail-closed, and do not inspect artifact payloads, raw document bodies or image bytes. No runtime source/test changes, merge, rebase, package, installer, or Release.

### Parallel trace poll — 2026-12-31 (latest metadata)

- Older XML trace run 52943896067, job 163916615892: **27/36 steps completed**. The active step is now `Trace WordConfig and WordRequest XML field/collection methods`; completed step metadata confirms that the bounded Word field-to-InlineShape update, InlineShapes acquisition/consumer, picture insertion interface, image-field routines, signData segment-to-temp-file helper, and IXMLFieldType accessor trace steps have run. Logs remain unavailable (`BlobNotFound`), so this is workflow-step progress only, not a semantic finding.
- Newer XML trace run 52944648190, job 163919104733: **11/36**, active at cross-checking TWordViwer class VMT and construction references.
- New ImageEnIO trace run 52944648197, job 163919103515: **8/20**, active at cross-checking ImageEnIO package import references.
- New StrToAlign/Range trace run 52944648240, job 163919103438: **6/11**, active at record/Variant/OleVariant helper analysis.
- Dedicated UNO run 52944648198 still has no job record. Do not claim a new UNO test result.

Step names and completion status are not proof of call argument values, per-entry image identity, actual raster output, or same-document Writer anchor mapping. Keep Writer mutation fail-closed and keep letterImages separate from SignData. No artifact payload, document body, or image bytes inspected.

### Exact-head validation and PR-base reconciliation — 2026-12-31 (HEAD 96917ef1)

PR #81 remains open, Draft and unmerged. Exact current PR metadata reports base branch `integration/reconcile-main-20261215` at `ee422b65ee2eb40d9b71846826fb84aa8c908b26`, head `96917ef17adb83d3cfaa9d6d9d62969b59ff26c8`, **1,440 commits**, **165 changed files**, +22,693/-328. This differs from earlier comparisons made against internal code/test checkpoint `386a51d4...` (which measured only incremental commits after that checkpoint). Do not describe that internal comparison as the PR's total ahead/behind count. The base/branch divergence needs a separate history/PR hygiene review; no rebase, base change, or merge was attempted.

Exact-head CI on `96917ef1...`:
- Signature image contract suite: **147 passed** (run 52945102639).
- Python bridge: **576 passed, 20 skipped** because LibreOffice integration dependencies are absent; metadata diagnostics **18 passed** (run 52945102660; artifact metadata 18320653393). No dedicated UNO pass is claimed.
- Word field print-refresh trace completed (run 52945102596; artifact 18322165452, 136,551 bytes). Bounded inventory: FillMSWFields has 4 direct callers; FillImgFldsForPrint and AddImagesToDoc each have 1; GetCaptionItemFont has 1; GetXmlFieldInfo has 3; FillImageField has 2; Fields collection slots total 151 callsites, Field.Result slots 271, Document dispatch slots 15. These are static inventories and do not establish the per-image filename/InlineShape/Writer-anchor identity join.
- FieldId DOM crosswalk completed (run 52945102591; artifact 18321847226, 120,863 bytes): getter/setter procedure targets each had one matching procedure; bounded direct-caller scans for concrete FieldId accessors returned zero. Generic DOM thunk 0x0044B488 has 123 bounded direct callsites; this does not prove FieldId is the signature insertion cause.
- Explicit FieldId contract trace completed (run 52945102573; artifact 18321776176). It again found one procedure match for the concrete getter/setter bodies and zero bounded direct callers for those methods; no runtime DOM read/write fixture is established by this static scan.
- WordXP document dispatch completed (run 52945102609; artifact 18321471429): 89 GetXml/document-property slot callsites, 26 module-wide document-slot callsites, and 451 direct references to 0x0042ABA0; selected other wrapper targets have zero bounded direct callers. Inventory only.
- TWordViewer VMT trace completed (run 52945102890; artifact 18321895991): candidate +0x38 target scans still yield zero TD32 procedure matches; no setter/image-insertion method is identified.
- XML trace run 52945102681 is active at 5/36; ImageEnIO run 52945102769 at 7/20; StrToAlign/Range run 52945102602 at 6/11; WordXP COM helper run 52945102717 active; UNO run 52945102575 is pending without job records. Debian package and Ubuntu 26.04 installer are skipped by design.

Only logs and artifact metadata were reviewed; no artifact payloads, raw document bodies, or image bytes were inspected. Keep letterImages separate from signData and production Writer mutation fail-closed. No runtime/test source changes, merge, rebase, package, installer, or Release.

### Exact PR-head parallel refresh — 2026-12-31 (HEAD 64d390d0)

PR #81 is still open/Draft/unmerged. Its actual base is `integration/reconcile-main-20261215` at `ee422b65ee2eb40d9b71846826fb84aa8c908b26`; GitHub compare against that base reports 1,442 commits ahead, 0 behind, and 165 changed files. The earlier small ahead count was only relative to internal checkpoint `386a51d4...`; it is not the PR total. The base/head history is an audit concern, not an instruction to rebase or retarget; neither was changed.

Exact-head CI/trace results at `64d390d0e4465a9851bd256649a55bbcdeffc58c`:
- Signature image contract suite run `52945419351`: **147 passed**.
- Python bridge run `52945419343`: **576 passed, 20 skipped** (optional LibreOffice integration dependencies absent); diagnostics **18 passed**. Artifact metadata `18321771391` only.
- FieldId DOM crosswalk run `52945419304` completed. Concrete getter/setter procedure targets each resolve to one procedure; bounded direct caller scans for those accessor bodies are zero. Generic DOM helpers have many callers (e.g. `0x0044B488` 123; `0x00403480` 1,396), but those generic counts do not prove FieldId use in the signature path. Artifact metadata `18321712806` only.
- Explicit FieldId contract run `52945419431` was previously reported in progress; later same-head dedicated run `52945419304` completed. No runtime DOM read/write fixture or causal link to signature insertion is established.
- WordXP document dispatch run `52945419332` completed: 89 GetXml/document-property slot callsites, 26 module-wide document-slot callsites, target `0x0042ABA0` has 451 direct references; selected other targets have zero bounded direct callers. Artifact metadata `18321628122` only; inventory, not semantics.
- TWordViewer VMT run `52945419326` completed: candidate parent slot `+0x38` target procedure scans return zero TD32 matches; concrete `TWordViewer` constructor/destructor-related targets have one procedure match each, with one direct caller for the constructor candidate and zero for destructor candidate. Root-fields setter helper candidate has no matching procedure and zero bounded direct callers. Artifact metadata `18321971398` only. No setter or image insertion method identified.
- WordXP COM helper run `52945419302` completed. Its bounded inventory reports 293 indirect-slot callsites, 500 candidate VMTs, 168 interface entries, 128 RTTI hits, and 27 module-wide slot callsites in the selected range. Numerous candidate helper bodies each match one TD32 procedure while many selected candidate addresses have zero direct callsites. These counts are structural candidates only; raw bytes remain authoritative and decoded strings/GUIDs are candidate interpretations. Artifact metadata `18320649442` only.
- XML run `52945419402` is 6/36, active resolving XML interface helper imports; ImageEnIO run `52945419286` is 8/20, active at package import cross-check; StrToAlign/Range run `52945419371` is 6/11, active at Variant/OleVariant helpers. UNO run `52945419273` has no job record. Debian package and Ubuntu 26.04 installer workflows remain skipped by design.

These bounded scans do not establish the same-document per-entry `signData` → Word InlineShape → Writer graphic anchor identity. Do not use aggregate call counts as proof of semantic use. Keep `letterImages` separate from `signData`; keep production Writer mutation fail-closed. No artifact payloads, document bodies, or image bytes were inspected. No runtime/test source edits, rebase, merge, package, installer, or Release.

### StrToAlign/ProcessWords helper trace completed — 2026-12-31

Run `52945419371`, job `163921683389`, completed successfully (12/12). Artifact metadata only: `18322460370`, 806,974 bytes; payload not inspected. New bounded inventories: text-measure helper reference scan 0 matches; text-extent helper 1; StrToAlign dynarray typeinfo pointer refs 7; TCaptionItem dynarray 10; FieldsList 4; ImgFieldsList 4; TCaptionItem static/debug type-table refs 0; WordXP Range/TextFrame slots 85; WrapRecord producer `0x004C468C` one procedure match/one caller; character-class target `0x00403220` zero TD32 procedure matches/three bounded callers; WrapText dynarray typeinfo refs at `0x004B0B00`=7, `0x004B0C10`=4, `0x004B0C48`=5. These are bounded inventories, not proof of line-break, bidi, pixel, or Writer-anchor semantics. Existing CharInSet byte-width mismatch finding remains; no renderer behavior changed.

Current parallel jobs: XML run `52945419402` is 9/36 at concrete XML field/caption VMT heads; ImageEnIO run `52945419286` is 15/20 at original BPL VMT resolution; UNO still has no job record.

### ImageEnIO/VCL and letterImages trace completed — 2026-12-31

Run `52945419286`, job `163921682673`, completed successfully (21/21). Artifact metadata only: `18321214656`, 631,370 bytes, SHA-256 `988ab6bcf1ab41c037b2f935106594ce105f8423a2e03d842fc5433fcd93b40a`; payload not downloaded or inspected.

Additional bounded inventory on this run:
- ProcessWords image-loader helper target `0x00401140`: 42 direct callsites in the bounded scan.
- WordDocument Range wrapper candidate: zero direct callsites in the bounded scan; this does not prove runtime absence.
- `letterImages` helper candidates: `CreateImageFile` at `0x004A0A68` one matching procedure/one caller; candidate addresses `0x004AFE88` one caller, `0x004AFEB8` seven, `0x004AFF08` two, `0x004AFF10` one; separate letterImages candidates `0x004A0148` two callers, `0x004A017E` zero, `0x004A0E88` one, `0x004A0BA8` one, `0x004A0C08` zero. Address-level candidate inventories only; no method/file-format semantics inferred.
- Five decoder pointer scans (targets `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, `0x00455314`) again returned zero bounded PE pointer matches.
- Original package VMT slots again resolve to TCanvas `+0x90→0x509705D4`, `+0x8C→0x50970810`, `+0x6C→0x509703DC`, `+0x38→0x5096FC78`; TBitmap `+0x6C→0x50978410`, `+0x38→0x50977C98`. TD32 signatures were not recovered and indirect import targets were not recovered; method names/argument/pixel semantics remain unresolved.

This run strengthens the bounded separation of letterImages helper inventory from SignData ProcessWords/JPEG work. It still does not prove actual runtime arguments, image format, pixel output, per-entry order, or same-document Writer anchor identity. Keep the routes separate and production Writer mutation fail-closed.

## 2026-12-31 parallel trace refresh (run set 52946128xxx; HEAD be6dbced45d96459190e0c40d42c9b32e28ffce6)

A fresh set of parallel GitHub Actions jobs completed on the recorded PR HEAD. These results are distinct from the earlier 64d390d code/test checkpoint.

- Python bridge run 52946128547: 576 tests executed, 20 skipped because GTK 4 / PyGObject or LibreOffice integration dependencies are absent in the runner; therefore 556 passed. The separate diagnostics suite reports 18 passed. Package/installer builds were not run.
- Focused signature/Writer contract run 52946128779: 147 passed.
- WordXP COM helper run 52946128696: completed. Bounded inventory: 293 indirect-slot callsites, 500 candidate VMTs, 168 interface entries, 128 RTTI hits, and 27 module-wide slot callsites in the selected range. These are inventory counts, not proof of a live signature-path COM identity or per-entry image order.
- FieldId DOM crosswalk run 52946128633: completed. Generic DOM thunk 0x0044B488 has 123 bounded direct callsites; 0x0044B4D8 has 42; 0x00403480 has 1,396. Concrete getter/setter candidates each match one TD32 procedure, while their bounded direct-caller scans are zero. Generic thunk counts do not establish FieldId-specific runtime use.
- Explicit FieldId contract run 52946128817: completed. Concrete accessor candidates have procedure matches, but no direct callers were found in the bounded scans; no runtime DOM read/write fixture or causal signature-path link was established.
- Word field refresh run 52946128649: completed. Bounded inventories: Word Fields collection 151 callsites, field-result slots 271, document-dispatch slots 15. GetXmlFieldInfo at 0x004BCA88 has one TD32 procedure match and three direct callers; FillTextField at 0x004BC980 has one procedure match and nine direct callers; FillImageField at 0x004BC30C has one procedure match and two direct callers. These counts do not establish the signature image's native InlineShape occurrence or Writer anchor.
- WordXP document dispatch run 52946128627: completed. GetXml/document-property slot inventory 89 callsites; selected module-wide document slots 26; target 0x0042ABA0 has 451 bounded direct references. Inventory only.
- StrToAlign / Range run 52946128553: completed. StrToAlign dynarray TypeInfo pointer refs 7; TCaptionItem 10; FieldsList 4; ImgFieldsList 4; WordXP Range/TextFrame slot inventory 85; WrapRecord producer at 0x004C468C has one matching procedure and one direct caller; character-class helper 0x00403220 has three bounded callers but no matching TD32 procedure signature. WrapText dynarray TypeInfo refs: 0x004B0B00=7, 0x004B0C10=4, 0x004B0C48=5.
- ImageEnIO/VCL run 52946128650: completed successfully. Artifact metadata only; no binary payload was downloaded or inspected. It re-confirmed the separate letterImages helper inventory and package-local VCL/Graphics VMT targets, but did not resolve method names, argument semantics, pixel ownership, or per-entry ordering.
- XML field-contract run 52946128623 remained in progress at the last poll; do not treat it as complete.

The new run set does not close the privacy-safe same-document ordinal ledger (raw SignData split -> accepted temp path -> ProcessWords output -> Word InlineShape occurrence/range -> Writer graphic anchor). Keep letterImages separate from SignData and keep production Writer graphic mutation fail-closed until that join is proven.

## Exact-head CI refresh — documentation head f79aee872644a4e7d9a7c670aa16d960ad43295d (2026-12-31)

Fresh PR workflows were dispatched against this exact documentation head; keep these statuses distinct from the preceding be6dbced analysis head.

Completed:
- Signature image contract tests run 52947323848: 147 passed.
- Python bridge transport run 52947323878: 576 tests executed, 20 skipped because GTK 4 / PyGObject or LibreOffice integration dependencies are absent in this runner (556 passed); separate local diagnostics suite 18 passed. The 20 skips include real UNO, Draw rasterization, Writer insertion, profile lifecycle, and protection integration cases, so this run does not validate those behaviors.
- TWordViewer VMT slot trace run 52947323874: completed successfully. Candidate +0x38 targets still have zero matching TD32 procedures; constructor candidate one procedure match/one direct caller; destructor candidate one procedure match/zero bounded direct callers; root-fields setter helper zero procedure matches/zero direct callers.
- WordXP document dispatch run 52947323949: 26 selected module-wide document-slot callsites; 89 GetXml/document-property slot callsites; target 0x0042ABA0 has 451 bounded direct references. Inventory only.
- Word field print-refresh run 52947323858: completed. GetXmlFieldInfo 0x004BCA88 one procedure match/three direct callers; FillTextField 0x004BC980 one/nine; FillImageField 0x004BC30C one/two. Word Fields collection 151 callsites; field-result slots 271; document-dispatch slots 15. StringList item-conversion helper 0x00401358 has 91 direct callsites in its bounded scan; this does not identify the receiver's list or prove path-list identity.
- FieldId DOM crosswalk run 52947323853: completed. Generic DOM thunk 0x0044B4C0 119 direct callsites, 0x0044B4D8 42, 0x00403480 1,396, 0x0044B488 123. Concrete WordConfig/WordRequest getter/setter candidates each match one procedure; bounded direct-caller scans are zero.
- Explicit FieldId contract run 52947323887: completed. Getter/setter candidates each match one procedure; their bounded direct callers remain zero. Generic DOM thunks do not prove FieldId-specific runtime use.

In progress at last poll:
- XML field trace run 52947323923: completed initial XML getter/consumer inventory; resolving XML interface imports and continuing native Word field-to-InlineShape pipeline.
- WordXP COM helper run 52947325233: tracing Delphi COM helper implementations.
- ImageEnIO/VCL run 52947323875: completed Canvas/GDI helper-chain and VMT ownership steps; tracing ImageEnIO construction and processing helpers.
- StrToAlign/Range run 52947323855: completed StrToAlign/ProcessWords text-measurement stages; tracing record, Variant, and OleVariant helpers.
- LibreOffice UNO run 52947323907: pending with no job record at last poll.
- Debian package and Ubuntu 26.04 offline installer workflows are skipped by design.

This head has no proof yet of native output-path identity with AddPicture filenames or same-document Writer graphic anchor identity. Keep letterImages separate from SignData; do not enable production Writer graphic mutation. No package, installer, merge, rebase, or release.

### Follow-up poll — current-head parallel traces (2026-12-31)

- WordXP COM helper rerun 52947325233 completed successfully on source head f79aee872644a4e7d9a7c670aa16d960ad43295d. It reproduced the bounded inventory: 293 indirect-slot callsites, 500 candidate VMTs, 168 interface entries, 128 RTTI hits, and 27 selected module-wide slot callsites. Artifact metadata: ID 18322861820, 327,022 bytes, SHA-256 be70c14433fe6b01706cc12c5e72b8796f7ecacea10a147d11feec38c7f485a3. Payload was not downloaded or inspected.
- XML field trace 52947323923 remains in progress; import and inline-picture method stages completed, and the job is tracing XML field-type interface getters.
- ImageEnIO/VCL trace 52947323875 remains in progress; Canvas +0x90/GDI helper chain, external VMT ownership and ImageEnIO construction/processing stages completed; package import cross-check is active.
- StrToAlign/Range trace 52947323855 remains in progress; StrToAlign, ProcessWords measurement/placement stages completed; record/Variant/OleVariant helper stage is active.
- UNO run 52947323907 remains pending with no job record. No UNO integration result is inferred.

### Completed parallel traces — follow-up 2026-12-31 (source head f79aee872644a4e7d9a7c670aa16d960ad43295d)

**ImageEnIO/VCL helper crosswalk** — run 52947323875 completed successfully:
- Rechecked letterImages route separately: 0x004A0E88 and 0x004A0BA8 each match one TD32 procedure and have one bounded direct caller; 0x004A0C08 matches one procedure and has zero bounded direct callers; 0x004A017E has zero bounded direct callers. These findings concern the letterImages path only and must not be merged into SignData.
- Native decoder candidates 0x004735D0, 0x004735C4, 0x0045518C, 0x00455108, 0x00455314 each produced zero recovered pointer references in the selected crosswalk; this does not negate earlier instruction-level branch evidence.
- ImageEnIO method-reference crosswalk found one reference each for TImageEnMIO.LoadFromFileAuto, GetParams, SaveToFile, TImageEnIO.SetAttachedBitmap, SaveToFileJpeg, TIOParamsVals.SetDpi, and TImageEnIO constructor. Reference counts alone do not establish SignData execution or pixel ownership.
- Package-local VMT resolution re-confirmed Canvas targets: TCanvas slots +0x90 -> 0x509705D4, +0x8C -> 0x50970810, +0x6C -> 0x509703DC, +0x38 -> 0x5096FC78; TBitmap +0x6C -> 0x50978410, +0x38 -> 0x50977C98. Method names/argument semantics remain unresolved.
- Artifact metadata only: ID 18321323967, 631370 bytes, SHA-256 3086a91052a9ea95bc44ff3b139844b17ac47209d626529479862839a4f0abd7. Binary payload not downloaded or inspected.

**StrToAlign / Word Range bounds** — run 52947323855 completed successfully:
- Confirmed TypeInfo references: StrToAlign dynarray 7; TCaptionItem 10; FieldsList 4; ImgFieldsList 4.
- WordXP Range/TextFrame slots: 85 bounded callsites.
- WrapRecord producer 0x004C468C: one matching TD32 procedure and one bounded direct caller.
- Character helper 0x00403220: three bounded direct callers and no matching TD32 procedure signature.
- WrapText TypeInfo references: 0x004B0B00 7; 0x004B0C10 4; 0x004B0C48 5.
- This remains static inventory; it does not establish final line-break, bidi shaping, glyph order, or pixel parity.
- Artifact metadata only: ID 18322532300, 806974 bytes, SHA-256 42d18677da83a014113adb9780f287a2b9e56b8c498bfbc6d87b3c477b027360. Binary payload not downloaded or inspected.

**XML field trace** — run 52947323923 remains active. Completed interface-helper import resolution, inline-picture method enumeration, TDocumentCProperty field-list layout, TWordViewer VMT/construction cross-check, IXMLFieldType/IXMLAttributeType property accessors, LoadDocument collection-vs-field dispatch, and TDocumentCProperty/XML-field VMT accessor stages. Current active stage is native Word field-to-InlineShape update pipeline. Job log fetch at this poll returned BlobNotFound; no final-stage result inferred.

No finding above closes the same-document SignData output filename -> native InlineShape occurrence/range -> Writer graphic anchor mapping. Keep Writer mutation fail-closed; no package, installer, merge, rebase, or release.


### 2026-12-31 XML trace poll — stages 28–29 completed

- Live run `52947323923`, job `163928028377`: stage 28 (WordConfig/WordRequest XML field and collection methods) and stage 29 (Word-side image-field dispatch and COM slots) completed successfully.
- Stage 30 (TWordViwer XML interface field assignment path) is currently in progress. Stages 31–33 (Range/AddPicture arguments, SetFieldValue encoding helpers, and raw XML/tokenizer string layouts) remain pending; artifact-upload stage has not run.
- Run remains `in_progress`; no final trace result is inferred. Job-log endpoint still returns Azure `BlobNotFound`, so this poll relies on GitHub job step status only.
- Artifact metadata refreshed: `emwat-xml-vmt-heads`, ID `18323160418`, 29,607 bytes, SHA-256 `5791088414bf41a27b3f6c8e24530cb4a926d2459edf30a42cc43d3358a455a7`. Payload was not downloaded or inspected.
- PR #81 remains open, Draft, and unmerged; branch `fix/signature-sign-data-path-contract-20261219`, PR head `00233b3884182d60ab59a84ee86d99bef2fb3e65`, base `ee422b65ee2eb40d9b71846826fb84aa8c908b26`. The workflow's source snapshot is `f79aee872644a4e7d9a7c670aa16d960ad43295d`, distinct from the current PR head.
- Completion of stages 28–29 does not prove per-entry JPEG filename identity through ProcessWords → Word InlineShape/Range → Writer anchor. Keep Writer graphic mutation fail-closed; no package, installer, merge, rebase, or Release.


### 2026-12-31 XML trace poll — TWordViwer interface assignment complete

- Live job `163928028377` in run `52947323923`: stages 28 (WordConfig/WordRequest XML methods), 29 (Word-side image-field dispatch/COM slots), and 30 (TWordViwer XML interface field assignment path) are now complete successfully.
- Stage 31, resolving Range bounds and AddPicture argument preparation, is active. Stages 32 (SetFieldValue encoding helpers) and 33 (raw XML/tokenizer constants) remain pending; artifact upload has not run.
- The workflow definition shows stage 31 will trace the Variant/String helper candidates, the `GetXmlFieldInfo` procedure, and indirect-call slots around Range, InlineShapes, and AddPicture. This is the analysis plan, not yet a result about argument values or insertion bounds.
- Job-log retrieval continues to return Azure `BlobNotFound`; no conclusions are inferred from unavailable logs. Run remains in progress.
- The current PR head after the sequential documentation commits is `ffc94ed8ed6dcc7746a9992f395f1f0f507f51b7`; workflow source snapshot remains `f79aee872644a4e7d9a7c670aa16d960ad43295d`. PR #81 remains open, Draft, and unmerged.
- The separate IGLZW32S report remains an ABI-research track: export ABI, bit-order flag mapping, and callback ownership are still unverified. No decoder implementation is justified yet; keep TIFF LZW isolated from the SignData JPEG path.
- No stage above proves the same-document ordinal join from SignData segment through ProcessWords output, Word InlineShape/Range, and Writer graphic anchor. Keep Writer mutation fail-closed; no package, installer, merge, rebase, or Release.


### 2026-12-31 XML trace poll — Range/AddPicture stage completed

- Job `163928028377`, run `52947323923`: stage 31 (Range bounds and AddPicture argument preparation) completed successfully. Stage 32 (SetFieldValue encoding conversion helpers) is now active; stage 33 (raw XML/tokenizer string constant layouts) and artifact upload remain pending.
- Stage completion is based on GitHub Actions step status. The job-log endpoint still returns `BlobNotFound`; no detailed helper names, argument values, or encoding conclusions are claimed from the step status alone.
- The only current run artifact remains `emwat-xml-vmt-heads` ID `18323160418` (29,607 bytes, SHA-256 `5791088414bf41a27b3f6c8e24530cb4a926d2459edf30a42cc43d3358a455a7`). No payload downloaded or inspected.
- UNO run `52947323907` currently returns no jobs; no UNO pass/fail result is inferred.
- This still does not prove same-document SignData output → Word InlineShape/Range → Writer graphic anchor identity. Keep Writer mutation fail-closed; no package, installer, merge, rebase, or Release.


### 2026-12-31 completed XML field / SetFieldValue trace refresh

- The PR-triggered XML trace run `52947323923` / job `163928028377` has now completed successfully: all 34 workflow steps and the job itself report `success`. The checkout was the PR merge snapshot `6faf7083d3c859566f04792493c6e9c8b06d55d1`, which merged source head `f79aee872644a4e7d9a7c670aa16d960ad43295d` into integration base `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`; do not describe this as validation of the later documentation-only PR head.
- Steps 32 and 33 completed: SetFieldValue encoding-helper procedure/caller/PE-target reports were generated, and the raw constant-layout dump was generated. The workflow log records **735 files** in the uploaded artifact. These are collection/completion facts only; the artifact payload has not been downloaded or inspected, so no new ANSI-code-page, malformed-input, tokenizer-literal, or decoder-parity conclusion is claimed from the generated files.
- Artifact `emwat-signature-xml-trace`, ID `18323635801`, size **1,550,249 bytes**, SHA-256 `9583a95757a23910ba2efa94ed45f896817bfce9de35fd96880be5f847f789ea`; metadata/logs only. Retention expiry reported as 2027-03-31.
- This closes the workflow execution gap, not the technical acceptance gap. The native UTF-16 length gate, URL conversion chain, Base64 selector path, active ANSI code page, malformed UTF-8 behavior and Unicode-to-file-byte representation still require content-level evidence and boundary fixtures. Same-document SignData segment → Word InlineShape → Writer anchor identity and Linux rasterizer parity remain unproven. Keep Writer mutation fail-closed.
- PR #81 remains open/Draft/unmerged. No package, installer, merge, rebase or release was created.


### PR/base divergence audit — 2026-12-31 (after XML trace docs)

- Live PR #81 metadata: head `0be71c9a13b177b6a23aece16f861a9d3c203e8a`, base branch `integration/reconcile-main-20261215`, PR state open/Draft/unmerged, mergeable flag true, 167 changed files, 1,468 commits.
- A fresh compare against the current integration branch reports `diverged`: PR head is **1,468 ahead and 1 behind**; merge base remains `ee422b65ee2eb40d9b71846826fb84aa8c908b26`, while the current integration branch tip is `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`. The one-commit difference from the old merge base to integration tip has no file diff in GitHub's compare response.
- Do not rebase, retarget, merge, or otherwise reconcile this automatically. Preserve the user's no-rebase/no-merge constraint; review the one-commit base movement separately before any future integration decision.
- Documentation-head validation wave for head `0be71c9a13b177b6a23aece16f861a9d3c203e8a` has been created; at latest poll the signature contract, Python bridge, ImageEnIO, XML trace and related static traces were queued/in progress, and UNO had no job record. Package and offline-installer jobs were skipped by design. Do not claim this head is green until the runs finish.


### Exact-HEAD XML trace completion — 2026-12-31 (PR HEAD ff64c88e)

- Run `52949992210`, job `163937000575`, completed successfully; GitHub reports 37 successful steps and no failed steps. This is the validation wave triggered by PR head `ff64c88e341114ed9e817d6c73c73567e3b58d8e`.
- Stages 31–33 completed: Range bounds/AddPicture argument-preparation inventory; SetFieldValue encoding-helper procedure/caller/PE-target reports; and raw XML/tokenizer constant-layout report generation. The workflow uploaded 735 files.
- Artifact `emwat-signature-xml-trace`: ID `18324750574`, 1,550,249 bytes, SHA-256 `71c6860cc7a775fb88c71bb797e684a493c191d6727ec17743df2e5d421956ee`; expiry 2027-03-31. Artifact metadata and job logs only; payload was not downloaded or inspected.
- The SetFieldValue helper inventory reports direct caller counts including `0x004012F8: 155`, `0x00401348: 110`, `0x00401248: 71`, `0x00403248: 59`, `0x00403268: 36`, `0x00401488: 3`; decoder/helper candidates include `0x00455314: 3`, `0x00455108: 4`, `0x004551FC: 1`, `0x004735C4: 3`, `0x004735D0: 14`, and `0x004738CC: 1`. These are bounded static caller counts, not proof of runtime path, helper semantics, active ANSI code page, malformed-input behavior, or decoder parity.
- The raw constant-layout generation targeted `0x004BFEE8`, `0x004BFF0C`, `0x004C49A8`, `0x004C49AC`, and `0x004C49CC`; values in the generated report were not reviewed.
- This closes execution of the XML trace on this validation wave, not the same-document SignData segment → ProcessWords output → Word InlineShape/Range → Writer graphic-anchor identity join. Keep Writer mutation fail-closed. UNO run `52949992204` remains pending with no job record; package and offline-installer workflows were skipped by design. No merge, rebase, package, installer, or Release.

### Exact-HEAD parallel trace closure — 2027-01-01 (PR #81 HEAD 9528599044)

Live PR metadata confirms head `9528599044d11e6f9ea64d5a49c755f9584dcaf3`, base `ee422b65ee2eb40d9b71846826fb84aa8c908b26`, 1,473 commits, open/Draft/unmerged, mergeable flag true. Do not interpret mergeable as authorization to merge or as proof of conflict-free current integration.

The remaining three trace jobs from run wave `52951926xxx` completed successfully:
- StrToAlign / Word Range job `163943442462`: 12/12 steps. Artifact `18325425309`, 806,974 bytes, 129 report files; helper/caller inventories, typeinfo refs, WrapRecord producer and Range/TextFrame slot reports.
- ImageEnIO / VCL job `163943441973`: 21/21 steps. Artifact `18324757939`, 631,370 bytes, 248 report files; TStringList/graphics VMT and package-import crosswalks. The log explicitly states no indirect import targets were recovered from candidate VMT methods; dynamic SI=-20 target remains unresolved.
- XML Field Contract job `163943442158`: 37/37 steps. Artifact `18326070806`, 1,550,249 bytes, 735 report files; Range/AddPicture argument preparation and SetFieldValue helper/caller/PE-target inventories plus raw constant-layout generation.

Only job logs and artifact metadata were reviewed; artifact payloads were not downloaded or inspected. Static inventories do not prove runtime image identity, ANSI code-page/decoder parity, malformed UTF-8 behavior, or file-byte representation. This closes execution of the trace wave only. Same-document ordinal join (SignData split → accepted path → ProcessWords output → Word InlineShape/Range → Writer graphic anchor), native rasterizer pixel parity, and dynamic ImageEnIO method target remain open. Keep Writer mutation fail-closed. No merge, rebase, package, installer, or Release.


### Exact-HEAD validation and parallel trace closure — 2027-01-01 (PR HEAD a6b231e9)

PR #81 head `a6b231e9a20ae61bcd64ef2be31d76191a5ed1e9` was checked against GitHub Actions. The PR remains open, Draft, unmerged, and marked mergeable; base SHA remains `ee422b65ee2eb40d9b71846826fb84aa8c908b26`. The mergeable flag is not authorization to merge and does not prove integration correctness.

All 12 applicable jobs in this exact-head wave completed successfully:
- Signature/Writer mapping contract job `164485674499`: **147 passed**.
- LibreOffice UNO integration job `164485674789`: **56 tests passed**, including real UNO roundtrips, Draw RTL-caption rasterization, cached INCLUDEPICTURE import, exact DOCVARIABLE/DocProperty result-end insertion, two-signer anchor independence, save/reopen, and protection/read-only cases. These are synthetic fixtures and Writer-mechanics evidence, not a real Almas SignData-to-InlineShape join.
- Python bridge job `164485674583`: **576 tests**, **20 skipped**, plus diagnostics **18 passed**. The skipped cases include environment-dependent integration paths; do not count them as passing.
- WordXP document dispatch `164485674408`, WordXP COM helper `164485674434`, StrToAlign/Range `164485674393`, FieldId DOM `164485674419`, explicit FieldId `164485674470`, XML field contract `164485674517`, TWordViewer VMT `164485673993`, Word field refresh `164485674741`, and ImageEnIO/VCL `164485674056`: all workflow steps completed and their trace artifacts uploaded.
- Debian package and Ubuntu 26.04 offline-installer jobs were skipped by workflow policy; no package/installer was built.

The ImageEnIO log again states that no indirect import targets were recovered from candidate VMT methods. Dynamic ProcessWords call target `SI=-20`, method semantics, argument ownership, and pixel-buffer ownership remain unresolved. WordXP/Range and XML traces add static callsite inventories but do not establish the same-document per-entry ordinal join.

Current technical acceptance gaps remain:
1. Privacy-safe ordinal ledger: SignData raw split → accepted temp path → ProcessWords output → Word InlineShape occurrence/Range → Writer graphic anchor, including short filtered and multi-segment cases.
2. Native SetFieldValue boundary parity: UTF-16 length gate, active ANSI code page, URL percent/form conversion, malformed UTF-8, Base64 selector, and final file-byte representation.
3. Native ImageEnIO dynamic target and rasterizer pixel/geometry parity against Linux.
4. Real Almas fixture evidence without document body or image bytes.

Keep `letterImages` separate from SignData and production Writer graphic mutation fail-closed. Artifacts were reviewed only through job logs and metadata; no artifact payload, document body, or image bytes were downloaded or inspected. No merge, rebase, package, installer, or Release.


### 2027-01-01 follow-up — dynamic-method table candidate rejected as a resolved target

On PR head `de9e67f7b71ab365f3f6c5c100d29207d8e322e6`, the exact-head validation wave passed the focused signature/Writer contract suite (**147 passed**), real LibreOffice UNO integration (**56 passed**), and Python bridge (**576 tests run, 20 skipped**) plus **18 diagnostics passed**. UNO success is synthetic Writer/UNO mechanics evidence only; it does not prove a real Almas SignData-to-InlineShape-to-Writer anchor join.

The ImageEnIO crosswalk completed with the strict dynamic-method tracer enabled (job `164550501928`, run `53138432462`; artifact metadata `emwat-signData-imageenio-helper-crosswalk`, 635,260 bytes). The candidate six-byte interpretation finds one `SI=-20` entry in `TImageEnIO` VMT `0x0060C988`, dynamic table `0x0060D4DE`, count 17. Its bytes are `EC FF EB FF EA FF`: signed WORD `-20` followed by candidate DWORD `0xFFEAFFEB`, which is not mapped in PKIECtrl23. This is **not** an identified method target; the table entry ABI/target encoding remains unverified. VCL230 has four candidate VMTs but no `-20` match; EmwatMethods and RTL230 have no direct candidates. No indirect import targets were recovered from the candidate VMT methods.

The workflow no longer suppresses errors from the four dynamic-table tracer invocations. Commit `66c942c804992e7d899d1e196c843a19bda59fae` adds bounded raw-window and candidate-table bytes to the CI log for the next investigation. Its push and PR validation waves are running; do not claim their results until completed. Debian package and Ubuntu offline-installer workflows remain skipped. PR #81 remains open/Draft/unmerged. Keep `letterImages` separate and production Writer graphic mutation fail-closed. No artifact payloads, document body, or image bytes were inspected; no package, installer, merge, rebase, or Release was performed.
