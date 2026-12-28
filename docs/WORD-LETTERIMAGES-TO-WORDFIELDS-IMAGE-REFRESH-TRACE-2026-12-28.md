# Word letterImages-to-field image refresh contract — 2026-12-28

## Evidence

This trace uses Word field print-refresh workflow run `52278177222`, artifact `18041898998`, plus the already-confirmed native Word picture insertion trace in `GetXmlFieldInfo` (`0x004BCA88`).

## Field-name to FieldsList mapping

`TWordViwer.CollectFieldsSets` at `0x004CB5E4`:
- reads the dynamic array at `TWordViwer+0xE8` (`FieldsList`);
- obtains its length via the Delphi dynamic-array helper;
- iterates entries at a 16-byte stride (`index * 0x10`);
- compares the UnicodeString pointer at entry offset `+0x00` with the requested field name using `0x00403248`;
- `0x00403248` resolves to `rtl230.bpl!System.SysUtils.CompareText(UnicodeString, UnicodeString)`;
- returns the matching byte index, or `0xFF` when no entry matches.

This proves case-insensitive field-name lookup for this collection. It does not establish signer identity.

## FieldsList record fields consumed by FillImgFldsForPrint

`FillImgFldsForPrint` at `0x004CCDC8`:
- iterates the Word `Fields` collection via `Fields.Count` (+0x28) and `Fields.Item` (+0x38);
- reads `Field.Code.Text` and parses the field name through `GetDocFieldName` (`0x004BC170`);
- applies regex `^sign.*end[0-2]?[0-9]?$` at `0x004CD094`; a positive match skips that field in this loop;
- treats `SignsArea` (`0x004CD0D0`) as a separate special case and calls `FillTextField` (`0x004BC980`);
- otherwise calls `CollectFieldsSets` (`0x004CB5E4`) to obtain the FieldsList index.

For a matched entry, the code indexes `FieldsList` at a 16-byte stride:
- `+0x00`: field-name UnicodeString used by `CollectFieldsSets`;
- `+0x04`: flag byte used to select the text/value path versus the image-list path;
- `+0x08`: value passed to `FillTextField` when the flag is zero;
- `+0x0C`: signed byte used as an index into `ImgFieldsList` when the flag is nonzero.

When the flag is nonzero, `FillImgFldsForPrint` reads `TWordViwer+0xEC` (`ImgFieldsList`) using that image index, checks the associated list count, then calls `0x004CCBBC`.

## Image-list consumer

The TD32-named helper `WordAppDocumentBeforeClose` at `0x004CCBBC` is called directly by `FillImgFldsForPrint` for the image-list branch. Its body:
- re-reads the matching `FieldsList` and `ImgFieldsList` entries;
- accesses the image-list record at a 16-byte stride;
- reads fields at offsets `+0x00`, `+0x04`, `+0x08`, and `+0x0C`;
- computes the length of the dynamic-array value at `+0x0C` using the Delphi dynamic-array length helper;
- obtains a Word Field interface from the active Word `Fields` collection;
- passes the resulting interface and associated image-list data into `GetXmlFieldInfo` (`0x004BCA88`).

`GetXmlFieldInfo` has a separately proven native Word picture-insertion sequence: `Range.Get_InlineShapes` (+0x164), `InlineShapes.AddPicture` (+0x34), then `InlineShape.Select` (+0x8C). Thus the image-list branch is connected to the routine that performs native Word picture insertion, although the exact image-list entry-to-AddPicture filename join still needs a complete data-flow trace.

After the field loop, `FillImgFldsForPrint` calls `Fields.Update` (+0x40) on the Word `Fields` collection.

## What remains unproven

- The exact producer that populates `FieldsList` and `ImgFieldsList` from the `letterImages` XML payload.
- The concrete types/semantics of every `ImgFieldsList` record member and its dynamic-array elements.
- The exact filename passed to `InlineShapes.AddPicture` for each selected field.
- Any stable mapping from image-list entry to a particular signer. Do not infer this from order, array index, image size, or technical suffix.
- The regex branch is a skip condition in this routine; it must not be interpreted as a signer identity rule.

