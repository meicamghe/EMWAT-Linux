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
