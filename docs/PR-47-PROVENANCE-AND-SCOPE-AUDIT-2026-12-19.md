> **Status note — 2026-12-28:** This provenance review is a historical audit of PR #47 at its recorded checkpoint. Current branch heads, PR states, CI and release gates are maintained in [CURRENT-STATUS-2026-12-28.md](CURRENT-STATUS-2026-12-28.md). Re-run GitHub provenance checks before merging; this file is not a live PR dashboard.

---

# PR #47 — provenance and scope audit (2026-12-19)

## Snapshot

- Repository: `meicamghe/EMWAT-Linux`
- Base branch: `main`
- Base SHA: `81414472e7b1a4e401e59d301d4b7c3d76841bdc` (unchanged)
- Head branch: `integration/reconcile-main-20261215`
- Audited head SHA: `b51986cd3f1f10a258348d969dc351067be23f54`
- PR state: open, Draft
- Changed files: 442 (GitHub pull-files API, 5 pages: 100 + 100 + 100 + 100 + 42)
- Commits in PR: 117 (GitHub pull-commits API, 100 + 17)

## First-pass scope observations

The PR is not limited to the four currently active acceptance workstreams. Its changed-file set includes, among other areas:

- Word/LibreOffice request handling, field/image inventory, protection and recovery.
- Primary-profile process ownership and desktop lifecycle.
- GTK desktop, service supervisor, diagnostics and local payload capture.
- Native scanner/image code and tests.
- Printer/spooler research and packaging/installer/service scripts.
- A large reverse-engineering workflow and documentation corpus.

This breadth is not by itself proof of a defect. It does mean that a file-count/mergeable status is not a sufficient review. Each subsystem needs an ownership/provenance check and its own acceptance evidence. The active project scope remains the four agreed tracks; unrelated expansion must not be silently treated as accepted merely because it is present in this integration branch.

## Exact-head CI snapshot

For head `b51986cd3f1f10a258348d969dc351067be23f54`, pull-request event runs were:

- Success: Integration tree integrity.
- Success: LibreOffice UNO integration.
- Success: Linux application Debian package.
- Success: Python bridge transport.
- Success: Ubuntu preview installer checks.
- Success: GTK desktop smoke test.
- Success: Native image core.
- In progress at audit time: Ubuntu 26.04 offline installer.

This is seven completed successes and one running workflow at the time of this snapshot. Do not report 8/8 until the final run is completed successfully on this exact head.

## Review gates before merge

1. Reconcile all 442 changed paths against the intended integration scope and prior merged PRs; identify accidental duplicate/stale artifacts.
2. Review the 117-commit provenance and ensure every change is attributable to a reviewed PR or an explicitly approved direct integration commit.
3. Review packaging, service, scanner and printer changes independently; do not infer physical-device acceptance from CI command availability.
4. Confirm the four active workstreams' code and test evidence at the exact final head.
5. Confirm the offline installer workflow completes successfully on the exact final head.
6. Obtain explicit acceptance before changing PR #47 from Draft or merging it.

## Decision

**Keep PR #47 open and Draft. Do not merge.** The current review is a first-pass scope/provenance audit, not a complete line-by-line review of all 442 files. `main` remains unchanged.

## Second-pass live inventory — 2026-12-19

A fresh pull-files API read at integration head
`2a159b3a8bee9125c9fabd43dfe36a7351a3972d` returned 443 unique changed paths.
The current category distribution is:

| Category | Files |
|---|---:|
| Documentation | 206 |
| GitHub Actions workflows | 80 |
| Python source | 49 |
| Python tests | 55 |
| Reverse-engineering/tool files | 19 |
| Packaging | 17 |
| Native source/header/tests | 10 |
| Other/root | 5 |
| **Total** | **443** |

The 80 workflow files are not all product CI. They include a substantial
number of analysis/reverse-engineering lanes alongside the product CI
workflows. Sampled workflows (the two largest parallel analysis workflows,
one legacy analysis workflow, and the product CI workflows for Python,
LibreOffice, GTK, native code, application packaging and offline packaging)
show:

- explicit `permissions: contents: read`;
- analysis lanes generally use path-filtered `push` triggers and/or
  `workflow_dispatch`;
- sampled workflows upload analysis or build artifacts;
- no `pull_request_target` trigger or write-token permission was found in
  the sampled files.

