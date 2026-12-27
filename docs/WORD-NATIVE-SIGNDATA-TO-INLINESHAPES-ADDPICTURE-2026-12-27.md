# Native signData path reaches Word InlineShapes.AddPicture (2026-12-27)

## Evidence inputs

- Native procedure trace: workflow run `52080699472`, artifact `17964457274`, source commit `a0d163ea37648f27fd610098e37544c6d6eadfa3`; file `procedure-004BCA88-GetXmlFieldInfo.md`.
- WordXP dispatch trace: workflow run `52080699462`, artifact `17963524693`, source commit `a0d163ea37648f27fd610098e37544c6d6eadfa3`; files `procedure-004314D0.md` and `procedure-0042CA50.md`.
- Exact Office 10 WordXP typelib crosswalk: `WordXP.pas`, generated 2003-12-11 from `MSWORD.OLB`; independently retrieved from public repository `rfriedr1/SAMS`, commit `47cc131e99b5bb3c7ae7de57022bb2a54601516a`, path `Worddriver/WordXP/WordXP.pas`. This is the same typelib generation date as the project’s checked WordXP trace notes. The relevant interface IIDs and declaration order are listed below.

## Exact same-document Word picture insertion chain

The previous trace proved that the signature path list is enumerated by `GetXmlFieldInfo` and each path is converted from UnicodeString to WideString. The current trace closes the next COM boundary:

1. At `0x004BE8E0`, `GetXmlFieldInfo` calls the saved WordXP `_Document` receiver through slot `+0x2C8`, passing the two OleVariant arguments at `[EBP-0x28]` and `[EBP-0x38]`, and receives an interface at `[EBP-0x0C]`.
2. The exact `_Document` declaration in Office 10 WordXP.pas identifies slot `+0x2C8` as `Range(var Start: OleVariant; var End_: OleVariant): Range`. The two-argument wrapper `TWordDocument.Range(OleVariant, OleVariant)` at `0x004314D0` independently calls the same slot `+0x2C8` at `0x00431519`.
3. The returned interface is therefore Word `Range`, IID `0002095E-0000-0000-C000-000000000046`.
4. At `0x004BED60`, the code calls that Range receiver through slot `+0x164`. In the exact Range interface declaration, zero-based method index `(0x164 - 0x1C) / 4 = 82` is `Get_InlineShapes: InlineShapes`.
5. The getter returns Word `InlineShapes`, IID `000209A9-0000-0000-C000-000000000046`, into `[EBP-0x544]`.
6. At `0x004BED74`, the returned InlineShapes receiver is called through slot `+0x34`. In the exact InlineShapes declaration, zero-based method index `(0x34 - 0x1C) / 4 = 6` is `AddPicture(const FileName: WideString; var LinkToFile: OleVariant; var SaveWithDocument: OleVariant; var Range: OleVariant): InlineShape`.
7. The WideString path retrieved from the signData TStringList was pushed before the Range getter so it remains on the call stack for the subsequent `AddPicture` call. Three OleVariant temporaries are initialized immediately before this sequence and passed as the three optional AddPicture arguments. The Range.Get_InlineShapes collection output is stored in `[EBP-0x544]`; the AddPicture return interface is stored separately in `[EBP-0x10]` and is the receiver for the following `InlineShape.Select` call.

This is a direct, typelib-verified Word picture insertion call. It supersedes the earlier conservative statement that no picture insertion method had been identified in `GetXmlFieldInfo`. The exact chain is:

`signData segment → Createtiff.PrintWordDoc temp path → TStringList → GetXmlFieldInfo indexed path → Document.Range(Start, End) → Range.InlineShapes → InlineShapes.AddPicture(FileName, LinkToFile, SaveWithDocument, Range)`.

## Important remaining join

This proves the path is inserted into a Word InlineShape through a Word Range object. It does **not yet** prove the semantic identity of the exact Range or the corresponding LibreOffice Writer graphic anchor.

Still to establish:

- How the two OleVariant inputs at `[EBP-0x28]` and `[EBP-0x38]` are constructed, and what Word document positions they denote.
- The values and semantics of the three OleVariant AddPicture arguments (the trace shows initialized temporaries, but their default values/flags must be decoded before naming behavior such as link/embed).
- Whether the resulting InlineShape's Range/Field/anchor can be joined to the exact DOCPROPERTY field key selected earlier by `CollectFieldsSets`.
- The same-document mapping from that Word Range/InlineShape to the corresponding Writer graphic anchor, without relying on collection order, image index, or visual position.

