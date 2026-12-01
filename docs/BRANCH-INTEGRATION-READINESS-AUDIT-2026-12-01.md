# Branch integration readiness audit — 2026-12-01

## Scope and safety

This is a read-only integration assessment recorded on a new branch based on `main` at `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`. It does not merge, rebase, close, delete, or rewrite any existing branch or pull request. No CI workflow was dispatched as part of this audit.

## Pull requests

| PR | Head | Base | State | Comparison with base |
|---|---|---|---|---|
| #2 | `feature/recovery-retention-policy` at `00bb6a3387dddc7b25d331f879ad5c60db846fa8` | `main` | Open, Draft, unmerged; GitHub reports not mergeable | 1,517 commits ahead, 12 behind; merge base is `c1538b93cddb931a168fdd157a32e93bf6c6e7fa` |
| #6 | `work/parallel-closure-2026-11-28` at `8f5003bfa9d6e4f051b0b044e4e2244be792eec3` | `feature/recovery-retention-policy` | Open, Draft, unmerged; GitHub reports mergeable | 474 commits ahead, 0 behind |

PR #6 is intentionally stacked on PR #2's head. Its 474-commit comparison is against the PR #2 branch, not against `main`. Do not retarget or merge it independently without first resolving the PR #2 integration strategy.

PR #2 has substantial history divergence from current `main`; it must not be merged or rebased blindly. Its 12-commit behind count and 1,517-commit ahead count make a deliberate history and file-level reconciliation necessary.

## Independent work branches

| Workstream | Branch | Head | Intended base | Ahead | Behind | Changed paths in branch comparison |
|---|---|---|---|---:|---:|---:|
| Image field/signature correlation | `work/field-signature-writer-correlation-2026-12-01` | `e56a5ff8622f10ca03de8e25381bdf6166f80c6f` | `feat/native-image-field-route-audit-2026-11-30` at `31ae4282579632e1bd6de724e4a96ab84f4f3adc` | 18 | 0 | 7 |
| Writer RTL validation | `work/writer-rtl-validation-2026-12-01` | `429e805ed8617af60e2e59021775426646835e74` | `feat/writer-emwat-field-direction-summary-2026-11-30` at `ad415f6297c6ab0c75c7f54945e0098181eaee18` | 10 | 0 | 3 |
| SANE scanner contract | `work/scanner-validation-contract-2026-12-01` | `4860c3cbff37f89e2424483b4120c5b6927f0051` | `main` at `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd` | 20 | 0 | 5 |
| Printing compatibility contract | `work/printer-compatibility-contract-2026-12-01` | `623e094aff9dee2c4d13a1fb88343d3944554e7d` | `main` at `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd` | 3 | 0 | 3 |

The field and RTL branches are based on two distinct feature branches. Their ahead counts are meaningful only against their respective intended bases; comparing either directly with `main` exaggerates the workstream-specific delta. The scanner and printer branches are based directly on `main`.

## Cross-branch file overlap

The following path overlaps were found by comparing each branch's changed-path set against the relevant PR/workstream comparisons:

- PR #2 and the scanner workstream: 4 paths overlap — `docs/SCANNER-INTERFACE-ANALYSIS.md`, `native/include/emwat/scanner.hpp`, `native/src/sane_scanner.cpp`, and `native/tests/test_scanner.cpp`.
- PR #2 and the field/signature workstream: 2 paths overlap — `python/src/emwat_linux/word_fields.py` and `python/tests/test_word_fields.py`.
- PR #6's incremental change set and the scanner workstream: `docs/SCANNER-INTERFACE-ANALYSIS.md` overlaps.
- PR #6's incremental change set and the printing workstream: `README.md` overlaps.
- PR #2 and PR #6 touch 41 common paths across their respective comparison ranges. This is expected to require review because PR #6 is stacked on PR #2; preserve that base relationship.

No direct path overlap was found between the current field/signature and RTL branch-specific deltas, or between scanner and printer branch-specific deltas. This does not prove semantic compatibility.

## Recommended integration sequence

1. Keep PR #2 and PR #6 open and Draft. Do not merge either while PR #2's history is diverged from current `main`.
2. Reconcile PR #2's 12 commits behind current `main` with a reviewed merge-base plan. Preserve the existing head and PR history until the reconciliation is approved.
3. Keep PR #6 stacked on the reconciled PR #2 branch; re-evaluate its base only after PR #2's integration plan is complete.
4. Before integrating scanner changes, reconcile the four overlapping scanner paths with PR #2. The scanner workstream's new tests have not been independently compiled or run in this audit.
5. Before integrating field/signature changes, reconcile `word_fields.py` and its tests with PR #2. Preserve empty-but-present external parameter semantics and the `not_proven` insertion status.
6. Review the RTL workstream against its actual feature base; do not cherry-pick only the three visible changed paths without checking its 10-commit ancestry.
7. Keep printer work independent until the actual BPL handler semantics are recovered. Its current branch adds evidence/validation contracts, not a working CUPS print backend.
8. Run targeted local tests and build checks after the reconciliation plan is accepted. Do not spend GitHub Actions until explicitly requested.