This is only a sampled workflow-security review. All 80 workflow definitions
still need a complete trigger/permission/action-reference/artifact-retention
inventory before PR approval. In particular, workflow volume and retained
analysis artifacts should be reviewed for operational noise, cost and
unintended exposure of repository analysis inputs. No conclusion that all
workflows are safe is made here.

## Exact-head CI and candidate artifact — 2026-12-19

At exact head `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`, all eight PR
workflows completed successfully: Ubuntu preview installer checks,
Integration tree integrity, GTK desktop smoke test, Python bridge transport,
LibreOffice UNO integration, Linux application Debian package, Native image
core (including sanitizer and package lifecycle jobs), and Ubuntu 26.04
offline installer.

The offline workflow produced:
- Artifact: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `17295993417`
- Size: 126,156,379 bytes
- SHA-256: `d44c51833c6c60167761bd4ba16d1accdb6e489e74fc0ecaf79979e86884732b`
- Run: `50454560824`
- Expiry: 2027-01-18
- Exact tested head: `2a159b3a8bee9125c9fabd43dfe36a7351a3972d`

This is a CI candidate, not a production release. The success does not close
real target Ubuntu/Almas, primary-profile coexistence, Recovery restore,
physical printer/scanner or licensing/provenance acceptance.

## Review disposition

The second pass improves the file inventory and exact-head validation
evidence but does not constitute a complete line-by-line review of all 443
paths, a full review of 121/122 individual commit patches, or a full audit of
all 80 workflow definitions. PR #47 remains open and Draft; `main` remains
unchanged. Do not merge until the remaining scope, provenance, workflow and
acceptance reviews are explicitly closed.

## Complete static scan of all 80 changed workflow files — 2026-12-19

All 80 workflow files in the PR changed-file set were fetched and scanned for
trigger types, token permissions, secret references, action references and
artifact retention settings. Results:

- `pull_request_target`: **0** occurrences.
- `workflow_run`: **0** occurrences.
- Explicit write permissions / `write-all`: **0** occurrences.
- Secret references: **1**, to `secrets.GITHUB_TOKEN` in
  `analyze-emwat-service-dispatch.yml`; that workflow declares
  `contents: read` and `actions: read` to download a preserved run artifact.
  No other named secret reference was found.
- Workflows uploading artifacts: **72**.
- Uploading workflows with explicit `retention-days`: **9**.
- Uploading workflows without an explicit retention override: **63**; these
  inherit the repository's configured default retention. The static scan does
  not establish the repository-level default value.
- Action references are predominantly major-version tags such as
  `actions/checkout@v4`, `actions/setup-python@v5` and
  `actions/upload-artifact@v4`. One workflow,
  `delphi-rtti-probe.yml`, references `dtolnay/rust-toolchain@stable`,
  a moving channel rather than an immutable commit SHA.

No direct high-privilege trigger or write-token issue was found in this
workflow scan. However, artifact-retention consistency is a concrete review
item: the historical 30-day retention objective is not uniformly expressed
across the 72 artifact-producing workflows. Before merge, decide whether the
63 workflows should receive an explicit bounded retention (for example 30
days), and pin the one moving `@stable` action reference to a reviewed
immutable revision. This audit records findings only; it does not change
workflow behavior or artifact settings.

This is a static configuration scan, not execution-level proof of all
third-party action behavior, repository-level token policy, or artifact
audience/access settings.

## Commit identity and review-state check — 2026-12-19

The live PR commits API returned 128 commits. GitHub associates all 128 with
the same account login, `meicamghe`. This is consistent with a consolidated
integration branch maintained by one integrator, but it does not independently
establish the original source PR or author provenance of every change. Commit
identity therefore cannot replace the planned mapping of each commit/path to
its originating PR, branch or explicit integration decision.

The PR currently has **zero submitted formal reviews and zero inline review
comments** in the GitHub API. There are eight issue-level comments, all posted
by the repository owner/integrator; these are status notes, not independent
code review approvals.

Disposition: the PR has a CI-green product-code ancestor and a useful static
workflow audit, but no independent formal review and no complete commit-to-
source-PR provenance map. Keep Draft until those review gaps are addressed.

## Commit-count refresh — 2026-12-19

The PR has advanced to 129 commits at head
`58630db60924e914b83a19be7e8e78969a7c8e71`. All 129 commit records map to
the same GitHub account login `meicamghe`. Only seven commit subjects contain
explicit PR-number references and none uses a conventional GitHub
`Merge pull request` marker. This does not imply the remaining commits are
unreviewed or invalid; it means origin-PR attribution must be reconstructed
from the integration history and the previously recorded merge/reconciliation
notes rather than assumed from commit subjects.

