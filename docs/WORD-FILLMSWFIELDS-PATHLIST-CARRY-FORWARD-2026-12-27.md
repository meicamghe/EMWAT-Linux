# FillMSWFields path-list carry-forward boundary (2026-12-27)

## Evidence

- Word field-refresh trace: workflow run `52076825359`, artifact `17962034046`, source head `de4d9e69049477a26ad46615eed48b861305f6ee`.
- `procedure-004C19C0-GetCaptionItemFont.md`: call setup at `0x004C2271–0x004C2294`.
- `procedure-004C009C-FillMSWFields.md`: complete procedure range `0x004C009C–0x004C02EB`; 505/592 bytes decoded.
- `procedure-004C0550-GetDocFieldIndex.md`: native Word Fields enumeration and the caller boundary for `AddImagesToDoc`.

## Call-site argument boundary

At `GetCaptionItemFont` call site `0x004C2294`, the caller passes the same object created at `0x004C1AC2` from the RTL package class reference `[0x0062F810]`. The package-import crosswalk identifies that class as `System.Classes.TStringList`. This is the path-list object previously populated with the temporary paths returned by `Createtiff.PrintWordDoc` and consumed by `ProcessWords`.

The call also passes the caller's field-selection values and a mode byte. The list is a separate argument; it must not be conflated with the Word `Fields` COM collection or a Word field ordinal.

## FillMSWFields internal storage

The decoded body shows that `FillMSWFields`:

1. Stores two incoming string-like values into per-viewer structures rooted at `[viewer+0xE8]` and `[viewer+0xEC]`.
2. Grows those structures and writes record flags and an index-like byte/value.
3. Constructs a new `TStringList` at `0x004C018F` using the same imported RTL class reference.
4. Calls a virtual method at `+0x1C` on the incoming list argument `[EBP+0x14]`, receives an output string in `[EBP-0x14]`, and passes that string to a virtual method at `+0x30` on the newly constructed list at `0x004C01BB`.
5. Stores the newly constructed list object in the per-viewer record at `[viewer+0xEC+...]`.

This proves that the incoming path-list object is carried into a per-entry internal record through a new TStringList object. It does **not** yet prove the exact semantic names of the two TStringList virtual methods, whether the copied string is the full Text property or another representation, or how an individual JPEG path is selected for a particular Word field.

## Independent Word field association evidence

`GetDocFieldIndex` enumerates the supplied Word `Fields` collection and reads each field's `Code` and `Range.Text` before calling the native field-name parser at `0x004BC170`. It then routes qualifying descriptors through `AddImagesToDoc` at `0x004C0A5D`. This is a separate, typed Word-field discovery path.

The current evidence therefore establishes two adjacent but not yet joined structures:

- the Word field discovery/descriptor path;
- the TStringList path-list copied into `FillMSWFields` internal records.

No decoded instruction in this boundary directly assigns an individual generated JPEG path to `Field.Result`, `InlineShapes.AddPicture`, `Shapes.AddPicture`, or a verified Writer graphic anchor.

## Next trace targets

- Resolve the exact TStringList VMT targets at `+0x1C` and `+0x30` using the RTL 23 class/VMT evidence, not displacement alone.
- Trace all readers of the viewer structures rooted at `+0xE8` and `+0xEC`; identify whether a record is matched to the same Word Field selected by `GetDocFieldIndex`.
- Trace the concrete field code/property value that consumes a generated JPEG path, then establish its same-document Writer anchor.
- Keep production Writer graphic mutation fail-closed until that crosswalk is explicit.

## Implementation boundary

No application code was changed. No signer identity is inferred from list order, field ordinal, image index, or payload size. No Linux package or release was built.
