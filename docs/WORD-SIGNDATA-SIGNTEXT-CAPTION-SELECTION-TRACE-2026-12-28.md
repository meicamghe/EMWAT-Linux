# Word signData / signText caption-selection trace

Date: 2026-12-28  
Source: latest successful `EMWAT signature XML field trace` artifact for commit `0e706573e42907c4f7b0157f0c3336b7c887b175`.

## Scope

This note records the newly completed native trace around `AddImagesToDoc`, `GetCaptionItemFont`, and the literal `signData` / `signText` comparisons. It is a static-binary control-flow trace. It does not assert that a caption record, temporary JPEG, Word InlineShape, or LibreOffice graphic belongs to a named signer.

## Confirmed dispatch

### MIME gate before caption processing

In `AddImagesToDoc` (`0x004C0410`):

- `0x004C0450–0x004C0452` obtains a property from the supplied field-like interface through slot `+0xB0`.
- `0x004C0458–0x004C0466` copies and compares that value with the literal `image/*` at `0x004C0510`.
- Equality falls through to the call at `0x004C048C`, which invokes `GetCaptionItemFont` (`0x004C19C0`).
- The surrounding routine logs `twin filling start.` and `twin filling end.` at `0x004C043A` and `0x004C0491`.

This establishes an explicit MIME gate for the caption/image-processing path. It does not identify a signer or a Writer target.

### Explicit signData parameter branch

In `GetCaptionItemFont` (`0x004C19C0`):

- `0x004C1AEB–0x004C1AF3` reads a property through the receiver's slot `+0xC0`.
- `0x004C1AFC–0x004C1B01` compares the resulting value against the literal at `0x004C2718`, whose recovered text is exactly `signData`.
- On the equality branch (`0x004C1B06–0x004C1B16`), the routine copies the value at `[ESI+0xF4]` into a local string.
- On the other branch (`0x004C1B18–0x004C1B20`), it obtains a different value through slot `+0x50` on the same receiver.

The comparison proves a distinct `signData`-keyed branch in this routine. The semantic name of the slot `+0x50` result and the identity of any signer remain unproven.

## Separate signText comparison

Later in the same routine:

- `0x004C1D67–0x004C1D7A` obtains a collection through the interface stored at `[ESI+0x40]`, then obtains a count-like value through slot `+0xAC`.
- The loop enumerates entries through slot `+0xC0`.
- `0x004C1DC1–0x004C1DD4` extracts a string and compares it with the literal at `0x004C287C`, recovered exactly as `signText`.
- A non-equal result continues the scan; a match enters the subsequent nested-property checks.

This is a second, separate key comparison. It must not be collapsed into the earlier `signData` branch or treated as a signer-name/image association.

## Related image-field observations

- The native literal inventory also contains `SignsArea` at `0x004C12A4`, the regex `^sign.*end[0-2]?[0-9]?$` at `0x004C10A0`, and twin diagnostics containing `xmlidx`, `isTwin`, and `twin name`.
- These strings show that the native pipeline has a sign-area/twin-field discovery path. They do not prove a stable one-to-one mapping between that discovery index and a Word field, InlineShape, or Writer graphic.
- `CreateImageFile` (`0x004C17CC`) uses the `.jpg` suffix literal at `0x004C1924`; the caller invokes it from the caption-processing routine. This confirms a JPEG-file creation stage, but not the final document object association.
- The separate Range-scoped insertion path remains the previously proven sequence: `Document.Range → Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select`.

## Consequence for the Linux bridge

Keep the production adapter fail-closed. A `signData` branch, a `signText` match, a `SignsArea` twin, and a generated JPEG are distinct evidence items. Do not infer signer identity from their order, index, filename, or proximity. The missing join is still an explicit same-document field identity/anchor association from native selected segment through the inserted Word shape to the Writer graphic.

No production graphics were changed by this trace. No packaging or release artifact was built.
