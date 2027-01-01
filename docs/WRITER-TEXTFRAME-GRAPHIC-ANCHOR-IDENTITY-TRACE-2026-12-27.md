# Writer TextFrame graphic discovery by UNO anchor identity (2026-12-27)

## Problem found by the real LibreOffice test

The first inspector implementation enumerated each TextFrame's paragraphs and text portions, looking for `TextPortionType == TextGraphicObject`. A real LibreOffice 26.2.7.3 test showed that this is incomplete: the frame content enumerated a `TextField` portion and a `Frame` portion, while the document-level graphic container exposed the image as `Image1`. The image was not returned as a `TextGraphicObject` portion.

## Corrected association method

The inspector now supplements TextPortion enumeration by:

1. Enumerating document graphics through `document.getGraphicObjects()`.
2. Reading each graphic's `getAnchor()`.
3. Comparing `anchor.getText()` to the current TextFrame's `getText()` using UNO object identity (`uno.areSame`), with a conservative equality fallback.
4. Only when the text containers are the same, recording the graphic's structural properties, anchor type, dimensions, visibility, embedded/file URL category, data availability, and frame-relative anchor offset.
5. Never retaining GraphicURL contents, graphic bytes, field presentation/value, or signer identity.

This uses the actual UNO anchor text object, not collection order, image name, dimensions, payload size, or visual position.

## Test evidence and correction

On the real UNO integration run for the anchor-identity implementation, the test reached the assertion with exactly one contained graphic discovered for the frame. The only remaining failure was an over-strong test assertion that the graphic's character offset must be greater than the custom field's offset. LibreOffice reported both offsets as 19. This shows that a field and an anchored graphic can legitimately share the same reported text offset; relative-offset ordering is not a valid association key.

The test now checks that both offsets are present and that the graphic is associated with the same TextFrame by UNO anchor identity. It no longer assumes the field must precede the graphic by character offset.

## Safety boundary

This establishes a structural association between a Writer graphic and a specific TextFrame. It does **not** establish that the frame or graphic is the Windows signer image, nor does it map a Word signer field to that Writer object. Native Word DOCPROPERTY-to-signData mapping and signer identity still require explicit same-document metadata and exact anchor association. Production image replacement remains fail-closed until that crosswalk is proven.

No production signature-image mutation was enabled. No Debian package, Ubuntu offline installer, or final release was built.


## Review-only signer co-residence candidate

The image-mapping inventory now adds a deliberately non-operative candidate when a configured native signer marker (for example, SignOfSignerEnd0) and exactly one Writer graphic are both contained in one exact TextFrame. The candidate records the TextFrame name and graphic name with match kind text_frame_co_residence_review.

This is not an accepted signer-to-image mapping and does not authorize mutation. It is emitted only as a review candidate. The inventory rejects the case as ambiguous when:
- the signer marker appears in more than one TextFrame, including a duplicate frame that contains no graphic;
- more than one matching signer field appears in a frame;
- more than one graphic appears in the matching frame; or
- the sole graphic has no usable structural name.

Focused tests cover the unique candidate, multiple graphics in one frame, and repeated signer markers across frames. The signature-image contract workflow passed on the code revision preceding this documentation-only update (run 52093497319, commit a33f089d3121eb1f2c51fe08bf1998e1f3eec730).

The candidate still does not join the native Word signData path to this TextFrame. Keep automatic mapping and image replacement disabled until the native path's exact Word field and Writer graphic identity are independently joined.

## Cross-version XText story identity correction

A direct UNO probe on LibreOffice 25.2.3.2 showed that:
- uno.areSame is not exposed by that bundled Python UNO module.
- frame.getText() and graphic.getAnchor().getText() can be distinct Python proxies for the same TextFrame; is and == both return false.
- Two different TextFrames containing identical text also compare false with Python ==, so equality fallback alone produces false negatives for same-frame graphics.

The production inspector now uses XTextRangeCompare.compareRegionStarts and compareRegionEnds on the XText objects before falling back to uno.areSame/proxy equality. On real LibreOffice 25.2.3.2, this returned 0 for both boundaries when comparing a graphic anchor's XText with its owning frame's XText, and a nonzero result when comparing against a second frame with identical text.

