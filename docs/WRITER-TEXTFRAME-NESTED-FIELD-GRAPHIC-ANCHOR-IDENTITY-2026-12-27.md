# Writer TextFrame nested field/graphic anchor inventory (2026-12-27)

## What changed

The read-only Writer inspector now returns two additional nested structures on each `WriterTextFrameInfo`:

- `contained_text_fields`: implementation name, supported services, custom-property field name when applicable, and frame-relative start offset.
- `contained_graphic_objects`: Writer graphic name, property-name inventory, anchor type, dimensions, visibility, graphic URL *kind*, whether a Graphic object is available, and frame-relative start offset.

The inspector does not retain field values, paragraph text, raw GraphicURL strings, image bytes, or image payloads. The existing frame text-length diagnostic remains a length only.

## Exact association method

LibreOffice did not expose the inserted graphic as a `TextGraphicObject` text portion in the integration fixture. The paragraph portion enumeration exposed the custom text field, while the document-wide `getGraphicObjects()` collection contained the graphic.

The inspector therefore associates a graphic with a frame by comparing:

`graphic.getAnchor().getText()` and `frame.getText()`

It uses UNO's `uno.areSame` object-identity check (with a conservative equality fallback when UNO identity comparison is unavailable). A graphic is included in a frame's nested inventory only when its anchor belongs to that exact XText object. The association does not depend on image order, collection index, size, file suffix, technical name, or visual position.

The integration fixture also asserts that the graphic anchor's XText is the exact TextFrame XText and that the frame-relative graphic offset follows the contained custom field.

## Verification

- Workflow: `LibreOffice UNO integration`
- Run: `52090863229`
- Head: `4b12b392fd09e8c000be066e09a1a761ec171de0`
- Result: success; `test_inspect_text_frame_nested_field_and_graphic_without_values` passed; 54 tests passed.

## Scope and limits

This is diagnostic inventory only. It does not update, move, replace, or otherwise mutate Writer graphics, and it is not yet consumed by the production signature-image mapping path.

The fixture proves the Writer-side anchor association mechanism for a synthetic TextFrame containing a custom field and graphic. It does not yet prove that a real Almas/Word-origin signature image imports into the same Writer structure, nor does it prove a signer identity. A real Windows-origin letter fixture and the native Word field-key-to-TextFrame join are still required before enabling image mapping.

No final Linux package, Debian package, or Ubuntu offline installer was built. Packaging workflows remained skipped.


## Independent UNO boundary probe (2026-12-29)

A separate minimal UNO probe was run against the locally installed LibreOffice `25.2.3.2` with `python-uno` available. It created a TextFrame, inserted a `DocInfo.Custom` field named `SignOfSignerEnd0`, then inserted an `AS_CHARACTER` TextGraphicObject at the same text cursor immediately after the field.

Observed result:

- `frameText.compareRegionStarts(graphic.getAnchor().getStart(), field.getAnchor().getEnd()) == 0`;
- the field and graphic anchors are both in the same frame XText;
- the comparison remained `0` after adding a trailing text marker.

This independently confirms the exact Writer-side field-end/graphic-start comparison used by `text_frame_field_end_anchor` on LibreOffice 25.2.3.2. It does not replace the repository's dedicated UNO integration fixture and does not prove the Word Range normalization or the Almas native Word-to-Writer anchor join. The target environment's LibreOffice version remains a separate validation point.


## Two-signer fixture coverage

The existing real-UNO test `test_inspect_text_frame_nested_field_and_graphic_without_values` also exercises two signer pairs in the same frame:

- `SignOfSignerStart0 / SignOfSignerEnd0` with its own graphic;
- `SignOfSignerStart1 / SignOfSignerEnd1` with its own graphic.

It expects two independent `text_frame_field_end_anchor` candidates, both in the intended frame, and separately creates a second frame with the same text but a different field marker and no graphic. This checks that same-frame identity is not inferred from text equality or enumeration order. The test remains diagnostic-only; it does not assert native signData occurrence-to-signer identity and does not mutate the existing graphics.