Do not yet enable Writer graphic mutation. Keep the existing fail-closed `skipped_no_exact_mapping` behavior until the Writer-side anchor identity is proven and round-trip tested.

No production code was changed. No Linux package or release was built.


## Range-bound origin: section primary-header text frame (2026-12-27)

A second typelib crosswalk in the same `GetXmlFieldInfo` body explains how the two Range boundary values are prepared before the later `Document.Range(Start, End)` picture insertion:

| Native call site | Receiver / slot | Office 10 WordXP member |
|---|---|---|
| `0x004BE056` | `_Document +0x70` | `Document.Sections` |
| `0x004BE067` | `Sections +0x40` | `Sections.Item(1)` → `Section` |
| `0x004BE078` | `Section +0x34` | `Section.Headers` |
| `0x004BE089` | `HeadersFooters +0x30` | `Headers.Item(1)` → `HeaderFooter` |
| `0x004BE09A` | `HeaderFooter +0x48` | `HeaderFooter.Shapes` |
| `0x004BE0AB` | `Shapes +0x30` | `Shapes.Item(index)` → `Shape` |
| `0x004BE0BC` | `Shape +0x8C` | `Shape.TextFrame` |
| `0x004BE0D0` | `TextFrame +0x50` | `TextFrame.TextRange` → `Range` |
| `0x004BE528` | returned `Range +0x180` | `Range.SetRange(Start, End)` |

The exact interface IIDs in the referenced Office 10 typelib are:

- `_Document`: `0002096B-0000-0000-C000-000000000046`
- `Sections`: `0002095A-0000-0000-C000-000000000046`
- `Section`: `00020959-0000-0000-C000-000000000046`
- `HeadersFooters`: `00020984-0000-0000-C000-000000000046`
- `HeaderFooter`: `00020985-0000-0000-C000-000000000046`
- `Shapes`: `0002099F-0000-0000-C000-000000000046`
- `Shape`: `000209A0-0000-0000-C000-000000000046`
- `TextFrame`: `000209B2-0000-0000-C000-000000000046`
- `Range`: `0002095E-0000-0000-C000-000000000046`

The two local Variant values at `[EBP-0x28]` and `[EBP-0x38]` are passed through helper `0x00403498` to `Range.SetRange` as its Start/End arguments. The same Variant locals are then passed to `Document.Range(Start, End)` at `0x004BE8E0`, whose returned Range supplies the InlineShapes collection for AddPicture.

This narrows the insertion-boundary origin to a text range obtained from a shape's TextFrame under Section 1's primary Header collection. The selected Shape index is dynamic (EBX); do not infer a signer or graphic identity from its ordinal. The code's later `Document.Range` call is the actual parent Range used for `InlineShapes.AddPicture`.

Still unresolved: the exact meaning/conversion of the two Variant values, the selected header Shape's semantic identity, and the final mapping to the corresponding Writer frame/graphic anchor. The follow-up workflow now traces helper `0x00403498` and the Variant construction helpers before naming their semantics. This is evidence for the range's structural origin, not yet proof that the Writer object with the same visual position or collection index is the correct target.


### Header-shape selection is an enumeration, not a signer ordinal

The `Shapes.Item` argument is sourced from `EBX` at `0x004BE000–0x004BE0AB`. In this search path, `EBX` is initialized to `1` at `0x004BDA44`; the no-match branch increments it at `0x004BE47E` and loops back to inspect another shape. Thus the code enumerates header shapes starting at one and selects one through its subsequent range/text checks. The exact predicate and the semantic identity of the selected shape are not yet decoded. Never treat this shape index as signer number, signData segment index, or Writer frame ordinal.


## Variant helper crosswalk and AddPicture defaults (artifact 17964049692)

The new runtime-import crosswalk resolves the helpers used to prepare the range and picture call:

- `0x004034E8 → IAT 0x0062F3B4 → rtl230.bpl!@System@Variants@@OleVarFromInt`.
- `0x00403498 → IAT 0x0062F3DC → rtl230.bpl!@System@Variants@@VarToInteger`.
- `0x00403550 → IAT 0x0062F380 → rtl230.bpl!@System@Variants@EmptyParam`.
- `0x00403560 → IAT 0x0062F378 → rtl230.bpl!@System@Variants@@VarSub`.
- `0x00403570 → IAT 0x0062F370 → rtl230.bpl!@System@Variants@@VarCmpNE`.
- `0x00403578 → IAT 0x0062F36C → rtl230.bpl!@System@Variants@@VarCmpGT`.