The real UNO integration test was strengthened: it creates two TextFrames with the same text and same custom field marker, places one graphic only in the first, and asserts that the inspector reports the graphic only in its owning frame. The focused unit test also covers two different proxies for one story versus a different story.

Validation:
- Local direct UNO identity probe: LibreOffice 25.2.3.2, same-frame anchor/frame = true; cross-frame = false.
- GitHub LibreOffice UNO integration workflow run 52096714418: success; 54 tests passed, including test_inspect_text_frame_nested_field_and_graphic_without_values.
- Focused signature-image contract workflow run 52096714410: success.
- Full Python bridge workflow run 52096714329: success.

This remains structural diagnostic evidence only. Same-frame co-residence can produce a review-only candidate; it does not establish signer identity or authorize automatic graphic replacement.
## Native Word InlineShape insertion boundary now proven

The later same-day native trace resolves the Word-side insertion operation that was previously open. In `GetXmlFieldInfo`, the native code prepares a Word `InlineShapes.AddPicture` call, using the selected signData path as `FileName`, then calls `InlineShape.Select`. The exact Office 10 WordXP typelib crosswalk and the staged argument stack are recorded in `WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md`.

This strengthens the native-to-Writer comparison: the Windows side creates a real inline picture at a `Document.Range` computed from the field/shape scan; the Linux side detects actual Writer graphics anchored in a specific TextFrame and can emit a review-only candidate when exactly one `SignOfSignerEndN` marker and exactly one graphic co-reside in that frame.

These are still not a proven one-to-one mapping. The Word trace includes both primary-footer DOCPROPERTY field scanning and primary-header Shape/TextFrame range discovery; the selected Word Range's story/semantic identity has not yet been joined to a specific Writer TextFrame. TextFrame co-residence is a structural candidate, not signer authorization. No automatic mapping or graphic mutation is enabled.

Latest Writer identity validation remains: LibreOffice 25.2.3.2 direct UNO probe (same-frame proxy identity true; distinct same-text frame false), with GitHub UNO integration and focused signature contract tests successful on commit `b87feb03afb0bcb932a0fcf43cd29e73e6fb613d` (runs `52098158511` and `52098158636`).
## Fixture-backed Writer field-end and TextFrame crosswalk validation

The Writer-side mapping now has two complementary real-LibreOffice fixture proofs, both read-only:

1. `test_two_signer_cached_includepicture_anchors_map_independently` builds a DOCX with two explicit `DOCPROPERTY SignOfSignerStartN/SignOfSignerEndN` twin pairs and nested cached `INCLUDEPICTURE` graphics. After import through LibreOffice, each graphic's `anchor_start_offset` equals the corresponding `SignOfSignerEndN` field's `anchor_start_offset + anchor_text_length_chars`. `inspect_word_image_mapping` returns two distinct `twin_end_anchor_offset` candidates, one for each signer. The mapping is based on the exact named field-result end boundary, not graphic order or collection index.
2. `test_inspect_text_frame_nested_field_and_graphic_without_values` builds two TextFrames with identical text. Only the first contains `SignOfSignerEnd0` and one graphic; the second contains a different marker and no graphic. The inspector associates the graphic only with its actual owning TextFrame, and the mapping inventory emits one `text_frame_co_residence_review` candidate for that frame.

These fixture results align with the native Word trace at the field-selection and picture-insertion boundaries: native code matches the DOCPROPERTY key, resolves the matching signData list, constructs a `Document.Range`, and inserts through `Range.InlineShapes.AddPicture`. The 2026-12-28 reconciliation establishes only the first Range bound: the matching primary-footer Word Field's `Field.Get_Result → Range.Get_End` supplies `Start = n+1`. The second bound is obtained through a distinct XML-interface argument at `[EBP+0x1C]`, called through slots `+0x40` and `+0x2C`, then adjusted by `-0x2A`; its exact IID and member semantics remain unresolved. Do not describe both bounds as derived from the same `n`, and do not use the earlier Paragraphs/TabStops hypothesis as the proven source. The runtime normalization/meaning of the resulting pair still requires execution of the Windows-only diagnostic on Microsoft Word. The fixture proves the corresponding Writer-side end-anchor pattern can be detected, including two signers, but it does not prove that every real Almas document uses this exact exported structure or that all TextFrame/header/footer variants are covered.

