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
