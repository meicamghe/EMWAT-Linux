

> **Current handoff (2026-12-31):** See [current consolidated status](CURRENT-STATUS-2026-12-28.md) and [image-pipeline reconciliation](IMAGE-PIPELINE-CROSSROUTE-RECONCILIATION-2026-12-31.md) for exact PR #81/documentation heads, code-test head, completed 37/37 XML trace, completed ImageEnIO/StrToAlign traces, CI state, and remaining signature-image gates. XML trace artifacts remain metadata-only pending a separately authorized and privacy-safe review; decoder parity and the real SignData→InlineShape→Writer-anchor join remain open.

# Latest session handoff — 2026-12-15 (repository-wide audit)

Read [repository-wide audit](REPOSITORY-WIDE-AUDIT-2026-12-15.md), [user acceptance register](USER-ACCEPTANCE-AND-OPEN-ISSUES-2026-12-13.md), and [release acceptance matrix](RELEASE-ACCEPTANCE-MATRIX.md) first. Those are the current status authorities; older handoff snapshots below are historical.

- Product: native Linux EMWAT bridge for Ubuntu 26.04 amd64. No Wine runtime in the final solution; LibreOffice is already installed and must not be bundled.
- User-observed acceptance: management window visible; one real letter opened/saved/closed successfully once. Repeated sessions, Almas return persistence and Save/Don't Save/Cancel remain open.
- Service: enabled/active and health/heartbeat passed in one checked session. After one reboot the first Almas request did not reliably show Writer; manual bridge restart restored that occurrence. Issue #24 remains open.
- Critical product gates: safe primary LibreOffice profile reuse (#23), protected/read-only letters (#37), signature/image mapping (#31), actual post-boot Almas readiness (#24).
- Lifecycle follow-ups: service exits on supervisor failure (#33 / PR #34), stop/restart waits for Writer drain (#35 / PR #36), GTK status polling off main thread (#39 / PR #40), full per-letter LibreOffice process-group cleanup (#41 / PR #42).
- CI is evidence only. PR #26/#27/#29/#32 passed their recorded exact-head workflows; PR #34/#36 passed three core workflows; PR #40 passed four core workflows plus GTK activation (441 tests, 5 skipped; one deep lane still running); PR #42 passed four core workflows including UNO/offline/package (443 tests, 5 skipped; four deep lanes still running).
- A clean integration candidate has been created from current `main`: branch `integration/reconcile-main-20261215`, Draft PR #47. It includes the core stack through PR #36 plus selected follow-ups #10, #27–#30, #38, #40, #42 and #46; PR #29 diagnostics were combined with PR #42's overlapping adapter changes. Combined-head CI is pending. `main` remains unchanged; do not close old PRs or delete branches until this candidate passes validation (Issue #43).
- Do not merge, delete branches/assets, publish a release or claim target-machine acceptance without user approval and actual Ubuntu/Almas tests.

Historical handoff entries follow.
---

# Latest session handoff — 2026-12-12

This is the current continuation point. Older entries below are retained as historical engineering notes; their branch heads, CI states and next steps are not current.

- Repository/branch: `meicamghe/EMWAT-Linux`, `release/offline-test-baseline-20261205`.
- Current PR head: latest release-branch revision; documentation-only updates follow the latest code/test head: `5101f17c6b4dad1d7392e21cc47e34b188009c46`. The commits after the tested code head are documentation-only.
- All five core CI workflows passed on the tested code head. Python bridge: 404 tests, 4 skipped; UNO, GTK, Debian package and Ubuntu 26.04 offline installer all succeeded.
- Latest offline artifact: ID `16622865355`, ZIP SHA-256 `27122c303f4c231dc110d521c70447e6d13cf2749599591fcd3af1bb5abe1e4e`. It was downloaded and all 236 inner checksum entries passed. It contains 229 DEBs, three supported UNO ABI variants, no LibreOffice and no bundled fonts; optional sibling `fonts/` is supported.
- Code hardening: image inventory exposes only allowlisted fixed error codes; unknown exception strings and image bytes remain suppressed. A regression test covers the actual observed WordConfig shape without `mimetype`/`encryption` attributes. The supervisor cleanup-retry test now creates a fresh one-shot server after cleanup.
- Writer: exact custom-property updates remain conservative. The rollback-compensated UNO `XTextRange` primitive and real save/reopen test exist, but no fixture-backed WordConfig field-to-Writer-range mapping is connected to the production request path.
- Signatures/images: metadata inventory and explicit-target image operations exist; actual Almas signature/image field-to-anchor mapping remains unresolved.
- Security: preserve the parent-origin allowlist and loopback-only listener. Do not weaken `init_origin_not_allowed`.
- PR #12 remains Draft/open and stacked; no merge or force-rebase was done. Review the dependency ancestry before any integration.
- Immediate external acceptance needed: install the latest artifact on Ubuntu 26.04, open the affected Almas template, and provide a fresh value-free diagnostic JSON. Then validate field targets and signature placement. Physical printer/scanner acceptance also remains open.
- Authoritative current status: [PROJECT-STATUS.md](PROJECT-STATUS.md); latest artifact detail: [UBUNTU-26.04-OFFLINE-BUNDLE.md](UBUNTU-26.04-OFFLINE-BUNDLE.md); release gates: [RELEASE-ACCEPTANCE-MATRIX.md](RELEASE-ACCEPTANCE-MATRIX.md).

---

# 2026-11-29 — current user test and native-product boundary

- User reports that launching Windows EMWAT under Wine removes the UI message “EMWAT service is not running”, but LibreOffice does not open. This is a Wine-only observation; no logs or request trace were supplied, so the mechanism is unknown.
- Do not count this as native Linux progress, UNO integration success, or Almas acceptance. Wine remains optional reverse-engineering/test infrastructure only and must not be a product runtime dependency.
- The product target remains a native loopback HTTP bridge on 127.0.0.1:1984, native XML dispatch, and LibreOffice Writer through UNO. The real acceptance path is Almas → native bridge → Writer → returned DOC → Almas persistence.
- `docs/WINUX-RUNTIME-VALIDATION.md` records the observation and its limits.
- Documentation-only commit `e08ff7e1fcd1b89d32e93be085b69527d2163a10` updates that Wine validation record. No workflow run was associated with this docs-only commit; it does not change code or test status.

---

# Latest session handoff — 2026-11-28 (SignData path + interface table)

**Working branch:** `work/parallel-closure-2026-11-28`; observed head `80b6300e`. **PR #6:** Draft/Open/unmerged. Do not merge.

## What is now proven

1. External `signData` is loaded into `TWordViwer+0xF4` and consumed by `GetCaptionItemFont` when the caption key equals `signData`.
2. `GetCaptionItemFont` splits the outer value using caption-item accessor `+0xB8` as delimiter; it obtains an encoding selector from `+0xB4`; each segment and the final tail pass through `SetFieldValue`.
3. `SetFieldValue` URL-decodes `urlencoded` segments and Base64-decodes `base64` segments. Base64 decode is proven from the reverse lookup table at `0x00627F98`, decoded-size math at `0x00473608`, and byte output in `0x00473700`.
4. The decoded UnicodeString is converted to AnsiString/PChar by `EmbedTextToImage` and passed to `GEAR32PD.DLL!IG_load_file`. Thus the segment is a path/filename to an image, not the raw PNG byte buffer.
5. ImageGear IAT map: `0x00630D34=IG_load_file`, `0x00630CF4=IG_image_resolution_get`, `0x00630CF0=IG_image_resolution_set`, `0x00630D1C=IG_image_delete`. Previous one-slot-shifted labels are superseded.
6. `SeparateImages` calls the same image-interface vtable at offsets `+0x48`, `+0x5C`, `+0x58`. The `0x00484B70` table candidate has entries `0x004849B1`, `0x004849D9`, `0x004849D1` at those offsets and uses a `-0x18` adjustor. Exact thunk targets are the next task.

## Next tasks (keep parallel)

- Trace the source/assignment path for `TWordViwer+0xF4`, especially the routine around `0x004B790A), to find who sets the external SignData value.
- Trace the path producer and lifecycle for the decoded image filename: locate temp-file creation, upload/staging, path normalization, cleanup, and whether the file is request-scoped.
- Resolve the exact Gear import table and confirm all image-processing calls; do not infer from TD32 names.
- Trace `0x004849B1`, `0x004849D1`, and `0x004849D9` to their GDI+ wrappers, then map `SeparateImages` Save/SaveAdd/SelectActiveFrame ordering and finalization.
- Continue XMLRTL lexical/schema fixture validation. Preserve the proven absent-attribute string output `no` without assuming Boolean coercion.
- Do not change runtime SignData/TIFF code until the image-path producer and a paired Windows fixture are known. Do not claim live Almas acceptance, printer/scanner acceptance, or byte parity.

## CI state at handoff

Last fully green core validation known: `27f2ad4d`. `5174b38c` had Python Bridge passed while GTK/Debian were running; `87e37039` had Python running and other core jobs queued; observed head `80b6300e` had three core workflows and parallel closure run `46186705122` queued. Poll current runs before claiming green.

## Latest checkpoint — ForceSinglePageFiles correction and IAT follow-up (2026-11-28)

- Current work branch head when written: `d36dc6aba57d9785cc1a946bdb935c13a2afbf11`; PR #6 remains Draft/open/unmerged, targeting `feature/recovery-retention-policy`.
- Latest completed component CI on head `c00aef1`: Python Bridge, GTK Desktop and Debian package all passed. Documentation commits after that head have new CI runs; check the current branch head before claiming them green.
- Analysis run `46182085889` completed all three lanes. Crucial correction: `0x0044B508` is `xmlrtl230.bpl!TXMLNode.RegisterChildNode`, and `0x00401448` is `rtl230.bpl!TInterfacedObject.AfterConstruction`. The TD32-labelled `Get_ForceSinglePageFiles` body at `0x004EA760` registers the `constraints` child node; it is not a proven Boolean getter. Withdraw the previous tentative false-default inference.
- `Set_ForceSinglePageFiles` at `0x004EA7A8` remains body-confirmed to reference `forceSinglePageFiles`, compare against literal `no`, and read/convert the attribute when present. The comparison helper `0x00401250` uses IAT slot `0x0062ED30`; exact import descriptor/thunk analysis is running in workflow `46182337714`.
- Next: inspect `46182337714` artifacts, identify the `0x0062ED30` import, then find the actual ForceSinglePageFiles getter via XML property registration/VMT and real callers. Do not implement a default based on the stale TD32 symbol label.
- SignData ImageGear chain, caption style attributes, and JobFinishes.GAM sentinel are documented in the current checkpoint and focused crosswalks. No payload decoder or real Almas/printer/scanner acceptance is claimed.

---

## Current branch checkpoint — 2026-11-28 (latest CI and XMLRTL helper follow-up)

- Current branch head at note time: `48d855567d6d7188272e4792081366b9019fd894`; PR #6 remains Draft/open/unmerged, base `feature/recovery-retention-policy`.
- Python Bridge, GTK Desktop and Debian package workflows all passed on this exact head: runs `46182112114`, `46182112136`, and `46182112097`, respectively.
- The previous static closure run `46181854187` passed all three jobs. Its ForceSinglePageFiles getter body initializes a zero candidate, calls `0x0044B508` with `0x004EA790` and global `0x004E9BD8`, then converts through `0x00401448`; setter references literal `no` and checks `forceSinglePageFiles`. Do not call the default false until helper semantics are closed.
- A new helper-level follow-up run `46182085889` adds raw traces for `0x0044B508`, `0x00401448`, `0x00401250`, and string `0x004EA790`; XMLRTL and print-worker jobs were still in progress at the last poll. Inspect the artifacts before changing the default interpretation.
- Current status and evidence are in `docs/PROJECT-STATUS.md` and `docs/ENGINEERING-CHECKPOINT-2026-11-28-PR6.md`. The README is reconciled with the GTK startup implementation.
- No runtime behavior has been changed based on speculative signData, caption, TIFF, or ForceSinglePageFiles assumptions. No live Almas, Windows, physical printer, or scanner acceptance has been performed. Do not merge or release.

---

## Latest continuation — 2026-11-28 (after XMLRTL/SignData/print closure)

- Current work branch head at note time: `6c808db10cff296799c23e5095bfe4aaca227f1d`; PR #6 remains Draft/open/unmerged and targets `feature/recovery-retention-policy`.
- Latest fully completed code validation on head `76d8112`: Python Bridge, GTK Desktop and Debian package all passed. Newer documentation/workflow commits have their own CI runs; inspect the latest branch-head results before claiming the branch is green.
- Parallel closure run 1 (`46181285312`) passed all three lanes. Corrected run `46181620053` also completed XMLRTL and SignData lanes successfully and completed the print-worker lane successfully. Artifacts are recorded in `docs/ENGINEERING-CHECKPOINT-2026-11-28-PR6.md`.
- New SignData evidence: `EmbedTextToImage` calls ImageGear `IG_save_file`, `IG_image_resolution_set`, `IG_IP_color_promote`, and `IG_image_is_valid`; `GetCaptionItems` reads exact style attributes `bold`, `italic`, `underline`, and `strikeout`. No non-empty SignData decoder or byte-level output parity is established.
- New print evidence: `THidePrintingThread.Execute` waits on `JobFinishes.GAM`, not the TIFF `.tif` file. It logs the Word print lifecycle and emits `TIFF Creation Timed Out. Check Doc Margins` on the relevant timeout path. Windows fallback kills `zvprtsrv.exe` and restarts Spooler; do not copy this global Windows recovery into Linux.
- XMLRTL string inventory now confirms `forceSinglePageFiles`, `constraints`, `colorDepth`, `minResolution`, `maxResolution`, and `maxFileSize`. ForceSinglePageFiles getter/setter bodies are being traced in run `46181854187`; inspect its artifacts before resolving the default.
- Next: inspect run `46181854187` artifacts; update the XMLRTL crosswalk only with body-confirmed default/serialization semantics; then check the latest Python/GTK/Debian workflows. Keep PR #6 Draft/unmerged.
- No live Almas persistence, Windows runtime, physical printer, or scanner acceptance has been performed. No release is approved.

---

## Latest checkpoint — 2026-11-28 (after PR #6 CI repair and parallel-lane expansion)

- Current branch head when this note was written: `f2c8d323ac466c2ded2cdcda611a7b9d0ecaaf97`; PR #6 remains Draft/open/unmerged, base `feature/recovery-retention-policy`.
- On preceding code/doc head `81f9e62`, Python Bridge run 1349, GTK run 401, and Debian package run 168 all passed. The prior Python stall was diagnosed from its artifact and fixed; Python run 1329 on `714b06f` passed.
- Added `.github/workflows/emwat-parallel-closure-next.yml` with independent read-only jobs for XMLRTL helper contracts, SignData caption/image helpers, and print-worker/file-wait handoff. Run ID `46181285312` was in progress at the last poll; inspect all three artifacts before treating any trace as evidence.
- Added `docs/ENGINEERING-CHECKPOINT-2026-11-28-PR6.md` and corrected the README's stale statement that GTK did not inject/start the BridgeSupervisor. The implementation is present on this PR branch; live Almas persistence remains unverified.
- New commits triggered fresh Python/GTK/Debian validation runs on the current head. At the last poll they were in progress; do not claim those latest runs green until checked.
- Next: inspect workflow `46181285312` artifacts; cross-check the XMLRTL helper bodies, caption attribute strings, print-worker path fragments and helper call chains; update the focused evidence reports with only independently confirmed findings. Then inspect the latest PR-head Python/GTK/Debian runs.
- Do not decode or split non-empty signData without a sanitized Windows fixture; do not infer GDI+ Save/SaveAdd/Flush slots from raw interface metadata; do not conflate worker file existence, spool queue disappearance, JobFinishes.GAM, and Agent heartbeat.
- No live Almas, Windows runtime, printer, or scanner acceptance has been performed. No merge or release is authorized.

## 2026-11-28 — persistent per-test Python CI diagnostics

- Current diagnostic workflow commit: `adb12c426c3fbc0baef73f4bb516e7310f747e69`.
- The Python Bridge run on prior head `0fea5f9...` remained stuck in the transport-test step; the GitHub job-log endpoint returned 404 while the job was active, so the blocked test is still unknown.
- Improved the workflow to stream and flush each unittest's start line, keep the 5-minute faulthandler dumps, tee all output to `python/bridge-test.log`, and upload that log with `if: always()` so a timeout still leaves a downloadable diagnostic artifact.
- This is CI-only instrumentation; no EMWAT runtime behavior changed. The new run must complete or time out before the artifact can be inspected. Do not claim the Python suite passes until then.
- Latest status before this commit: PR #6 Draft/open/unmerged; GTK succeeded on `0fea5f9`; Debian lifecycle succeeded on the same head; Python remained in progress.
- Current priority: inspect the uploaded per-test log and faulthandler trace, isolate the exact hanging test/thread, then make the smallest runtime/test fix with a targeted regression test. Keep PR #6 unmerged.

---

## 2026-11-28 — Python CI timeout diagnostics and current continuation

- PR #6 remains Draft/open/unmerged. The workflow code change is commit `556c99379544c80c9b0521d11d76b9627ad71e4f`; the accompanying status note is `c83338ff53f5b7f096112031ba05fa7fcf80a491`.
- Python Bridge workflow repeatedly reaches `Run bridge transport tests` after successful dependency installation and CLI entrypoint checks, but does not report completion. Active job logs could not be retrieved from GitHub while running; the exact test is unknown.
- Added a 15-minute job limit, 12-minute test-command timeout, and faulthandler thread dumps every 5 minutes to expose a stuck test on the next run. Latest observed Python run for the diagnostic workflow commit was still executing the test step; do not mark it passed.
- On the preceding commit `0725cd2...`, GTK and Debian package workflows passed. New GTK and package runs for `556c993...` were still running at last check.
- The static WordConfig/signData implementation remains deliberately conservative: request binding and metadata inventory are implemented, but non-empty signData decoding/placement is not. No synthetic decoder should be added without a paired Windows fixture and trace.
- Reviewed RE run 78 / deep run 51 artifacts; findings and caveats are in `docs/REVERSE-ENGINEERING-RUN78-RUN51-2026-11-28.md`. TIFF procedure remains partially disassembled; scanner colour labels are known but numeric protocol values are not.
- Next action: inspect the timed Python workflow output after the 5-minute faulthandler dump, identify the exact blocked test, then make a narrowly targeted fix and rerun. Do not change runtime semantics based on speculation.

---

## 2026-11-28 — reviewed CI artifacts and evidence report

- Latest PR head at this note: `811b91760d390a95de36c71783a130b038fbfb48`; PR #6 remains Draft/open and unmerged.
- Manually downloaded and reviewed the five uploaded artifacts from reverse-engineering run 78 and deep-follow-up run 51. The evidence review is documented in `docs/REVERSE-ENGINEERING-RUN78-RUN51-2026-11-28.md`.
- Safe static findings: separate Word BeforeSave/BeforePrint procedure ranges; concrete `TCreateTiff.SeparteImages` range at `0x004A0148–0x004A0A67` (partial disassembly); scanner colour labels recovered from four global pointers. The numeric scanner enum values, exact close callback, GDI+ encoder lifecycle, and full ImageEn/WIA backend selection remain unresolved.
- Do not treat TD32 names or skipdata pseudo-instructions as runtime proof without event-registration and control-flow cross-checks. No runtime code was changed based on these artifact outputs.
- Validation on preceding code head `eb5933a...`: GTK and Debian package passed; Python bridge remained in progress. New documentation commits triggered another CI set; check the latest run for head `08ca4263...` / current PR head before claiming validation. The artifact review itself is static analysis only.

---

## 2026-11-28 — continuation snapshot (latest observed CI state)

- Work branch: `work/parallel-closure-2026-11-28`; PR #6 is Draft/open, unmerged, targeting `feature/recovery-retention-policy`.
- Latest checked head: `eb5933a10c443cc3cba54fb8204b1239b677700b`.
- Current code validation on that head: GTK desktop run 365 succeeded; Debian package run 132 succeeded; Python bridge run 1313 was still in progress and has no pass/fail result yet.
- Reverse-engineering run 78: image/UI/VMT and Word/print/COM jobs succeeded; native regression job's native build/regression step succeeded and Python regression was still running.
- Deep-follow-up run 51: scanner result ownership, ImageEn acquisition, and Word printer-thread jobs succeeded; native regression job's native build/regression step succeeded and Python regression was still running.
- Uploaded artifacts exist for the completed analysis jobs. They must be inspected before treating their output as confirmed findings. Static analysis does not prove hardware behavior or live Almas acceptance.
- Do not claim signData parity, TIFF/GDI+ parity, physical scanner/printer acceptance, Duplex ADF, or full Almas persistence. A non-empty Windows signData fixture and live Almas save/reopen test remain release gates.
- The older snapshot immediately below is retained as historical context and is superseded by this one. No merge was performed.

---

## 2026-11-28 — latest continuation snapshot (after CI concurrency repair)

- Current work branch head at this note: `a1d7ef24ca6459c751c23c29cea49cbc53de2926`; PR #6 remains Draft/open and targets `feature/recovery-retention-policy`. Do not merge to `main`.
- GTK startup composition is implemented in `deployment.py` and wired into the normal GTK entry point. The old Run-47 statements saying it was not implemented are superseded. Live Almas persistence is still unverified.
- Fixed reverse-engineering and deep-follow-up workflow concurrency: each commit now has its own group and `cancel-in-progress: false`. Python bridge workflow was also changed to include `github.sha` in its concurrency group because GitHub retains only one pending run per group; a pending run for an older commit can otherwise be replaced even with cancellation disabled.
- Latest observed independent analysis runs: reverse-engineering run 78 / ID `46146592017` has `image-ui-and-vmt`, `word-print-com`, and `native-regression` in progress; deep-follow-up run 51 / ID `46146595651` has all four jobs in progress (`scanner-result-ownership`, `imageen-acquisition`, `native-regression`, `word-printer-thread`). Do not mark these passed until completed.
- Latest completed code validations on commit `4b93639859d7971eb2060deb3557bec6a69b026b`: GTK run 359 and Debian package run 126 passed. Python bridge run on that commit was cancelled before jobs started. Newer docs/workflow commits have fresh validation runs queued/in progress; check Actions before claiming a pass.
- New analysis plan: `docs/REA-ASSISTED-REVERSE-ENGINEERING-PLAN-2026-11-28.md`. REA is optional analyst tooling only, not a product dependency; no REA execution against the Windows binary is claimed.
- Workflow cancellation root cause and repair are recorded in `docs/PROJECT-STATUS.md`. The acceptance document now records GTK startup as implemented while keeping real Almas acceptance as a release gate.

## 2026-11-28 — isolated parallel closure branch

- Working branch: `work/parallel-closure-2026-11-28`; based on `feature/recovery-retention-policy` HEAD `00bb6a3387dddc7b25d331f879ad5c60db846fa8`.
- PR #6: https://github.com/meicamghe/EMWAT-Linux/pull/6 — Draft, base `feature/recovery-retention-policy`; do not merge to `main` until the long-lived branch's 9-commit divergence is reconciled.
- Implemented on this work branch: `deployment.py` composes a fresh LibreOffice bridge server per start using the captured loopback bind/Origin/Referer `127.0.0.1:1984`; normal GTK entry point injects the supervisor and auto-starts after required Python/LibreOffice/UNO checks pass.
- Explicit operation-level `DISCARDED` gets a local HTTP 409/plain-text fail-closed response only. This is not Windows wire parity. Writer Don't Save returns the last confirmed saved document; close-prompt Cancel keeps Writer open and the HTTP request pending.
- Added tests for deployment composition, fresh server factory behavior, explicit-discard guard, GTK main injection, and missing-supervisor auto-start rejection.
- CI on code commit `2863933ea90079fd3ba011207cea6a84c64bd57a`: GTK desktop run 353 (ID `46142068190`) passed, including the shutdown retry test after fixing the error-label overwrite; Debian package run 120 (ID `46142068204`) passed build/install/upgrade/remove. Python bridge run 1301 (ID `46142068195`) was cancelled before any job was reported. The preceding GTK run 349 failed because refresh overwrote the actionable drain-failure label; that bug is fixed in the current head.
- Current docs-only head: `57e52b511c63fec922f39cac5c83b3cefdf7a394`. Latest PR workflows: Python run 1303 (ID `46142156482`), GTK run 355 (ID `46142156520`), Debian package run 122 (ID `46142156527`) are pending/queued with no jobs reported yet. Source code is unchanged from the GTK/package-passing commit `2863933`.
- No local test/build, live Almas, Writer, printer, or scanner hardware acceptance was performed in this work session.
- Full five-workstream boundaries and acceptance criteria: `docs/PARALLEL-CLOSURE-WORKLOG-2026-11-28.md`.

## 2026-11-28 — Run 50 native pending-request timing

- The ~54.56-second PCAP request-to-response gap is explained by TWordViwer.OnTmrAutoSave polling viewer field +0x58 until the Word close callback clears it at 0x004CD154/0x004CD31C. This is the long user editing interval.
- The EFOpenError class poll at 0x004B7D57 is a separate short ~505 ms wait and must not be confused with the close wait.
- LibreOfficeAdapter.close_timeout_seconds defaults to None; keep it indefinite so the HTTP request remains pending until Writer terminal close. Bridge socket timeout applies to I/O, not this lifecycle wait.
- Acceptance doc update commit 9a3d9d1.

## Current verified snapshot — 2026-11-28

- Static EditWordDocument dispatch is closed: TEditWordDocument VMT 0x005ED764 -> concrete method 0x005EE82C; TEmwatMethod Invoke wrapper is 0x0046C9E0; WordViewer loader 0x004B7724.
- Successful wire response is established from PCAP: HTTP 200, text/html; charset=ISO-8859-1, response-word status=success, application/msword/base64, decoded CFB DOC. PCAP response has 68 missing TCP payload bytes.
- XHR Origin and init Referer origin are both http://127.0.0.1:1984. GTK startup composition is implemented on the isolated work branch; live Almas acceptance remains pending.
- Writer local Save/Don't Save/Cancel behavior and pending HTTP lifecycle are implemented/tested in previous local acceptance, but real Almas persistence is not verified.
- Run67 word-print-com and image-ui-and-vmt analysis jobs passed. Native regression step passed. Python regression step was cancelled; no full Python test result.
- Current release blockers: live Almas->Writer->save->response->Almas persistence; full response bytes if exact parity required; targeted WordConfig/signData mappings; exact print/TIFF and scanner acceptance; Python bridge suite on the current commit. GTK startup injection is implemented but not live-accepted. No release is approved.

## 2026-11-28 — Run 49 ClassType/EFOpenError wait interpretation

- Cross-correlation with GearImgProc procedures identifies helper 0x004010A8 as a high-confidence TObject.ClassType/VMT accessor.
- WordViewer's 0x004B7D57 loop therefore waits while ESI.ClassType == imported EFOpenError class at 0x0062F850, with application message pumping and 5 ms sleeps, max 101 iterations (~505 ms sleep).
- This is distinct from printer Worker file existence; ESI object ownership/mutation remains unresolved.
- Worker analysis commit a4a315a; Run 49 report 65034ea.

## 2026-11-28 — Run 48 WordViewer poll comparison target

- Run-67 import map identifies global 0x0062F850 as imported class reference @System@Classes@EFOpenError@.
- Run49 cross-correlation identifies 0x004010A8 as a high-confidence TObject.ClassType/VMT accessor. The WordViewer loop therefore repeats while ESI.ClassType == EFOpenError, with message pumping and 5 ms sleeps, up to 101 iterations.
- ESI object ownership and the operation that changes its class/state remain open; this is not the printer-worker file-existence gate.
- Worker analysis commit f5deca4; Run 48 report 6949eca.

## 2026-11-28 — Run 47 GTK startup wiring plan

- Exact loopback values are evidence-backed: bind 127.0.0.1:1984; allowed XHR Origin http://127.0.0.1:1984; allowed parent Referer origin http://127.0.0.1:1984; numeric invoke nonce.
- Added docs/ALMAS-GTK-STARTUP-WIRING-PLAN.md with the exact factory composition: LibreOfficeAdapter -> EditWordDocumentService -> create_editword_handler -> XMLMethodDispatcher -> BridgeHTTPServer -> BridgeSupervisor -> GTK injection.
- Explicit DISCARDED gets a fail-closed local 409 policy only; this is not claimed to match Windows. Writer Don't Save is a successful return of last confirmed state; Writer Cancel keeps the request pending.
- Normal GTK entry point still does not inject/start BridgeSupervisor. The wiring plan is documented but not implemented.
- Startup plan commit cda1173; acceptance update commit 825618c.

## 2026-11-28 — Run 67 automatic workflow outcome

- Run 67 was automatically triggered by the push that changed Python code; it was not manually dispatched.
- Jobs `word-print-com` and `image-ui-and-vmt` completed successfully.
- In `native-regression`, the native build/regression step completed successfully, but the Python bridge regression step ended cancelled. The full Python suite therefore has no pass/fail result.
- Run ID `46136978712`, conclusion `cancelled`, updated `2026-11-28T11:15:17Z`. No local clone/test run succeeded because GitHub DNS was unavailable in the container.
- No additional workflow was dispatched. Do not report the Python suite as passed.

## 2026-11-28 — Run 46 authoritative handler/VMT and wire closure

- Correction to Run 40: the Run-67 generic VMT resolver's no-candidate result was a false negative. The direct VMT/interface crosswalk already establishes TEditWordDocument VMT 0x005ED764, parent TEmwatMethod, slot +0x10 -> 0x005EE82C. TScanDocument VMT 0x005ED884 slot +0x10 -> 0x005EEB48.
- The service constructs TEditWordDocument from XML class EditWordDocument via GetClass("T"+className), invokes TEmwatMethod VMT +0x0C wrapper 0x0046C9E0, then the concrete method through +0x10. Actual handler identity is now closed; TD32 procedure labels remain stale.
- Successful wire response is established by PCAP: HTTP 200, Content-Type text/html; charset=ISO-8859-1, response-word/status=success, return-types/type application/msword/base64, decoded legacy DOC/CFB. Native BPL writes ContentText, calls Indy WriteContent, then sets bResultSet.
- Request Origin and Referer evidence are loopback-local: http://127.0.0.1:1984. The captured deployment can use this explicit Origin allowlist while remaining bound to 127.0.0.1. Do not guess external Almas domain for XHR CORS.
- PCAP response still has 68 missing TCP payload bytes, so full response bytes/hash remain unverified. Live Almas persistence through LibreOffice remains the release gate.
- Updated acceptance doc commit 9aff17e; Run 40 correction commit 1cb571b; Run 46 report commit e3b3eb7.

## 2026-11-28 — Run 45 WordViewer ABI/output handoff

- Recovered loader call ABI at 0x005EE961: EAX=wordConfig, EDX=wordBody, ECX=letterImages; stack args are output-string pointer at [EBP+8], handler state [self+4] at [EBP+0xC], and signData at [EBP+0x10]. Callee `ret 0xC` confirms three stack args.
- Loader obtains a UnicodeString through the output slot; handler forwards it to the output collection at 0x005EE970 and sets a completion byte at 0x005EE988.
- Exact result meaning/output key remain unproven; do not assume it is the response `wordBody` without the Windows wire fixture.
- Updated Almas acceptance doc commit `c71ccb4`; Run 45 report `256f030`.

## 2026-11-28 — Run 44 WordViewer argument routing

- Full skipdata trace shows `wordBody` is decoded by 0x00457050/0x00454B9C, checked non-empty, and used to build the temporary source stream/file. This confirms non-empty body is required for successful native load.
- `letterImages` is passed into `SeparteImages` at 0x004B7A9C/0x004B7ABD; its proven use is TIFF/preview. Defer with TIFF while not required by live Almas fixture.
- `signData` enters XML/interface operations at 0x004B7AEB–0x004B7B2F. Preserve opaque; exact schema/field mapping unresolved.
- Updated Almas acceptance doc commit `0540a65`; Run 44 report `ee4c943`.

## 2026-11-28 — Run 43 WordViewer state wait

- Full Run-50 skipdata trace exposes a second bounded wait: counter 0..100, message-pump helper 0x00404F04, ClassType helper 0x004010A8, comparison to imported EFOpenError class 0x0062F850, and Sleep(5) via 0x004028D0 while equal.
- Nominal maximum sleep is ~505 ms plus processing. ESI ownership/state mutation remains open; this is not the printer-worker file-existence gate.
- This is distinct from spooler job disappearance and THidePrintingThread's output-file existence gate.
- Updated worker analysis commit `d4a6612`; Run 43 report `bfd5ad3`.

## 2026-11-28 — Run 42 correction: wordBody success-path requirement

- Correction after reading the full skipdata trace of `TWordViwer.LoadDocument` from Run-50 artifact `15253702066`: the connector's TryGetValue for `wordBody` is unchecked at the handler level, but the loader decodes it and tests the decoded length at `0x004B77AB–0x004B77B5`; zero enters an error path.
- Therefore a non-empty decoded `wordBody` is required for successful native document loading. The Linux parser's requirement is consistent with the native success path; only the exact missing/empty-body error envelope may differ.
- No evidence supports successful blank-document creation from WordConfig alone. The earlier Run42 wording suggesting that as a valid path is superseded.
- Correction commits: Run42 report `e456bb6`; Almas acceptance doc `907d679`.

## 2026-11-28 — Run 42 native wordBody optionality mismatch

- Initial handler-level analysis showed wordBody TryGetValue may default empty, but the full LoadDocument trace corrects this: it decodes wordBody and rejects a zero-length result before successful load.
- A non-empty decoded wordBody is required for successful native open; the Linux parser's requirement is consistent with success-path semantics. Only the exact early-error envelope may differ.
- No evidence supports successful blank-document creation from WordConfig alone; do not relax the parser or fabricate a template.
- Almas acceptance update commit `77da960`; Run 42 report commit `bd32b58`.

## 2026-11-28 — Run 41 parity boundary refinement

- Corrected the image/signature parity statement after reviewing existing `word_assets.py` and `libreoffice_adapter.py`: inline Base64 `image/*` WordConfig inventory and controlled Writer graphic updates already exist; explicit text/image update APIs are available but require caller-supplied verified target maps and are not auto-applied at open.
- Outer `letterImages` is preserved in `extra_parameters`; WordConfig `paramId` external-image references are inventoried but not resolved against the outer parameter. `signData` remains opaque and is not split/applied. This is the remaining image/signature binding gap, not absence of all image support.
- Updated Run 41 and Almas acceptance docs: Run 41 refinement commit `0741bdf`; acceptance doc refinement `73bd75c`.

## 2026-11-28 — Run 41 Word handler input data flow

- Confirmed concrete EditWordDocument.PerformMethod is procedure 0x005EE82C: TEditWordDocument VMT 0x005ED764 slot +0x10 points to it. TD32 decorates it as TScanDocument.PerformMethod; the label is stale. It requires wordConfig, reads wordBody/letterImages/signData, and calls TWordViwer.LoadDocument at 0x005EE961.
- Missing `wordConfig` raises `Requset XML is not valid (wordConfig parameter is null)`; other three fields default to empty when absent/empty according to the shared dictionary lookup helper.
- The separate `TFaxDocument`-labelled procedure at `0x005EEB48` reads `document` and calls `TScanCommand.GetNextPage`, consistent with ScanDocument. TD32 labels are demonstrably mismatched in this region.
- Linux currently preserves `signData` and `letterImages` as opaque data, but LibreOfficeAdapter does not apply them or EMWAT field substitutions. Basic open/edit/save is not full parity.
- `TWordViwer.AddImagesToDoc` exists at `0x004C0410`; its callsite/payload format remain open.
- Updated Almas acceptance doc commit `1aa7391`; Run 41 report commit `83a7964`.

## 2026-11-28 — Run 40 connector class VMT resolution boundary

- Run-67 artifact `15260427307` generic resolver reported no standard-layout candidate, but this was a tooling false negative superseded by the direct VMT map: TEditWordDocument VMT 0x005ED764 slot +0x10 -> 0x005EE82C.
- The only `TWordViwer` candidate (`0x004B10A4`) is explicitly unverified and has an implausible parent/type profile; do not treat it as a true VMT.
- The Word-edit handler class/VMT association is resolved through the direct VMT/interface crosswalk; only the generic resolver's class-layout heuristic failed. The runtime handler identity is closed.
- Updated Almas acceptance doc commit `770af79`; Run 40 report commit `b1b66c9`.

## 2026-11-28 — Run 39 TD32 handler-name caveat

- In Run-67 artifact `15260640277`, the procedure labelled `TCompareWordDocument.PerformMethod` at `0x005EF8AC` actually reads `ExcelConfig` and `ExcelWorkBookContent` dictionary keys. This confirms a mismatch between at least one TD32 connector class label and the actual request data flow.
- Therefore no conclusion about the EditWordDocument handler's presence/absence can be drawn from the missing `TEditWordDocument.PerformMethod` symbol. Resolve via literal keys, VMT/registration data, and live Windows capture.
- Run 39 report commit `0c2add6`; Run 38 report refined in `f17293c`.
- No production code or workflow source changed.

## 2026-11-28 — Run 38 WordViewer/connector distinction

- Run-67 artifact `15260640277` shows `TWordViwer.LoadDocument` calls `TCreateTiff.SeparteImages` at `0x004B7A9C` and `0x004B7ABD`. This connects viewer document-load to the Word-to-TIFF path, not to the Almas browser edit protocol.
- The Run-67 connector symbol scan omitted a TEditWordDocument.PerformMethod TD32 symbol, but direct VMT evidence resolves the concrete handler at 0x005EE82C. This is a symbol-selection/label mismatch, not an unresolved handler identity.
- Updated Almas acceptance doc commit `b2c0cc4`; Run 38 report commit `aad3209`.
- Exact EditWordDocument handler registration, dictionary keys, and Windows wire response remain unproven. Real sanitized request/response is still required.

## 2026-11-28 — Run 37 GDI+ VMT tooling coverage

- Audited `tools/resolve_delphi_vmt_slots.py`, called by the existing `image-ui-and-vmt` job. Its `TARGET_CLASSES` omits `TGPImage` and `TGPEncoderParameters`; therefore that automated VMT pass cannot close the raw GDI+ method table.
- Added the targeted extraction command to the GDI+ crosswalk:
  `python3 scripts/dump_pe_va_ranges.py analysis-input/EmwatMethods.bpl1 --range 0x00484700:0x300 --range 0x0047DD2C:0xA0 --range 0x0062EE88:0x90`.
- Run 37 report: `docs/REVERSE-ENGINEERING-PARALLEL-FOLLOWUP-2026-11-28-RUN37.md`; crosswalk update commit `c2aa4f0`; report commit `ca8553d`.
- No tool or workflow source was modified; no new workflow was triggered.

## 2026-11-28 — Run 36 diagnostic strings and automatic workflow status

- Decoded the exact SeparteImages/Worker diagnostics from Run-50 inline constants: 0x004A08F4 `Gam Printer is in "Paused" state! please check.`; 0x004A0960 `Error on setting gam printer parameters.`; 0x004A09C0 `Error occured during Convert Word Document to Tiff.` (original misspelling preserved).
- The Worker false-return path at 0x004A02C1 uses the last message. The exact path fragments and stale-output deletion helper remain open.
- Focused doc update: `docs/THIDEPRINTINGTHREAD-FILE-WAIT-ANALYSIS-2026-11-28.md` commit `bf167a2`; Run 36 report commit `86918cc`.
- Push of Python files automatically triggered the existing `EMWAT parallel reverse-engineering lanes` workflow, run 67 / ID `46136978712`. This was not manually dispatched. At last check, native-regression was running the full Python suite, while word-print-com and image-ui-and-vmt were continuing their static-analysis jobs.
- No further Python/workflow-triggering file changes are planned while run 67 is in progress. Docs-only updates do not match the workflow's push path filter. No release package was built.

## 2026-11-28 — Run 35 additional failure-path coverage

- Added `test_request_drain_releases_registration_if_worker_creation_raises`. It forces ThreadingMixIn worker creation to raise and verifies the synchronous active-request registration is rolled back, so the drain counter cannot remain permanently nonzero.
- Test commit: `eba0ddb803d264ad6c469394b866eb2d7806b64a`.
- Together with the delayed-worker test, the new tests cover both sides of the request counter: registration-before-thread-start and rollback-on-start-failure.
- Neither test has been executed; no Actions run was started.

# Engineering follow-up — 2026-11-28 Run 35

## Track A — bridge request-drain race

### Defect

The prior request-drain counter was incremented inside `process_request_thread`. Python's `ThreadingMixIn.process_request` starts a new thread and returns to the serving loop; the worker may not execute its first instruction before the accept loop observes shutdown. Therefore the serving thread could stop while an accepted worker had not yet incremented the counter. `wait_for_requests_idle()` could incorrectly return true, after which `ThreadingMixIn.server_close()` would join that non-daemon worker without a timeout.

### Correction

- Override `_ServingThreadingHTTPServer.process_request` and increment the active count synchronously in the accept-loop thread before delegating to `ThreadingMixIn`.
- If worker creation/start raises, decrement and notify in the exception path.
- Decrement only from `process_request_thread`'s `finally` block after the worker has completed.
- The runtime's shutdown order remains: stop/join accept loop -> bounded worker drain -> socket/server close -> serving-thread join.
- On drain timeout, socket closure remains deferred and retryable; non-daemon request workers are not abandoned.

Implementation commit: `eaa87e4903b47fecf1c5af7aa9503ba44fe16f63`.

### Regression coverage

Added `test_request_drain_counts_accepted_socket_before_worker_first_instruction`:
- Patches the worker entry point to pause before its first base-class instruction.
- Sends a loopback heartbeat request.
- Verifies the drain hook still sees one active request while the worker is paused.
- Releases the worker, verifies the HTTP 200 `TickTack` response, then closes the runtime.

Test commit: `063f0c63666040b2d4d149fae08a3382db168a30`.

The test has not been executed. A local shallow clone attempt could not resolve github.com in this environment; no GitHub Actions run was started.

## Track B — Almas shutdown acceptance gate

Updated `docs/ALMAS-LIVE-END-TO-END-ACCEPTANCE.md`: the implementation now has an explicit bounded drain/retry policy, but it remains unaccepted until the deterministic worker-start race test, existing pending-request drain test, GTK close-retry test, and live Almas workflow are executed/verified.

Documentation commit: `38f68dc0f0c2acbf8b9039f29d10287ded835358`.

## Remaining external gates (current)

- Implement the evidence-backed GTK startup injection in docs/ALMAS-GTK-STARTUP-WIRING-PLAN.md. The loopback Origin/Referer and successful request/response envelope are already captured; do not ask for or guess an external Almas hostname.
- Run the actual Almas -> LibreOffice Writer -> Save/close -> response -> Almas persistence test and reopen the document to verify a unique saved marker.
- Run the targeted Python bridge drain/race and GTK shutdown tests locally. Run-67's automatic Python regression step was cancelled; no full suite pass/fail result exists.
- Obtain a gap-free successful Windows response capture only if byte-for-byte full-body parity is required; the current PCAP has 68 missing response payload bytes.
- Complete WordConfig/signData mapping only to the extent required by the live acceptance fixture. TIFF-only letterImages remains deferred.
- Actual Windows forced-termination behavior remains outside the bounded graceful-shutdown guarantee.

No Linux release package was built. No additional workflow was dispatched. PR #2 remains open Draft; no PR was merged.


## 2026-11-28 — Python Bridge CI stall source audit

- Added `docs/BRIDGE-CI-STALL-INVESTIGATION-2026-11-28.md` after auditing the active Python test suite's wait/join sites and the BridgeRuntime startup path.
- Latest observed run `46149684182` remained in `Run bridge transport tests`; GTK and Debian package jobs passed on the same commit. The diagnostics artifact had not yet uploaded, and active job-log retrieval returned 404/BlobNotFound.
- Most explicit test waits/joins are bounded. `BridgeRuntime.start()` still relies on an unbounded `wait_until_serving()` contract; the real server currently signals it on serve-loop entry and exit. This is a lifecycle hardening candidate, not a proven cause of the CI stall.
- Next action is to inspect the uploaded per-test log/traceback, identify the exact blocking test, then make a targeted fix. No Python runtime code change or complete-suite pass is claimed.


## 2026-11-28 — REA Delphi VMT capability boundary

- Current work-branch head at this note: `39e4b859a55ba77c8830a3ac2527706efda3e628`; PR #6 remains Draft/open/unmerged.
- REA source review found its Delphi VMT/class recovery is still a proposed feature request (#2811), not a built-in parser. Its Ghidra provider accepts `REA_GHIDRA_SEED_FILE` in `address<TAB>kind[<TAB>name]` format; the issue reports one external Delphi 7 PE32 parser experiment importing 1,610 method seeds successfully.
- Next REA step is a read-only, external VMT parser pilot on the exact EMWAT PE/BPL after compiler-layout invariants are proven. Do not assume Delphi 7 from PE32 alone, and do not claim any REA run or recovered EMWAT class/method count yet.
- Ghidra/REA installation is an analyst-host prerequisite and version-sensitive; run `rea doctor --json` on the actual analyst host before selecting a provider. REA is not an EMWAT runtime dependency.
- Detailed boundary and procedure: `docs/REA-ASSISTED-REVERSE-ENGINEERING-PLAN-2026-11-28.md`.


## 2026-11-28 — Python Bridge root cause and fix handoff

- Artifact `python-bridge-diagnostics-46149684182` identifies the stall: 337 tests finished in 11.037s, then interpreter shutdown hung on a non-daemon fake serve thread left alive by two Runtime cleanup failures.
- Fixed `BridgeRuntime._close_once()` to close the listening socket after a successful bounded request drain even when shutdown raises, preserving the first error and retry behavior.
- `EditWordDocumentRequest.external_parameter_bindings` now defaults to `()` for backward-compatible manual construction; parser-created requests continue to pass actual resolved bindings.
- Added optional pytest test extra and installed it in the Python Bridge workflow; this addresses the `test_pe_va_ranges` import error.
- Latest validation queued on head `714b06f10e390688e584eec87c87a8d3dcf32544`: Python `46150833510`, GTK `46150833548`, Debian `46150833597`. Inspect results before claiming green.
- Full diagnostic and failure list: `docs/BRIDGE-CI-STALL-INVESTIGATION-2026-11-28.md`.


## 2026-11-28 — scanner ColorDepth/VMT findings

- Run 51 deep scanner artifact `15263439921` closes the `colorDepth` internal mapping: 1=black/white, 4=grayscale, 8=grayscale-or-256-colour, 24=24-bit colour; zero is unmatched/default. Both `VerifyConstraints` and `Finalization` agree.
- `TScanCommand` stores the options at `+0x08/+0x0C/+0x10/+0x14`: colour selector, min resolution, max resolution, max file size.
- Existing EMWAT VMT script assumes a later Win32 layout, unlike REA issue #2811's Delphi 2–2007 profile. Candidate `TScanCommand` VMT `0x004F1F94` validates self/class-name/size/parent; `0x004F1F3C` is the self-pointer slot, not a separate false candidate. Field-table raw bytes contain candidate names but are not structurally parsed; method-table pointer `0x004F20B9` reports count zero and trailing bytes are not yet attributable to methods. Do not use Delphi 7 offsets blindly.
- Details: `docs/SCANNER-XML-SERIALIZATION-CONTRACT-2026-11-28.md`, `docs/IMAGE-SCANNER-EDITOR-CALLGRAPH-INVENTORY.md`, `docs/REA-ASSISTED-REVERSE-ENGINEERING-PLAN-2026-11-28.md`.


## 2026-11-28 — Word close/save, SignData and Delphi 10 metadata

- undelphi 0.5.1 successfully parsed the actual EMWAT BPL as Delphi 10 Seattle 30.0 Win32: 526 classes, 3,862 extended methods, 1,192 extended fields, 3,834 Ghidra seeds. This is not yet an REA/Ghidra execution.
- VMT header start for TScanCommand is `0x004F1F3C`; class pointer is `0x004F1F94`. The previous apparent second candidate was the header/self-pointer address, not a separate VMT.
- TWordApplication event fields and TMethod assignments prove `0x004CD154` is BeforeClose and `0x004CD54C` is BeforeSave despite stale TD32 labels.
- BeforeClose checks `ReadyToClose`, queries Document.Saved, and conditionally shows the Persian Yes/No/Cancel prompt when unsaved and `OpenAsFree` is true. Yes prepares SaveChanges=-1; No prepares 0; Cancel sets the event Cancel word.
- BeforeSave intercepts Word's event, handles the custom save path, and can invoke `PrintWithGamPrintOptions`; controller autosave is a separate `OnControlerNotify -> CostumizeRecAndCC -> Document.Save` route.
- `SignData` is stored at TWordViwer+0xF4 and consumed by GetCaptionItemFont for the caption-item key `signData`; its payload format remains opaque.
- `ReadyToClose` is a busy gate toggled by field processing/save/controller paths. `OpenAsFree` is read but no direct writes were found in this BPL; locate host-side initialization before asserting the Almas-mode prompt behavior.
- Full trace: `docs/WORD-AUTOMATION-CLOSE-SAVE-EVENT-CROSSWALK-2026-11-28.md`.
- Next: trace host-side `OpenAsFree` initialization, the `TWordApplication` connection-point helper/IID, `PrintWithGamPrintOptions` and BeforePrint selection, then merge TD32 seeds with undelphi seeds and run REA/Ghidra. Keep live Almas acceptance marked pending.


## Latest handoff — 2026-11-28

- Latest analysis artifact run `46153451750` succeeded. It parsed 8,411 TD32 procedures into validated executable addresses and emitted `rea-combined-seeds.tsv` with 8,411 unique function labels. The Word/scan index contains 859 procedures. REA/Ghidra has not yet been run; use the artifact from the workflow run.
- Current branch PR checks on head `23b4d38`: Python Bridge, GTK and Debian package all passed. PR #6 remains Draft/open/unmerged.
- Word close/save event mapping is now strong: BeforeClose `0x004CD154`, BeforeSave `0x004CD54C`; the Persian Save/Discard/Cancel prompt and its SaveChanges branches are documented.
- SignData is stored in `TWordViwer+0xF4` and consumed by GetCaptionItemFont for the caption key `signData`; payload encoding/rendering parity remains open.
- Save may invoke `PrintWithGamPrintOptions`; BeforePrint selects between `LoadOptions` and `WordAppDocumentBeforePrintBGPrint` using `fBG_Printing`. Save-before-print policy is controlled by registry flags.
- Next: trace `THidePrintingThread.Execute` (`0x004A1AA0`) and `TEmwatDocPrintHandler.Execute` (`0x004A609C`), prove file wait/worker completion, then import the combined seed file into REA/Ghidra. Also locate the host-side writer of `OpenAsFree`; do not infer its runtime value from this BPL alone.


## Latest handoff — print worker and SignData CFG — 2026-11-28

- Latest CFG/VMT run `46154581970` succeeded; artifact `emwat-undelphi-rtti-and-rea-seeds`.
- VMT confirms `THidePrintingThread.Execute=0x004A1AA0` and `TEmwatDocPrintHandler.Execute=0x004A609C`. TD32 labels at these addresses are stale.
- THidePrintingThread hides the Word window titled `Printing` using FindWindowW/ShowWindow(SW_HIDE), 15 ms polling, with a 500- or 10,000-iteration cap.
- TEmwatDocPrintHandler.ForgotMe sets FAbort and terminates/waits; TEDPController.Notify invokes it. TPrintJobs uses GetCurrentThread pseudo-handle keys, not process IDs.
- TCreateTiff.SeparateImages checks GAM printer pause state and uses LZW/MultiFrame TIFF settings; GDI+ vtable method names still need exact mapping.
- SignData is read for caption key `signData` in GetCaptionItemFont and flows to EmbedTextToImage with TCaptionItem metadata; payload decoding and output byte parity remain unverified.
- TWordViwer has no published properties; OpenAsFree remains private with no direct writer found in this BPL.
- Next: decode caption XML attributes and image helper calls, trace main print-worker helpers and string xrefs, map Save/SaveAdd/Flush slots, and locate host-side OpenAsFree initialization.
- Detailed report: `docs/PRINT-WORKER-TIFF-SIGNDATA-CROSSWALK-2026-11-28.md`.


## 2026-11-28 — IAT analysis pipeline fix

- Inspected XMLRTL artifact `15277939670` from run `46182337714`. It did not actually resolve `0x0062ED30`: the import-thunk scanner used over-escaped byte literals and therefore could not match `FF 25` / `FF 15`; the workflow also omitted the full import/caller report from the artifact.
- Fixed `tools/scan_pe_import_thunks.py` to match the actual x86 opcode bytes, fixed `tools/trace_import_and_callers.py` to emit its detailed report to stdout, and fixed the closure workflow to include that report and watch the analysis scripts in its path filters.
- New closure run `46182994432` and standard Python/GTK/Debian CI runs on head `766f10e` were in progress at the time of this note. Inspect artifacts and exact-head checks before claiming success.
- The previous no-match result is withdrawn. The `0x00401250` target, `no` comparison semantics, and actual ForceSinglePageFiles getter/default remain unresolved. No runtime behavior was changed.


## 2026-11-28 — ForceSinglePageFiles default closed by cross-callsite ABI

- Run 46182994432, XMLRTL artifact 15277829081, fixed the earlier thunk-scan false negative: 0x00401250 is a real JMP [IAT] thunk through slot 0x0062ED30.
- The IAT slot is not named by pefile's standard import descriptor table; raw on-disk value 0x00231F32 is outside the analyzed image. A Delphi .idata package-import scanner was added to resolve the package descriptor and thunk relation.
- Cross-callsite ABI resolves the helper's behavior without guessing its module name: 0x004EA7CF passes the output-string address in EAX and literal no in EDX; 0x004B790A passes TWordViwer+0xF4 as destination and a UnicodeString input as source. This matches Delphi @UStrAsg (destination EAX, source EDX).
- Therefore no is the output-string default when forceSinglePageFiles is absent, not a comparison value. When present, the attribute is read and converted to a string. The TD32 Set_ForceSinglePageFiles label at 0x004EA7A8 is getter-shaped; the TD32 Get_ForceSinglePageFiles label at 0x004EA760 actually registers the constraints child node.
- Exact package import identity and accepted lexical values still need closing. No runtime code changed. New workflow run after the package-import and additional caller tracing updates is pending; inspect it before claiming final symbol resolution.


## 2026-11-28 — GDI+ TIFF call-chain expansion

- Print-worker artifact 15278686342 from run 46183114860 confirms GDI+ imports: GdipSaveAddImage (IAT 0x006307CC), GdipSaveAdd (0x006307D0), GdipSaveImageToFile (0x006307D8), GdipDisposeImage (0x006307DC), GdipCreateBitmapFromFile (0x0063074C), and GdipLoadImageFromFile (0x006307EC).
- TD32 symbols identify GDI+ import thunks at 0x00481C5C/0x00481C6C/0x00481C74 and TGPImage.Save overloads at 0x004908AC/0x004908E4/0x00490950/0x004909B4 plus SaveAdd overloads at 0x00490A18/0x00490A84.
- These are symbol/import inventories, not proof of the actual TCreateTiff call order or final flush. The latest analysis workflow expands tracing to these bodies/callers and TCreateTiff.SeparateImages at 0x004A0148. Inspect the new artifact before implementing TIFF lifecycle behavior.


## 2026-11-28 — exact RTL import and AnsiString correction

- XMLRTL artifact 15278367576 from run 46183230174 resolves IAT slot 0x0062ED30 to rtl230.bpl descriptor 1, entry 76, symbol @System@@LStrAsg (AnsiString assignment).
- This supersedes the earlier @UStrAsg hypothesis. The forceSinglePageFiles default literal no is assigned to an AnsiString output buffer before the attribute-presence check; absent-attribute default is AnsiString no.
- TWordViwer.LoadDocument callsite 0x004B790A assigns the field at TWordViwer+0xF4 through the same @LStrAsg helper, establishing AnsiString storage for SignData. This does not decode the payload.
- The latest workflow also traces callers of 0x00401250 and additional TXMLOutputType class methods; inspect its artifacts for any further confirmation. No runtime code changed.


## 2026-11-28 — SignData consumer path and helper follow-up

- TWordViwer.GetCaptionItemFont at 0x004C19C0 compares the caption item's name to literal signData (0x004C2718) through helper 0x004012D8. On match, it reads TWordViwer+0xF4 as caption text; otherwise it reads the item's own XML/interface value.
- The +0xF4 field is assigned via rtl230.bpl @System@@LStrAsg, so the SignData storage path is AnsiString. The consumer path leads into caption text processing and EmbedTextToImage.
- New SignData trace targets include helpers 0x004BFDB0, 0x004C17CC, 0x004012D8 and 0x00401348. Inspect their artifacts before inferring SignData grammar or adding a decoder. Byte-level output parity remains unverified.


## 2026-11-28 — SignData exact compare and helper classification

- 0x004012D8 resolves to rtl230.bpl @System@@LStrEqual; GetCaptionItemFont compares the caption key to signData using AnsiString equality.
- 0x004BFDB0 is TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString), a typed WordConfig field setter/converter; it is not yet a SignData decoder.
- 0x004C17CC is TCreateTiff.PrintWordDoc(UnicodeString), not a payload parser.
- 0x00401348 uses IAT slot 0x0062ECB4; exact import resolution is queued through the Delphi .idata scanner.
- SignData field storage and caption consumer are established, but non-empty payload grammar and byte-level image parity remain open.


## 2026-11-28 — TIFF pipeline caller link

- TWordViwer.LoadDocument calls TCreateTiff.SeparateImages (0x004A0148) at 0x004B7A9C and 0x004B7ABD from two branches.
- SeparateImages creates/uses GDI+ image objects, reads frame counts and iterates frames. It dispatches through interface slots +0x48, +0x5C and +0x58.
- TGPImage.SaveAdd wrappers at 0x00490A18 and 0x00490A84 have no direct CALL xrefs; likely interface dispatch, but mapping is not yet proven.
- Next analysis correlates interface-table pointer references to Save/SaveAdd wrappers with those dispatch offsets. TIFF lifecycle/finalization order remains open.


## 2026-11-28 — SignData encoding boundary resolved

- IAT slot 0x0062ECB4 resolves to rtl230.bpl @System@@UStrFromLStr.
- SignData field TWordViwer+0xF4 is stored as AnsiString via @LStrAsg, selected by @LStrEqual on the exact signData key, then converted into a UnicodeString local buffer via @UStrFromLStr.
- This establishes the storage-to-consumer encoding boundary; it does not decode the SignData grammar or prove rendered-image parity.
- Do not implement a payload parser until separators, field order, escaping, and the WordConfig field mapping are traced and validated against a paired fixture.


## 2026-11-28 — GDI+ body/API evidence supersedes TD32 wrapper labels

- Print-worker artifact 15279151269: 0x004908E4 calls GdipSaveImageToStream; 0x00490950 and 0x004909B4 call GdipSaveAdd; 0x00490A18 calls GdipSaveImageToStream; 0x00490A84 calls GdipGetImageGraphicsContext; 0x00490AFE calls GdipSaveAddImage; 0x004908AC calls GdipGetImagePalette.
- Several of these bodies have TD32 names Save/SaveAdd/SelectActiveFrame that do not match the GDI+ API they call. Treat method labels as stale until verified by the body.
- SeparateImages dispatches via interface offsets +0x48/+0x5C/+0x58. Static pointer scans do not map most wrapper addresses into a vtable, so the interface-table encoding remains unresolved.
- Next: trace 0x00490AE8/0x00490B28/0x00490B64 and reconstruct the interface slots. Do not implement SaveAdd/finalization order yet.


## 2026-11-28 — SignData Unicode helper inventory

- 0x00401260 = rtl230.bpl @System@@UStrLen.
- 0x00401388 = @System@@UStrCopy; 0x00401390 = @System@@UStrDelete; 0x00401378 = @System@@UStrCatN.
- 0x00403248 = SysUtils.CompareText(UnicodeString); 0x00403268 = SysUtils.Trim(UnicodeString).
- 0x00401350 = @UStrFromWStr; 0x00401358 = @WStrFromUStr.
- GetCaptionItemFont converts SignData AnsiString to UnicodeString, checks a 0x400 length boundary, and uses UnicodeString copy/delete while calling the typed WordConfig field setter. This is consistent with segmented field processing, but delimiters, grammar and field order remain unknown.
- 0x004012F8 and 0x00401488 remain unresolved. New traces include adjacent debug strings and owner procedures.


## 2026-11-28 — WordConfig per-field encoding dispatch

- TWordViwer.SetFieldValue at 0x004BFDB0 checks exact encoding strings urlencoded and base64.
- urlencoded branch: helper 0x00455314, then string conversion/Trim.
- base64 branch: UnicodeString→WideString conversion, helpers 0x00455108 and 0x004735D0, then conversion back to UnicodeString.
- Other values use plain Trim. These are per-field encoding rules; do not assume all SignData segments use the same encoding.
- Next: resolve the three decoder/helper bodies and recover the GetXmlFieldInfo/GetDocFieldIndex field-name/index mapping before implementing any SignData parser.


## 2026-11-28 — SignData parser loop recovered

- GetCaptionItemFont converts SignData AnsiString to UnicodeString, then repeatedly reads a delimiter through interface slot +0xB8 and searches the buffer using helper 0x00401398.
- It copies the segment before the delimiter with UStrCopy, gets a TXmlWordConfigField descriptor through interface slot +0xB4, calls SetFieldValue, and removes the consumed prefix with UStrDelete. The last remainder is handled after the loop.
- SetFieldValue decodes according to per-field encoding metadata: urlencoded, base64, or plain Trim. The delimiter is dynamic; do not hardcode a character.
- The empty SignData branch calls the image-field clearing path (FillImageField) and logs its completion.
- Still needed: resolve 0x00401398, delimiter value, GetXmlFieldInfo/GetDocFieldIndex field map, field order, and paired fixture. No parser/runtime changes.


## 2026-11-28 — decoder correction

- urlencoded: 0x00455314's body decodes percent escapes (%HH) and maps '+' to space, despite TD32's UrlEncode label. This is the confirmed URL-decoding path used by SetFieldValue.
- base64: the call path through 0x00455108/0x004735D0 is not yet proven to decode. 0x004735D0 is a short wrapper to 0x004738CC; Base64Decode procedures exist at 0x00473644/0x00473828/0x0047387C but are not linked to the field setter yet.
- New trace targets include those Base64 procedures, 0x004551FC and 0x00402908. Do not implement the Base64 decoder until the caller chain is proven.


## 2026-11-28 — WordConfig field-map findings

- GetDocFieldIndex (0x004C0550) builds/updates the GAM document f-array; it logs field count and completion.
- Signature field regex: ^sign.*end[0-2]?[0-9]?$; separate SignsArea key.
- Supports single and multi-value XML field extraction; tracks XML index and twin-field relationships.
- Skips fields by business rules, repeat processing, or exceptions; missing twin field and invalid GAM password have abort paths.
- GetXmlFieldInfo (0x004BFC18) performs UnicodeString-key lookup and returns field index/metadata. The SignData delimiter and encoding are therefore selected through the field map.
- Exact field names/order/indexes/twin relationships still need the real XML/GAM fixture. No runtime code changed.


## 2026-11-28 — Base64 field decoder confirmed

- Existing body-level trace and Wine 11 direct decoder probe establish SetFieldValue 0x004BFDB0 → 0x004735D0 → 0x004738CC → 0x00473608 (decoded-size calculation) → 0x00473700 (actual Base64 decoder).
- The 0x00473608 and 0x00473700 bodies decode despite misleading TD32 Base64Encode labels. The result is converted from AnsiString to UnicodeString through @UStrFromLStr.
- This closes generic WordConfig Base64 conversion. It does not yet prove that outer request signData traverses this field path or that arbitrary PNG bytes survive the AnsiString-to-UnicodeString conversion unchanged. Keep SignData opaque pending field-map association and paired Windows fixture/output.


## 2026-11-28 — GDI+ adjustor thunks

- Class RVA method table candidate: 0x0064AF40.
- Interface adjustor-thunk table candidates: 0x004846C0 (this adjustment -0x14), 0x00484B70 (-0x18), 0x00485B08 (-0x18).
- Example: 0x004845C1 adds -0x14 to EAX then jumps to 0x00490A18; 0x00484A71 adds -0x18 then jumps to the same method body.
- Class-table slots align with Clone (+0x48), SetPalette (+0x58), SaveAddImage (+0x5C), SaveImageToStream (+0x70), GetImagePalette (+0x74), but the object/interface owner is not yet proven.
- Next: inspect table contents/owners and all indirect CALL sites for +0x48/+0x58/+0x5C/+0x64/+0x68/+0x70/+0x74. Do not claim final SaveAdd/flush order until the active interface is identified.


## 2026-11-28 — IXMLFieldType interface metadata

- 0x004BCA88 = large GetXmlFieldInfo returning IXMLFieldType.
- 0x004BFC18 = separate small dictionary lookup returning TXmlWordConfigField.
- GetCaptionItemFont calls +0xB8/+0xB4 on the interface pointer stored in the TCaptionItem record. +0xB8 yields the dynamic delimiter passed to System.Pos (0x00401398); +0xB4 yields per-field metadata/encoding for SetFieldValue.
- Exact getter/property names remain unresolved; do not collapse separator/concater/concator.
- FillImageField is 0x004BC30C; the empty-SignData log is not evidence that 0x004BCA88 itself is FillImageField.


## 2026-11-28 — FillImageField attribution correction

- GetCaptionItemFont's empty SignData branch calls GetXmlFieldInfo at 0x004BCA88 and returns; no direct FillImageField call appears in that body.
- The "No sign data...FillImageField..." message belongs to an adjacent image-processing routine.
- FillImageField is 0x004BC30C; its direct caller scan is now included. Keep the clearing-path relationship unproven until the caller trace confirms it.


## FillImageField direct caller established (2026-11-28)

The WordConfig artifact 15279881376 confirms FillImageField at 0x004BC30C has two direct callsites, both inside FillTextField: 0x004BC9CB and 0x004BCA10. FillTextField therefore dispatches to image-field handling under two branches. This does not connect the separate "No sign data...FillImageField..." diagnostic to GetCaptionItemFont's empty SignData branch; that attribution remains open. The next run decodes the FillImageField field-name/type literals and traces FillTextField callers.


## TCaptionItem vtable attribution correction (2026-11-28)

Correction to the immediately preceding IXMLFieldType attribution: TD32 names GetCaptionItemFont (0x004C19C0) with a TCaptionItem parameter, and the +0xB4/+0xB8 indirect calls in that procedure dereference the TCaptionItem parameter's vtable. They are not proven IXMLFieldType getters. The dynamic delimiter is supplied by the interface pointer stored in the TCaptionItem record at +0xB8; +0xB4 supplies per-segment metadata/encoding. The exact interface type remains under crosswalk. Exact property names remain unresolved. GetXmlFieldInfo at 0x004BCA88 separately returns IXMLFieldType for the document field-map path and must not be conflated with the TCaptionItem parser interface. A new symbol search targets TCaptionItem/GetCaptionItemFont.


## TXMLFieldType property getter / adjustor-thunk map (2026-11-28)

The WordResponseXML symbol table and procedure bodies identify these getter pairs:

| Property | Getter body | Interface adjustor thunk |
|---|---:|---:|
| Mimetype | 0x00478568 | 0x00474EF0 |
| Encryption | 0x004786A4 | 0x00474EF5 |
| Separator | 0x004787F0 | 0x00474EFD |
| Concator | 0x0047893C | 0x00474F05 |
| ParamId | 0x00478A84 | 0x00474F0D |
| IsNew | 0x00478BC8 | 0x00474F15 |

The Mimetype entry at 0x00474EF0 is a direct JMP; the remaining getter stubs at 0x00474EF5/0x00474EFD/0x00474F05/0x00474F0D/0x00474F15 first add -0x50 to EAX, then jump to their getter bodies. This is a concrete interface-adjustor pattern. Semantically, Get_Encryption is the likely source for the per-field urlencoded/base64 selector, and Get_Concator is the likely SignData delimiter getter. The parser's +0xB4/+0xB8 slots are consistent with Encryption/Concator respectively, but the actual interface table entries are still being scanned; do not call the slot mapping final until those entries are matched.


## TXMLFieldType getter-label mismatch — body strings take precedence

The first body-level attribute strings contradict several TD32 getter labels:
- TD32 Get_Encryption at 0x004786A4 passes the literal at 0x0047871C, decoded as "mimetype".
- TD32 Get_Separator at 0x004787F0 passes 0x00478868, decoded as "encryption".
- TD32 Get_Concator at 0x0047893C passes 0x004789B4, decoded as "separator".

Therefore do not map interface slots from TD32 method names alone. The literal passed to the XML attribute accessor at 0x0044B4C0 is the current body-level evidence. The +0xB4/+0xB8 slot mapping is still open; +0xB4 plausibly returns the encryption selector, and +0xB8 plausibly returns the separator delimiter, but the interface table must confirm. The "concator" attribute may be read by a later getter (the 0x00478A84/0x00478BC8 bodies have not yet had their string literals decoded).


## 2026-11-29 — seven-lane parallel closure continuation

- Expanded .github/workflows/emwat-parallel-closure-next.yml from four to seven independent read-only analysis jobs. New jobs: sign-data-producer, image-file-lifecycle, and gdiplus-dispatch-closure; existing XMLRTL, SignData caption, WordConfig, and print-worker lanes remain intact.
- Workflow expansion commit: ec331aea0faf002f36aec9361c6273812271d00d. The change is on work/parallel-closure-2026-11-28; it does not alter runtime behavior or merge PR #6.
- The indirect-VMT scanner source currently has the safe intermediate module_desc expression and no escaped quote sequence inside the f-string. The earlier CI SyntaxError was recorded at line 78 in the prior run; the fetched current source is already corrected. Re-run the expanded workflow and inspect each artifact before treating this as closed.
- Seven lanes and their boundaries are listed in docs/SEVEN-LANE-CLOSURE-2026-11-29.md.
- This workflow is static PE/TD32 analysis only. Do not claim live Almas acceptance, Windows output parity, printer/scanner acceptance, or TIFF/SignData byte parity. Keep PR #6 Draft/open/unmerged.
- The connector's commit-to-workflow-runs lookup only reports pull-request-triggered runs; an empty result for the push commit is not evidence that the push workflow did not run. Verify through Actions UI or a run-list endpoint before reporting CI status.


## 2026-11-29 — closure workflow failure diagnosis and repaired run

- Historical runs #70 (46187432592) and #71 (46187515863) completed successfully with the original four lanes; all four jobs passed and each run produced four non-expired artifacts.
- Runs #72–#76 (46189053468, 46189115692, 46189118891, 46189121357, 46189124249) failed before job creation; GitHub returned no jobs and no artifacts for these runs.
- Root cause found in the workflow source: sign-data-producer was accidentally placed at root indentation rather than under jobs:. The workflow therefore failed validation before job creation. The three new lane keys are now consistently nested under jobs:.
- The push.paths allowlist was also incomplete: it omitted tools/list_td32_symbols.py and bpl-analysis/EmwatMethods-import-and-caller-trace.md, both referenced by job commands. Both paths are now included.
- Repair commit: f6d8b2aa195a6e25443ff414974ee2c369f071c4. The push automatically created run #77 (46189425303); GitHub has parsed seven separate jobs: XMLRTL, SignData caption, WordConfig, print worker, SignData producer, image-file lifecycle, and GDI+ dispatch. At handoff time all seven were in progress; final conclusions and artifacts are pending.
- A manual workflow_dispatch was not separately invoked: the corrective push triggered the configured push event and produced the seven-job run. Do not report the run as green until all seven jobs complete and all artifacts are reviewed.
- The three main project workflows on commit 3d9b81f (Python Bridge, GTK Desktop, Debian Package) passed independently. PR #6 remains Draft/open/unmerged. No runtime behavior was changed.


## Run #77 interim artifact review — 2026-11-29

Run 46189425303 has now completed five of seven lanes successfully: xmlrtl-contract, sign-data-caption, sign-data-producer, image-file-lifecycle, and gdiplus-dispatch-closure. WordConfig and print-worker remain in progress at the latest poll. Five artifacts are present and have been downloaded for static review; do not mark the full run green yet.

Evidence notes from the downloaded artifacts:
- SignData producer: LoadDocument at 0x005EE961 is a direct caller of 0x004B7724. The additional requested addresses 0x004B790A, 0x004B7AEB, and 0x004B7B2F have no direct CALL xrefs in the artifact, consistent with internal control-flow targets rather than independent call targets. The exact store into TWordViwer+0xF4 still needs confirmation in the procedure body; the producer-to-field chain is not closed.
- Image lifecycle: 0x004AFE88 and 0x004AFEB8 are six-byte import-jump wrappers through IAT slots 0x00630D34 and 0x00630D1C. The ImageGear import crosswalk separately identifies IG_save_file and IG_image_is_valid nearby, but the exact wrapper-to-import slot pairing must be reconciled before attributing them. This is not yet a complete file create/consume/cleanup chain.
- GDI+ dispatch: the three candidate interface tables at 0x004846C0, 0x00484B70, and 0x00485B08 contain ordered absolute-VA entries targeting wrapper bodies. The GDI+ import crosswalk identifies GdipSaveAddImage (IAT 0x006307CC), GdipSaveAdd (0x006307D0), GdipSaveImageToStream (0x006307D4), GdipSaveImageToFile (0x006307D8), GdipDisposeImage (0x006307DC), and GdipLoadImageFromFile (0x006307EC). This improves the dispatch crosswalk, but does not yet prove the runtime Save/SaveAdd/finalization order or TIFF frame order.
- The artifacts are static-analysis outputs only. They do not prove runtime SignData decoding, WordConfig behavior against live Almas, physical printing/scanning, or Windows/Linux byte parity.


## Run #77 final result and Print Worker follow-up — 2026-11-29

- Run #77 (`46189425303`) completed with all seven jobs successful and seven non-expired artifacts. This supersedes the interim five-of-seven/two-pending status recorded above.
- The Print Worker job completed successfully; its downloaded artifact was inspected locally. The extended indirect-call scan found five SeparateImages sites at `0x004A0470` (+0x48), `0x004A04BA` (+0x70), `0x004A04F9` (+0x74), `0x004A0507` (+0x5C), and `0x004A0568` (+0x58).
- New detailed analysis: `docs/PRINT-WORKER-GDIPLUS-VMT-2026-11-29.md`. Important correction: wrapper symbols and native call targets reveal a semantic mismatch in part of the current GDI+ import crosswalk. Do not treat the native-call map or VMT slot mapping as fully closed until the IAT/imports and object interface ownership are revalidated.
- The workflow is static analysis only. Live Almas, physical printer/scanner, TIFF frame ordering, and Windows/Linux byte parity remain acceptance gates. PR #6 remains Draft/open/unmerged.


## 2026-11-29 — GDI+ import/wrapper reconciliation correction

The dedicated audit `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md` supersedes any earlier wording that described the SeparateImages Save/SaveAdd slot map as fully closed. The PE import descriptor and raw six-byte jump thunks now establish: `0x00481C5C -> GdipDisposeImage`, `0x00481C64 -> GdipSaveImageToFile`, `0x00481C6C -> GdipSaveImageToStream`, `0x00481C74 -> GdipSaveAdd`, and `0x00481C7C -> GdipSaveAddImage`. Several TD32 labels/wrapper signatures disagree with those destinations and with their argument shapes. The five SeparateImages sites support initial-save / frame-query / SelectActiveFrame / SaveAdd(image) / final-Flush hypotheses, but the live object-to-table mapping is still unproven. No runtime implementation changes are permitted from this static evidence alone.


## 2026-11-29 — GDI+ TIFF dispatch correction and ownership closure

A direct PE export-directory parse establishes that `0x0064AF00` is part of the Export Address Table, not a method/VMT table. EAT names correct the earlier TD32 misattribution: Save(filename, image format, encoder parameters) at `0x00490A18`; SaveAdd(image, encoder parameters) at `0x00490A84`; SaveAdd(encoder parameters) at `0x00490AE8`; SelectActiveFrame at `0x00490B28`. Their wrapper bodies agree with the IAT-resolved GDI+ APIs.

The TGPImage VMT is `0x00484780`; its interface table at `0x00484704` specifies vtable `0x00484678` and interface offset `0x14`. This matches the constructor return-pointer adjustment in SeparateImages. The exact callsite slots are now located in that vtable: +0x48 (`0x004846C0`), +0x70 (`0x004846E8`), +0x74 (`0x004846EC`), +0x5C (`0x004846D4`), +0x58 (`0x004846D0`). +0x48/+0x5C/+0x58 now map to Save / SaveAddImage / SaveAdd and their exact GDI+ native APIs. +0x70/+0x74 thunk target verification remains in progress. No Linux runtime changes. Full evidence: `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`.


## 2026-11-29 — Full TGPImage TIFF dispatch closure

The final parallel artifact resolves all five SeparateImages indirect slots through the verified TGPImage interface vtable at `0x00484678`:

- `+0x48` → `TGPImage.Save(UnicodeString, IGPImageFormat, IGPEncoderParameters)` → `GdipSaveImageToFile`.
- `+0x70` → `TGPImage.GetFrameCount(GUID)` → `GdipImageGetFrameCount` (wrapper `0x0049021C`, thunk `0x00481D04`, IAT `0x00630788`).
- `+0x74` → `TGPImage.SelectActiveFrame(GUID, UINT)` → `GdipImageSelectActiveFrame` (wrapper `0x00490B28`, thunk `0x00481D0C`, IAT `0x00630784`).
- `+0x5C` → `TGPImage.SaveAdd(IGPImage, IGPEncoderParameters)` → `GdipSaveAddImage`.
- `+0x58` → `TGPImage.SaveAdd(IGPEncoderParameters)` → `GdipSaveAdd`.

Constructor provenance is also closed: `0x0048FF60` converts the UnicodeString path with `rtl230.bpl!@System@@UStrToPWChar`; the false embedded-color-management flag at both SeparateImages constructor sites selects `GdipLoadImageFromFile` (not the ICM variant); the object is converted to its interface subobject with offset `0x14`; `IntfCopy` and `IntfClear` manage the interface locals. The VMT interface entry's vtable pointer and offset match this exactly.

This establishes the static native sequence: **Save(MultiFrame) → GetFrameCount → SelectActiveFrame → SaveAddImage(FrameDimensionPage) for each additional frame → SaveAdd(Flush)**. Encoder GUID/value semantics and runtime file/Almas acceptance remain separate gates. No Linux runtime implementation was changed from static evidence.

Analysis workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/46226716628
Detailed evidence: `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`.



## 8. Encoder GUIDs, TIFF codec cache, and exact save flags

The parallel encoder artifact resolves the GUID indirections (the values at 0x0062A804/84C/810 are pointers, not inline GUIDs):

| Pointer slot | GUID address | GUID | Meaning |
|---|---:|---|---|
| 0x0062A804 | 0x00628228 | 292266FC-AC40-47BF-8CFC-A85B89A655DE | GDI+ EncoderSaveFlag |
| 0x0062A84C | 0x00628198 | E09D739D-CCD4-44EE-8EBA-3FBF8BE4FC58 | GDI+ EncoderCompression |
| 0x0062A810 | 0x00628168 | 7462DC86-6180-4C7E-8E3F-EE7333A7A483 | FrameDimensionPage |

The TGPImageCodecInfo enumeration compares native codec FormatId values with image-format GUIDs and fills BSS cache slots:

| Image format GUID VA | Format | Cache global |
|---|---|---:|
| 0x006280B8 | BMP | 0x0062B32C |
| 0x006280E8 | JPEG | 0x0062B330 |
| 0x00628108 | GIF | 0x0062B334 |
| 0x00628118 | TIFF | 0x0062B338 |
| 0x006280F8 | PNG | 0x0062B33C |

The PE EAT corrects another TD32 label shift: 0x0048EDA8 is TGPImageFormat.InitializeCodecs; 0x0048ED8C is TGPImageFormat.GetTiff, and it copies the TIFF cache interface at 0x0062B338. Nearby exports are GetCodecId=0x0048ED18, GetGif=0x0048ED28, GetGuid=0x0048ED44, GetJpeg=0x0048ED54, GetPng=0x0048ED70, GetTiff=0x0048ED8C. The previous TD32 labels in this range are shifted and must not be used as the export-name source.

The encoder parameter values in SeparateImages now have exact GUID semantics:
- EncoderCompression = 2 → LZW.
- EncoderSaveFlag = 18 → MultiFrame on the initial Save.
- EncoderSaveFlag = 23 → FrameDimensionPage for each additional page.
- EncoderSaveFlag = 20 → Flush in the final SaveAdd.

This closes the static GDI+ multipage TIFF sequence, including the TIFF codec identity. It does not yet establish byte-for-byte parity or live Almas acceptance.

## 9. Word print worker sentinel is a separate completion stage

THidePrintingThread.Execute (0x004A0E88) uses RTL FileExists (0x004032C0) to poll for JobFinishes.GAM (0x004A1784). The string has four literal references, all in this worker's wait loop; the BPL contains no matching producer reference. The producer is therefore outside this module and is likely in the GAM virtual-printer/monitor process, but that external ownership is not yet proven.

The worker computes a deadline from the page count: Time + (30 + 2 × page_count) / 86400 days, i.e. 30 seconds plus 2 seconds per page. It polls with Sleep(10) (10 ms). If the sentinel remains absent, it checks OS version and invokes ShellExecuteW to run taskkill.exe /f /t /im zvprtsrv.exe, then net stop Spooler and net start Spooler (the newer branch uses the RunAs verb). The timeout message “TIFF Creation Timed Out. Check Doc Margins” is emitted on this worker path.

The .tif extension literal at 0x004A071C is separately referenced by SeparateImages; it is not the JobFinishes.GAM sentinel. The worker's timeout is therefore a printer-job completion wait, not the final GDI+ SaveAdd/Flush call. Do not port Windows process killing or global Spooler restart to Linux; implement a scoped per-job CUPS/IPP completion signal and bounded cleanup after the producer contract is established.

Evidence: five-lane workflow run 46227178460, artifacts emwat-gdiplus-tiff-encoder-guid-codec-map and emwat-worker-output-sentinel-lifecycle.


## 2026-11-29 — Parallel reverse-engineering follow-up (Run #85 / Deep #56)

The branch advanced to `80547b881bfd6364109d06f5b361f8c602d0b71c` before this follow-up. Run #85 (46228412666) passed all three jobs; Deep follow-up Run #56 (46227610621) passed all four; GDI+ ownership/codec Run #11 (46227178460) passed all five. The PR-triggered Debian package, GTK smoke, native image core, and Python bridge checks for the analyzed head also passed.

New evidence is consolidated in `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md`. Highlights: Word event-context callback records populate BeforeSave/NewDocument/WindowActivate and a conditional BeforeClose-or-BGPrint slot; BeforeSave has a direct write of 0xFFFF to its by-reference Cancel argument when TWordViwer+0x5E is zero. Scanner VerifyConstraints compares none/jpg/yes/no and stores normalized values at known object offsets, but XML property names remain unresolved. The ImageEn trace corrects a misleading acquisition label: 0x00624F4C is a decrement-and-return helper, while 0x004B0154 is an unresolved import thunk called from DoPrintingPanel. GAM printer configuration INI literals and profile/registry API imports are mapped; effective file paths and helper argument order still need confirmation.

No runtime implementation changed. Static evidence and passing CI do not replace live Almas, Word, physical printer, or scanner acceptance. PR #6 remains Draft/open/unmerged.


### ImageEn acquisition edge closed (Run #56 artifact)

Correction to the immediately preceding ImageEn note: `0x004B012C` is the actual `PKIECtrl23.bpl!TImageEnMIO.Acquire` thunk (IAT `0x00630D84`), called from `TfrmImageTools.InsertPicture` at `0x0050A364`. `0x004B0154` is `TImageEnMIO.PrintImage` (IAT `0x00630D70`) and belongs to `DoPrintingPanel`; `0x00624F4C` only decrements `0x0062B404`. Scanner selection, source configuration, ADF/duplex mapping remain open. Full note: `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md`.


## 2026-11-29 — Cross-document correction: Word event slots and scanner XML names

A reconciliation against the older detailed contracts corrected two overstatements in the parallel follow-up note. First, Word event-field layout—not stale TD32 names—maps `0x004CD154` to `FOnDocumentBeforeClose`, `0x004CD54C` to `FOnDocumentBeforeSave`, and `0x004CD9C0` to `FOnNewDocument`; `+0x88` is conditional BeforePrint/LoadOptions. The ReadyToClose=0 Cancel write belongs to BeforeClose at 0x004CD154. `0x004CCBBC` is a print-field filter helper, not the registered close callback. Second, scanner XML names were already recovered: root `scan-document`, child `constraints`, properties `colorDepth`, `minResolution`, `maxResolution`, `maxFileSize`, and error property `error`. The remaining XML gap is defaults/empty values/serialization order and ownership of `none/jpg/yes/no` literals. Corrected note: `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md`.

## 2026-11-29 — Parallel closure update 2

New static findings are recorded in `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md`:

- Scanner XML now separates request/config properties (`type`, `driverDialog`, `imageEditor`, `multiJpegSupport`, `previousImageName`), output (`forceSinglePageFiles`, `constraints`), and response (`response-scan` v1.0 with `status`, `errorCode`, `scanedimage/imageName/encoding`). TD32 getter labels for `constraints` and `forceSinglePageFiles` appear swapped; key-string evidence is stronger than those labels.
- `TWordViwer+0x5F`, the flag used by BeforeClose/BeforeSave, is written by `OnTmrAutoSave` from the document-config status and view-mode getters. The two embedded comparison constants and full truth table remain unresolved.
- Correct GAM printer INI mapping: `general/hidestsdialog=1`, `general/sentinel=1`, `general/sentinelfile=JobFinishes.GAM`. EMWAT configures the filename; the actual sentinel file producer is not proven in this BPL.
- Production scanner GEAR path is separate from ImageEn/WIA editor acquisition: `TGearImgProc.SelectScanner → IG_scan_pages`; `SetCurrentPage → IG_scan_source_select`. ADF/duplex arguments remain unresolved.
- Four PR workflows for `b6310071` passed (native image core, GTK smoke, Python bridge, Debian package lifecycle). This is not physical hardware or Almas acceptance.

No runtime behavior was changed. Keep PR #6 Draft/open/unmerged. Do not add scanner/printer runtime behavior until the XML/GEAR/driver contracts are sufficiently grounded and covered by tests.

## 2026-11-29 — Evidence correction after helper cross-check

The latest parallel follow-up report now includes a correction section superseding parts of its earlier update 2:

- `forceSinglePageFiles` absent-attribute default is the AnsiString `no`; `0x004EA760` registers the `constraints` child node and is not its getter. Do not Boolean-coerce the attribute. Ownership of the `none/jpg/yes/no` branches remains unresolved because they traverse nested XML interfaces.
- `TWordViwer+0x5F` is written by `OnTmrAutoSave` at `0x004B9682` from document-config status/view-mode getters. Exact constants/truth table remain open; the previous “no writer found” note is superseded.
- `THidePrintingThread.Execute` consumes `JobFinishes.GAM`, removes stale output, polls every 10 ms, and uses a deadline of 30 s + 2 s/page. `CheckPrinterPaused` writes `general.ini`: `hidestsdialog=1`, `sentinel=1`, `sentinelfile=JobFinishes.GAM`. The sentinel producer is still unproven and must not be invented.
- Four CI workflows on latest docs HEAD `ec07b912` completed successfully (native image core, GTK smoke, Python bridge, Debian package lifecycle).

No runtime code changed. PR #6 remains Draft/open/unmerged.

## 2026-11-29 — Final cross-callsite corrections

- `forceSinglePageFiles`: absent-attribute default is AnsiString `no`; `0x004EA760` registers the `constraints` child node, while `0x004EA7A8` is the getter-shaped attribute resolver despite its stale TD32 Set label. Do not Boolean-coerce it. The `none/jpg/yes/no` branches still traverse nested XML interfaces and are not mapped to flat properties.
- `TWordViwer+0x5F` is written by `OnTmrAutoSave` at `0x004B9682`, from document-config status/view-mode getters. Exact constants/truth table remain open; the previous “no writer found” note is superseded.
- GAM sentinel: `THidePrintingThread.Execute` consumes `JobFinishes.GAM`, removes stale output, polls every 10 ms, and uses 30 s + 2 s/page. `general.ini` keys are `hidestsdialog=1`, `sentinel=1`, `sentinelfile=JobFinishes.GAM`. The producer remains unresolved.
- Accusoft's public TWAIN/ISIS documentation is recorded as a research lead only; it does not establish that the legacy `IG_scan_pages` / `IG_scan_source_select` exports in this binary use those newer API contracts.
- Four CI workflows on `ec07b912` passed. The next docs-only commit has new workflows pending; poll those before reporting latest-head status.

No runtime code changed. PR #6 remains Draft/open/unmerged.

## 2026-11-29 — GDI+ TIFF static closure

The TGPImage interface/VMT and GDI+ API sequence is now statically closed: initial Save(MultiFrame), GetFrameCount, SelectActiveFrame, SaveAddImage for each additional page, and final SaveAdd(Flush). EncoderCompression is LZW (2); EncoderSaveFlag values are MultiFrame (18), FrameDimensionPage (23), Flush (20). The five interface slots and constructor provenance are documented in `docs/PRINT-WORKER-GDIPLUS-VMT-2026-11-29.md` and `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`. Byte-for-byte TIFF output and live Almas acceptance remain unverified.

## 2026-11-29 — OpenAsFree formula and next artifact

The `OnTmrAutoSave` writer now has a known predicate: `OpenAsFree = (Status == K_status) OR (ViewMode == K_viewMode) OR (ViewMode is empty)`. The two literals are at `0x004BAB28` and `0x004BAB40`. The workflow `.github/workflows/emwat-word-close-bridge-next.yml` was updated to dump raw bytes and decoded text for these addresses, but no run was triggered from the current connector session; execute that workflow manually to obtain the strings. Current branch HEAD at the time of this handoff is `a4c0bd66e73c47af9fe4772d1d4a562873193415`.

## 2026-11-29 — OpenAsFree exact predicate closed

The Word close-bridge artifact (workflow run `46232068102`, artifact `15297804603`) decoded the two UTF-16LE constants: `0x004BAB28 = "edit"`, `0x004BAB40 = "free"`. The exact `OnTmrAutoSave` predicate is `Status == "edit" OR ViewMode == "free" OR ViewMode == ""`; only when all three alternatives are false is `TWordViwer+0x5F` cleared. This closes the static writer/predicate/literal chain. Runtime status/view-mode samples for actual Almas document types remain outstanding.

## 2026-11-29 — GEAR VMT and XML accessor correction

- Word flag fully statically resolved: `OpenAsFree = Status=="edit" OR ViewMode=="free" OR ViewMode==""`; UTF-16LE literals are at `0x004BAB28` and `0x004BAB40`.
- Important scanner XML correction: withdraw the earlier absent-`forceSinglePageFiles` default `no` claim. `0x004EA760` is TD32-labelled Get_ForceSinglePageFiles but requests `constraints`; `0x004EA7A8` is setter-shaped and writes the `forceSinglePageFiles` attribute. Literal `no` is passed through unresolved helper `0x00401250`; default semantics remain open.
- `TGearImgProc` VMT `0x004EE074` and instance size `0x60` recovered. Slots +0/+4/+8 are HasError/CheckOutputParameter/SelectScanner. Fields include `FResultImage +0x24`, `FOpened +0x28`, `FPageCount +0x2C`, `FCurrentPage +0x30`, `FImageFileName +0x34`, `FErrorCode +0x4C`.
- GEAR SelectScanner calls `IG_scan_pages`; return stored in FErrorCode. GetEditorModalResult maps byte 0/1/2/3 to 0/`0x80028`/`0x15`/2. The raw arguments remain opaque.
- `SetCurrentPage` does not read its integer argument; it calls `IG_scan_source_select` with VMT slot +0 result. `TfrmGScanPreview.ShowCropRectangle` is a second direct caller, passing helper `0x004049CC` output. Do not infer page-index semantics.
- Newer Accusoft TWAIN/ISIS docs are research leads only, not proof of legacy GEAR mode semantics.

See `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md` and the scanner callgraph inventory. No runtime code changed.

## 2026-11-29 — Final field-table correction

The TGearImgProc VMT self-pointer, instance size, class name, and first three virtual slots are verified. The previous exact field-name/offset pairs are withdrawn because the field-table bytes were emitted raw, not parsed, and they conflict with code-body evidence. Keep only direct offsets: HasError reads +0x24 via interface slot +0x0C; SelectScanner reads +0x28 via interface slots +0x0C/+0x04, calls IG_scan_pages, and stores its return at +0x4C. The long TD32-labelled SetEditorForm body at +0x004EFF94 treats EDX as page index, bounds it using +0x30, and writes +0x34. The short TD32-labelled SetCurrentPage at +0x004EFF6C ignores EDX and calls IG_scan_source_select with virtual slot +0 result. Names/types of these fields and exact GEAR argument meanings remain open.

Scanner XML helper cross-check: +0x00401448 resolves to rtl230 TInterfacedObject.AfterConstruction; +0x00401250 is a package jump whose runtime target is outside the file-backed PE, so the literal `no` at +0x004EA86C has no proven default meaning. Do not reassert the absent-attribute default.

## 2026-11-29 — ForceSinglePageFiles default restored from completed package-import artifact

A prior correction withdrew the default because the latest trace stopped at the relocated IAT pointer. That withdrawal was incorrect: earlier completed workflow `46184004625`, artifact `15279400408`, contains the Delphi BPL package-import crosswalk and resolves `0x0062ED30` to `rtl230.bpl!@System@@LStrAsg`. In `0x004EA7A8`, ESI is the output AnsiString address and the call at `0x004EA7CF` assigns literal `no` before checking `forceSinglePageFiles`. If absent, the output remains AnsiString `no`; if present, the attribute is read and converted to a string. `0x004EA760` registers the `constraints` child and calls AfterConstruction. The TD32 getter/setter labels are stale/swapped. Preserve the default as string `no`, not Boolean false. Accepted non-default values remain open.

## 2026-11-29 — Consolidated handoff

- Word: `OpenAsFree = Status=="edit" OR ViewMode=="free" OR ViewMode==""`; UTF-16LE literals at `0x004BAB28` and `0x004BAB40`.
- XMLRTL helpers: GetAttributeNodes `44B488`, HasAttribute `44B498`, SetAttribute `44B4C0`, GetChildNodes `44B4D8`, RegisterChildNode `44B508`. ForceSinglePageFiles getter-shaped routine `4EA7A8` defaults to AnsiString `no`; setter-shaped routine `4EA8A8` writes the attribute; `4EA760` registers `constraints`. TD32 labels stale.
- Scanner: colorDepth 1/4/8/24 maps to black/white, grayscale, grayscale-or-256-colors, 24-bit. minResolution +0x0C, maxResolution +0x10, maxFileSize +0x14 KiB. Output suffixes .tif/.jpg/.bmp; connector calls euGetASFileName and GetNextPage.
- ImageEn editor path: GetRoot → SelectAcquireSource(mask 0x01) → Acquire; MIO +0x38 set to 1. Enum bit is conditional pending deployed PKIECtrl23 RTTI. ScanPicture is stub. Separate from GEAR.
- GEAR VMT first slots confirmed; raw field offsets not assigned. IG_scan_pages and IG_scan_source_select arguments remain opaque.
- GAM Winspool imports are queue/printer inspection only; sentinel consumer waits 10 ms intervals, 30 s + 2 s/page; producer remains unproven.
- Linux TIFF now uses one full-height strip per page; 64×256 regression verifies rowsperstrip, LZW and multipage. Four standard CI workflows passed on code commit `2f713ee`.

See the parallel follow-up report for details. Physical scanner/printer and live Almas acceptance remain open.

## 2026-11-29 — SANE color-depth limitation

Current SANE reader accepts only 8-bit per channel: Gray8 or RGB8 (24 bits/pixel), including planar RGB. It rejects 1-bit/4-bit frames and has no indexed 8-bit palette format. This covers EMWAT colorDepth 8 grayscale and 24-bit RGB only; the 8-bit 256-color alternative and 1/4-bit modes are not implemented. No mode negotiation from EMWAT colorDepth is wired yet. Do not silently normalize bitonal/4-bit input to Gray8; preserve original depth or reject explicitly.

## 2026-11-29 — Scanner config property mapping completed

The nested `none/jpg/yes/no` values are now mapped:
- `type`: `none` → default TIFF index 1; `jpg` → JPEG index 2; internal +0x1D, explicit-none +0x1B.
- `driverDialog`: `none` → mode 1; `yes` → mode 2; internal +0x1E, companion +0x1C and yes flag +0x18.
- `imageEditor`: `no` disables; otherwise enabled at +0x19.
- `multiJpegSupport`: `no` disables; otherwise enabled at +0x1A.
- `previousImageName`: path +0x2C; existence flag +0x29.
Interface getter slots: +0xAC Type, +0xB0 DriverDialog, +0xB4 ImageEditor, +0xB8 MultiJpegSupport, +0xBC PreviousImageName. The output-model `forceSinglePageFiles` property remains separate; its full downstream file-splitting semantics are not yet proven.

## 2026-11-29 — Result-image and GAM install trace

- `TResultImage` factory `0x004EC8B4` receives config `type` index +0x1D and `driverDialog` mode +0x1E. Default TIFF index 1/mode 1 dispatches DeleteAllImages; index 1/mode 2 dispatches TSetOfMultiPageImages.DeleteImageFile; format indices 2/3/4 construct TSetOfMultiPageImages. TSetOfSinglePageImages constructor is called from unit Finalization, not the GetNextPage runtime path. Do not infer that `forceSinglePageFiles` selects it; downstream semantics remain open.
- `InstallZanPrinter` is only a printer-exists status probe (0 if present, 2 if absent), despite its name. `GetZanInstallDir` is called by TCreateTiff when the printer is absent; it checks registry/install state, waits up to 30 s in 100 ms intervals, and calls SetPrinterForTiffout after printer discovery. It builds a fallback installer command through helper 0x0040275C; exact command/verb strings still pending.

## 2026-11-29 — final parallel crosswalk additions

- Scanner XML accessor map: 0x004EA760=Get_Constraints; 0x004EA7A8=Get_ForceSinglePageFiles (absent default AnsiString `no`); 0x004EA8A8=Set_ForceSinglePageFiles. Response XML is v1.0 root `response-scan`, attrs `status/errorCode`, child `scaned-image` with attrs `imageName/encoding`; Base64 is child text.
- GEAR IAT map and GScanPreview UI calls are in the parallel follow-up. Multi-page page iteration is evidenced; duplex is not proven.
- Word events map to ApplicationEvents2 DISPIDs 6–9. OpenAsFree formula is known; its two compared literal strings remain pending.
- GAM print worker creates hidden Word.Application, prints through the GAM queue, checks BackgroundPrintingStatus and JobFinishes.GAM, and uses Windows-only taskkill/Spooler recovery on timeout. Sentinel producer remains external/unproven.
- WordConfig image fields use image/* with base64/urlencoded encodings; print content controls are Receivers, ReceiverDeps, ccReceivers, ccReceiverDeps with Persian `رونوشت: ` prefix.

No runtime code changed. PR #6 remains Draft/open/unmerged. Outstanding: GEAR result-image class VMT, TCaptionItem slots, LoadDocument caller/source, signature temp-file lifetime, literal OpenAsFree strings, and GAM sentinel producer.

## 2026-11-29 — SignData call boundary closed

The internal connector request keys are confirmed: `wordConfig`, `wordBody`, `letterImages`, `signData`. `wordConfig` is a required non-null receiver object; the call is `wordConfig.LoadDocument(wordBody, letterImages, signData)`. Missing wordConfig raises the binary's exact message `Requset XML is not valid (wordConfig parameter is null)`. Inside LoadDocument a separate per-document context object (class reference `0x004B104C`, identity pending VMT) stores letterImages at `+0x40` and signData at `+0xF4). Correction: this is not a field on TWordViwer itself.

OpenAsFree constants are now decoded: Status `edit`, ViewMode `free`; predicate is `Status=="edit" OR ViewMode=="free" OR ViewMode empty`. The SignData field source and argument order are closed; the context class VMT and exact consumer field mapping remain.

## 2026-11-29 — Word constant correction and GEAR import crosswalk

- Word `OpenAsFree` predicate operands are `0x004BA350`, `0x004BA368`, and `0x004BA388`. The earlier `0x004BAB28`=`edit` and `0x004BAB40`=`free` candidates are unrelated to this predicate and must not be used as its literal values. The workflow now dumps the actual operands.
- GEAR callsites are now exact: `0x004AFF30 → GEAR32PD.DLL!IG_scan_pages` called from `TGearImgProc.SelectScanner` and `TfrmGScanPreview.SelectScanner`; `0x004AFF28 → GEAR32PD.DLL!IG_scan_source_select` called from `TGearImgProc.SetCurrentPage` and `TfrmGScanPreview.ShowCropRectangle`. These call edges do not alone establish the full API ABI or ADF/duplex support.
- Latest PR-triggered native image, GTK and Python bridge checks passed. Debian package lifecycle failed before build because Ubuntu mirror/security downloads for four Python keyring dependencies timed out. The package workflow now requests APT retries and longer network timeouts; package build/install/upgrade/remove steps have not yet been reached on that failing run.



## 2026-11-29 — Scanner ColorDepth and NextPage response-state work

- Exact ColorDepth mapping: 1=black/white, 4=grayscale, 8=grayscale-or-256-color, 24=24-bit color.
- GetNextPage branches on the command's +0x28 state byte (values 1–4) and constructs XML through the response interface. Response key candidates are being dumped by the expanded XML workflow.
- A prior pointer-table artifact was invalid as a semantic state map and must not be reused.

## Final correction — OpenAsFree field writer operands (2026-11-29)

The previous section in this report that assigned the OpenAsFree/+0x5F comparison to 0x004BA350/0x004BA368/0x004BA388 is incorrect and is superseded here.

The exact writer is in TWordViwer.OnTmrAutoSave at 0x004B95DE–0x004B9682:
1. Read Status through the document-config getter at vtable slot +0xAC.
2. Compare it with the UTF-16LE literal "edit" at 0x004BAB28. The branch treats a match as OpenAsFree=true.
3. If Status did not match, read ViewMode through slot +0xB0 and compare it with "free" at 0x004BAB40. A match is OpenAsFree=true.
4. If neither string matched, test the returned ViewMode value; a null/empty value also selects true.
5. Otherwise the flag is false. The final byte is written to TWordViwer+0x5F at 0x004B9682.

Thus the exact predicate is:
OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty/null).

The separate strings at 0x004BA350 ("view"), 0x004BA368 ("readonly"), and 0x004BA388 ("protected") are compared earlier in the same timer for a different branch; they are not the operands that write +0x5F. The workflow now dumps both address groups to prevent this mix-up. This is a static predicate; actual Almas document status/view-mode values and Word Save/Discard/Cancel runtime behavior still need live acceptance.
## 2026-11-29 — GetNextPage response keys recovered

- Response property keys confirmed by callsite: success and base64.
- LoadRequestXML error property key: error.
- 0x004F2A28 is fallback text “Operation failure. Unknown Error!”, not a response property. 0x004F29A0 and 0x004F29F4 are SCAN diagnostic log strings.
- XML root name, success value/type and four state meanings remain open.
## Winspool import ownership and separate completion signals — 2026-11-29

The printer API artifact (run 46232068102, artifact 15299150783) gives the authoritative thunk-to-IAT map:

| EMWAT thunk | IAT slot | Winspool export |
|---|---:|---|
| 0x004044B4 | 0x0062F9FC | ClosePrinter |
| 0x004044BC | 0x0062F9F8 | EnumJobsW |
| 0x004044C4 | 0x0062F9F4 | EnumPrintersW |
| 0x004044CC | 0x0062F9F0 | EnumPrintersA |
| 0x004044D4 | 0x0062F9EC | GetPrinterA |
| 0x004044DC | 0x0062F9E8 | OpenPrinterW |
| 0x004044E4 | 0x0062F9E4 | OpenPrinterA |

Cross-callsite findings:
- Emwatutils.getPrinterNumJobs at 0x00456258 calls EnumJobsW via 0x004044DC and returns the job count. It is called by TrimLF at 0x004A6173 and TWordViwer.BGPrintWithGamPrintOptions at 0x004C6099.
- Zanprinter.GetPrinterName at 0x0047CAF0 calls EnumPrintersA (level 8) and matches the installed printer name.
- Zanprinter.Finalization at 0x0047D8BC calls OpenPrinterA, probes and retrieves PRINTER_INFO_2 through GetPrinterA (level 2), closes the handle, then tests the status field at buffer offset +0x48 for value 1 (PRINTER_STATUS_PAUSED). This is a paused-state query, not a print-completion callback.
- These APIs expose queue count, printer enumeration, open/close and paused status. No direct write of JobFinishes.GAM is found in these BPL call paths.

Keep the signals separate:
1. Winspool queue job count (EnumJobsW).
2. PRINTER_INFO_2 paused status (GetPrinterA level 2).
3. JobFinishes.GAM sentinel consumed by THidePrintingThread.
4. TIFF output and page count.

The external producer of JobFinishes.GAM remains unresolved. The queue count reaching zero or the printer becoming unpaused is not proof that the sentinel has been written. On Linux, use a per-job CUPS/IPP completion event plus explicit output verification; do not emulate a global Windows Spooler restart.

## GEAR32PD complete scanner/image-I/O thunk crosswalk — 2026-11-29

The import table and thunk disassembly correct an easy naming trap in TfrmGScanPreview.SelectScanner: thunk 0x004AFF20 is **IG_save_JPEG_quality_set** (IAT 0x00630CEC), not IG_scan_get_default_DS. The caller passes constant 0x41 (decimal 65), so this path sets JPEG quality to 65 before the subsequent scanner calls.

### Exact imported thunks

| Thunk | IAT | GEAR32PD export |
|---|---:|---|
| 0x004AFE98 | 0x00630D2C | IG_load_FD |
| 0x004AFEA0 | 0x00630D28 | IG_save_FD |
| 0x004AFEB8 | 0x00630D1C | IG_image_delete |
| 0x004AFEC0 | 0x00630D18 | IG_image_is_valid |
| 0x004AFED8 | 0x00630D0C | IG_error_check |
| 0x004AFEE0 | 0x00630D08 | IG_error_clear |
| 0x004AFEE8 | 0x00630D04 | IG_error_get |
| 0x004AFF20 | 0x00630CEC | IG_save_JPEG_quality_set |
| 0x004AFF28 | 0x00630CE8 | IG_scan_source_select |
| 0x004AFF30 | 0x00630CE4 | IG_scan_pages |
| 0x004AFF38 | 0x00630CE0 | IG_IP_crop |

The export name IG_scan_get_default_DS appears in the DLL export catalog, but it is not one of the BPL's static imports in this import table. Do not infer a call to it from thunk 0x004AFF20.

### Callsite separation

- IG_scan_pages: called by TGearImgProc.SelectScanner at 0x004EFA96; the EAX return is stored in TGearImgProc+0x4C. It is also called twice by TfrmGScanPreview.SelectScanner at 0x0061E036 and 0x0061E059. Those two preview calls push different constants (0x28 versus 2) and a final flag 1; the full parameter semantics remain unresolved.
- IG_scan_source_select: called by TGearImgProc.SetCurrentPage at 0x004EFF83 and TfrmGScanPreview.ShowCropRectangle at 0x0061E3DF. The SetCurrentPage path treats a zero return as failure. The exact argument type/meaning is not proven by the symbol name.
- IG_save_JPEG_quality_set: called by TfrmGScanPreview.SelectScanner at 0x0061DF66 with 65 (0x41).
- TfrmGScanPreview.Scan (0x0061DC80) loops over image pages and uses IG_load_FD, IG_save_FD, and IG_image_delete for file-descriptor/image handling. This is downstream image processing, not the acquisition call itself.
- IG_error_check/get/clear are used in the GEAR scanner-selection and preview paths for error-state handling.
- IG_IP_crop is imported, but the inspected direct-call scan did not yet establish its direct caller.

This narrows the scanner contract but does not establish ADF/duplex behavior. In particular, the two IG_scan_pages call modes (0x28 and 2) must not be relabeled as simplex/duplex until the legacy ABI or device traces prove that mapping. Keep the GEAR scanner path separate from ImageEn/WIA and SANE.
## 2026-11-29 — Scanner response class model

TScanCommand creates TXMLResponseScanType at 0x004EB7F4 and stores it at +0x34. The class exposes Status, ErrorCode and Scanedimage; the nested TXMLScanedImageType exposes ImageName and Encoding. The root/property string addresses are included in the next XML string-closure run; wire names are not guessed from Delphi symbols. Confirmed callsite keys remain success, base64 and error.

## Final semantic correction — response XML property values vs names (2026-11-29)

The prior note that called the strings "success" and "base64" response property keys was imprecise and is superseded.

- TScanCommand+0x34 is a TXMLResponseScanType object, not a generic untyped response node.
- The generated response model is XML v1.0 root response-scan, with status and errorCode attributes and a scaned-image child. The child has imageName and encoding attributes; the image Base64 payload is its text.
- In GetNextPage, literal "success" is passed as the **value** for Status; literal "base64" is passed as the **value** for the child Encoding field. They are not XML property names.
- The property names are supplied by the generated accessors: status, errorCode, scaned-image, imageName, and encoding. The response string workflow now dumps the underlying addresses to independently verify these spellings.
- The literal "error" at 0x004F2BF8 belongs to LoadRequestXML's request-side error parsing/diagnostic path; it must not be conflated with the response model's ErrorCode attribute.
- The fallback text "Operation failure. Unknown Error!" remains an error message, not a field name. "SCAN: NextPage Requested." and "SCAN: NewDocument." are diagnostic log strings.

The response state byte +0x28 still has four observed branches. The exact status/errorCode values for every branch and the complete error mapping remain to be correlated.

## Final response XML wire schema — string bytes decoded (2026-11-29)

Workflow run 46245828238, artifact 15304275131, decodes the response-root and accessor literals directly from the BPL:

| VA | UTF-16LE value | Wire role |
|---|---|---|
| 0x004EB890 | response-scan | response document root |
| 0x004EB9B0 / 0x004EBA38 | status | response status attribute |
| 0x004EBAF0 / 0x004EBB7C | errorCode | response errorCode attribute |
| 0x004EB8EC / 0x004EBC24 | scaned-image | child element (literal spelling has one n in scaned) |
| 0x004EBCF8 / 0x004EBD84 | imageName | child image-name attribute |
| 0x004EBE40 | encoding | child encoding attribute |

The successful GetNextPage path supplies the values status=success and encoding=base64; the Base64 payload is the scaned-image element text. The errorCode is a string field. The literal error at 0x004F2BF8 belongs to LoadRequestXML's separate request-side error parsing path, not the response's errorCode attribute.

Several TD32 accessor labels are shifted relative to their bodies: e.g. the body at 0x004EBD0C reads imageName despite its Get_Encoding label; 0x004EB9C0 reads status despite Get_ErrorCode; 0x004EBB04 reads errorCode despite Get_Scanedimage. Use the UTF-16LE literal and the caller/interface role, not the stale symbol label, to name the wire field. The encoding setter body at 0x004EBD98 writes encoding; no separate encoding getter was proven in this traced range.

This closes the static response XML root and wire names. It does not establish every status/errorCode value for all branches, exact XML whitespace/attribute ordering, or byte-for-byte serialization. Existing native ScanResponseMetadata and test_scan_result.cpp already represent and assert status=success, errorCode as a string, imageName and encoding=base64; they do not yet serialize the full XML document.

## GetNextPage success/error serializer — final call-flow refinement (2026-11-29)

The complete GetNextPage body (0x004F2558–0x004F2A93) confirms the actual setter roles, beyond the decoded string bytes:

1. The success serializer calls the TXMLResponseScanType interface at TScanCommand+0x34 with value "success" through slot +0xB8. This is the value of the response status field, not an XML member name.
2. It obtains the scaned-image child through slot +0xB4.
3. It reads the page payload from the image/result object at TScanCommand+0x20. State 2 converts the image object through 0x004ECE2C and 0x004735C4; states 3 and 4 initialize an empty string.
4. It passes value "base64" through the child interface slot +0xB8 (encoding attribute), then passes the payload string through child slot +0x68 (element text).
5. State 1 takes the error path and jumps past this success serializer. It copies the existing error text or the fallback "Operation failure. Unknown Error!" into global error buffers; exact ErrorCode/status serialization for that branch remains unresolved.

Therefore the proven success document shape is:
- root: response-scan
- root status attribute: success
- root errorCode attribute: string field (value depends on error path; not yet fully mapped)
- child: scaned-image
- child imageName attribute: image name set by the output path (exact producer still to correlate)
- child encoding attribute: base64
- child element text: Base64 payload

The literal request-side error key at 0x004F2BF8 is not the response errorCode member. The output schema's status/errorCode/imageName/encoding names are decoded from the response accessor bodies. Keep the XML state-byte branches 1–4 separate; only the state-2 image conversion and states-3/4 empty-payload behavior are established here.

## GEAR preview mode branch decoded — 2026-11-29

The focused GEAR artifact (run 46246225477, artifact 15304395077) decodes the branch condition inside TfrmGScanPreview.SelectScanner:

- The path/extension string at this+0x458 is compared with the UTF-16LE literal ".tif" at 0x0061E130.
- If the extension is ".tif", the subsequent IG_scan_pages call at 0x0061E036 pushes mode constant 0x28; otherwise the call at 0x0061E059 pushes mode constant 2.
- Both branches pass the output path, the value returned by helper 0x004049CC, and trailing flag 1 to IG_scan_pages. Interpreted in logical stack order, the observed arguments are (helper-return, path, mode, 1).
- Before the format branch, the routine calls IG_save_JPEG_quality_set with 0x41 (65), and the operation/log strings decode to "Scan-Set JPEG Quality" and "Scan-Scan Pages".
- After the call, it checks the global GEAR error state, invokes the current-page helper, and validates the image handle at this+0x428 with IG_image_is_valid.

This proves that the 0x28-versus-2 branch is selected by the output filename extension, not by an ADF/duplex setting. The values are format-path selectors in this call context; their exact GEAR enum names remain unproven. The preview DFM exposes TIFF/JPEG radio buttons and defaults TIFF checked, which is consistent with—but does not alone prove—the extension mapping.

The separate TfrmGScanPreview.Scan method loops through pages and uses IG_load_FD/IG_save_FD/IG_image_delete to build the selected output container. Its format-like argument is 0x40028 when this+0x434 equals 1, otherwise 0x80028. Keep these raw values tied to the observed TIFF/JPEG UI state until the legacy GEAR prototype confirms the exact enum labels.

## 2026-11-29 — Linux scan response serializer implemented

A pure serializer is now implemented in python/src/emwat_linux/protocol.py as serialize_scan_response(). It emits the recovered response-scan shape: root status and optional errorCode attributes; optional scaned-image child; imageName and encoding attributes; Base64 payload in child text. The caller supplies status/error_code/image_name/image_data, so the implementation does not invent error-code mappings or filename ownership. Empty payloads serialize as an empty child; Base64 size is preflighted before expansion.

Four protocol tests cover successful Base64 round-trip, XML attribute escaping and empty payload, error response without image child, input validation and response-size bounds. Python bridge CI on commit 38a9979b passed all 340 tests with 3 skipped. Native image core passed all five CTest suites including sanitizer/build-test; GTK activation and Debian package lifecycle passed.

This is a shape-level serializer, not byte-for-byte Delphi XML writer parity: XML declaration, whitespace and attribute ordering remain unverified. It is not yet connected to an EMWAT scanner method handler because the top-level scan method class/parameter names, imageName producer, and full errorCode mapping remain open. The existing dispatcher still correctly returns 501 for unregistered methods.

## Final request-config enum ownership correction — 2026-11-29

The earlier note that the none/jpg/yes/no comparisons in VerifyConstraints were unassigned is superseded by the accessor/caller crosswalk in docs/SCANNER-XML-ROOT-AND-PROPERTY-NAMES-2026-11-28.md:

- Config.type accepts none and jpg; this selects the default TIFF/JPEG path when none is used and the JPEG-specific path when jpg is selected.
- Config.driverDialog accepts none/yes.
- Config.imageEditor and Config.multiJpegSupport are disabled by literal no; their non-no values remain enabled.
- Config.previousImageName is a path string; the code checks whether it exists before using it.
- These map to TScanCommand offsets +0x1D/+0x1B, +0x1E/+0x1C/+0x18, +0x19, +0x1A, and +0x2C/+0x29 respectively.
- Output.forceSinglePageFiles remains a separate AnsiString attribute whose absent default is no; do not confuse it with Config.type or the Constraints child.

This closes ownership of the four lexical values none/jpg/yes/no. Exact absent/empty defaults for every Config property, accepted values beyond those observed, and downstream forceSinglePageFiles splitting behavior remain open.

## Top-level scanner method bridge — outer parameter recovered (2026-11-29)

The connector-handler trace (run 46246499897, artifact 15304675732) confirms the outer-to-inner request path:

- TEmwatMethod.Invoke reads the XML class value, resolves the Delphi class by prefixing T, and calls its PerformMethod. This is why the Linux dispatcher must use an explicit allowlist rather than unrestricted reflection.
- TFaxDocument.PerformMethod at 0x005EEB48 extracts the outer dictionary key document. Its value is the inner scan-document XML string.
- It constructs TScanCommand (0x004F21DC), calls GetNextPage (0x004F2558), obtains the response XML from TScanCommand+0x34 through interface slot +0x54, and returns that XML string to the outer bridge.
- The error/log text in this handler says "[Invoke ScanDocument].", but this is not sufficient to prove the outer XML class value. The exact class string used to resolve TFaxDocument remains to be extracted from a real request or the class-registration/constructor path. Do not register a guessed class name.
- TScanDocument.PerformMethod at 0x005EE82C is a separate handler: it consumes wordConfig, wordBody, letterImages, and signData and calls TWordViwer.LoadDocument. Do not confuse this Word-document path with TFaxDocument's scanner path.

The Python serialize_scan_response helper now produces the inner response-scan XML shape, but it is not yet connected to a dispatcher handler. Remaining integration gates are the exact outer class value, exact outer request envelope fixture, imageName producer, and errorCode mapping. The inner document parameter name "document" and inner root "scan-document" are proven.

## 2026-11-29 — Inner scan-document parser implemented

Added python/src/emwat_linux/scan_request.py with immutable request/config/output/constraints models and parse_scan_document_request(). It parses only the inner document parameter; the outer EMWAT envelope remains separate in protocol.py.

The parser preserves lexical strings (including colorDepth such as "024"), preserves unknown attributes/child tags, leaves unproven Config defaults absent, and applies only the proven absent Output.forceSinglePageFiles default "no". It rejects malformed XML, DTD/entity declarations, duplicate known nodes, invalid UTF-8, and oversized input.

Six tests cover the request hierarchy, lexical preservation, unknown extension fields, the proven forceSinglePageFiles default, absent nodes, malformed/unsafe input, duplicate nodes and size/type bounds. This is a parser/contract layer only: no scanner hardware is invoked, no errorCode values are invented, and no dispatcher handler is registered until the outer class fixture and SANE option mapping are validated.

## Response status initialization and setter ownership — 2026-11-29

The new immediate-reference artifact (workflow run 46247051412, artifact 15304028883) adds two useful facts:

- TScanCommand constructor at 0x004F21DC initializes TXMLResponseScanType.Status with the literal "error" at 0x004F22A4. GetNextPage overwrites Status with "success" only on the success serializer path. Thus "error" is the proven initial status value.
- The literal references for ErrorCode (0x004EBAF0), imageName (0x004EBCF8), and encoding (0x004EBE40) occur only inside their generated setter bodies in the immediate-reference scan. No direct immediate caller was found in the scanned BPL procedures. This does not rule out indirect VMT/interface calls or another module, so it is not proof that ErrorCode/imageName are unused.

The current GetNextPage path sets status=success, encoding=base64, and the Base64 child text. The exact producer of imageName and the setter/value path for ErrorCode remain unresolved. The fallback error message and request-side error attribute are not substitutes for the response ErrorCode value.

## TScanCommand VMT field table — final object layout (2026-11-29)

The completed VMT/field-table artifact (workflow run 46246499897, artifact 15304881124) identifies TScanCommand VMT 0x004F1F94, instance size 0x40, and the following Delphi fields:

| Offset | Exact TD32 field name | Meaning |
|---:|---|---|
| +0x20 | ResultImage | Current TResultImage object |
| +0x24 | FEditorForm | Image editor form reference |
| +0x28 | FCommandState | GetNextPage/DoRequest state byte (observed values 1–4) |
| +0x29 | FIsNextPageRequest | Boolean selecting NextPage vs NewDocument path |
| +0x2C | FPreviousReturnedFileName | Previous returned image filename |
| +0x30 | FRequestXML | Request-side scan-document XML object |
| +0x34 | FResponseXML | Response-side response-scan XML object |
| +0x38 | FHasConstraints | Constraint-presence flag |

This supersedes any earlier tentative naming of +0x29 as a generic error flag: it is FIsNextPageRequest. The state byte at +0x28 is FCommandState; its values 1–4 are still not fully semantically named. The request and response XML objects are separate fields, not one shared document object. The class's constructor initializes FResponseXML.Status to "error"; the successful GetNextPage path changes it to "success".

## Print-to-TIFF path separated from scanner acquisition — 2026-11-29

The completed Word/printer thread artifact (run 46246499892, artifact 15304636694) establishes the role of THidePrintingThread.Execute (0x004A0E88):

- It is a Word print worker: creates Word.Application, sets ActivePrinter, opens the requested document and invokes Word's PrintOut path. Its own log strings include "PrintWordDoc function called", "PrintWordDoc Printing..." and "PrintWordDoc print job of MS.Word complet."
- It removes/clears the prior JobFinishes.GAM sentinel before printing, then waits for the driver-side completion file. The wait loops poll every 10 ms.
- It calculates a deadline from a fixed base plus two seconds per page; the prior callsite trace establishes the 30-second base.
- On timeout it attempts taskkill /f /t /im zvprtsrv.exe, then net stop Spooler, waits 3000 ms, net start Spooler, and waits 50 ms. It reports "TIFF Creation Timed Out. Check Doc Margins".
- It returns a success/failure result to TCreateTiff.SeparteImages (direct caller at 0x004A02B8), which then controls the GDI+ multipage TIFF path.

This is the **Word/print-to-GAM/TIFF** path, not the GEAR scanner acquisition path. The separate TFaxDocument → TScanCommand → IG_scan_pages route handles scanner acquisition and returns response-scan XML. Do not use JobFinishes.GAM as a scanner-page completion signal.

The likely sentinel producer is the GAM printer monitor/driver service associated with zvprtsrv.exe, because that process is explicitly targeted by timeout recovery. This remains circumstantial: the BPL only proves the consumer and the recovery target, not the file writer. A copy of GAMPrinterSetup.exe or the installed zvprtsrv.exe/print processor is required to prove the producer. Do not port Windows taskkill or global Spooler restart to Linux; use per-job CUPS/IPP completion and output verification.


---

## 2026-11-29 — latest parallel continuation checkpoint 2

- Verified branch head immediately before this note: `885580662b0aa9f241a50a4765113c454e66f63d`; PR #6 is Draft/open/unmerged, base `feature/recovery-retention-policy`.
- The checked-in BPL and extracted strings are available under `analysis-input/` and repository root; continue static work from those inputs instead of blocking on repeated Actions artifact downloads.
- Read [`docs/PARALLEL-CLOSURE-UPDATE-2026-11-29-2.md`](PARALLEL-CLOSURE-UPDATE-2026-11-29-2.md) before continuing. It records the GEAR `IG_scan_pages` call-site argument provenance, scanner XML implementation boundary, distinct GAM/queue/output completion gates, unresolved Word mode literals, and TIFF parity status.
- Existing scanner request parser and response serializer are implemented with unit tests; they are not evidence of scanner dispatcher integration or hardware parity. Keep the unregistered method at 501 until the exact outer class/request fixture, imageName producer and errorCode mapping are recovered.
- No runtime behavior changed and no Actions run was started in this checkpoint. PR #6 must remain Draft/open/unmerged unless explicitly instructed otherwise.


---

## 2026-11-29 — parallel continuation, BPL inventory and offline CI repair

- Current branch head at the latest follow-up note: `ae6a3d14138afc6e48b912f1de6c9b5ea437bfe2`. PR #6 remains Draft/open/unmerged, base `feature/recovery-retention-policy`; do not merge without explicit instruction.
- Added `docs/EMWATMETHODS-STRING-INVENTORY-2026-11-29.md` from the user-uploaded 5.77 MB `EmwatMethods-Strings.txt`. It records the connector class names, Word/image/print/scanner symbol groups, XML response vocabulary, image config RTTI (including exact `Movalbe` spelling), and observed error strings. It explicitly separates static strings from runtime proof.
- Added `docs/OFFLINE-INSTALLER-CI-FIX-2026-11-29.md`. The offline installer CI failure was a Bash `set -u` expansion of the dpkg format token `${Version}`, after the package had already installed in a no-network Ubuntu 26.04 amd64 container. Workflow fix commit: `20642bd2f7a177a3cfa5bbc71ce064565ec3d2f8`.
- Offline installer runs #7 (`46257461236`), #8 (`46257489910`) and #9 (`46257554827`) passed all steps, including clean-container installation with networking disabled, doctor/entry-point checks, and artifact upload. Artifacts: `15308358645`, `15308527015`, and `15309200599` (about 218 MB each).
- Python bridge run #1657 (`46257554716`) passed 346 tests with 3 optional skips. GTK smoke run #722 (`46257554732`) passed; Debian package lifecycle run #489 (`46257554785`) passed.
- Native image core run #908 (`46257554819`) passed all three jobs: build/test, ASan/UBSan sanitizer test, and Debian package lifecycle. The seven parallel reverse-engineering jobs (runs `46257548359` and `46257548345`) were still in progress at the latest poll: `native-regression` passed in both runs and `imageen-acquisition` passed; `image-ui-and-vmt`, `word-print-com`, `scanner-result-ownership`, and `word-printer-thread` remained in progress. Review their final conclusions and artifacts before reporting all lanes complete.
- Corrected the stale scanner parser docstring to name the runtime `ScanDocument` connector. Corrected `docs/PARALLEL-CLOSURE-UPDATE-2026-11-29-2.md`: the service class/VMT crosswalk confirms `TScanDocument` at `0x005EEB48`; the TD32 label `TFaxDocument.PerformMethod` at that address is stale. The Linux ScanDocument handler remains unregistered pending a sanitized request fixture, imageName producer, complete errorCode mapping and SANE option/format mapping.
- No live Almas persistence, physical scanner/printer parity, or TIFF byte parity is claimed. Wine remains outside the Linux product runtime.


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


## 2026-12-31 exact-HEAD continuation handoff

PR #81 was rechecked at source/test HEAD `73780df64836027f2a303155bc20c0bd14f4f649`; it remains open, Draft and unmerged. The latest exact-head workflow round has 147 signature-image contract tests passing; Python bridge 576 tests with 20 optional LibreOffice-dependent skips and 18 diagnostics tests passing. ImageEnIO, StrToAlign/Range, WordXP COM, WordXP dispatch, Word field refresh, TWordViewer VMT, explicit FieldId and FieldId DOM crosswalk traces completed successfully. Their bounded caller/VMT inventories do not prove same-document image identity.

Still active: XML trace `52937980112` / job `163896793142` at generic XML DOM and IXMLFieldType accessors; dedicated UNO run `52937980081` / job `163902103284` after successful Writer/Draw/UNO setup, currently executing adapter and real roundtrip tests. Active log retrieval returns BlobNotFound; use job-step metadata, do not invent results. Package/offline-installer workflows are skipped by design.

Next: poll both active jobs; retrieve completed logs only; keep artifact handling to metadata only. If UNO passes, record exact test count and scope, but continue to distinguish synthetic Writer mechanics from real Almas same-document SignData→raster→Word InlineShape→Writer anchor proof. Preserve the privacy-safe ordinal ledger requirement and no document body/image bytes. Keep decoder/threshold unchanged pending native Unicode/ANSI/UTF-8 parity. Keep `letterImages` separate. Do not merge, rebase, package, build the final installer, or release without explicit authorization.


## UNO result and XML trace continuation — 2026-12-31

Dedicated UNO run `52937980081`, job `163902103284`, completed **56/56 tests successfully** after installing LibreOffice Writer/Draw/Python UNO. Coverage includes synthetic RTL-caption Draw rasterization, a real UNO bookmark range update, protection detection after export, loopback bridge document flow, independent two-signer cached INCLUDEPICTURE anchors, and fail-closed partial multi-segment RTL mapping. Treat this as UNO mechanics/fixture validation only, not proof of real Almas SignData-to-Writer identity or pixel parity.

XML trace `52937980112` / job `163896793142` has completed 26 steps successfully and remains active at WordConfig/WordRequest XML field/collection methods. Remaining steps cover Word image dispatch/COM slots, TWordViwer assignment, Range/AddPicture, SetFieldValue conversion and raw XML/tokenizer layouts. Active log retrieval returns BlobNotFound; use job metadata only. Generic Python bridge results are separate: 576 tests, 20 optional LibreOffice-dependent skips, and 18 diagnostics tests passed.

Next: continue polling XML trace; record exact evidence only after completed logs/metadata are available. Keep artifact payloads unopened, no document body/image bytes, no Writer mutation before the same-document ordinal join, and keep `letterImages` separate. No runtime changes, merge, rebase, package, final installer, or Release without explicit authorization.


### Latest XML and CI checkpoint — 2026-12-31

XML run `52937980112`, job `163896793142`, reports 27/36 successful steps; WordConfig/WordRequest field/collection tracing remains active. Next pending targets: Word-side image-field dispatch/COM slots, TWordViwer assignment, Range/AddPicture, SetFieldValue conversion and raw XML/tokenizer layouts. Active logs are BlobNotFound, so use job metadata only. Dedicated UNO on the prior exact head is 56/56 passed. Documentation commits triggered a fresh workflow round on the updated head; tests and bounded traces were queued at the latest poll. Recheck those runs after docs are updated.

Continue with no artifact payload downloads, no document body/image bytes, no speculative native semantics, no Writer mutation before same-document identity proof, and no merge/rebase/package/final installer/Release without explicit authorization.



## Exact-head parallel trace handoff — 2026-12-31 (HEAD 386a51d4)

PR #81 remains open, Draft, and unmerged. The docs-only range from code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a` is 45 commits ahead, zero behind. No runtime or test source changes occurred in this range.

- Dedicated LibreOffice UNO: run `52939977942`, job `163904675743`, **56/56 passed** (18.531s). This validates Writer/Draw/UNO mechanics and synthetic fixtures only, not live Almas SignData-to-Writer image identity or pixel parity.
- Generic Python bridge: run `52939977912`, **576 tests**, 20 optional LO-dependent skips; diagnostics **18 passed**. Do not combine these with the separate UNO count.
- Successful exact-head trace/crosswalk jobs: Word field refresh `52939977902`; WordXP document dispatch `52939977974`; WordXP COM helpers `52939977917`; ImageEnIO `52939977960`; StrToAlign/Range `52939977978`; explicit FieldId `52939977962`; FieldId DOM `52939978004`; focused signature contract tests `52939977957`.
- Artifact metadata only: ImageEnIO `18319992149`; StrToAlign/Range `18318993791`; WordXP COM helper `18320620743`. No artifact payloads were downloaded or inspected.
- XML trace `52939977915` / job `163903505837` is active at 15/36 steps, currently tracing TDocumentCProperty and XML field VMT accessors. Poll job metadata; do not infer findings from unfinished steps.
- Package and Ubuntu offline-installer workflows are skipped by design.

Next actions: continue the XML trace and exact-head CI polling; review only completed logs and metadata. If the XML trace completes, reconcile the actual interface/field methods against existing WordConfig/WordRequest findings before updating conclusions. Preserve the same-document privacy-safe ledger from raw SignData split ordinal through accepted path, native raster output, Word InlineShape/range and Writer anchor. Keep Writer mutation fail-closed, `letterImages` separate, and decoder/threshold semantics unchanged until native parity fixtures exist. No raw document body/image bytes, no artifact payloads, no merge/rebase/package/final installer/Release without explicit authorization.


## 2026-12-31 ImageEnIO completion / XML trace still active

- ImageEnIO/VCL crosswalk run `52941974498`, job `163910173708`, completed all 20 main steps successfully and uploaded artifact `18321026070` (631,370 bytes; SHA-256 `6e8bcf9ffa2c0fd9eb8a15817f890f29d0eb2fa1c71d07eb94485e72b128bc0a`). Logs and metadata only were reviewed; no artifact payload was opened.
- The final VCL230 bounded sweep traced TCanvas slots `+0x90/+0x8C/+0x6C/+0x38` to `0x509705D4/0x50970810/0x509703DC/0x5096FC78` and TBitmap slots `+0x6C/+0x38` to `0x50978410/0x50977C98`, plus internal target bodies. TD32 signatures were not found. Retain candidate-VMT and unresolved source-level method/argument semantics; this does not close native rasterizer parity or the Writer anchor join.
- XML trace `52941974561`, job `163910174482`, remains active at step 17/36 (“Trace native Word field-to-inline-shape update pipeline”). Active log fetch returns BlobNotFound; no semantic result is claimed. Steps 18–33 remain pending, including InlineShapes consumers, AddPicture calls, signData segment-to-temp-file, Range bounds, SetFieldValue conversion and XML/tokenizer layouts.
- Dedicated UNO run `52941974386` still has no job record; no pass/fail result is claimed.
- PR #81 remains open, Draft and unmerged at head `9c2cdc13c16f5d30dab00ac243d3dae0ad63fd2f`. Focused signature contract suite on merge ref `01328cb99101b4ac8c8cfe81bdd4cb6e538b1026` passed 147 tests. Package and offline-installer workflows remain skipped by design.

Next: poll XML and UNO job metadata; retrieve XML logs only once available. Keep `letterImages` separate, Writer mutation fail-closed, no artifact payloads/document body/image bytes, and no merge/rebase/package/final installer/Release without explicit authorization.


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

A fresh parallel run set completed on the recorded PR HEAD. Distinguish these results from the earlier 64d390d code/test checkpoint.

- Python bridge run 52946128547: 576 tests executed, 20 skipped due to missing GTK 4 / PyGObject or LibreOffice integration dependencies; 556 passed. Separate diagnostics suite: 18 passed. No package or installer build.
- Focused signature/Writer contract run 52946128779: 147 passed.
- WordXP COM helper run 52946128696: 293 indirect-slot callsites, 500 candidate VMTs, 168 interface entries, 128 RTTI hits, 27 module-wide slot callsites in selected range. Bounded inventory only; not proof of live signature-path COM identity or per-entry image order.
- FieldId DOM crosswalk run 52946128633: 0x0044B488 has 123 bounded direct callsites, 0x0044B4D8 has 42, and generic helper 0x00403480 has 1,396. Concrete getter/setter candidates each have one TD32 procedure match; bounded direct-caller scans are zero. Generic counts do not prove FieldId-specific runtime use.
- Explicit FieldId contract run 52946128817: completed; no direct callers found for the concrete accessor candidates in bounded scans. Runtime DOM fixture and causal signature-path link remain absent.
- Word field refresh run 52946128649: 151 Word Fields collection callsites, 271 field-result slot callsites, 15 document-dispatch slot callsites. GetXmlFieldInfo 0x004BCA88: one procedure match / three direct callers; FillTextField 0x004BC980: one / nine; FillImageField 0x004BC30C: one / two. No same-document InlineShape-to-Writer-anchor identity established.
- WordXP document dispatch run 52946128627: 89 GetXml/document-property slot callsites, 26 selected module-wide document-slot callsites, target 0x0042ABA0 has 451 bounded direct references. Inventory only.
- StrToAlign / Range run 52946128553: TypeInfo refs StrToAlign=7, TCaptionItem=10, FieldsList=4, ImgFieldsList=4; Range/TextFrame inventory=85; WrapRecord producer 0x004C468C has one procedure match and one direct caller; character-class helper 0x00403220 has three bounded callers and no matching TD32 procedure signature; WrapText TypeInfo refs 0x004B0B00=7, 0x004B0C10=4, 0x004B0C48=5.
- ImageEnIO/VCL run 52946128650 completed successfully. Artifact payload was not downloaded or inspected. The result re-confirms helper/VMT address inventory only; method semantics and per-entry output order remain unresolved.
- XML field-contract run 52946128623 was still in progress at last poll.

No proof yet for the same-document ordinal chain from SignData segment to accepted temporary file, ProcessWords output, Word InlineShape occurrence/range, and Writer graphic anchor. Keep letterImages distinct from SignData; production Writer graphic mutation remains fail-closed.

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


> **2026-12-31 XML trace completion:** Run `52947323923` / job `163928028377` finished successfully (34/34 workflow steps). Steps 32–33 generated the SetFieldValue encoding-helper reports and raw XML/tokenizer constant-layout dump; artifact `18323635801` (`emwat-signature-xml-trace`, 1,550,249 bytes, SHA-256 `9583a95757a23910ba2efa94ed45f896817bfce9de35fd96880be5f847f789ea`) contains 735 files. Logs/metadata only: artifact contents were not reviewed. Do not infer ANSI code-page or decoder parity from artifact creation. The exact same-document SignData→Word InlineShape→Writer anchor join and Linux rasterizer parity remain open; keep Writer mutation fail-closed. The run used source head `f79aee872644a4e7d9a7c670aa16d960ad43295d` in merge snapshot `6faf7083d3c859566f04792493c6e9c8b06d55d1`, not the later PR documentation head.


> **PR #81 base audit (2026-12-31):** live head `0be71c9a13b177b6a23aece16f861a9d3c203e8a`; current integration tip `428f1c902e9bc1b8acc6bed60fd8a3b08ba25b8b`; merge base `ee422b65ee2eb40d9b71846826fb84aa8c908b26`. Compare reports 1,468 ahead / 1 behind. Do not rebase/merge/retarget automatically. The latest docs-head validation wave is queued/in progress; UNO has no job record and packaging workflows are skipped by design.


### Exact-HEAD XML trace execution closure — 2026-12-31 (PR HEAD ff64c88e)

Run `52949992210` / job `163937000575` completed successfully with 37 successful steps and no failures. The workflow generated the Range/AddPicture preparation inventory, SetFieldValue helper reports, and raw XML/tokenizer constant-layout report, then uploaded 735 files. Artifact metadata: `18324750574`, 1,550,249 bytes, SHA-256 `71c6860cc7a775fb88c71bb797e684a493c191d6727ec17743df2e5d421956ee`; payload deliberately not downloaded or inspected.

The helper inventory's bounded direct-caller counts include RTL conversion candidates `0x004012F8=155`, `0x00401348=110`, `0x00401248=71`, `0x00403248=59`, `0x00403268=36`, `0x00401488=3`; decoder/helper candidates `0x00455314=3`, `0x00455108=4`, `0x004551FC=1`, `0x004735C4=3`, `0x004735D0=14`, `0x004738CC=1`. These counts are inventories only; they do not close active ANSI code page, URL/Base64 semantics, malformed UTF-8, file-byte representation, or parity. Raw constant report targets: `0x004BFEE8`, `0x004BFF0C`, `0x004C49A8`, `0x004C49AC`, `0x004C49CC`; report contents remain unreviewed.

Same-document occurrence-to-anchor identity and Linux rasterizer parity remain open; keep Writer graphic mutation fail-closed. UNO run `52949992204` is still pending without a job record. No package, installer, merge, rebase, or release.

### Handoff — exact-HEAD trace wave closure (2027-01-01)

PR #81 is confirmed at HEAD `9528599044d11e6f9ea64d5a49c755f9584dcaf3`, base SHA `ee422b65ee2eb40d9b71846826fb84aa8c908b26`, 1,473 commits, open/Draft/unmerged. Do not merge/rebase/retarget.

Completed jobs: StrToAlign/Range `163943442462` (12 steps; artifact `18325425309`, 129 files); ImageEnIO/VCL `163943441973` (21 steps; artifact `18324757939`, 248 files); XML field contract `163943442158` (37 steps; artifact `18326070806`, 735 files). Logs and artifact metadata only; payloads not inspected. The ImageEnIO log says no indirect import targets were recovered from candidate VMT methods, so SI=-20 target and method semantics remain open. XML and StrToAlign reports are inventories, not proof of runtime path or encoding parity.

Next: prioritize same-document privacy-safe ordinal ledger across SignData segment, accepted temp path, ProcessWords output, Word InlineShape/range, and Writer anchor; continue dynamic VMT target investigation and native/LO rasterizer differential work. Design SetFieldValue boundary fixtures (ASCII, Persian, percent-encoded, plus, malformed UTF-8, Base64 selector) but do not change decoder/threshold before native semantics are established. Keep `letterImages` separate and Writer mutation fail-closed. No document body/image bytes, artifact payloads, package, installer, merge, rebase, or Release.


### Handoff — exact-HEAD validation closure (2027-01-01, PR #81 HEAD a6b231e9)

Current PR head: `a6b231e9a20ae61bcd64ef2be31d76191a5ed1e9`; base SHA `ee422b65ee2eb40d9b71846826fb84aa8c908b26`. PR #81 is open/Draft/unmerged. Do not merge, rebase, retarget, package, build the offline installer, or release.

Exact-head jobs completed:
- Contract tests: job `164485674499`, **147 passed**.
- UNO integration: job `164485674789`, **56 passed**. Includes synthetic cached INCLUDEPICTURE import, insertion at named field result end, two-signer independent anchor mapping, two-signer multi-segment rejection, RTL-caption Draw rasterization, and save/reopen paths. These do not prove a live Almas SignData → Word InlineShape → Writer anchor identity chain.
- Bridge: job `164485674583`, **576 tests run, 20 skipped**; diagnostics **18 passed**.
- Static trace jobs completed: ImageEnIO `164485674056`, StrToAlign/Range `164485674393`, WordXP document dispatch `164485674408`, FieldId DOM `164485674419`, XML contract `164485674517`, WordXP COM `164485674434`, explicit FieldId `164485674470`, TWordViewer VMT `164485673993`, Word field refresh `164485674741`. Artifact payloads remain uninspected; metadata/logs only.
- Debian and Ubuntu offline installer workflows were skipped by design.

Critical next work, in parallel:
1. Build a privacy-safe occurrence ledger fixture covering raw segment ordinal, accepted path ordinal, ProcessWords output ordinal, Word InlineShape/range ordinal, and Writer anchor identity. Include one filtered short segment and multi-segment signer; never capture body text or image bytes.
2. Continue ImageEnIO dynamic method target resolution at ProcessWords `SI=-20`; the latest log again recovered no indirect import targets. Need another evidence source (class method table/dynamic method table or caller-side receiver/type evidence), not another identical bounded import scan.
3. Design decoder boundary fixtures for ASCII, Persian, percent escapes, plus signs, malformed UTF-8, Base64-marked SignData, and Unicode-to-file-byte output. Do not alter decoder/threshold until native semantics are established.
4. Keep `letterImages`/TIFF analysis isolated from SignData/JPEG.
5. Compare native GDI text measurement/drawing with Linux/UNO Draw using geometry and pixel metrics only after font/fixture inputs are fixed; synthetic Draw success is feasibility, not parity.

Production Writer graphic mutation remains fail-closed. No document body/image bytes and no artifact payloads were inspected.


### Handoff — SI=-20 table ABI remains unresolved (2027-01-01)

Latest fully reviewed code/test head: `de9e67f7b71ab365f3f6c5c100d29207d8e322e6`. Focused signature/Writer contract tests passed **147**; UNO integration passed **56**; bridge ran **576 tests with 20 skipped**; diagnostics passed **18**. Synthetic UNO coverage does not establish a real Almas SignData → Word InlineShape → Writer anchor identity chain.

The strict ImageEnIO crosswalk completed. Candidate table at `TImageEnIO` VMT `0x0060C988` / table `0x0060D4DE` has count 17. Candidate entry bytes for ID `-20` are `EC FF EB FF EA FF`; under the current unverified `(signed WORD, DWORD absolute VA)` interpretation the target is `0xFFEAFFEB` (unmapped). Treat this as a failed candidate interpretation, not a resolved method. Four VCL230 VMT candidates produced no `-20` match; EmwatMethods and RTL230 produced no direct VMT candidates; no indirect import targets were recovered.

Latest tracer improvements: parent VMT traversal uses the Delphi VMT parent slot `-0x30`; the workflow now fails visibly if the four dynamic-table tracer invocations fail; commit `66c942c804992e7d899d1e196c843a19bda59fae` adds bounded raw table/window bytes to CI logs. Its push run `53139220185` and PR run `53139229397` are still executing at the time of this handoff. Re-check the exact run/job steps and inspect logs plus artifact metadata only. Never download artifact payloads.

Next parallel work: (1) use the new raw table window to test/confirm the actual dynamic-table entry ABI without assuming the six-byte layout; (2) finish the XML field/Word InlineShapes/Range consumer trace; (3) retain the privacy-safe ordinal ledger as the acceptance gate. Do not mutate Writer graphics, merge, rebase, package, build the offline installer, or release without explicit authorization. Keep `letterImages` separate from SignData.