Validation on code commit `6337da65477c9d8a406353ef0fa29130ad3ea8ac`: LibreOffice UNO integration succeeded, 54 tests passed (run `52099651088`); signature-image focused tests succeeded (run `52099651194`); Python bridge succeeded (run `52099651091`); Word print-refresh trace succeeded (run `52099651117`).

Both candidate types remain diagnostic. No production graphic replacement was enabled; the exact real-document occurrence crosswalk and round-trip acceptance remain required before mutation.
## Exact TextFrame field-end identity (not text-length inference)

The inspector now records `coincident_field_names` on each TextFrame graphic. It derives this metadata by comparing the graphic anchor's collapsed start range with the corresponding custom TextField text-portion end range using the owning TextFrame's `XTextRangeCompare.compareRegionStarts`. This is a direct range-boundary equality check inside one XText story; it does not read or retain the field result text, image bytes, or document body.

`inspect_word_image_mapping` first matches the exact custom-property field name case-insensitively (for example `SignOfSignerEnd0`), then accepts a `text_frame_field_end_anchor` candidate only when exactly one graphic reports that field's end boundary. This supports distinct signer fields in the same TextFrame without using graphic order, field order, suffix similarity, or image enumeration index. Duplicate matching fields, duplicate exact-boundary graphics, or repeated same-name markers across frames remain ambiguous. If exact boundary metadata is unavailable, the old one-graphic co-residence path remains review-only.

Validation on code commit `a3ff639ac7c7299e0132c41f5597b343341aad4c`: LibreOffice 26.2.7.3 integration passed 54 tests (run `52100976589`), including `test_inspect_text_frame_nested_field_and_graphic_without_values` and the two-signer cached INCLUDEPICTURE field-end test. Focused contract tests for the exact two-signer TextFrame mapping and duplicate-boundary rejection are queued on this commit.

Important boundary: this improves the structural Word-field-end ↔ Writer-graphic association. It does not yet prove which staged signData path occurrence corresponds to that graphic. The staged-update builder intentionally accepts only the existing `twin_end_anchor_offset` occurrence candidates and rejects `text_frame_field_end_anchor`; the production adapter remains `skipped_no_exact_mapping`.
## Two-signer TextFrame validation and fail-closed extra-graphic guard

The real LibreOffice integration fixture now contains two explicit signer twin pairs (`SignOfSignerStart0/End0` and `SignOfSignerStart1/End1`) and two graphics in the same TextFrame. A second TextFrame has identical body text and a different custom field marker but no graphics. The inspector associates each first-frame graphic with its exact matching field end through `XTextRangeCompare`; the two candidates map to their respective named end fields without using graphic order or suffix similarity.

The mapping layer also fails closed if a frame contains an additional graphic with no exact field-end association. This prevents updating only the first image when the native Word path may have inserted multiple signData pictures for one field. Duplicate graphics at the same field-end boundary, duplicate marker names, or unassociated graphics remain ambiguous. A one-graphic same-frame match without exact boundary evidence remains review-only.

Validation on commit `13ef349e62a03e9aa16cd91095e3690624f612c1`: focused contract suite 121 passed (run `52102953506`); LibreOffice 26.2.7.3 UNO integration suite 54 passed (run `52102953442`), including `test_inspect_text_frame_nested_field_and_graphic_without_values` with two signer pairs in one frame.

The staged update builder explicitly rejects `text_frame_field_end_anchor` candidates. This is intentional: the Word field-end ↔ Writer graphic boundary is now proven, but the native TStringList path occurrence ↔ resulting graphic occurrence join is not. No automatic Writer graphic mutation is enabled.
## Case-insensitive signer field-name comparison

The exact field-end candidate now compares `custom_property_name` with each `coincident_field_names` entry using `casefold()`. This matches the native Word `CompareText` key semantics and avoids false negatives when DOCX/UNO preserves a different case spelling. A focused unit test verifies that `SignOfSignerEnd0` and `signofsignerend0` resolve to the same structural candidate.