### Range bounds

- The two local values `[EBP-0x28]` and `[EBP-0x38]` are OleVariants initialized through `OleVarFromInt` and later populated/compared as numeric values.
- At `0x004BE510–0x004BE528`, `VarToInteger([EBP-0x38])` is pushed first (the final `End` argument), then `VarToInteger([EBP-0x28])` (the first `Start` argument), and the returned TextFrame `Range` receives `SetRange(Start, End)` through slot `+0x180`.
- At `0x004BE8E0`, the same two OleVariant values are passed to `_Document.Range(Start, End)`, in the same logical order.
- Therefore the native picture placement uses a numeric Word Range whose Start comes from `[EBP-0x28]` and End from `[EBP-0x38]`. The algorithm that derives those two numbers from the selected header shape/text still needs exact decoding.

### AddPicture optional arguments and returned object

The stack at `0x004BECF0–0x004BED74` now resolves exactly against the typelib signature:

`InlineShapes.AddPicture(FileName, LinkToFile, SaveWithDocument, Range): InlineShape`

- Three consecutive argument temporaries `[EBP-0x518]`, `[EBP-0x528]`, and `[EBP-0x538]` are each populated by `EmptyParam` (`0x00403550`). In reverse stack order they correspond to optional `Range`, `SaveWithDocument`, and `LinkToFile`; the call therefore omits all three optional values rather than supplying explicit booleans or a separate range.
- The path converted to WideString is the `FileName` argument.
- `[EBP-0x544]` is the output interface for `Range.Get_InlineShapes`.
- `[EBP-0x10]` is the hidden result interface for `InlineShapes.AddPicture`, i.e. the returned Word `InlineShape`.
- Immediately after insertion, `0x004BED89` calls the returned `InlineShape` through slot `+0x8C`; the exact `InlineShape` typelib maps this to `InlineShape.Select`.

This closes the native Word insertion operation through the returned picture object. It still does not identify which Writer text-frame/graphic object corresponds to this selected Word InlineShape. Do not map the selected shape by collection ordinal or turn the numeric Word range into a Writer offset without a same-document fixture-backed crosswalk.


## Additional range-discovery branch: primary footer fields

The same `GetXmlFieldInfo` procedure also has a separate, typelib-resolved path at `0x004BCB97–0x004BCBF0`:

| Native call site | Receiver / slot | Office 10 WordXP member |
|---|---|---|
| `0x004BCB99` | `_Document +0x70` | `Document.Sections` |
| `0x004BCBA7` | `Sections +0x40` | `Sections.Item(1)` |
| `0x004BCBB5` | `Section +0x38` | `Section.Footers` |
| `0x004BCBC3` | `HeadersFooters +0x30` | `Footers.Item(1)` (primary footer) |
| `0x004BCBD1` | `HeaderFooter +0x28` | `HeaderFooter.Range` |
| `0x004BCBDF` | `Range +0x88` | `Range.Fields` |
| `0x004BCBF0` | `Fields +0x28` | `Fields.Count` |

This means the function does not inspect only the primary header text frame: it also enumerates fields in the first section's primary footer. The header-shape/TextFrame branch and the footer-Fields branch are both real native paths in the same method. The later selected numeric range and picture insertion still require a complete control-flow join to determine which footer field or header shape supplied the final Start/End pair for a particular signData item.

Do not simplify this to "the signature is in the header" or "the signature is in the footer." The evidence shows both structural collections are scanned; the selected story and its exact Writer counterpart remain unresolved.


### Word API defaults for omitted optional parameters

Microsoft's Word API reference confirms that `LinkToFile` defaults to `False`, `SaveWithDocument` defaults to `False`, and omitting `Range` lets Word place the picture automatically. Because the native call passes `EmptyParam` for all three optional parameters, the source code does not explicitly request a linked image or a separate Range override. With `LinkToFile=False`, Word creates an independent copy of the file; this is consistent with the temporary source path being consumed during insertion rather than retained as a live file link. Reference: https://learn.microsoft.com/en-us/office/vba/api/word.inlineshapes.addpicture


## Same-document DOCPROPERTY field → AddPicture range join

A further read of the same `GetXmlFieldInfo` body closes the field-key-to-Word-range side of the insertion path:

1. It obtains `Document.Sections.Item(1).Footers.Item(1).Range.Fields` and reads `Fields.Count`.
2. It enumerates `Fields.Item(EBX)` starting at index 1. For each Word Field it reads `Field.Code` (slot `+0x28`) and then `Range.Text` (slot `+0x1C`).
3. At `0x004BCDF4`, the code passes that field-code text to `0x004BC170`, the native `DOCPROPERTY` key parser.
4. At `0x004BCE05`, it compares the parsed key with the requested UnicodeString key argument. A non-match advances to the next Field; a match enters the range-preparation branch.
5. For the matching Field, it obtains `Field.Result` through Word Field slot `+0x40`, yielding a Word `Range`, then reads `Range.End` through Range slot `+0x34` at `0x004BCF0C`.
6. The returned integer is incremented by one and converted to an OleVariant at `0x004BCF14–0x004BCF1D`, becoming the `[EBP-0x28]` Start-bound value used later by `TextFrame.TextRange.SetRange` and `Document.Range`.

Thus the native code does not choose the picture destination solely by field enumeration order: it scans the primary-footer Fields collection and matches the actual `DOCPROPERTY` key in each Field.Code.Text before using that Field's Result range to derive the insertion boundary. The loop is ordinal only as a traversal mechanism; the key comparison is the selector.

The other Range bound `[EBP-0x38]` is still produced by a separate branch in the same routine and its exact semantic lineage is not fully resolved. The full `SetRange` call uses Start=`[EBP-0x28]` and End=`[EBP-0x38]`; a positive `End - Start` check gates the call. Do not invent the second bound's meaning.

This establishes a same-document chain from the requested DOCPROPERTY field key to its Word Field.Result range and then to the generated signData path's InlineShapes.AddPicture operation. The corresponding LibreOffice Writer frame/graphic anchor is still unproven and remains fail-closed.


### Second Range bound is supplied through the XML field interface

The second bound is **not** yet attributable to a second Word Field. At `0x004BE857–0x004BE882`, the routine uses a stack interface value at `[EBP+0x1C]` through slot `+0x40`; the returned interface is then called through slot `+0x2C`, yielding an integer in `[EBP-0x60]`. The TD32 signature includes an `IXMLFieldType` parameter, but the exact register/stack parameter-to-interface binding for this call is still being cross-checked, so the receiver must remain unnamed for now. The code subtracts `0x2A` and converts the result to the `[EBP-0x38]` OleVariant End bound. The exact returned IID and the names/semantics of these two XML-interface methods are still unresolved. The final gate checks `End - Start > 0` before `Range.SetRange`.

Current exact bound lineage:

- **Start** (`[EBP-0x28]`): matched primary-footer Word Field's `Field.Result.End + 1`.
- **End** (`[EBP-0x38]`): stack interface at `[EBP+0x1C]` → slot `+0x40` returned interface → slot `+0x2C` integer → subtract `0x2A` (exact receiver IID/parameter binding pending).

This distinction matters: do not label the second bound as another Word field's start/end until the XML receiver IID and both methods are identified.


## Post-insertion behavior

After `InlineShapes.AddPicture` returns the new `InlineShape` in `[EBP-0x10]`, the code immediately calls `InlineShape.Select` at `0x004BED8F`. It then obtains `Document.Application` through `_Document+0x20`, obtains the Application selection through `+0x3C`, and continues the per-image loop. The loop walks the TStringList entries in reverse index order (count-1 down to 0) and emits the native log `image[%d] added.` for each processed item. This confirms the native path is a repeated real Word InlineShape insertion operation, not just staging or a diagnostic count.


## Full native raster-to-Word chain and Linux parity requirement

Combining the previously traced `GetCaptionItemFont`/`ProcessWords` boundary with the current `GetXmlFieldInfo` consumer gives the complete native path:

`signData segment → Createtiff.PrintWordDoc temporary file → TStringList path entry → ProcessWords → TBitmap/Canvas text rasterization → TImageEnIO.SaveToFileJpeg(same path) → GetXmlFieldInfo TStringList item → Document.Range → Range.InlineShapes.AddPicture(FileName)`.