## Separation from signData

The `signData` path has a separate caption/rasterization flow through `GetCaptionItemFont`, GEAR32 resolution handling, and ImageEnIO JPEG output. Do not merge it with `letterImages` or use the caption JPEG as the signature bitmap without proof.

No Writer graphic mutation is authorized by this trace.

## Producer-side array construction

The same print-refresh artifact traces `FillMSWFields` at `0x004C009C`, which directly constructs the two arrays consumed above. It is called from `GetDocFieldIndex` (`0x004C0550`) and from `GetCaptionItemFont` (`0x004C19C0`).

Observed writes in `FillMSWFields`:
- `FieldsList` at viewer offset `+0xE8`: dynamic-array length is increased; a 16-byte record is populated with a UnicodeString at `+0x00`, a flag byte at `+0x04`, a UnicodeString/value pointer at `+0x08`, and, for the image branch, the corresponding `ImgFieldsList` index byte at `+0x0C`.
- When the flag selects the image branch, `ImgFieldsList` at viewer offset `+0xEC` is extended by one 16-byte record. The record receives a UnicodeString at `+0x00`, a byte at `+0x04`, a newly created `TStringList` object at `+0x08`, and a dynamic array at `+0x0C`.
- The `TStringList` receives an item through its virtual `Add` slot (+0x30); the returned item index is stored in the record's byte at `+0x04`.
- The dynamic array at `ImgFieldsList[imageIndex]+0x0C` is allocated to the source length and populated by copying 16-bit words from the source buffer. The consumer later obtains its length with the Delphi dynamic-array helper.

This confirms that `FieldsList` and `ImgFieldsList` are constructed records, not simple parallel string lists. The exact semantic types of the `ImgFieldsList` string, `TStringList` item, and UTF-16 code-unit array are not yet fully established; do not relabel them as signer names or image filenames without tracing the call arguments and the later `GetXmlFieldInfo` conversion.

## Current end-to-end boundary

The current native chain is now:
1. `FillMSWFields` constructs `FieldsList` / `ImgFieldsList` records.
2. `CollectFieldsSets` resolves a Word field key to a `FieldsList` byte index.
3. `FillImgFldsForPrint` selects the text or image-list branch.
4. The image-list branch enters `0x004CCBBC` and calls `GetXmlFieldInfo`.
5. `GetXmlFieldInfo` invokes Word `InlineShapes.AddPicture`.

The exact mapping from the source data arguments in `FillMSWFields` to the final `AddPicture` filename is the remaining high-value join.

## Exact AddPicture filename source

The call boundary at `GetXmlFieldInfo` (`0x004BCA88`) now establishes the filename source:
- The helper `0x004CCBBC` passes the `ImgFieldsList[imageIndex]+0x08` object into the `GetXmlFieldInfo` stack arguments.
- `GetXmlFieldInfo` uses that object at `[EBP+0x10]` as a VCL `TStrings`/ `TStringList` receiver: it calls virtual slot `+0x0C` with the current item index and an output string location.
- The returned UnicodeString is converted to the Word-compatible WideString form and pushed as the filename argument to `InlineShapes.AddPicture` at `0x004BED74`.
- The same list object's `Count` is read through slot `+0x14`; the insertion loop walks item indices from `Count-1` down to zero.
- `FillMSWFields` creates the `TStringList` object at `ImgFieldsList+0x08` and adds the source string through `TStringList.Add` (+0x30). The returned Add index is stored at `ImgFieldsList+0x04`.

Therefore the final Word picture filename is **a string item in the per-entry TStringList at ImgFieldsList+0x08**, not the raw dynamic-array value at ImgFieldsList+0x0C. The dynamic array and its length are separate arguments to `GetXmlFieldInfo`; their semantic role remains unresolved.

The exact origin of the string passed to `TStringList.Add` (and whether it is always the path emitted by the `letterImages` file writer) remains the last source-side join. Do not equate list order with signer identity.