The API still reports zero formal reviews and zero inline review comments.
The latest commit-count and review-state check therefore reinforces the
existing decision: do not mark the PR ready for review/merge until an
independent reviewer and complete source-PR provenance map are available.


## 2026-12-19 — source PR ancestry reconciliation (live API)

A fresh read of PR #47's commit endpoint returned 132 commits across two pages. A separate closed-PR query scoped to base branch `integration/reconcile-main-20261215` returned 30 source PRs. Their GitHub `merged_at`, `merge_commit_sha`, and `head.sha` values were compared against the exact PR #47 commit list.

### Confirmed merged source PRs — 21

For each PR below, GitHub reports a non-null `merged_at` and its recorded `merge_commit_sha` is present in the 132-commit PR #47 history:

| PR | Topic |
|---:|---|
| 48 | LibreOffice owned process-group lifecycle correlation |
| 54 | Safe signData and multi-signer diagnostics |
| 56 | Shared LibreOffice primary-profile lifecycle |
| 57 | Windows live Word signature capture evidence |
| 58 | Cross-reference Windows signature capture and native image path |
| 59 | Protected-letter Writer roundtrip test |
| 60 | SignData decoded segments are image paths |
| 61 | Failed document-open cleanup with shared LibreOffice |
| 62 | Shared-profile and SignData merge checkpoint |
| 63 | LibreOffice profile-lock symlink handling |
| 65 | Safe initialization of missing primary profile |
| 66 | Sanitized Word/signature evidence reconciliation |
| 69 | Preserve protected Word documents before automatic field updates |
| 70 | Public ECR mirror for Ubuntu 26.04 installer tests |
| 71 | Reject group-writable LibreOffice profile paths |
| 72 | Primary-profile CI/offline artifact evidence |
| 73 | Image payload integrity validation before Writer insertion |
| 74 | Image payload integrity CI evidence |
| 75 | Library evidence reconciliation for Word/signature mapping |
| 76 | Cross-process active Writer Recovery leases |
| 78 | Case-insensitive Writer image twin markers |

### Closed without merge — 9

The following PRs have null `merged_at`. Their head SHA and reported merge-commit field are both absent from the PR #47 commit list, so their contents are **not** counted as integrated on the basis of their PR records:

| PR | Topic | Disposition |
|---:|---|---|
| 49 | Draft primary-profile session-owner design | closed, not merged |
| 50 | Draft Word field/signature integration workstream | closed, not merged |
| 51 | Keep letterImages opaque in diagnostics | closed, not merged |
| 52 | Two-signer live Word capture evidence | closed, not merged |
| 53 | Discover indexed signer field pairs | closed, not merged |
| 55 | Primary-profile office-manager foundation | closed, not merged |
| 64 | Earlier safe primary-profile bootstrap attempt | closed, not merged |
| 67 | Earlier Recovery active-snapshot protection attempt | closed, not merged |
| 68 | Earlier Recovery active-snapshot protection attempt | closed, not merged |

The 21/9 reconciliation closes the source-PR mapping for all 30 PRs created against this integration base. It is not a complete attribution of every direct commit in the 132-commit integration chain. All 132 commit records still report author login `meicamghe`; 21 report `web-flow` as committer; exactly one commit has multiple parents (the PR #78 merge commit). Only seven commit subjects explicitly mention PR numbers. Do not equate this attribution evidence with independent code review.

### Exact current-head CI and review status

At exact head `b0f0cbd27f7c0d472fd3fcc84d56f26451f17636`, all eight PR workflows succeeded (run IDs: 50455974849, 50455974876, 50455974884, 50455974903, 50455974848, 50455974898, 50455974869, 50455974846). The offline installer run installed in a clean container with networking disabled, verified supported Ubuntu 26.04 UNO binding metadata, and uploaded candidate artifact 17296797764 (126,156,357 bytes; SHA-256 `da4c25ea425674dd772bde02adc9d6dda674b723d69ae967504993d40f29c5a2`). This is CI evidence, not production approval.

PR #47 remains open and Draft with 443 changed files and 132 commits. GitHub reports zero formal reviews and zero inline review comments. `main` remains unchanged at `81414472e7b1a4e401e59d301d4b7c3d76841bdc`. Keep Draft until independent review and remaining target acceptance/licensing gates are complete.