Therefore the file inserted by Word `AddPicture` is the JPEG produced by `ProcessWords`, not the original opaque signData segment. The `.jpg` suffix on the earlier temporary file is not proof that its pre-ProcessWords bytes are already a valid JPEG. Linux parity must reproduce the rasterization/JPEG stage (including the caption text, font, style, sizing and layout inputs) and validate the resulting image bytes before any Writer insertion. The current Linux adapter's fail-closed `skipped_no_exact_mapping` remains correct; the existing raw staging layer must not be reinterpreted as the final picture payload.

## Exact argument-stack proof for Range.Get_InlineShapes → InlineShapes.AddPicture

The apparent signature mismatch at `0x004BED60` is resolved by the order in which the caller stages arguments:

| Address | Stack action | Purpose |
|---|---|---|
| `0x004BECF0` | push `[EBP-0x10]` | hidden AddPicture return interface |
| `0x004BED01` | push `[EBP-0x518]` | AddPicture Range = EmptyParam |
| `0x004BED13` | push `[EBP-0x528]` | AddPicture SaveWithDocument = EmptyParam |
| `0x004BED25` | push `[EBP-0x538]` | AddPicture LinkToFile = EmptyParam |
| `0x004BED4D` | push WideString path | AddPicture FileName |
| `0x004BED54` | push `[EBP-0x544]` | separate output argument for Range.Get_InlineShapes |
| `0x004BED5D` | push Range receiver | receiver for getter |
| `0x004BED60` | call Range `+0x164` | getter consumes its own output argument only |
| `0x004BED71` | push returned InlineShapes receiver | receiver for AddPicture |
| `0x004BED74` | call InlineShapes `+0x34` | consumes the staged AddPicture arguments and returns `[EBP-0x10]` |
| `0x004BED8D` | push returned InlineShape | receiver for Select |
| `0x004BED8F` | call InlineShape `+0x8C` | `InlineShape.Select` |

The Office 10 type-library declarations independently match the three slot offsets and signatures: Range `Get_InlineShapes` index 82, InlineShapes `AddPicture` index 6, InlineShape `Select` index 28. The `AddPicture` optional parameters are passed as `EmptyParam`, not explicit booleans. This is the corrected call-frame interpretation and supersedes the older note that the call sequence was inconsistent with AddPicture.

Proven native chain: `signData TStringList path → WideString FileName → Document.Range(Start, End) → Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select`.

Remaining work: identify the exact same-document correspondence between this Word InlineShape/Range and the LibreOffice Writer graphic/TextFrame anchor. The native insertion call is proven; the Linux-side anchor mapping is not.
## Writer-side fixture crosswalk follow-up (2026-12-27)

The Linux-side real-LibreOffice tests now exercise the field-end pattern implied by the native `Field.Result.End + 1` placement:

- `test_two_signer_cached_includepicture_anchors_map_independently` imports a DOCX fixture with two explicit DOCPROPERTY twin pairs and nested INCLUDEPICTURE cached graphics. Each graphic anchor equals the corresponding `SignOfSignerEndN` field's start offset plus its visible result length. The mapping inventory returns two distinct `twin_end_anchor_offset` candidates, with no reliance on graphic enumeration order.
- `test_inspect_text_frame_nested_field_and_graphic_without_values` imports two TextFrames with identical text and verifies the actual graphic is associated only with the frame containing the matching `SignOfSignerEnd0` marker; the second same-text frame is a decoy. The result is a review-only co-residence candidate.

These tests are fixture-backed evidence that Writer exposes a structural field-end-to-graphic-anchor pattern compatible with the native Word range boundary. They do not establish that a specific real Almas letter's Word InlineShape is the same occurrence as a specific Writer graphic after conversion. Production mutation remains disabled until that real-document crosswalk and round-trip test are complete.

Validation on code commit `6337da65477c9d8a406353ef0fa29130ad3ea8ac`: LibreOffice UNO integration passed (54 tests, run `52099651088`); focused signature-image tests passed (run `52099651194`); Python bridge passed (run `52099651091`).
## TextFrame field-end identity counterpart in Writer (2026-12-27)

The Linux inspector now compares each TextFrame graphic anchor start directly with the end of each named custom TextField portion via `XTextRangeCompare`. It records the exact field names whose end boundaries coincide with that graphic, without reading field values. The mapping layer matches the exact `SignOfSignerEndN` name and requires exactly one graphic at that field end; duplicate field names/graphics fail closed. This is a stronger Writer-side structural counterpart to the native Word `Field.Result.End + 1` boundary than simple same-frame co-residence.

