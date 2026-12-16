# EMWAT Linux — PR #60/#61 merge checkpoint (2026-12-16)

## Exact integration state

The integration branch `integration/reconcile-main-20261215` is at
`214181fda841d5d286d6fd74c0a8ec70ce092c90`.

- PR #60, `docs: clarify SignData decoded segments are image paths`, was
  squash-merged as `faced0f6527f487af8ef47a71c80a1350257f81c`.
- PR #61, `test: cover failed document-open cleanup with shared LibreOffice`,
  was squash-merged as `214181fda841d5d286d6fd74c0a8ec70ce092c90`.

## SignData evidence boundary

Native tracing establishes that a decoded `signData` segment is consumed as
an image filename/path by ImageGear `IG_load_file(path)`; it is not the raw
image-file byte buffer. The decoder therefore retains opaque bytes and does
not write them as JPG/PNG or insert them into Writer.

Still unresolved: the Windows-side path producer, path encoding, staging
directory, request-scoped file lifetime, and the exact mapping from each
segment to a native Word field pair and Writer target. No signer mapping may
be inferred from segment order, count, field index, or payload length.
`letterImages` remains a separate input path.

## Shared LibreOffice failure-path verification

PR #61 adds a real UNO test using a ZIP-valid but non-Word document. The test
verifies all of the following:

1. Writer rejects the invalid document after the shared office process starts.
2. The failed document's lease is released.
3. The shared LibreOffice process remains alive and owned by the adapter.
4. Explicit adapter shutdown stops the owned process and releases ownership.

The LibreOffice UNO workflow completed successfully on PR head
`e44038bb8616c34284074470fbb205a3f060a8bc`; its log reports 42 tests run,
including `test_primary_profile_open_failure_releases_only_failed_document_lease`,
with result `OK`. The Python bridge and Ubuntu 26.04 offline-installer
workflows also completed successfully on that PR head.

The shared primary-profile manager is selected by the production composition
in `application.py` (`use_primary_profile=True`). Its safety policy remains
conservative: it does not attach to an unverified desktop LibreOffice process,
remove profile locks, or terminate an unowned process.

## Remaining acceptance gates — not closed by these merges

- First-use behavior when the user's LibreOffice profile is absent or not yet
  initialized. The current probe reports `not_found`/`not_initialized`,
  which is not an available profile; bootstrap behavior must be verified
  without replacing or resetting user settings.
- Coexistence when a normal desktop LibreOffice process already owns the
  primary profile. Attachability is not proven; the current behavior is a
  non-destructive conflict, not an attach.
- Repeat multiple Almas requests and a second cold reboot; verify no orphaned
  EMWAT-owned LibreOffice processes or profiles accumulate.
- Real Almas WordConfig/Writer roundtrip, including the exact password-on-edit
  behavior for protected letters. The read-only guard is a defensive
  non-mutating safeguard, not password-protection parity.
- A paired signed-letter capture that proves the SignData path producer,
  lifetime, field-pair mapping, Writer image target, and save/reopen behavior.
- Recovery restore acceptance on the installed Ubuntu target.
- Physical printer/scanner acceptance and repository provenance/licensing
  review remain separate release gates.

Hosted CI is automated evidence for the exact PR heads above. It is not a
substitute for target Ubuntu/Almas acceptance, and neither merge authorizes a
production installer or release.