## Validation limits

This audit used GitHub branch, PR, and compare metadata plus source/document reads. It did not execute Python tests, compile native code, run LibreOffice/UNO acceptance tests, test physical scanner/printer hardware, or dispatch CI. No runtime parity claim is made.


---

## Current refresh — 2026-12-01

### Protected branch and PR state

- `main` remains at `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; no workstream changes have been merged.
- PR #2 remains Open, Draft, unmerged, and GitHub reports `mergeable=false`. Its head is `feature/recovery-retention-policy` at `00bb6a3387dddc7b25d331f879ad5c60db846fa8`; comparison with main remains 1,517 ahead and 12 behind.
- PR #6 remains Open, Draft, unmerged, and GitHub reports `mergeable=true`. Its head is `work/parallel-closure-2026-11-28` at `8f5003bfa9d6e4f051b0b044e4e2244be792eec3`; its base remains PR #2's head, and its comparison against that base remains 474 ahead, 0 behind.

### Refreshed independent workstreams

| Workstream | Branch head | Intended base | Ahead / behind | Changed paths |
|---|---|---|---:|---:|
| Image field/signature correlation | `bae22a299ba11ad8ce51ded2d87bb38a8e777d9e` | `feat/native-image-field-route-audit-2026-11-30` | 29 / 0 | 7 |
| Writer RTL validation | `cc55c86e65b13c3ffa7dfdc3276b0f3bb858804e` | `feat/writer-emwat-field-direction-summary-2026-11-30` | 12 / 0 | 3 |
| SANE scanner contract | `019d69e1990f9b015459f872473a7786c05960d3` | `main` | 32 / 0 | 6 |
| Printing compatibility contract | `8b01da56fb66d531ee75dbdf5c6aff9b4e2b3b06` | `main` | 5 / 0 | 3 |
| Print request and page-range model | `de02237a09c2783bb085e6a3f73435a2fe6599a7` | `main` | 22 / 0 | 8 |
| Standalone page-range parser | `e5f556b0d21b912c74b97d1c816356b80f17b3bb` | `main` | 10 / 0 | 3 |

The print-request branch contains the parser work plus the immutable request model and its resolver. The standalone parser branch remains separately available; avoid integrating both copies of the same parser paths as independent changes.

### CI evidence refreshed

| Workstream | Verified run | Result |
|---|---|---|
| Scanner | [Native Image Core #46594909870](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46594909870) | Normal and ASan/UBSan builds each passed all 4 CTest targets |
| Field/signature correlation | [Python Bridge #46593926234](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46593926234) | 265 passed, 3 skipped, 77 subtests passed |
| Print request | [Python Bridge #46595090497](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46595090497) | 217 passed, 2 skipped, 50 subtests passed |
| Writer RTL audit | [Python Bridge #46595198334](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46595198334) | 252 passed, 3 skipped, 77 subtests passed |
| Writer/LibreOffice integration | [UNO integration #46595198352](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46595198352) | 24 tests passed, including real UNO document/response and close/export flows |

The RTL Python run initially exposed one test-fixture expectation error: the fixture inherited a body paragraph while the expected location set omitted it. The fixture was corrected and the subsequent Python and UNO runs both passed. The first failing run is historical, not the current result.

### Updated overlap assessment

All current workstreams that add README documentation links touch `README.md`. These links occupy separate documentation sections, but should be consolidated in one reviewed README edit during integration rather than independently cherry-picking each README version.

Additional non-README overlap with the older PR history remains:
- PR #2 overlaps the correlation branch in `python/src/emwat_linux/word_fields.py` and `python/tests/test_word_fields.py`.
- PR #2 overlaps the scanner branch in `docs/SCANNER-INTERFACE-ANALYSIS.md`, `native/include/emwat/scanner.hpp`, `native/src/sane_scanner.cpp`, and `native/tests/test_scanner.cpp`.
- PR #2 and PR #6 each overlap the print-request branch in `.github/workflows/python-bridge.yml`; preserve the exact workflow changes and reconcile them rather than replacing the file wholesale.
- PR #6 overlaps the scanner branch in `docs/SCANNER-INTERFACE-ANALYSIS.md`.

Among the independent workstream deltas themselves, no shared implementation source/test path was found; the common path is README only. This is path-level evidence, not proof of semantic compatibility.

### Integration decision

Keep all work branches and PRs unmerged. The scanner, correlation, print-request and RTL changes now have successful relevant CI evidence, but physical scanner/printer behavior, ADF/duplex/multipage scanning, actual Writer signature/image insertion, and Persian visual parity against the Windows template remain unproven. PR #2's history divergence remains the primary integration blocker. Reconcile PR #2 first, preserve PR #6's stacked relationship, then integrate the independent workstreams with an explicit README/workflow conflict pass.


---

## Current refresh — scanner frame-geometry workstream (2026-12-01)

A new independent child branch was created from the existing scanner contract branch:

| Workstream | Branch | Head | Intended base | Ahead / behind | Changed paths |
|---|---|---|---|---:|---:|
| Scanner frame geometry | work/scanner-frame-geometry-contract-2026-12-01 | d82e75799e08f0ad6d232c2469ba84f2687e6970 | work/scanner-validation-contract-2026-12-01 at 019d69e1990f9b015459f872473a7786c05960d3 | 4 / 0 | 5 |

The branch extracts SANE frame geometry arithmetic into a pure helper and adds hardware-independent native test cases for dimensions, channel count, stride, overflow, and the 1 GiB allocation ceiling. The scan read loop now consumes the validated geometry result. The branch has been re-read from GitHub and compared with its intended base. Native Image Core run 46596197363 passed both normal and ASan/UBSan jobs; all four CTest targets passed in each configuration. This validates compilation and hardware-independent tests only, not physical scanner behavior.

This child branch deliberately overlaps the scanner parent in the same three native paths (scanner.hpp, sane_scanner.cpp, test_scanner.cpp) because it extends that workstream. Integrate it as a continuation of the scanner branch, not as a separate cherry-pick on top of the parent. Its new documentation path is additive. main remains unchanged at 4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd; PR #2 and PR #6 remain Open, Draft, and unmerged.


---

## Current refresh — CUPS printer discovery workstream (2026-12-01)

| Workstream | Branch | Head | Intended base | Ahead / behind | Changed paths |
|---|---|---|---|---:|---:|
| CUPS discovery | work/cups-printer-discovery-2026-12-01 | f31912dfe24267526d7f7b8e795c46df67e0b3c0 | work/native-print-request-model-2026-12-01 at de02237a09c2783bb085e6a3f73435a2fe6599a7 | 5 / 0 | 4 |

The branch adds a read-only pycups adapter for local printer enumeration and reported capabilities (color modes, sides, media, resolutions and copies range), plus injected fake-connection tests. It deliberately does not submit/cancel jobs or invent print-unit ordering. Python bridge CI run 46596918697 passed: 228 tests, 2 skipped, 50 subtests. The workflow exercised fake CUPS data only; no local CUPS daemon or physical printer was tested. The branch includes README and CUPS-specific documentation updates. README is also modified by other workstreams, so consolidate its sections during eventual integration.

The scanner geometry child branch compares 4 commits ahead and 0 behind its scanner-validation parent, with five changed paths; its parent workstream's earlier Native Image Core run 46596197363 passed both normal and ASan/UBSan jobs (4/4 CTest targets each). This child branch should be integrated as a continuation of scanner validation, not independently on main.

No branch has been merged in this refresh. main remains 4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd. PR #2 and PR #6 remain Open, Draft, and unmerged.


---

## Corrected branch refresh — 2026-12-01 10:50 +0330

- CUPS discovery branch advanced to `f31912dfe24267526d7f7b8e795c46df67e0b3c0`: 5 commits ahead, 0 behind its print-request parent; 4 changed paths. The adapter and regression fixtures now reject actual embedded NUL characters (Python `\\0` escapes), rather than mistakenly checking for the two-character backslash/zero sequence. This correction has been committed and re-read from GitHub. No new workflow run was returned for the fix; the earlier 228-pass run applies to the prior code commit only.
- Scanner geometry child is `d82e75799e08f0ad6d232c2469ba84f2687e6970`: 4 commits ahead, 0 behind `work/scanner-validation-contract-2026-12-01`, with 5 changed paths. The previously recorded 36-ahead/7-path count was incorrect for this exact parent comparison and is superseded here. Existing Native Image Core run #46596197363 remains the available validation evidence for its code lineage.
- `main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; PR #2 and #6 remain Open, Draft, and unmerged.


