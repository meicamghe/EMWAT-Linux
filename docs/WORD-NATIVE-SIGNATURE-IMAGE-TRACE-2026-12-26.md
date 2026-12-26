# Native Word signature-image pipeline trace — 2026-12-26

This note records the additional bounded trace performed against `analysis-input/EmwatMethods.bpl1` in GitHub Actions run `51930092001` (job `160556888293`). It is evidence about the Windows/Word implementation, not proof that the Linux Writer adapter can safely mutate graphics.

## Confirmed call path

- `TWordViwer.AddImagesToDoc` at `0x004C0410` enumerates XML field items through the `IXMLFieldsType` collection interface (`+0xB0`, GetNode). It tests the field's configured name and dispatches eligible entries to `GetCaptionItemFont` at `0x004C19C0`.
- `GetCaptionItemFont` obtains field configuration through `GetXmlFieldInfo` (`0x004BCA88`), reads the configured `paramId` and compares it with the literal `signData`; it also obtains the configured separator and encryption values. The payload is split/decoded under that configuration and subject to the native `0x400` length gate before the temporary-file helper is called.
- `0x004C17CC` is named `Createtiff.PrintWordDoc` in TD32. Its body creates a file stream with create mode, writes the supplied bytes, and returns a status. The caller supplies a `.jpg`-suffixed temporary path; that suffix alone does not establish the encoded image format.
- The later caption-processing path invokes ImageGear and an image-processing save operation. This is a transform/staging path; the traced `AddImagesToDoc` body does not itself call Word `InlineShapes.AddPicture`.
- Separately, `FillImageField` at `0x004BC30C` uses Word field result text and locking operations. This is a field-result/property write path, not demonstrated graphic insertion.

## Negative evidence and limits

- The symbol scan found `TWordDocument.Get_InlineShapes` at `0x0042CA50`, but no `AddPicture`, `InsertPicture`, or InlineShape insertion symbol in the scanned modules. The bounded WordViewer indirect-call scan also found no insertion callsites. This does not rule out Word's own INCLUDEPICTURE field evaluation or unscanned modules.
- `TDocumentCProperty` VMT metadata reports instance size `0x1C`, but the field-offset reference scan found no bounded method accesses that establish its member layout. Do not assign semantics to offsets based on size alone.
- The XML item/collection distinction remains essential: collection calls and `IXMLFieldType` item calls use separate interface pointers. Slot numbers must not be interpreted without the concrete interface type.
- This trace does not establish a deterministic mapping from each decoded `signData` segment to a particular Word field anchor or cached graphic, nor does it establish signer identity.

## Linux adapter safety decision

Keep the production Writer adapter in non-mutating/skip mode when the segment-to-target association is unverified. The current two-signer UNO fixture proves that paired technical field ranges can be associated with cached graphics using measured document anchor offsets despite out-of-order UNO enumeration. It does not prove which payload segment belongs to which anchor or signer.

Do not infer identity or pairing from image order, size, index, technical twin field names, or visual position. Only an explicit same-document signer metadata record combined with a proven exact field-anchor association can establish signer identity. Otherwise leave the mapping unresolved.

## Next trace targets

1. Recover the actual `TDocumentCProperty` constructor/initializer and member contract from the class type information and all allocation/write/read sites; the current offset scan is insufficient.
2. Follow the `GetCaptionItemFont` transitions that use the object at `[ESI+0x40]` and classify the concrete interface pointer at each call.
3. Trace the `signData` segment container from decode output through temporary-file creation to the exact target field/anchor, without relying on enumeration order.
4. Continue searching other modules and Word field-evaluation paths for the actual graphic insertion/update operation.

No Linux package, offline installer, or Release artifact was built or published by this trace.