Validation: focused signature contract suite passed 122 tests on code head `ea0fc3497e5eb43193ba1e45790ea064e20b7a86` (run `52103214361`); real LibreOffice UNO integration passed 54 tests on the same production-code state (run `52103214226`).
## Review-only candidate is not an update authorization

The `text_frame_field_end_anchor` match kind is intentionally excluded from `build_staged_writer_graphic_updates`; that builder accepts only the stricter `twin_end_anchor_offset` candidate kind after its field/occurrence checks. `test_staged_sign_data_rejects_range_only_or_wrong_occurrence_candidates` explicitly verifies that a `text_frame_field_end_anchor` candidate is rejected. Therefore the TextFrame co-residence and field-end evidence remains diagnostic/review-only and cannot reach the Writer graphic setter through the staged update builder.

This guard is unchanged by the case-insensitive field-name comparison. No production signature image mutation is enabled by the new TextFrame candidate.
## Native signer metadata cross-link

The Windows/native side now proves a separate explicit metadata join: `IXMLFieldType.id` matches the `fieldId` of the captions item whose `type` is `signText`. See `WORD-SIGNDATA-IXMLFIELDTYPE-RECEIVER-PROVENANCE-2026-12-27.md`. This establishes which signText metadata item belongs to the native XML field; it does not yet identify every Writer graphic occurrence produced from that field's path list.

Accordingly, the Writer `text_frame_field_end_anchor` remains review-only. Exact field-end/graphic-anchor co-residence plus native `fieldId` metadata is necessary, but path-list occurrence → Word InlineShape → Writer graphic occurrence is still the final missing join. Extra unassociated graphics continue to make the frame ambiguous.
## Multi-segment signData regression: RTL separator breaks partial mapping

A new real LibreOffice regression test now reproduces the native multi-path insertion boundary:

- One `SignOfSignerEnd0` custom field is inserted into a TextFrame.
- The first graphic is inserted at that field-end boundary.
- The native separator sequence `space + U+200F RIGHT-TO-LEFT MARK` is inserted.
- A second graphic is inserted after the separator.

The Writer inspector reports the first graphic as coincident with `SignOfSignerEnd0`, while the second graphic has no coincident field marker. The mapping inspector returns **no candidate** and marks the image field ambiguous, rather than replacing only the first image or assigning the second by enumeration order.

Test: `test_rtl_separator_and_second_sign_data_graphic_block_partial_mapping`. It passed in the real LibreOffice 26.2.7.3 integration suite on code commit `22ace756ce102a5db028e308ef78e0db5df32685`; run `52106525309`; all 55 integration tests passed. The focused signature contract suite also passed on that commit (run `52106525287`).

This is a positive fail-closed result: it validates the RTL separator's effect on Writer anchor identity and prevents partial signature replacement. It does not yet solve the native path-index → Word InlineShape → Writer graphic occurrence mapping.
## Multi-signer RTL-separated segment guard — latest validation

A stronger regression fixture now includes **two signer fields, four graphics, and two native `space + U+200F` separators** in one TextFrame. For each signer, the first graphic is exactly coincident with its own `SignOfSignerEndN` field-end anchor; the second graphic is not. The inventory rejects both image-field mappings as ambiguous, rather than accepting the first graphic for each signer and silently leaving a second segment behind. It does not use graphic enumeration order or signer suffix order to assign the unanchored segments.

Validation on the current code state: focused signature contract suite **122 passed** (run `52117625504`); real LibreOffice 26.2.7.3 UNO integration suite **55 passed** (run `52117625374`). The tested code is unchanged from the production-code revision at `1f8780277b323cf1f7d9a4e0a2a8fa8d75109b7d`; the later `3261c8f207753e6b97b244cd6c8586f9fa757f36` commit only corrects documentation about unresolved Range argument semantics.

Remaining hard boundary: the native signData path-list item → specific Word InlineShape → specific Writer graphic occurrence has not been proven. The staged update builder continues to reject `text_frame_field_end_anchor` and same-frame co-residence candidates. No automatic mapping or production graphic mutation is enabled.