---

## CUPS follow-up — 2026-12-01

The CUPS branch advanced to `25c3118947e416948145f2220f4cf09c59e7fcc4`, seven commits ahead and zero behind its print-request parent, with four changed paths. Two follow-up fixes were added: actual embedded-NUL rejection in the CUPS adapter/fixtures, and support for list-form as well as tuple-form three-integer IPP resolution values. The code, tests, and CUPS documentation were re-read from GitHub after the updates. Push workflow run [#46598313512](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46598313512) was observed in progress at audit time; no result is claimed yet. This remains fake-connection validation until a local CUPS service and physical printer are tested.

`main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; PR #2 and PR #6 remain open Draft and unmerged.


### CUPS follow-up CI result

Push workflow run [#46598313512](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46598313512) completed successfully for CUPS commit `25c3118947e416948145f2220f4cf09c59e7fcc4`: 228 passed, 2 skipped, and 50 subtests passed. The added list-form IPP resolution regression is included in this run. This remains Python bridge/fake-connection validation only; it is not evidence of a live CUPS daemon or physical print.


---

## Print request and CUPS integration refresh — 2026-12-01

- The print-request model now rejects embedded NUL in main-recipient and CC identifiers while preserving other nonblank identifier text verbatim. This is input-boundary hardening only; recipient order and print-unit policy remain unresolved. Commit `5e450863d182eb2bb36dab02852bf9b6cfff5c4c` passed Python Bridge run [#46598544204](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46598544204): 217 passed, 2 skipped, 50 subtests.
- The CUPS work branch now incorporates the print-request model fix as a two-parent integration commit `ee2a12cf46c93d2fc5606b4556300466c4532d22`, preserving the CUPS work and the updated request-model ancestry. Its comparison against the print-request model head is now 8 commits ahead, 0 behind, with four CUPS-specific changed paths. Python Bridge run [#46598573253](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46598573253) passed: 228 passed, 2 skipped, 50 subtests.
- CUPS follow-up also accepts list-form and tuple-form three-integer IPP resolution values, and rejects actual NUL characters in printer text/identifiers. The tests use Python NUL escapes, not literal backslash-plus-zero strings.
- No live CUPS daemon, physical print, ADF/duplex scanner, or end-to-end Word/Writer print equivalence is established by these tests.

`main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; PR #2 and PR #6 remain open Draft and unmerged.



## CUPS print-preflight follow-up — 2026-12-01

A separate child branch now adds a read-only preflight between the immutable print-request model and the CUPS discovery adapter:

| Workstream | Branch | Head | Parent | Ahead / behind | Changed paths |
|---|---|---|---|---:|---:|
| CUPS print preflight | work/cups-print-preflight-2026-12-01 | 561d1a85dfd8c8208bc80b9c3713bcf7464177e1 | work/cups-printer-discovery-2026-12-01 at ee2a12cf46c93d2fc5606b4556300466c4532d22 | 3 / 0 | 3 |

The module checks exact printer-ID presence, an explicitly reported accepting-jobs state, and each of the four independent copy counts against the CUPS-advertised copies-supported range. Unknown CUPS attributes produce warnings rather than assumed values. A missing queue, explicit refusal of jobs, or known copy-range violation is a preflight error.

The branch adds `python/src/emwat_linux/print_preflight.py`, `python/tests/test_print_preflight.py`, and `docs/CUPS-PRINT-PREFLIGHT-2026-12-01.md`. All three files were re-read from GitHub and the branch comparison confirms three commits ahead, zero behind, with exactly those three added paths. No test command was run in the authoring environment and no Actions workflow run was returned for the final commit.

This is not print dispatch: it does not submit/cancel jobs, expand recipient categories into jobs, infer CC policy, persist settings, render documents, or prove physical printing. Keep this branch stacked on CUPS discovery; do not cherry-pick it directly onto main without its parent.

`main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`. PR #2 and PR #6 remain open Draft and unmerged.



## Independent follow-ups — print-copy state and field parameter presence (2026-12-01)

### Print copy-category enable state

- Branch: `work/print-copy-enable-flags-2026-12-01`
- Parent: `work/cups-print-preflight-2026-12-01` at `561d1a85dfd8c8208bc80b9c3713bcf7464177e1`
- Current branch comparison after fixture correction: 8 commits ahead, 0 behind; six changed paths. The two positive preflight fixtures explicitly enable the categories they exercise, while the disabled-category fixture confirms dormant counts do not block readiness.
- The immutable request model now preserves the four copy-category checkbox states as independent booleans. Main-recipient copy is enabled by the DFM default; CC, archive, and selected-copy checkboxes default unchecked. CUPS preflight checks the copies-supported range only for enabled categories. Tests and documentation were added and re-read from GitHub.
- This remains preflight only. No job expansion, recipient ordering, or Windows event-handler semantics are claimed. Tests have not been executed in this authoring environment.

### Empty external parameter presence

- Branch: `work/field-payload-presence-contract-2026-12-01`
- Parent: `work/field-signature-writer-correlation-2026-12-01` at `bae22a299ba11ad8ce51ded2d87bb38a8e777d9e`
- Current branch comparison: 3 commits ahead, 0 behind; three changed paths.
- The metadata-only payload-shape audit now uses `external_parameter is not None` rather than truthiness. This preserves the distinction between an explicitly present empty parameter and an absent parameter. Regression tests and the evidence-boundary documentation were added and re-read from GitHub.
- This does not resolve the parameter's meaning or payload ownership and does not prove image/signature insertion. Tests have not been executed in this authoring environment.

Both workstreams remain stacked on their respective parents. No CI was dispatched. `main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; PR #2 and PR #6 remain open Draft and unmerged.


---

## Current refresh — print dispatch and scanner ADF/duplex boundaries (2026-12-01)

Two independent documentation-only child branches were added after source review:

| Workstream | Branch | Head | Parent | Ahead / behind | Added path |
|---|---|---|---|---:|---|
| Native print dispatch boundary | `work/native-print-dispatch-boundary-2026-12-01` | `8cabe62345c816a15fdabb3df324eb80de26941e` | `work/print-copy-enable-flags-2026-12-01` at `24229548d37c5b4ee5de2dd0fda9a1bb8599d1aa` | 1 / 0 | `docs/NATIVE-PRINT-DISPATCH-BOUNDARY-2026-12-01.md` |
| Scanner ADF/duplex discovery | `work/scanner-adf-duplex-discovery-contract-2026-12-01` | `01b003c4b608a8891672ba805bf4dc8a9428b7be` | `work/scanner-frame-geometry-contract-2026-12-01` at `d82e75799e08f0ad6d232c2469ba84f2687e6970` | 1 / 0 | `docs/SCANNER-ADF-DUPLEX-DISCOVERY-CONTRACT-2026-12-01.md` |

The print boundary records the exact current layering: page selection, immutable print request, read-only CUPS discovery, and preflight. It explicitly blocks job expansion or dispatch until BPL event-handler evidence establishes recipient selection, CC policy, four copy-category semantics, ordering, and persistence behavior. The CUPS backend still does not submit or cancel jobs.

The scanner boundary was written after reviewing `scanner.hpp`, `sane_scanner.cpp`, and `test_scanner.cpp`. Current capability inspection reads basic mode/source/resolution metadata; the scan API accepts one complete Gray/RGB frame and rejects multi-frame output. The new contract specifies bounded, read-only SANE option-descriptor inventory and tri-state ADF/duplex evidence. It does not claim that ADF, duplex, or multipage acquisition is implemented.

Both documents were re-fetched from GitHub after commit; their branch comparisons show exactly one added path each. These are documentation commits only; no tests were run and no CI was dispatched. They do not change the earlier CI evidence for their parent branches.

`main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`. No merge or PR was performed.

---

## Current refresh — bounded scanner descriptors and CUPS preflight failure handling (2026-12-01)

| Workstream | Branch | Head | Parent | Ahead / behind | Changed paths |
|---|---|---|---|---:|---:|
| SANE descriptor traversal bounds | `work/sane-descriptor-bounds-2026-12-01` | `77704b94dfe7877aef66195343d29b382e92e567` | `work/scanner-adf-duplex-discovery-contract-2026-12-01` at `01b003c4b608a8891672ba805bf4dc8a9428b7be` | 3 / 0 | 2 |
| CUPS preflight connection failures | `work/cups-preflight-connection-failures-2026-12-01` | `703db010c5d18fc274274434c2a6935f64a5cdbd` | `work/print-copy-enable-flags-2026-12-01` at `24229548d37c5b4ee5de2dd0fda9a1bb8599d1aa` | 2 / 0 | 3 |

The scanner child bounds existing SANE option traversal to 4,096 descriptors, bounds collected string-list entries and values, bounds option-name comparisons, and caps device discovery and device metadata string lengths. It does not yet expose a generic raw descriptor inventory or implement ADF/duplex semantics. Source and contract document were re-read from GitHub; static content checks confirmed the new loop bounds and the absence of the previously unbounded option loops. No native compile, unit test, sanitizer run, or CI execution was performed.

The print child makes preflight fail closed with an explicit not-ready result when CUPS printer discovery or capability queries raise `CupsBackendError`. This is intentionally distinct from a successful query with missing optional IPP attributes, which remain warnings. Two regression tests were added for discovery and capability transport failures. Source, tests, and docs were re-read from GitHub and the branch comparison confirms exactly three changed paths. Tests were not executed and no CI was dispatched.

Both branches remain independent and unmerged. `main` remains `4d09a1e8ac7d990fe1a83839ce445899ebb0f6cd`; PR #2 and PR #6 remain Open, Draft, and unmerged.


## SANE device-list truncation follow-up — 2026-12-01

- Branch: `work/sane-device-list-truncation-guard-2026-12-01`
- Head after the two-file update: `3c45bba26ff6f7872b7af697e34e36fec037c26c`
- Intended parent: `work/sane-descriptor-bounds-2026-12-01` at `77704b94dfe7877aef66195343d29b382e92e567`
- Compare: 2 commits ahead, 0 behind; exactly two paths changed: `native/src/sane_scanner.cpp` and `docs/SCANNER-ADF-DUPLEX-DISCOVERY-CONTRACT-2026-12-01.md`.
- Device enumeration now checks the first pointer after the 4,096-device cap and throws instead of returning a silently truncated list. This prevents a partial list from being mistaken for a complete inventory.
- This is not a generic SANE descriptor inventory and does not resolve ADF/duplex semantics. No native build, test, sanitizer, or CI run was performed.


## CUPS preflight diagnostic preservation follow-up — 2026-12-01

- Branch: `work/cups-preflight-preserve-printer-errors-2026-12-01`
- Head: `a2807dac70f1e6902895660cd2dc763d2412f687`
- Intended parent: `work/cups-preflight-connection-failures-2026-12-01` at `703db010c5d18fc274274434c2a6935f64a5cdbd`
- Compare: 4 commits ahead, 0 behind; three changed paths: `print_preflight.py`, its regression tests, and the CUPS preflight contract document.
- If a queue is already known not to accept jobs and the subsequent capability query fails, the result now retains both errors instead of discarding the queue rejection. A regression test covers this combined case.
- Tests were not executed locally and no CI was dispatched. This remains a read-only preflight contract, not print-job planning or dispatch.


## Generic SANE option inventory — 2026-12-01

- Branch: `work/sane-generic-option-inventory-2026-12-01`
- Intended parent: `work/sane-device-list-truncation-guard-2026-12-01` at `3c45bba26ff6f7872b7af697e34e36fec037c26c`
- Adds `ScannerOptionInventory`, `ScannerOptionDescriptor`, explicit read states, and `SaneScannerBackend::inspect_options()`.
- Retains raw type/unit/constraint codes, bounded option names and constraints, capability flags, and whether a GET_VALUE read succeeded. It does not expose current values or mutate scanner settings.
- Bounds: 4,096 descriptors (with a sentinel completeness check), 4,096 constraint entries, 256 retained string values, and 256-byte option/string values. Malformed recognized constraints are not silently interpreted.
- New document: `docs/SCANNER-GENERIC-OPTION-INVENTORY-2026-12-01.md`; ADF/duplex contract cross-linked.
- This remains diagnostic metadata, not ADF/duplex support. Native compilation, unit tests, ASan/UBSan, and hardware validation have not been run.

## Print DFM-to-request traceability — 2026-12-01

- Branch: `work/print-dfm-request-traceability-2026-12-01`
- Intended parent: `work/printer-compatibility-contract-2026-12-01` at `8b01da56fb66d531ee75dbdf5c6aff9b4e2b3b06`
- Extends `docs/PRINT-HANDLER-STATIC-TRACE-MAP-2026-12-01.md` with an explicit row-by-row mapping from DFM controls to immutable `PrintRequest` fields.
- Separates proven stored UI state from unresolved handler semantics, job ordering, recipient expansion, CC policy, persistence, and archive/selected-copy meaning.
- No BPL handler was newly disassembled and no Windows print observation was performed. No Linux print planner semantics are inferred.


## SANE option-inventory source review — 2026-12-01

- Re-reviewed the generic descriptor inventory implementation after the first branch publication.
- Corrected the resolution capability collector so it no longer references an out-of-scope inventory row and only updates `ScannerCapabilities`.
- Corrected generic range-constraint handling: missing range pointers and non-integer/non-fixed descriptor types are now classified as malformed rather than silently proceeding to value-read status.
- Updated `docs/SCANNER-GENERIC-OPTION-INVENTORY-2026-12-01.md` with the review boundary and CI caveat.
- The latest source/document commits are on `work/sane-generic-option-inventory-2026-12-01`; no local compile, CTest, sanitizer, or hardware scan was performed. The native-core workflow is configured for push changes under `native/**`; actual run status remains unverified.


## Print-handler trace tooling review — 2026-12-01

- Inspected all five helper scripts referenced by `.github/workflows/analyze-word-print-handler-controller.yml` under `tools/`.
- Confirmed the TD32 procedure scanner uses module segment metadata plus PE section/raw-range bounds; the direct caller scanner only detects immediate direct `CALL` instructions; the pointer scanner finds raw little-endian address byte patterns; the PE target tracer follows only simple JMP thunks; and the symbol indexer reports matching TD32 procedure names/addresses.
- Updated `docs/PRINT-HANDLER-STATIC-TRACE-MAP-2026-12-01.md` to make these evidence limits explicit.
- No workflow was dispatched, no new BPL disassembly artifacts were generated, and no handler semantics were promoted from unresolved.
- `work/print-dfm-request-traceability-2026-12-01` is two commits ahead of its printer-compatibility parent and has no divergence from that parent.


## SANE option-inventory test harness added — 2026-12-01

- Added `native/tests/test_sane_option_inventory.cpp`, a hardware-independent SANE API mock covering valid range, word-list, and string-list descriptors; missing pointers; incompatible range types; and GET_VALUE failures.
- Registered the new `sane_option_inventory` CTest target in `native/CMakeLists.txt`.
- The tests are authored but not compiled or executed here. Their use of executable-level SANE symbol overrides still requires confirmation by the native CI build; do not treat the mock as validated until that build passes.


## SANE mock fixture hardening — 2026-12-01

- Re-reviewed the newly added mock SANE descriptor test against the C API declarations.
- Replaced string-literal assignments to mutable `SANE_String` descriptor members with mutable `SANE_Char` fixture arrays to avoid a C++ const-conversion compile error.
- Added a 4096-entry bounded-inventory case with a non-null 4097th descriptor sentinel; it asserts `complete=false`, exactly 4096 retained rows, and zero GET_VALUE calls for inactive options.
- These are source-level test additions only. The native-core workflow was not manually dispatched; no compile, CTest, sanitizer, or hardware result is claimed.


## SANE option inventory test matrix expanded — 2026-12-01

- The mock test now also covers SANE FIXED and BOOL values, unconstrained STRING values, BUTTON/GROUP non-readability, inactive and non-soft-detect descriptors, and an assertion that the inventory never calls `SANE_ACTION_SET_VALUE`.
- It also verifies the 4096-descriptor safety cap with a non-null 4097th sentinel and no GET_VALUE calls for inactive rows.
- Current SANE inventory branch head: `74be858102675e09f352681abe6b4fe2f9c1050c`; compare against its intended parent `work/sane-device-list-truncation-guard-2026-12-01`: 16 ahead, 0 behind, six changed paths. Compare against `main`: 58 ahead, 0 behind, eleven changed paths.
- GitHub returned no workflow runs and no combined status checks for this commit. Native build, CTest, sanitizers, and hardware scans therefore remain unverified.


## Expanded SANE option mock matrix — 2026-12-01

- Extended `native/tests/test_sane_option_inventory.cpp` to cover fixed-point, boolean, string, button, group, inactive, and non-soft-detect descriptors in addition to the earlier range/list/error cases.
- Added explicit instrumentation asserting the inventory does not call `SANE_ACTION_SET_VALUE`.
- Retained the 4096-descriptor safety-bound test and the 4097th-descriptor sentinel behavior.
- Updated the generic inventory contract document. Compilation and execution remain pending; no claim of passing tests is made.


### Additional SANE fixed-point regression

The mock descriptor matrix now supplies an actual SANE 16.16 fixed-point range and asserts that minimum, maximum, and quantization are normalized back to 75/600/25 DPI. This checks the fixed-point conversion rather than only the readable status. The test is authored but has not been compiled or run; no CI result is available.


## TD32 parser boundary hardening — 2026-12-01

- Created isolated branch `work/td32-parser-boundary-hardening-2026-12-01` from the printer compatibility workstream.
- `tools/analyze_emwat_td32.py` now validates image bounds and the full subsection-directory header before unpacking; it rejects undersized headers/entries, excessive counts, and directory tables outside the supplied end bound.
- Added `tools/test_analyze_emwat_td32.py` with malformed-header, invalid-offset, excessive-count, and truncated-table cases, plus a valid empty-directory case.
- Added `docs/TD32-PARSER-BOUNDARY-HARDENING-2026-12-01.md`.
- Tests are authored but not executed; no CI workflow was dispatched. This is parser safety work only and does not resolve any print-handler target semantics.


## PE VA mapping hardening — 2026-12-01

- Created isolated branch `work/pe-va-file-backed-mapping-2026-12-01` from the printer compatibility workstream.
- `tools/trace_pe_target.py::va_to_raw` now maps only bytes inside `SizeOfRawData`; virtual zero-fill tails no longer alias unrelated file bytes from a following section or overlay.
- Added regression tests for file-backed addresses, virtual tails, addresses below ImageBase, and raw offsets beyond the input blob.
- Tests are authored but not executed; no CI workflow was dispatched. This improves address-trace correctness but does not establish event wiring or print semantics.


## 2026-12-01 — follow-up branch inventory

| Workstream branch | Delta from its stated base | Change | Validation boundary |
|---|---:|---|---|
| `work/registration-field-destination-audit-2026-12-01` | 6 ahead / 0 behind `work/field-signature-writer-correlation-2026-12-01` | Adds native `FillImageField` destination classification, registration special-transform candidate/gate reporting, synthetic regression coverage, and handoff notes | Tests authored only; no real DOC/wordConfig/PDF fixture, Writer parity, or Almas E2E |
| `work/sane-option-inventory-aggregate-bounds-2026-12-01` | 4 ahead / 0 behind `work/sane-generic-option-inventory-2026-12-01` | Adds inventory-wide 65,536 constraint-entry and 4 MiB retained-string budgets; reports exhausted rows as truncated; adds a 17-descriptor numeric-list regression case | Native compilation, CTest, ASan/UBSan, and physical-device tests not run |

Both are independent child branches. Neither has been merged into `main`; no PR was created and no CI workflow was intentionally dispatched. GitHub workflow-run lookup for the newest SANE child commit did not return a readable run result in this check, so do not infer a CI status from that lookup.


| `work/native-print-page-count-resource-bound-2026-12-01` | 4 ahead / 0 behind `work/native-print-page-range-parser-2026-12-01` | Rejects page counts above 1,000,000 before explicit/all-pages tuple expansion; adds regression tests and handoff documentation | Tests authored only; no Python test run, CI, print dispatch, or Windows compatibility claim |


| `work/sane-option-string-budget-regression-2026-12-01` | Child of `work/sane-option-inventory-aggregate-bounds-2026-12-01` | Adds a 65-descriptor regression proving the aggregate SANE string-list payload remains below the 4 MiB ceiling (4,194,240 retained bytes) and marks the final descriptor truncated | Test authored only; no native compile, CTest, CI or hardware scan |


| `work/field-payload-empty-parameter-presence-2026-12-01` | Child of `work/field-signature-writer-correlation-2026-12-01` | Preserves distinction between an empty-but-present external field parameter and an absent parameter; adds regression test | Tests authored only; no CI or real EMWAT document fixture |


| `work/cups-preflight-stopped-queue-warning-2026-12-01` | Child of `work/cups-preflight-preserve-printer-errors-2026-12-01` | Separates CUPS stopped queue state from accepting-jobs and surfaces stopped/unknown state as warnings | Tests authored only; no CUPS daemon or physical printer validation |


| `work/cups-preflight-stopped-queue-warning-2026-12-01` | Child of `work/cups-preflight-preserve-printer-errors-2026-12-01` | CUPS stopped state (IPP value 5) blocks readiness even when accepting-jobs is true; unknown state remains a warning | Tests authored only; no CUPS daemon/physical printer validation |
| `work/native-print-page-count-resource-bound-2026-12-01` | Child of `work/native-print-page-range-parser-2026-12-01` | Removes duplicate safety constant and explicitly tests >1,000,000 page rejection in all/current/explicit modes | Tests authored only; not executed |


| `work/recovery-store-concurrent-writer-serialization-2026-12-01` | Child of `main` | Serializes recovery session mutations/verified reads with a no-follow cross-process lock; adds concurrent writer and lock-symlink regression tests | Tests authored only; no local run, CI, crash-injection, or multi-process runtime validation |

- Page-range resource-bound follow-up also caps explicit expression length at 65,536 characters before splitting; test and documentation added on `work/native-print-page-count-resource-bound-2026-12-01`. Tests not executed.

- Recovery store concurrency branch additionally rejects hard-linked lock files before permission changes and opens the lock close-on-exec; a regression test verifies the linked target mode is preserved. Tests remain unexecuted.
