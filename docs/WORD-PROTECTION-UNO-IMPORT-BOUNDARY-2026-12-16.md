# Word document protection and safe Writer handling — 2026-12-16

## Distinct states

Do not conflate these values:

- EMWAT `WordConfig.status` (whether the request is intended to be editable).
- File-open `ReadOnly` (whether Writer is asked to open the file read-only).
- Microsoft Word `ProtectionType` (for example, 3 = `wdAllowOnlyReading`).

The live Almas capture reported `ReadOnly = False` and
`ProtectionType = 3`. This is not evidence that the document is unprotected.

## LibreOffice import evidence

Writer imports OOXML document restrictions into the document
`InteropGrabBag` as `DocumentProtection` attributes. For legacy Word binary
documents, the import path also preserves `FormPasswordHash` in the
`InteropGrabBag` while Writer's `com.sun.star.document.Settings.ProtectForm`
state represents form/document protection.

The inspector reads only:
- the boolean `ProtectForm`;
- the presence (not value) of `FormPasswordHash`;
- `DocumentProtection.edit` and `DocumentProtection.enforcement`;
- section-level `IsProtected` booleans.

It never returns, logs or persists password hashes, salts or document text.

## Adapter behavior

When protection is detected, even if EMWAT status is `edit`:

- Writer is still opened with the request's file-open `ReadOnly` value; the
  bridge does not force the entire window read-only.
- Automatic WordConfig field updates are skipped. The bridge does not bypass
  Writer/Word protection or try legacy fallback passwords.
- The initial confirmed/recovery baseline is the exact incoming Word bytes;
  Writer does not reserialize the document merely because it was opened.
- Periodic recovery starts only after Writer reports a real modification,
  such as a permitted form-field edit or a user unlock followed by editing.
- A confirmed user save is captured normally. After a confirmed save, the
  saved payload is a Writer-exported Word 97 document; before that, an
  unchanged original DOCX remains byte-preserved.

This allows Writer's own protection UI to handle any password interaction.
It does not implement Almas' native password/fallback logic.

## Validation and remaining gate

- Unit tests cover an enforced OOXML read-only restriction and the legacy
  `ProtectForm` + `FormPasswordHash` metadata shape without exposing hashes.
- A real UNO test opens an enforced protected DOCX with EMWAT status `edit`,
  verifies no WordConfig field mutation, and verifies byte-identical initial
  and final payloads when the user does not save.
- The supplied Almas sample is legacy `.doc`. A paired real `.doc` fixture
  must still confirm that the installed LibreOffice import reports
  `ProtectForm` and/or `FormPasswordHash` for `ProtectionType = 3`.
- Password-on-edit behavior, explicit unlock, field fill after unlock, and
  re-protection after save remain target Ubuntu/Almas acceptance gates.

No general password, credential, or fallback scheme is inferred from this
metadata.
