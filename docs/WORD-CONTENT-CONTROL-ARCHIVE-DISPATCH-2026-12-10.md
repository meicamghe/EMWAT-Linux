# Word archive Content Control dispatch addendum — 2026-12-10

This addendum extends `WORD-CONTENT-CONTROL-AND-EVENT-THREAD-TRACE-2026-12-10.md`. It is based on the `emwat-deep-word-printer-thread` artifact (`16369657278`) and is read-only analysis; no runtime behavior or production mapping is changed.

## Archive-specific Content Control path

Procedure:
- Symbol: `TEmwatDocPrintHandler.SetCCValueForArchive`
- VA: `0x004A9464–0x004A9883` (1,056 bytes).

The archive path is not identical to `SetCCValueForMain`:
- It reads the two collections at handler offsets `+0xD4` and `+0xD8`.
- It builds output strings at `+0x60` and `+0x64`.
- Two handler flags at `+0x84` and `+0x85` select the archive formatting path. When the relevant flags are false, the output strings are cleared or populated through a simpler collection-copy path.
- In the selected-entry path, it loops over the two collections, calls the selection predicate at `0x004AA85C`, and appends selected entries into the two output strings. The append operation uses a separator constant and an archive-specific Persian prefix constant whose decoded text is `رونوشت: ` (the binary also contains `رونوشت: \r\n`).
- The two output strings are maintained independently, matching the two underlying collections.

This establishes that archive printing has its own Content Control value preparation and formatting rules. It does not establish a general-purpose Word Content Control setter or a mapping to LibreOffice UNO fields.

## Implementation boundary

Do not reuse archive formatting for normal letters or ordinary fields. Keep these paths distinct:
- Main print Content Controls: `SetCCValueForMain`.
- Archive print Content Controls: `SetCCValueForArchive`.
- Selected CC values: `SetCCValueForSelected`.
- Selected recipients: `SetReceiversValueForSelected`.
- Ordinary Word `Fields` and DOCPROPERTY handling: `TWordViwer` path documented in the main trace and prior field-dispatch contract.

A production Writer implementation still requires a real paired Almas request/document fixture identifying whether the template element is a Word Field, a custom document property, or a Content Control.
