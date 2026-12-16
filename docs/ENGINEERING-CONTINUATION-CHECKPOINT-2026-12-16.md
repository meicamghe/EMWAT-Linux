# EMWAT Linux — parallel continuation checkpoint — 2026-12-16

## Scope and evidence

This checkpoint records the repository state inspected on 2026-12-16 and the user's latest target-machine observation. It is not a release approval.

- Repository: `meicamghe/EMWAT-Linux`
- Integration branch: `integration/reconcile-main-20261215`
- Inspected integration head before this checkpoint: `9db95e905b3df7444b300328afe1bb96cef8aebb`
- Main head at inspection: `81414472e7b1a4e401e59d301d4b7c3d76841bdc`
- PR #47 remains open and Draft; PRs #49 and #50 remain open and Draft.
- The branch tree contained 549 entries and 218 Markdown/RST documents (215 under docs/, plus three root-level files). This is an inventory count, not a claim that every document has been line-by-line reconciled.

## Latest user-observed target result

The user reported on 2026-12-16 that, after rebooting Ubuntu, the EMWAT service started automatically without a manual restart and the first tested Almas letter opened in LibreOffice Writer.

This supersedes earlier reports in which the first post-reboot Almas request required a manual service restart. Acceptance scope is limited to this one successful reboot/first-letter session. Repeated sessions, repeated reboot cycles, Save/Don't Save/Cancel behavior, and full Almas return/reopen persistence remain separate gates.

## Workstream status

### 1. PR #48 and safe integration

- PR #48 is already integrated into the integration branch.
- PR #47 is the integration candidate targeting main. At inspection it was open, Draft, and based on main head `81414472e7b1a4e401e59d301d4b7c3d76841bdc`.
- Do not merge PR #47 until its current-head checks and remaining release gates are reviewed. Do not merge docs-only planning PRs #49/#50 as substitutes for implementation.

### 2. LibreOffice primary-profile architecture

Source inspection confirms `LibreOfficeAdapter.open_document()` still creates a fresh `/tmp/emwat-lo-*/profile` for each letter, launches a separate LibreOffice process and UNO listener, and owns cleanup of that process group.

`primary_profile_probe.py` is read-only discovery. It does not attach to an existing LibreOffice process or prove that a usable UNO listener is available.

Therefore:
- The successful reboot/first-letter test verifies service startup and Writer launch for that session.
- It does not verify persistent use of the user's normal LibreOffice profile.
- A single profile-owning office process, shared UNO dispatcher, document-session ownership, coexistence with normal desktop LibreOffice, and safe conflict handling remain unimplemented.

### 3. Word fields and signature images

Source inspection confirms:
- WordConfig field writes are attempted only for explicitly editable requests.
- Current exact mappings are conservative and limited to existing verified Writer custom-property / DocInfo.Custom destinations.
- The native special date/number transform is deliberately disabled because the runtime gate is not proven.
- The request parser retains `signData` and resolves exact external parameter bindings, but it does not stage or insert images.
- Image mapping currently inventories exact/case-fold/anchor candidates and twin-field presence. It does not apply those candidates.
- `letterImages` remains a separate opaque payload; its native file-list/TIFF grammar is not established.

No positional Word-field-to-Writer-index mapping or guessed signature graphic target is permitted. The decisive fixture remains a sanitized same-letter DOCX plus its exact matching WordConfig and, where available, signData and known-good Windows output.

### 4. Letter protection and Recovery

Source inspection confirms:
- `status="edit"` is the only current editability signal.
- Missing/unknown/non-edit status opens read-only; the adapter avoids WordConfig writes and preserves the exact incoming Word bytes rather than reserializing the read-only document.
- This is a conservative implementation boundary, not full proof of native Almas protection semantics.
- Recovery has immediate baseline and confirmed-save capture logic with CI coverage. Installed GTK picker, interrupted-session recovery, restore-to-new-path, retention, and target-VM acceptance remain open.
- Recovery encryption is optional; the default store remains plaintext at rest under owner-only filesystem permissions. Do not describe AES-GCM as enabled by default.

## Documentation reconciliation findings

Several historical documents remain useful evidence but contain status statements superseded by later code or user tests. In particular:
- The 2026-12-13 consolidated acceptance report describes the post-reboot first-letter failure as current; the 2026-12-16 user report supersedes that specific occurrence.
- Older statements that the adapter unconditionally opens documents writable or applies WordConfig to every letter are superseded by the current `status="edit"` gate and read-only load path.
- The release acceptance matrix remains authoritative for release blockers, but dated sections must be read chronologically; older snapshots are not current status.
- The document inventory has 218 Markdown/RST files at the inspected integration head, not 217.

## Next implementation gates

1. Complete PR #47 review against its exact head, tree integrity, and current CI; preserve main until all required changes are safely reconciled.
2. Implement the persistent LibreOffice session owner in staged, testable changes; never attach blindly or launch a second process against an occupied profile.
3. Obtain and use the exact paired sanitized letter fixture to prove field and signature-image destinations; retain unknown/ambiguous fields unchanged.
4. Verify protected viewing/edit-attempt behavior and the installed Recovery restore/retention workflow on the target Ubuntu system.

No production release, physical printer/scanner acceptance, full signature-image parity, persistent primary-profile support, or complete Almas compatibility is claimed by this checkpoint.
