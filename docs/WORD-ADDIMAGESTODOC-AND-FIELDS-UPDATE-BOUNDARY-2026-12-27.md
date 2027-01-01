# AddImagesToDoc and Word field-refresh boundary (2026-12-27)

## Evidence

Workflow run `52075875816`, artifact `17962702059`, source head `dc016e795cdb596344d2baf69ae5d53af88f3956`:

- `procedure-004C0410.md`: `TWordViwer.AddImagesToDoc`, `0x004C0410–0x004C054F`.
- `callers-004C0410.md`: only direct caller is `GetDocFieldIndex` at `0x004C0A5D`.
- `procedure-004C19C0.md`: `GetCaptionItemFont`, `0x004C19C0–0x004C2B1F`.
- `procedure-004CCDC8.md`: `FillImgFldsForPrint`, `0x004CCDC8–0x004CD153`.
- WordXP typelib crosswalk: `Wordxp.Fields.Update` is the Fields interface method at slot `+0x40` (distinct from `Wordxp.Field.Get_Result`, which also occupies +0x40 on a different interface).

## AddImagesToDoc call boundary

The `AddImagesToDoc` body does the following:

1. Reads the supplied XML field descriptor's `mimetype` through its interface slot `+0xB0`.
2. Compares the value with literal `image/*`.
3. If it is not the image wildcard, it calls `GetCaptionItemFont` at `0x004C048C`, passing the current viewer, Word Fields interface, indexes, direction/mode and descriptor-related arguments.
4. It does not contain a direct Word `InlineShapes.AddPicture`, `Shapes.AddPicture`, or another already-identified picture-insertion call.

Its only direct caller is `GetDocFieldIndex` at `0x004C0A5D`. The TD32 method name therefore identifies the high-level application role, but is not evidence that this small wrapper itself performs a COM picture insertion.

## Word field refresh candidate

The separate print-refresh path `FillImgFldsForPrint` enumerates the supplied Word `Fields` collection:

- `0x004CCE15`: Fields.Count (+0x28).
- `0x004CCE55`: Fields.Item(index) (+0x38).
- `0x004CCE63`: returned Field.Code (+0x28).
- `0x004CCE71`: returned Range.Text (+0x1C).
- `0x004CCFBB`: Fields.Update (+0x40), identified from the typed `Wordxp.Fields` receiver and its no-input, Long-return signature.

This establishes a real native Word field-refresh operation after the print-preparation field scan. It is a plausible rendering/refresh boundary for field-backed image content, but this trace does not show that the specific JPEG produced by `ProcessWords` is assigned to a specific Word field before that update.

## Cross-chain conclusion

The confirmed native raster path now ends at a generated JPEG path held in a TStringList and passed to `ProcessWords`. The confirmed Word print path separately enumerates Word Fields and calls `Fields.Update`. The missing proof is the same-document data join between:

- the generated JPEG path (and its exact file contents),
- the specific Word Field.Code / Field.Result or associated document property that references it,
- and the resulting Word picture object/anchor.

The symbol `Get_InlineShapes` remains a misleading generic-dispatch wrapper, and the ImageEnMView `InsertPicture` method is not a Word COM insertion method. Do not bridge these paths by name, index, or order alone.

## Implementation boundary

Do not change Writer graphic insertion or signer mapping. Continue to require explicit same-document field metadata and an exact Writer anchor before applying a staged image. No application code was changed. No package or release was built.
