# Native Writer result-text mapping and recipient layout — 2026-12-13

## Scope

This checkpoint records the next compatibility layer after the two supplied diagnostics, `full.json` and `half.json`. It is deliberately separate from the existing custom-document-property path.

## Confirmed mapping facts

- The Windows compatibility classifier identifies `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps` as `Field.Result.Text` destinations.
- In both supplied reports, `Receivers` has one exact Writer `DocInfo.Custom` field with the same `Name`. Its implementation is `SwXTextField`; its property list has no writable `Content` property.
- The reports show different Writer destination structures between the two letters. The `half` report also has exact `LetterRegistrationDate` and `LetterRegistrationNo` result-text candidates. The `full` report updates those two through its existing custom-property path.
- `letterId` remains a separate field and is not aliased to `LetterRegistrationNo`.
- `ReceiverDeps` and `ReceiverCeremonialUnits` remain unmapped in the supplied `half` report. No positional or fuzzy target is inferred.

## Implemented on the stacked Draft PR

PR #14, branch `fix/native-field-result-text-20261213`, adds a result-text path that:
- accepts only exact custom-property-name matches from the read-only Writer catalog;
- verifies the WordConfig field index, Writer enumeration index, UNO implementation name, exact Writer field `Name`, and anchor length before writing;
- uses the existing rollback-compensated `XTextRange` batch helper;
- compares Writer text ranges before batching in both document orders; only proven-disjoint ranges are written, while overlapping or unprovable ranges are skipped and reported;
- re-inspects the Writer catalog after any custom-property refresh, so result-text writes validate against the current anchor snapshot rather than stale pre-refresh lengths;
- keeps image fields, external parameters, ambiguous candidates, marker-only candidates, and missing targets untouched;
- reports result-text updates separately from custom-property updates.

The LibreOffice integration fixture now creates actual `com.sun.star.text.TextField.DocInfo.Custom` fields through UNO. It deliberately does not assume that a custom-property entry in `docProps/custom.xml` alone creates a corresponding Writer field; the earlier DOCX-only fixture failed to import four such fields and was not valid evidence for this Writer-specific setter. The test verifies exact fields `Receivers`, `ccReceivers`, `LetterRegistrationDate`, and `LetterRegistrationNo`, the separate custom-property update path for `ProduceDate`, `LetterProducerName`, and `letterId`, paragraph metadata, and persistence after Writer save/export to legacy DOC and reopen. This is a real UNO Writer range-update test, not proof of Almas DOCX importer parity or live Almas persistence.

The LibreOffice workflow path filter explicitly includes `word_config_apply.py`, so changes to this mapping module cannot silently bypass UNO integration validation. Unit coverage includes overlapping ranges, identical empty anchors, and disjoint anchors whose WordConfig order is opposite to their document order. A review caught and corrected the range comparator's direction predicate and a missing `inspect_writer_document` import. All four workflows passed on code/test head `ae5f5ae88e99b29a16292a07af6547832c943d47`: Python bridge, LibreOffice UNO, Debian package, and Ubuntu 26.04 offline installer. The offline workflow validated shell syntax and systemd configuration, built the dependency-complete bundle, installed it in a clean container with networking disabled, verified the supported UNO ABI metadata, and uploaded the archive.

The uploaded candidate artifact is `emwat-linux-offline-ubuntu-26.04-amd64` (ID `16667086234`, ZIP size `145,677,303` bytes). Independent inspection confirmed outer ZIP SHA-256 `54088f24adc1df1d1cf17f1032c15800d0d95db5b9205dc0a740b9ce32ff0e2f`, inner TAR.GZ SHA-256 `878b1f45c51284753c27e336d2989fdb62541950ca3178892e1e1e7331bbf58c`, all 236 internal checksums valid, 229 DEB packages, no LibreOffice packages, and no bundled fonts. This is a CI-verified candidate test bundle, not final production acceptance or proof of Almas DOCX importer parity.

## Recipient layout diagnostics

Writer inspection now records only safe paragraph metadata from a text-field anchor:
- `ParaAdjust`
- `WritingMode`
- `ParaLastLineAdjust`
- `ParaExpandSingleWord`

No alignment or writing direction is changed automatically. In particular, right alignment is not forced until the actual paragraph properties and a real letter fixture establish that it is the correct repair. The current two reports do not contain these paragraph properties.

## Signature/image boundary

- The supplied reports do not provide a usable non-empty `signData` payload or `letterImages` value.
- The native Windows SignData path splits the external string by caption-item metadata, decodes each segment according to its encoding, and passes the resulting value into the ImageGear image-path consumer. It must not be treated as one raw PNG byte array.
- `Image1` is present in the full Writer inventory, but its URL/anchor metadata does not identify it as a particular signer image. It is not automatically bound to a signature field.
- The full report's image-asset inventory fails with `unsupported_image_payload_format`; the half report records an empty external image payload and missing bindings for optional image fields. Neither report proves that every signer should have an image.

No signature image insertion or Windows image-path staging is claimed by PR #14.

## Image payload diagnostics

The default `inspect_word_assets` path remains strict for any future image application. The open-report collector now calls its diagnostic-only tolerant mode: one unsupported inline image no longer erases metadata for every other image field. The report records only the field index/ID, fixed error code, byte length, and a coarse payload-kind classification (for example, recognized raster format, text/path candidate, or unknown binary). Writer graphic inventory also records whether the UNO `Graphic` property is non-null, without reading or storing graphic bytes. It never records image bytes or path text. This is diagnostic evidence only; it does not convert an unknown payload or stage a signature image.

## Release boundary

- PR #13 remains Draft/open/unmerged and its four workflows passed on its own head.
- PR #14 is Draft/open and stacked on PR #13. Neither PR has been merged.
- No new offline package has been declared final from this branch.
- Live Almas open/edit/save/return persistence, signature rendering and physical printer/scanner acceptance remain release gates.


## Additional release gate — read-only/password semantics

The adapter currently loads Writer with `ReadOnly=false` and applies WordConfig fields unconditionally during document opening. The Writer catalog does not yet prove the incoming document's password/protection state or a native-equivalent per-field lock state. This is not accepted as proof that the new range writes preserve Almas read-only semantics.

The required behavior remains: read-only letters open without a password; the password is requested only on an edit attempt; without it, the document remains uneditable. Before production acceptance, test one real read-only Almas letter and one user-created editable letter. Confirm that opening the read-only letter does not alter it or bypass protection, and that the editable letter still receives the intended field updates. No password bypass or forced unlocking is allowed.
