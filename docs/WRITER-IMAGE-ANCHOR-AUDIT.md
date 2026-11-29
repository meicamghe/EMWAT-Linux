# Writer image-field anchor audit — 2026-11-29

## Purpose and evidence boundary

This checkpoint extends the non-mutating Writer catalog audit for image-like fields in an EMWAT `wordConfig`. It is an investigation aid, not an image insertion implementation and not proof that any matching Writer object is the correct native insertion target.

Evidence sources already present in this repository:

- `docs/WORD-LIFECYCLE-STATIC-TRACE.md`: `TEditWordDocument.PerformMethod` reads `wordConfig`, `wordBody`, `letterImages`, and `signData`, then forwards them to `TWordViwer.LoadDocument`.
- `docs/EDITWORD-REQUEST-SCHEMA.md`: a captured `wordConfig` contains 180 fields; image-like fields declare per-field MIME/encoding metadata; the documented `SignsStart†SignsEnd` field references `signData`.
- `docs/IMAGE-CALL-GRAPH.md`: image editor / ImageGear paths are separately mapped; their presence does not prove the Word letter-image insertion contract.
- `python/src/emwat_linux/writer_inspector.py`: inventories Writer structures and custom-property references without reading document text or property values.

The native method symbols `FillImageField` (`0x004BC30C`), `AddImagesToDoc` (`0x004C0410`), and `FillMSWFields` (`0x004C009C`) are identified. Their full argument/data-flow semantics and the exact image insertion target are not established by symbol names alone.

## What the audit now compares

For every image field, exact case-sensitive name intersections are checked against:

- bookmarks;
- named ranges;
- text sections, tables, and frames;
- graphic objects and document indexes;
- Writer custom document property names;
- names referenced by Writer `DocInfo.Custom` text fields.

For a twin identifier separated by U+2020 DAGGER, the full identifier and each non-empty side are checked independently. Every result is a candidate only. Multiple candidate kinds can legitimately be reported for the same name; this does not establish precedence or insertion behavior.

The audit does not read field values, custom-property values, document text, or image bytes. It does not modify Writer or insert images.

## External image parameters remain opaque

The method handler's use of `letterImages` and `signData` is confirmed, but their payload grammar, ordering, separators, byte decoding, image-to-field association, and anchor/placement semantics are not established.

The captured request documented in `EDITWORD-REQUEST-SCHEMA.md` has an empty `signData` value. Therefore it cannot validate non-empty signature payload decoding. The field-level `separator`, `concater`, and `concator` attributes remain preserved literally; the spellings are not normalized and their meanings are not inferred.

The Linux request model consequently retains both external parameters as opaque text. No image insertion or payload splitting is enabled by this audit.

## Code and focused tests

- Implementation: `python/src/emwat_linux/image_field_anchor_audit.py`
- Tests: `python/tests/test_image_field_anchor_audit.py`
- Added candidate categories for custom document properties and `DocInfo.Custom` references.
- Focused test cases now cover those categories in addition to structural anchors, twin-field parts, case sensitivity, non-image exclusion, and unmatched fields.

**Verification status:** the focused tests and full Python suite have not been run for this change. No GitHub Actions workflow was triggered. Do not describe this change as test-passing.

## Required evidence before implementing insertion

1. Obtain a privacy-reviewed representative Almas DOC/CFB template and its matching `wordConfig`.
2. Capture a request containing non-empty `letterImages` and/or `signData`, with customer content and credentials removed.
3. Trace the full native bodies and callers for `FillImageField`, `AddImagesToDoc`, `GetImagesFromXML`, and their data-producing helpers.
4. Establish exact byte decoding, parameter assembly, image ordering, field association, and insertion/resize/anchor behavior from code plus a runtime fixture.
5. Run the metadata-only Writer catalog against the matching template; manually verify any candidate against the actual document layout.
6. Only then implement a transactional LibreOffice insertion adapter and tests proving the resulting saved document.

Until these steps are satisfied, image fields and external image parameters remain preserved but unapplied. The product runtime remains native Linux/LibreOffice; Wine is not an implementation path.