Real LibreOffice integration passed on code commit `a3ff639ac7c7299e0132c41f5597b343341aad4c` (54 tests, run `52100976589`), including the same-text decoy TextFrame test and the two-signer cached INCLUDEPICTURE anchor test. Unit tests cover two distinct signer end fields in one frame and reject duplicate exact-boundary graphics.

This still does not map a particular decoded signData path to a particular graphic occurrence. Native GetXmlFieldInfo processes the per-field TStringList in reverse index order; `signText` child selection preserves source slots, but the path-list occurrence ↔ Writer graphic occurrence relationship is not yet proven. The staged update builder deliberately rejects this new TextFrame candidate kind, and production mutation remains disabled.
## Post-insertion RTL separator and loop order

After each `InlineShapes.AddPicture` call, the native code queries the returned InlineShape and checks the current TStringList index against `Count - 1`. For every iteration except the first processed (highest) index, it:

1. Calls `InlineShape.Select` at `0x004BED8F`.
2. Calls `_Document.Get_Application` through slot `+0x20` (Office10 `_Document` IID `0002096B-0000-0000-C000-000000000046`).
3. Calls `_Application.Get_Selection` through slot `+0x3C` (Office10 `_Application` IID `00020970-0000-0000-C000-000000000046`).
4. Calls `Selection.InsertAfter(WideString)` through slot `+0x144` (Office10 `Selection` IID `00020975-0000-0000-C000-000000000046`, method index 74).

The string pointer passed to InsertAfter is `0x004BFA0C`; its UTF-16LE contents are a space followed by U+200F RIGHT-TO-LEFT MARK. This is an RTL layout separator inserted between pictures, not a signer ID or image ID. The literal `[FillTextField]. ` is at a different address (`0x004BC95C`) and is unrelated to this InsertAfter call; it is a separate FillTextField diagnostic string.

The TStringList loop runs from `Count - 1` down to zero. The RTL separator is inserted after each picture except the first processed/highest-index item. This is consistent with maintaining separation in a right-to-left picture sequence, but it does not prove which path/segment belongs to which resulting Writer graphic. Do not use separator count, image order, or the RTL mark itself as signer identity.

Remaining trace target: determine whether the space+U+200F separator survives the Word-to-Writer conversion, and whether the same-frame field-end/graphic-anchor relationships remain exact when a field has multiple staged paths. Until that is established, multi-graphic occurrences within one field remain ambiguous.
## Writer-side two-signer anchor validation

The Writer integration fixture now verifies two signer end fields and two graphics in the same TextFrame, with a second same-text decoy frame. `XTextRangeCompare` links each graphic anchor start to the exact end of its named custom TextField portion. The mapping code requires exact field-name identity and fails closed if there are duplicate or unassociated graphics in the same frame, preventing partial updates when a signer may have multiple native signData images.

Validation on commit `13ef349e62a03e9aa16cd91095e3690624f612c1`: 121 focused tests passed (run `52102953506`) and 54 real LibreOffice 26.2.7.3 UNO integration tests passed (run `52102953442`).

This establishes the Writer-side field-end anchor relation for two signers in one frame. It still does not map each reverse-iterated native TStringList path to a particular Writer graphic occurrence. The staged update builder continues to reject this candidate kind; production mutation remains disabled.

## Stack-local correction (2026-12-27)

For clarity, the two interface locals in the insertion sequence are distinct:

- `[EBP-0x544]` receives the output of `Range.Get_InlineShapes` and is the `InlineShapes` collection receiver for the following `+0x34` call.
- `[EBP-0x10]` is the hidden result-interface output for `InlineShapes.AddPicture`; it receives the returned `InlineShape`, which is then called through `+0x8C` for `Select`.

An earlier sentence in step 7 above says the AddPicture return interface is stored in `[EBP-0x544]`; that local reference is a transcription error and is superseded by this correction. The call sequence and the separate Writer-side identity gap are unchanged.


**Call-frame transcription correction:** The paragraph above is the authoritative local assignment. `[EBP-0x544]` is the `InlineShapes` collection returned by `Range.Get_InlineShapes`; `[EBP-0x10]` is the returned `InlineShape` from `InlineShapes.AddPicture`. Any earlier reference in this document that assigns the AddPicture result to `[EBP-0x544]` is a transcription error. The three optional OleVariant parameters are initialized with `EmptyParam`; do not describe them as explicit True/False values.

## Same-invocation signData → signText → Word InlineShape hand-off (2026-12-27)

