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
