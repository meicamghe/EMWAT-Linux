# EMWAT Linux — correction and continuation addendum — 2026-12-16

This addendum corrects and extends `ENGINEERING-CONTINUATION-CHECKPOINT-2026-12-16.md` after a second source/test pass on `integration/reconcile-main-20261215`.

## Recovery UI correction

The GTK recovery picker is already wired into the desktop management shell:
- `gtk_desktop.py::main()` supplies `create_default_recovery_controller()`.
- The desktop window's Recovery button opens `build_recovery_picker()`.
- `gtk_recovery_view.py` provides a selection list and a user-selected restore destination.
- `RecoveryPickerController.restore()` delegates to the service; tests verify restore to a non-existing destination without overwrite.
- Recovery retention is deliberately opt-in: no policy is applied by default; callers must supply and invoke one.
- AES-256-GCM storage is optional and requires the strict Secret Service backend. The default `create_libreoffice_bridge_server()` path uses an unencrypted owner-only store unless `encrypt_recovery=True` is explicitly supplied.

Correction: the earlier checkpoint phrase that the installed GTK picker remained an open implementation item was too broad. The picker is implemented and wired. What remains open is full installed-target acceptance of picker visibility, restore UX, interrupted-session recovery, retention behavior and user confirmation—not basic UI wiring.

## Image pipeline re-audit

The normal request/open path still does not automatically invoke the signData external-parameter decoder and insert the resulting images into Writer graphics. Existing code/tests cover payload inspection, signer-slot extraction, candidate mapping and explicit graphic update operations. They do not prove the automatic native anchor crosswalk. `letterImages` remains a separate unresolved grammar and pipeline.

No image-to-graphic mapping may be inferred from image order, field index, signer-slot number or guessed graphic name.

## LibreOffice profile re-audit

The adapter still creates a fresh `/tmp/emwat-lo-*/profile` for each document session and starts a dedicated office process/UNO listener. The primary-profile probe is read-only and cannot attach to or own an existing primary LibreOffice process. The repeated first-run dialog is therefore consistent with the temporary-profile implementation. The requested primary-profile architecture remains unimplemented.

## Protection and recovery gates

The `status="edit"` guard and read-only load path are present. They do not yet prove the native Almas password-on-edit behavior for protected documents. Recovery snapshot store, baseline/save capture, GTK picker wiring and safe restore controller are implemented with tests; installed-target crash recovery, full restore UX, retention acceptance, and default-at-rest encryption remain separate gates.

## Scope discipline

No source code or customer payloads were changed in this addendum. This is a source-backed status correction, not a release approval. The user's successful 2026-12-16 reboot/first-letter observation remains limited to one observed cycle. PR #47 remains open/Draft pending full review and release gates.
