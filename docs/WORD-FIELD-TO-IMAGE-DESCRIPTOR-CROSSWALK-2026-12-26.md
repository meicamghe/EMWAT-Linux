# Word field-to-image descriptor crosswalk — 2026-12-26

This note follows the complete bounded TD32 bodies for `FillImgFldsForPrint` (`0x004CCDC8`), `FindFieldInActiveFields` (`0x004BC170`), `CollectFieldsSets` (`0x004CB5E4`), and `WordAppDocumentBeforeClose` (`0x004CCBBC`) from artifact `17927323260`.

## Confirmed descriptor lookup

1. `FillImgFldsForPrint` enumerates Word's `Fields` collection and reads each field's `Code.Text`. It passes that code text through `FindFieldInActiveFields`, which normalizes the field-code string before the next lookup.
2. `CollectFieldsSets` scans `TWordViwer.FieldsList` at object offset `+0xE8`, compares the normalized key to the record's stored key, and returns the zero-based matching descriptor index; `0xFF` means no match.
3. The matching `FieldsList` descriptor is 16 bytes in the already documented native layout. Its flag at `+0x04` selects the handling branch. Its byte link at `+0x0C` indexes `ImgFieldsList` at object offset `+0xEC`.
4. When the descriptor flag is nonzero, `FillImgFldsForPrint` follows that link into `ImgFieldsList`, checks the associated list/count, and calls `WordAppDocumentBeforeClose` (`0x004CCBBC`) with the exact descriptor index and current Word field context. That routine dereferences the same `FieldsList` entry and linked `ImgFieldsList` entry, then calls `GetXmlFieldInfo` (`0x004BCA88`) using the associated item/configuration data.
5. When the descriptor flag is zero, `FillImgFldsForPrint` calls `FillTextField` (`0x004BC980`) with mode zero. The body of `FillTextField` dispatches that mode directly to `FillImageField` (`0x004BC30C`). `FillImageField` writes the generated path through the Word Field result/range text interface and applies field locking, with document unprotect/protect around the write where required.

## Newly confirmed orchestration

The complete `GetFieldIndexInList` body (`0x004CB1B4`) adds an outer loop around the descriptor path:

- It calls `FillPrintDocFields` (`0x004CB638`) to populate the per-document field/descriptor state.
- It iterates the resulting Word field references and calls `FillImgFldsForPrint` (`0x004CCDC8`) for each applicable field.
- After that loop it calls a Word Fields-interface slot at displacement `+0xDC` with argument `-1`. The exact WordXP interface method name for this distinct slot remains unresolved; do not conflate it with `Fields.Update`, which is separately confirmed at `FillImgFldsForPrint +0x40`.
- The callsite is direct and confirmed at `0x004CB361`; the `+0xDC` dispatch is at `0x004CB375`.

This establishes the high-level order `FillPrintDocFields → per-field FillImgFldsForPrint → Fields.Update (+0x40) → unresolved Word Fields +0xDC dispatch`. It still does not prove how Word converts the written field result into a cached inline graphic.

## What this establishes

The native implementation has an explicit, field-code-driven association chain:

`Word Field.Code.Text → normalized active field name → FieldsList descriptor → ImgFieldsList link → XML image configuration`.

This is stronger than pairing images by array order or UNO enumeration order. The descriptor index is a native lookup result derived from the actual Word field code, not an inferred signer ordinal.

The Writer-side structural matcher now fails closed for four additional ambiguous shapes: duplicate marker offsets, partial repeated ranges (even when one occurrence appears individually pairable), overlapping/nested candidate ranges, and missing offsets. It emits no graphic candidate for these shapes; UNO enumeration order is never used to break ties. The focused regression suite exercises each condition.

## What it does not establish

- It does not yet show the exact mapping from each decoded `signData` segment to a particular `ImgFieldsList` item or temporary image path.
- It does not show a direct `InlineShapes.AddPicture` call in the scanned module. The traced write is to Word Field result text; subsequent field evaluation may be performed by Word itself, but that is not established by these TD32 bodies alone.
- The `FieldsList` descriptor index and `ImgFieldsList` link are technical routing identifiers, not signer identity. They must not be used as signer numbers.
- No signer identity may be inferred from image order, image size, descriptor index, technical field names, or visual position. Identity still requires explicit same-document signer metadata plus a proven exact field-anchor association.

## Next decisive trace

Trace the `ImgFieldsList` item object from the linked descriptor through `GetXmlFieldInfo`, `GetCaptionItemFont`, decoded-segment selection, `0x004C17CC` temporary-file creation, ImageGear load/save, and the Word field-result write. Preserve the originating Word field-code key throughout. The acceptance fixture should include two signers and prove each complete chain independently without deriving signer identity from the technical descriptor index.

No Linux package, offline installer, or Release artifact was built or published by this analysis.

## Fields.Update cross-reference (2026-12-27)

A separate complete print-refresh artifact on source head `2e59e49809f794c56123122469abea3806dc8ed0` confirms that `FillImgFldsForPrint` calls its typed Word `Fields` receiver at `+0x40` after processing field codes. The call has no explicit input arguments and a 32-bit return-value output pointer; combined with the same receiver's Count (+0x28), Item (+0x38), and the Word Fields IID `00020930-0000-0000-C000-000000000046`, it matches the documented `Fields.Update()` signature. This is separate from the `+0x40` calls on individual Field receivers in `FillPrintDocFields`, which are `Field.Result`.

The remaining `GetFieldIndexInList +0xDC` call is a different dispatch and remains unresolved. The new crosswalk is documented in [WORD-FIELDS-COLLECTION-AND-FIELD-CODE-READ-CROSSWALK-2026-12-27.md](WORD-FIELDS-COLLECTION-AND-FIELD-CODE-READ-CROSSWALK-2026-12-27.md).
