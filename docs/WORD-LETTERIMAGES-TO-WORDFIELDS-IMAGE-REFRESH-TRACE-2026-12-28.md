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