The latest `GetCaptionItemFont`/`GetXmlFieldInfo` call-boundary trace closes the native side of the path chain:

1. `GetCaptionItemFont` creates the local `TStringList` from accepted `signData` segments (`Createtiff.PrintWordDoc` temp paths → `TStringList.Add` → `ProcessWords`).
2. In the same invocation, it finds the document caption entry whose type/name string is `signText`, compares that entry's child string property against the local ID string supplied to `IXMLFieldType.Set_Id` with `CompareText`; the origin of the local string and the exact child-property semantics remain unresolved, and stores the matched signText item index.
3. The matched signText item index and the current path-list index are passed together to `StrToAlign` at `0x004C2156`.
4. The same local `TStringList` is passed to `GetXmlFieldInfo` at `0x004C2329`.
5. In `GetXmlFieldInfo`, `[EBP+0x10]` is that `TStringList`. The routine loops from `Count-1` down to zero, retrieves each indexed WideString path at `0x004BED26–0x004BED42`, gets the Range's InlineShapes collection at `0x004BED60`, and calls `InlineShapes.AddPicture` at `0x004BED74` with that path.

This proves that the signData-derived path list is consumed as Word picture filenames within the same field-processing call, and that the native code also selects a signText entry by a string-key comparison. It does not prove which of multiple reverse-iterated paths becomes which Writer graphic after DOCX import. Do not use reverse order or the RTL separator as signer identity.

Trace provenance: `GetCaptionItemFont`/`GetXmlFieldInfo`/`StrToAlign` artifact 17974018261, run 52104343511; native source input `analysis-input/EmwatMethods.bpl1`. The exact WordXP Range/InlineShapes member crosswalk is documented above.
## Case-insensitive signer-end field identity validation

The exact TextFrame field-end candidate now compares the `SignOfSignerEndN` name case-insensitively, matching the native `CompareText` behavior used by the Word field-key join. A unit test covers differing case between the imported custom field name and the graphic's coincident-field metadata.

Validation on code head `ea0fc3497e5eb43193ba1e45790ea064e20b7a86`:
- Focused signature contract suite: **122 passed**, workflow run `52103214361`.
- Real LibreOffice 26.2.7.3 UNO integration: **54 passed**, including `test_inspect_text_frame_nested_field_and_graphic_without_values` and `test_two_signer_cached_includepicture_anchors_map_independently`, workflow run `52103214226`.
- These tests validate structural candidate detection and fail-closed behavior; they do not enable production graphic replacement.
## Explicit descriptor-to-signText key join

The signData descriptor and its matching signText child are now joined by native XML attributes, not by order:

- The current `WordConfigRequestXML.IXMLFieldType` descriptor exposes its `id` through the var-string accessor at interface slot `+0xAC` (TD32 label `Set_Id`).
- The captions collection item exposes its `type` through `IXMLAttributeType +0xAC` (TD32 label `Set_Type_`); the code compares it case-insensitively with `signText`.
- For a `signText` item, `IXMLAttributeType +0xB4` (TD32 label `Set_FieldId`) returns its `fieldId`; the code compares that value case-insensitively with the current `IXMLFieldType.id`.

Thus the same-document match is `type == signText && fieldId == currentField.id`. The matching signText item index is retained and passed to `StrToAlign` alongside the current path-list index. This proves the metadata association, but not yet the individual path-to-Word-InlineShape-to-Writer-graphic occurrence mapping.

See `WORD-SIGNDATA-IXMLFIELDTYPE-RECEIVER-PROVENANCE-2026-12-27.md` for the interface/IID and call-boundary evidence. A dedicated StrToAlign/Range-bound trace is now running to resolve how the two indices and the dynamic Word Range bounds are used.
## StrToAlign two-index ABI clarification

At `GetCaptionItemFont` call site `0x004C2156`, the matched signText item index (`[EBP-0x2A]`) is passed in `EDX`, while the current `TStringList` path index (`EBX`) is passed in `ECX`; `EAX` is the viewer and a string-result pointer is passed on the stack. `StrToAlign` stores `EDX` in its `EBX` register and stores `CL` in local `[EBP-0x05]`, then uses the signText item index to select the matched captions item and the path index in subsequent nested collection/property calls.

This proves that the path index is used to select path-specific metadata beneath the already fieldId-matched signText item. It does not yet prove the resulting path-to-InlineShape-to-Writer-graphic occurrence mapping.