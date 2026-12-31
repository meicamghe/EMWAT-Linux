# Native signText rasterizer and direction contract — 2026-12-29

## Provenance

- PR: #81
- Analysis sources: GitHub Actions artifacts from the successive exact PR heads `61325236ced51068954e523046f6bff2c7db4d56` and `5f86fcd6aa3fe9a09c389468bf06876f90e98ad1`
- WordXP COM helper crosswalk artifact: `18120349479` (run `52465649650`)
- StrToAlign / Range-bound trace artifact: `18122115888` (run `52465649713`)
- WordXP document dispatch artifact: `18121995919` (run `52465649707`)
- Explicit FieldId contract artifact: `18121731834` (run `52465649854`)
- ImageEn helper crosswalk artifact: `18117923961`
- StrToAlign / ProcessWords artifact: `18118179067`
- Word field refresh artifact: `18118382819`
- Explicit FieldId trace artifact: `18118608240`
- FieldId DOM crosswalk artifact: `18118806352`
- XML VMT head artifact: `18118917835`
- WordXP COM helper artifact: `18119231682`

These are static PE/TD32 and import-table traces. They establish code paths and call contracts, not pixel parity or runtime behavior on Linux.

## TDirection enum — corrected mapping

The Delphi RTTI record at VA `0x004B09B8` identifies `TDirection` with the explicit enum names and order:

1. `dUknown` (native ordinal 0; spelling as stored in RTTI)
2. `dRTL` (native ordinal 1)
3. `dLTR` (native ordinal 2)

The caption item record RTTI at VA `0x004B08AC` reports a 0x20-byte record:

| Offset | Field |
|---:|---|
| 0x00 | fontNameRTL |
| 0x04 | fontNameLTR |
| 0x08 | fontStyleRTL |
| 0x0C | fontStyleLTR |
| 0x10 | fontSizeRTL |
| 0x14 | fontSizeLTR |
| 0x18 | Align |
| 0x19 | VAlign |
| 0x1C | trailing field / not yet identified |

Consequently, direction value 1 selects the RTL font/style/size triplet; value 2 selects the LTR triplet. Unknown value 0 follows the non-LTR branch in the current Linux resolver and therefore selects the RTL triplet (the same fallback as all values other than 2). The phrase “defaults to LTR” in the earlier version of this paragraph was incorrect and contradicted both the native `GetCaptionItems` branch and `resolve_sign_text_font_settings`; this correction makes the documentation consistent with the implemented behavior. The earlier direction=2→RTL change was incorrect and has been reverted. The Linux resolver and regressions now use the RTTI enum mapping. Do not treat an arbitrary field index or image index as a TDirection without a proven caller-side conversion.

## Caller-side TDirection propagation — register-flow correction

A fresh exact-head caller trace (EMWAT Word field print-refresh trace, run 52461253446, artifact 18118684099) requires a correction to the earlier hand-off interpretation:

- GetDocFieldIndex initializes local [EBP-0x28] to 1 and uses it as the 1-based Word Fields collection index; it is incremented at 0x004C0E17.
- At the AddImagesToDoc call (0x004C0A5D), the caller sets EAX=[EBP-0x20], EDX=[EBP-0x28], and ECX=EBX (the return from helper 0x004C02EC).
- AddImagesToDoc stores its incoming EDX in [EBP-0x04] and incoming ECX in [EBP-0x08].
- At its GetCaptionItemFont call (0x004C048C), it loads ECX=[EBP-0x04] and pushes the saved [EBP-0x08] as a stack argument. Thus the helper return in EBX is not forwarded in the ECX register at this call; the 1-based field-loop value occupies that register.

This is a register-flow statement only. The semantic identity of every argument at the GetCaptionItemFont boundary—including whether the field-loop value is actually consumed as TDirection, and the meaning of the helper return/stack argument—remains unproven. Do not convert a field ordinal into RTL/LTR, and do not change the direction resolver based on this trace. The earlier statement that EBX becomes the GetCaptionItemFont direction register is retracted.

## GetDocFieldIndex helper identity — FillTwinFields

The latest Word field refresh artifact (`emwat-word-field-refresh-trace`, run `52461906540`) resolves helper `0x004C02EC` by its TD32 symbol: **`FillTwinFields`** (not a generic register helper).

Its observed register inputs are `EAX=Word Fields interface`, `EDX=field-key string`, and `ECX=start index`. It reads the Fields collection count through interface VMT slot `+0x28`, iterates from the supplied 1-based index, obtains collection items through slot `+0x38`, compares the candidate field key through helper `0x00403248`, and returns the matching collection index in EAX (or zero when no match is found).

In `GetDocFieldIndex`, the current loop index `[EBP-0x28]` is initialized to 1 at `0x004C0656` and incremented at `0x004C0E17`. The call to `FillTwinFields` at `0x004C0A17` passes that current index in ECX and receives the matching/twin field index in EAX/EBX. The subsequent `AddImagesToDoc` call at `0x004C0A5D` passes the current loop index in EDX and the returned matching index in ECX.

This closes the helper-identity question and distinguishes the two integer values: current Word Fields loop index versus matched twin-field index. It does **not** by itself prove the semantic mapping of either integer to the `TDirection` parameter at the `GetCaptionItemFont` call boundary. Keep that mapping open until the complete Delphi argument/receiver ABI is resolved; do not infer RTL/LTR from the field ordinal alone.

## Native rasterizer path: ProcessWords

TD32 procedure `ProcessWords` begins at `0x004C4DBC` and ends at `0x004C5CDB`.

The trace establishes the following sequence:

1. Read the document/page scale inputs and compute the floating-point scale passed through the ProcessWords path.
2. Construct an ImageEnIO object through the import thunk `0x004B02FC` (IAT target `0x00630ED0`, ImageEnIO TImageEnIO constructor).
3. Construct a VCL TBitmap through `0x00404614`.
4. Attach that bitmap to ImageEnIO through `0x004B031C` (IAT `0x00630EC0`, `TImageEnIO.SetAttachedBitmap`).
5. Invoke a Delphi dynamic-method dispatcher at `0x00401140` with selector `SI=0xFFEC` and the image path. The current trace does not resolve this selector to a named ImageEn method; do not label it `LoadFromFileAuto` without resolving the selector.
6. Obtain the canvas from the bitmap through `0x00404654` (`TBitmap.GetCanvas`).
7. Iterate the parsed caption/word structures. The routine calls `GetCaptionItems` at `0x004C2B20`, obtains a canvas/font, sets the font through `0x00404574` (`TCanvas.SetFont`), measures text with `0x00404564` (`TCustomCanvas.TextWidth`) and `0x0040455C` (`TCustomCanvas.TextHeight`), and emits text using the canvas VMT slot `+0x90` (the call site prepares x/y and the text pointer).
8. The loop accumulates measured word widths and line heights. Horizontal placement branches on the parsed alignment value; vertical placement accumulates the measured text height and uses `TWrapRecord.TotalHieght` at `0x004D2EB4` for line-height totals.
9. Set output image DPI through `0x004B0304` (IAT `0x00630ECC`, `TIOParamsVals.SetDpi`).
10. Save the final raster through `0x004B030C` (IAT `0x00630EC8`, `TImageEnIO.SaveToFileJpeg`).

The rasterizer is therefore a real VCL Canvas text-layout and bitmap pipeline. A substitute that only inserts the original image, or only paints one caption string, is not equivalent.

## Alignment values and placement branches

The string-to-ordinal helper at `0x004C2DE0` maps the exact tokens as follows:

| Native value | Token |
|---:|---|
| 0 | unknown / unrecognized |
| 1 | right |
| 2 | center |
| 3 | left |
| 4 | top |
| 5 | middle |
| 6 | bottom |

Missing Align defaults to center (2); missing VAlign defaults to bottom (6). The ProcessWords horizontal branch at `0x004C54D6` compares the caption item's byte at offset `0x18`, and the vertical branch at `0x004C55F0` compares the byte at offset `0x19`. This is consistent with the parsed record layout above. The exact branch formulas are preserved in the TD32 artifact; the Linux code must retain the measured text width/height and current line offset inputs rather than reducing these modes to simple left/right flags.

The prior open question about the Align/VAlign token-to-ordinal mapping is closed by this helper trace. Pixel-level equivalence and exact y-placement semantics remain open.

## ProcessWords midpoint divisor — resolved

The scalar referenced at VA `0x004C5BA4` is now resolved from the exact branch binary. Its PE raw-file offset is `0x000C4FA4`; the four bytes are `00 00 00 40`, which decode as IEEE-754 binary32 **2.0**. The source BPL1 blob SHA-1 is `9b1943c6f9bef982e93bb635f7db6ef732e56d36`.

In `ProcessWords`, both the horizontal center-placement branch (`0x004C5542`) and the per-line vertical text offset (`0x004C557F`) divide their remaining-space/height difference by this exact 2.0 before calling `0x00401058`. This confirms half-difference arithmetic at those two points. The conversion helper at `0x00401058` is not named by this finding, so its exact rounding/conversion semantics remain unasserted.

This closes the prior question about the numeric value at `0x004C5BA4`; it does not resolve the independent dynamic-method selector `SI=0xFFEC`.

## ImageEnIO dynamic image-loader dispatch — class boundary narrowed

The latest ImageEnIO crosswalk artifact (`emwat-signData-imageenio-helper-crosswalk`, run `52461906430`) narrows the `SI=0xFFEC` dispatch without over-naming it:

- In `ProcessWords`, `0x004C4EC0` calls the imported constructor thunk `0x004B02FC`; its IAT target is `PKIECtrl23.bpl!Imageenio.TImageEnIO.Create(TComponent)`. The returned instance is saved at `[EBP-0x50]`.
- A VCL `TBitmap` is then created and attached to that same instance through `0x004B031C`, whose IAT target is `Imageenio.TImageEnIO.SetAttachedBitmap(TBitmap)`.
- At `0x004C4F02`, the code sets `SI=0xFFEC`, `EAX=[EBP-0x50]` (the `TImageEnIO` instance), and `EDX=[EBP-0x90]` (the path produced by the immediately preceding string helper), then calls `0x00401140`.
- `0x00401140` is only a thunk to `rtl230.bpl!System.CallDynaInst`. It performs Delphi dynamic-method dispatch using the receiver's runtime class and the selector. It does not itself identify a method name.
- The same numeric selector `0xFFEC` is also used by `TfrmImageTools.FreeRotate` at `0x00508BCE` on a different receiver. This confirms that the selector is class-relative and cannot be mapped globally to one method name.
- The `EmwatMethods.bpl1` image contains the external-package imports for `TImageEnIO` constructor, `SetAttachedBitmap`, `SetDpi`, and `SaveToFileJpeg`, but no usable `TImageEnIO` VMT/dynamic-method table candidate. The imported implementation belongs to external `PKIECtrl23.bpl`, which is not present in the current `analysis-input` set.
- `TImageEnMIO.LoadFromFileAuto` is a distinct imported method (IAT `0x00630D74`) on a different class. Its thunk/reference is at `0x004B014E`; it is not evidence that the `TImageEnIO` receiver's `0xFFEC` dynamic method is `LoadFromFileAuto`.

Therefore the receiver class and dispatch mechanism are now established, but the exact method name remains unresolved until the matching `PKIECtrl23.bpl` dynamic-method metadata or equivalent runtime evidence is available. Do not substitute `TImageEnMIO.LoadFromFileAuto` for this call.

## Separate EmbedTextToImage resolution helper

`TWordViwer.EmbedTextToImage` at `0x004C436C` is a separate helper called by `GetCaptionItemFont`. Its traced calls are:

- `0x004AFE88` → `GEAR32PD.DLL!IG_load_file`
- `0x004AFF08` → `GEAR32PD.DLL!IG_image_resolution_get`
- `0x004AFF10` → `GEAR32PD.DLL!IG_image_resolution_set`
- `0x004AFEB8` → `GEAR32PD.DLL!IG_image_delete`

It converts image resolution values using the 80-bit constants 39.37 and 0.3937, then sets the native resolution mode to 3. This helper is about reading/updating image resolution and releasing the GEAR image handle; the actual caption text measurement and painting occur in ProcessWords.

## Separate letterImages TIFF pipeline

The `letterImages` work is in `EmwatDocPrintHandlerUnit`, through `CreateTiff.SeparteImages` and `PrintWordDoc` (including the helper at `0x004A0A68`). It is not the `signData` ImageEnIO/JPEG rasterizer. Keep the two paths separate in code, tests, and per-document temporary storage.

## Linux implementation consequences

- Use the actual enum values: Unknown=0, RTL=1, LTR=2.
- Preserve the 0x20-byte caption-item field ordering and distinguish it from the separate 8-byte parsed word/line structures consumed by ProcessWords.
- Implement measurement with the active font and actual target image DPI; do not approximate TextWidth/TextHeight with character counts.
- Reproduce alignment, vertical alignment, line-height accumulation, and per-word positioning before enabling final signature image replacement.
- Keep the dynamic-method selector `0xFFEC` unresolved until the correct class/import slot is traced.
- Keep exact Word Range / Writer anchor mapping and two-document isolation as separate acceptance checks.
- Production Writer graphic mutation remains fail-closed until raster output and anchor association are validated.

## Still open

1. Resolve the `SI=0xFFEC` dynamic-method selector from the concrete ImageEnIO class/import table.
2. Prove the caller-side `GetDocFieldIndex → AddImagesToDoc → GetCaptionItemFont` argument semantics; do not infer TDirection from a field ordinal.
3. Implement a deterministic native-equivalent rasterizer and compare output dimensions, DPI, baseline, line wrapping, and pixels against Windows captures.
4. Prove the resulting JPEG is inserted into the correct Word Range/Writer anchor for each signer without cross-document leakage.

No package, offline installer, merge, or release was created by this trace.


## 2026-12-29 fresh trace: exact letterImages producer boundary

A later independent ImageEnIO/helper crosswalk run (52462747971, artifact 18120891523) traced the separate EmwatDocPrintHandlerUnit producer through the actual caller and callee boundaries. This supersedes the earlier high-level note that merely named CreateTiff.SeparteImages and PrintWordDoc.

### CreateImageFile collection loop

TD32 identifies CreateImageFile at 0x004A0BA8 (range 0x004A0BA8–0x004A0E87). Its observed flow is:

1. It receives its object/input in EAX and preserves it as [EBP-4].
2. It creates a separate object through 0x0040414C, retained in [EBP-0x14].
3. It obtains a collection/list-like value from the input through 0x00401348 and obtains its count through helper 0x00401398.
4. It walks the collection by index. The collection's count is read through VMT slot +0x14; an indexed item is retrieved through slot +0x0C.
5. The selected item is copied/converted through string helpers at 0x00401358, 0x00455108, and 0x004735D0. A separate path/name value is prepared from the literal/reference at 0x004A0DE8 through 0x00454B9C.
6. At 0x004A0C96, it calls PrintWordDoc at 0x004A0A68 with EAX holding the selected item string and EDX holding the prepared second string/path value.
7. The Boolean result is tested at 0x004A0C9D. On the false branch, the routine calls VMT slot +0x3C on the separately created object with the prepared path value. It then continues the collection loop.

The exact semantic names of the collection class, its item type, the second string's filename meaning, and the VMT +0x3C method are not asserted by this call-boundary trace alone. The important proven fact is that CreateImageFile processes a collection of string-like entries and delegates each entry to PrintWordDoc; this is not the ProcessWords ImageEnIO/JPEG path.

### PrintWordDoc helper boundary

TD32 identifies PrintWordDoc at 0x004A0A68 (range 0x004A0A68–0x004A0BA7). It saves incoming EAX in EBX and EDX in ESI, copies the EAX string through 0x004012F8, constructs an object through 0x004041BC using ESI and the 0xFF00 constructor argument, then invokes that object's VMT slot +0x10 with the copied string and a value returned by 0x00401270. It returns a Boolean in AL. These are ABI-level facts; do not assign a concrete class/method name to the constructor or VMT slot without its class metadata.

### Scope consequence

- ProcessWords: TImageEnIO + TBitmap/TCanvas + TextWidth/TextHeight + SaveToFileJpeg, producing the caption/signText raster.
- CreateImageFile → PrintWordDoc: a separate collection-driven per-entry producer under EmwatDocPrintHandlerUnit, associated with the letterImages/TIFF side.
- A Linux implementation must preserve these as independent pipelines and must not route letterImages through the signData rasterizer merely because both ultimately produce image files.
- Per-letter temporary paths and cleanup must be scoped to the current letter invocation; do not share collection state or generated filenames between simultaneously opened documents.

The trace closes the missing CreateImageFile → PrintWordDoc callsite question. It does not yet identify the external class metadata needed to name the helper's VMT methods, nor does it establish pixel parity or the exact final Word insertion anchor.


## XML field VMT identity snapshot (run 52462747961)

The targeted XML-class VMT snapshot artifact 18120870462 records separate concrete class VMTs for the WordConfig and WordRequest object graphs. In particular:

| XML class | Context | VMT VA |
|---|---|---:|
| TXMLFieldType | WordConfig | 0x0047518C |
| TXMLFieldType | WordRequest | 0x006177FC |
| TXMLCaptionType | WordConfig | 0x004766AC |
| TXMLCaptionType | WordRequest | 0x006185C4 |
| TXMLCaptionsType | WordConfig | 0x00476310 |
| TXMLItemType | WordConfig | 0x00476AA4 |
| TXMLAttributeType | WordConfig | 0x004758B4 |

The snapshot exposes method-table/field-table pointers and the concrete class names, but it is a bounded VMT-head dump, not a semantic mapping of each accessor to its caller. The two TXMLFieldType instances are in different object graphs and must not be collapsed into one global class/slot assumption. The XML field contract workflow is still tracing IXMLFieldType/IXMLAttributeType property accessors and the WordConfig/WordRequest assignment path; the final Range bounds/AddPicture argument-preparation step is still running at the time of this note.

This narrows the class-identity side of the FieldId investigation but does not yet prove which XML field instance feeds the active Word field consumer, whether a given FieldId is populated in the loaded document, or how it reaches the signature-image insertion Range.


## FieldId XML getter/setter key discrepancy — newly isolated

The successful FieldId DOM crosswalk artifact from run 52464712927 (`18119704441`) exposes a potentially material XML contract inconsistency in both compiled object graphs. This is a static call-boundary finding, not yet proof of a runtime defect:

| Object graph | TD32 getter symbol | Attribute key passed by getter | TD32 setter symbol | Attribute key passed by setter |
|---|---|---|---|---|
| WordConfig / WordResponseXML | `TXMLAttributeType.Get_FieldId` at `0x00479200` | `type` (literal at `0x00479278`) | `TXMLAttributeType.Set_FieldId` at `0x00479284` | `fieldId` (literal at `0x0047932C`) |
| WordRequest / GScanPreview | `TXMLAttributeType.Get_FieldId` at `0x0061AFD0` | `type` (literal at `0x0061B048`) | `TXMLAttributeType.Set_FieldId` at `0x0061B054` | `fieldId` (literal at `0x0061B0FC`) |

For both getters, the receiver is passed with the `type` literal to the shared XML helper thunk at `0x0044B4C0`. For both setters, the incoming string is prepared against the `fieldId` literal, then the XML attribute node is written through its VMT slot `+0x50`. The same key mismatch is duplicated in the WordConfig and WordRequest implementations, so it is unlikely to be a one-off disassembly boundary error.

Do not silently normalize this as a Linux implementation detail. Before implementing the XML contract, establish whether the getter symbol is stale/misnamed, whether the schema intentionally aliases `FieldId` to `type`, or whether the native binary contains a getter/setter defect. The literal keys are unambiguous in the traced code; the semantic intent is not. A regression should separately cover reading a `fieldId` attribute, reading a `type` attribute, and round-tripping through the native getter/setter contract. This finding is adjacent to XML field selection but does not yet prove that it causes the missing signature image.


## WordXP dispatch wrappers and Word object boundaries — 2026-12-29 fresh trace

The successful WordXP document-dispatch workflow on PR head `5f86fcd6aa3fe9a09c389468bf06876f90e98ad1` (run `52465649707`, artifact `18121995919`) adds concrete wrapper-level evidence. It is static TD32/PE evidence and must not be mistaken for proof of the external Word COM implementation or a live insertion result.

### Fields collection wrapper

TD32 identifies `TWordDocument.Get_Fields` at `0x0042B55C` (procedure range `0x0042B55C–0x0042B5B9`). It:
- obtains the underlying document interface through the common `0x0042ABA0` wrapper;
- invokes the returned interface's VMT slot `+0x80`;
- manages the returned interface/variant through the Delphi cleanup helpers.

This establishes the native wrapper boundary for the Fields collection property. The slot target is an interface dispatch and should be named only after matching the exact interface vtable metadata.

### InlineShapes wrapper

TD32 identifies `TWordDocument.Get_InlineShapes` at `0x0042CA50` (range `0x0042CA50–0x0042CAE3`). It obtains the underlying document interface, then passes a local variant plus an embedded constant at `0x0042CACC` to helper `0x00403488` after preparing the argument record. This is a distinct late-bound/helper-mediated property path; it is not evidence that the Fields collection slot and InlineShapes use the same dispatch contract. The embedded constant's exact string/dispatch semantics are not assigned here without decoding the constant and helper implementation.

### Range overload wrappers

Two overloads are identified:
- `TWordDocument.Range(OleVariant)` at `0x00431454` (`0x00431454–0x004314CF`);
- `TWordDocument.Range(OleVariant, OleVariant)` at `0x004314D0` (`0x004314D0–0x0043154F`).

Both acquire the underlying document interface and dispatch through interface VMT slot `+0x2C8`; the overloads differ in how they prepare/push their one- versus two-argument Variant values. The wrapper trace does not identify the concrete Word Range returned, the semantic meaning of either Variant argument, or a callsite that uses these overloads for the signature image.

### Selection wrapper

`TWordApplication.Get_Selection` at `0x0043EBCC` obtains the underlying application interface and dispatches through slot `+0x38`. This is a separate application-level Selection property, not a substitute for proving the document Range used by `FillImageField`.

### Evidence boundary and next crosswalk

The current artifact also identifies `TWordDocument.Get_Application` and `Get_ActiveWindow` as separate wrapper methods. These wrapper facts give us the exact native bridge points to map against `TWordViwer.FillImageField`, but they do not yet close the signature-image insertion contract. In particular:
- this artifact independently confirms the `TWordDocument.Range` wrapper's `+0x2C8` interface dispatch; the previously documented Office 10 typelib and native AddPicture callsite crosswalk remain the evidence for the actual `Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select` insertion sequence. Do not treat this wrapper-only artifact as a replacement for that caller-side proof;
- do not infer the meaning of the `+0x2EC` call seen in the FillImageField region from the same numeric slot in a different interface;
- resolve the WordXP COM helper interfaces and the `FillImageField` argument/hidden-frame layout before implementing a Linux Range/InlineShape mapping.

The WordXP COM helper workflow (run `52465649650`, artifact `18120349479`) has since completed successfully and its resolved Variant helper boundaries are recorded below. The native XML/InlineShapes/Range trace (run `52465649687`) remains in progress as of the 2026-12-29 checkpoint; its conclusions are intentionally not inferred before the artifact is available and reviewed.


### WordXP variant-helper resolution — exact late-bound boundary

The successful WordXP COM helper crosswalk (run `52465649650`, artifact `18120349479`) resolves the previously opaque helper thunks used by the document wrappers through the authoritative Delphi BPL package import table:

| Helper thunk | Resolved RTL target | Meaning at the wrapper boundary |
|---|---|---|
| `0x00403488` | `rtl230.bpl!System.Variants.DispInvoke` (IAT `0x0062F3E4`) | Late-bound dispatch using a `TCallDesc` and Variant arguments |
| `0x00403510` | `rtl230.bpl!System.Variants.VarFromDisp` (IAT `0x0062F3A0`) | Convert an IDispatch interface to a Variant |
| `0x00403528` | `rtl230.bpl!System.Variants.OleVarFromVar` (IAT `0x0062F394`) | Convert/copy a Variant to OleVariant |
| `0x00403480` | `rtl230.bpl!System.Variants.VarClr` (IAT `0x0062F3E8`) | Clear a Variant |

This resolves an important distinction in `TWordDocument.Get_InlineShapes` at `0x0042CA50`: after obtaining the document IDispatch and converting it to a Variant, the wrapper calls `DispInvoke` with a call descriptor at `0x0042CACC` and the prepared argument data. The descriptor's exact member identity/flags are not decoded by this artifact, so this note does not invent a DISPID or claim the descriptor's full semantics.

By contrast, `TWordDocument.Get_Fields` at `0x0042B55C` invokes the underlying interface VMT slot `+0x80` directly. Thus Fields and InlineShapes are distinct native dispatch mechanisms even though both are Word document properties. The Range overload wrappers at `0x00431454` and `0x004314D0` use the document interface slot `+0x2C8`; the existing Office 10 typelib/callsite crosswalk above remains the authority for mapping that slot to the actual Range/InlineShapes/AddPicture sequence.

The import table also distinguishes the true Delphi BPL package IAT from the PE import directory. Only the package descriptor's FirstThunk mapping is used for these resolutions. This closes the helper-thunk identity question for these four Variant operations, but not the exact call-descriptor payload or the caller-side meaning of the separate `+0x2EC` call observed in `FillImageField`.

### Explicit FieldId contract rerun

The latest explicit FieldId workflow (run `52465649854`, artifact `18121731834`) completed successfully and reproduced the same getter/setter asymmetry in both compiled XML object graphs:
- WordConfig/WordResponseXML: `Get_FieldId` at `0x00479200` passes the `type` literal to helper `0x0044B4C0`; `Set_FieldId` at `0x00479284` writes using the `fieldId` literal through XML node VMT slot `+0x50`.
- WordRequest/GScanPreview: `Get_FieldId` at `0x0061AFD0` passes `type`; `Set_FieldId` at `0x0061B054` writes `fieldId` through the same setter-side node slot.

This is a repeated static mismatch, not a runtime proof that the wrong XML attribute is read in a real letter. Keep it as an unresolved native contract issue; do not make Linux read both keys opportunistically or use `type` as a fallback for `fieldId` without fixture evidence.


## StrToAlign call contract — separate from TDirection (2026-12-29)

The exact-head StrToAlign/Range-bound trace (run `52465649713`, artifact `18122115888`) resolves the only direct callsite of `StrToAlign` at `0x004C2156`, inside `TWordViwer.GetCaptionItemFont`:

- Immediately before the call, the caller pushes the address of local output storage `[EBP-0x14]`, sets `EAX=Self`, sets `EDX=zero-extended byte [EBP-0x2A]`, and sets `ECX=EBX`.
- In the same GetCaptionItemFont body, `[EBP-0x2A]` is populated from `BL` at `0x004C201A` when the nested caption lookup finds a match. Separately, `EBX` is reset to zero at `0x004C2090`, used as the index for the subsequent caption collection item lookup (VMT slot `+0x0C`), and advanced by the collection loop.
- The GetCaptionItemFont entry's incoming `ECX` is saved separately at `[EBP-0x1C]`; that saved value is later passed as an argument to the caption object's VMT slot `+0x38` at `0x004C1A70` and `0x004C2316`.

Therefore the two integer registers passed to `StrToAlign` at `0x004C2156` are internal caption-lookup/collection indices, not a direct forwarding of GetCaptionItemFont's saved `TDirection` argument. This closes the earlier ambiguity that conflated the StrToAlign caller's ECX with the TDirection argument. The exact semantic names and expected bounds of the two indices, the VMT `+0x38` property's meaning, and the conversion/output semantics of the returned dynamic array still require their own metadata/caller crosswalk.

The trace also confirms that `StrToAlign` is a substantial procedure (`0x004C2EFC–0x004C436B`, 5,232 bytes), not a one-token string-to-enum helper. It accesses the WordConfig XML object graph through multiple interface slots and builds/uses dynamic arrays. Do not replace it with a simplistic Align-token parser; the small `0x004C2DE0` token-to-ordinal helper is a different routine.

The TD32 signature for GetCaptionItemFont includes `TCaptionItem`, `TDirection`, and a floating-point parameter, but the complete stack/hidden-argument ABI and semantic identity of the caller's supplied values still need to be reconciled before using this signature to assign direction semantics. In particular, this trace does not justify converting the Word Fields collection index into RTL/LTR.


## GEAR32PD resolution helper — call-level correction (2026-12-29)

The exact-head StrToAlign/Range-bound artifact `18122115888` also contains the full TD32 body for `TWordViwer.EmbedTextToImage` at `0x004C436C–0x004C4653`. Its GEAR32PD imports are now independently resolved from the package/import thunks:

| Callsite | Thunk | Resolved external operation |
|---|---:|---|
| `0x004C43C7` | `0x004AFE88` | `GEAR32PD.DLL!IG_load_file` |
| `0x004C43EE` | `0x004AFF08` | `GEAR32PD.DLL!IG_image_resolution_get` |
| `0x004C44D7` | `0x004AFF10` | `GEAR32PD.DLL!IG_image_resolution_set` |
| `0x004C44E0` | `0x004AFEB8` | `GEAR32PD.DLL!IG_image_delete` |

Observed call flow:

1. The routine converts the supplied image path to the native string representation and calls `IG_load_file`; the returned handle is retained in ESI. A nonzero load result bypasses the resolution-get/set work and proceeds to cleanup.
2. On the successful-load path, it calls `IG_image_resolution_get` with the loaded handle and five output addresses. The **fifth** output (the `nUnits` pointer) is treated as the resolution-unit selector; the first four outputs are the X/Y resolution numerators and denominators.
3. Selector value 2 divides each of those four scalar values by the 80-bit constant at `0x004C4590`; selector value 4 divides them by the 80-bit constant at `0x004C459C`. The conversion helper is `0x00401058`. The exact semantic names/units of the four output scalars are not assigned by this trace alone.
4. The routine writes resolution mode value 3 and calls `IG_image_resolution_set` with the image handle and the transformed values.
5. It calls `IG_image_delete` on the loaded handle on the common cleanup path.

This confirms that `EmbedTextToImage` is a GEAR image-handle/resolution normalization helper. It does **not** paint caption text, create the final JPEG, or establish that the image is inserted into a Word/Writer anchor. Text measurement and drawing remain in the separate `ProcessWords` TBitmap/TCanvas path. Do not model these GEAR calls as ImageEnIO methods, and do not conflate this helper with the `letterImages` TIFF producer.

At the time of the initial trace, the four scalar output meanings and rounding helper were unresolved. The subsequent ABI and import-crosswalk sections below resolve the four output positions and identify `0x00401058` as Delphi `System.Round`. Runtime behavior of the GEAR32PD implementation, pixel-equivalence, and final-anchor placement remain unverified.


### GetCaptionItemFont caller linkage

The direct-caller artifact `18122115888` contains exactly one immediate call to `EmbedTextToImage`, from `GetCaptionItemFont` at `0x004C2186`. At that call the caller sets `EAX=Self`, `EDX=[EBP-0xFC]` (the resolved image-path string), and `ECX=&[EBP-0x28]` (an output integer). Immediately afterward it tests `[EBP-0x28]` and uses that output in subsequent comparisons against another local scalar. Inside `EmbedTextToImage`, `EDI=ECX`, and the normalized `xResNumerator` output (`[EBP-0x08]`, the first of the four rational resolution components) is written through `[EDI]` at `0x004C44B6`. The unit selector is a separate fifth API output at `[EBP-0x18]`. The caller consumes the normalized X numerator; its higher-level semantic role remains open. The caller's later comparisons must not be reinterpreted as pixel dimensions or DPI without resolving the remaining local-value producers and the GEAR API contract.


### GEAR resolution ABI reconciled against the official ImageGear API (2026-12-29)

The official ImageGear Professional v18.2 Linux declarations for `IG_image_resolution_get` and `IG_image_resolution_set` were checked against the exact stack setup in `EmbedTextToImage` (TD32 artifact `18122115888`, procedure `0x004C436C–0x004C4653`).

The documented getter signature is:

```c
IG_image_resolution_get(
    hIGear,
    &xResNumerator,
    &xResDenominator,
    &yResNumerator,
    &yResDenominator,
    &nUnits
);
```

At the native callsite `0x004C43D6–0x004C43EE`, the pushes are in reverse argument order. Therefore the local-output mapping is:

| Native local | API output |
|---|---|
| `[EBP-0x08]` | `xResNumerator` |
| `[EBP-0x0C]` | `xResDenominator` |
| `[EBP-0x10]` | `yResNumerator` |
| `[EBP-0x14]` | `yResDenominator` |
| `[EBP-0x18]` | `nUnits` |

This corrects the earlier ambiguous wording: the branch at `0x004C43F5` tests the **fifth API output, nUnits**, not the first resolution scalar. The four values converted at `0x004C4407–0x004C449E` are the four rational numerator/denominator components.

After conversion, the native code writes the `nUnits` local to value `3` at `0x004C44B8`, then calls `IG_image_resolution_set` with the same argument order (handle, X numerator, X denominator, Y numerator, Y denominator, units). The output pointer supplied by `GetCaptionItemFont` through ECX is populated at `0x004C44B6` from the normalized `xResNumerator` local `[EBP-0x08]`; it is not the unit selector.

The official v18.2 enum documentation lists the unit members in this order: `NO_ABS`, `METERS`, `INCHES`, `CENTIMETERS`, `10_INCHES`, `10_CENTIMETERS`, `LAST`. The native branch compares numeric selectors 2 and 4, applies the corresponding constants 39.37 and 0.3937 to all four rational components, and writes numeric unit value 3. The constants are now decoded directly from the checked-in PE image `analysis-input/EmwatMethods.bpl1` (SHA-1 `9b1943c6f9bef982e93bb635f7db6ef732e56d36`): VA `0x004C4590` / raw offset `0x000C3990` contains x87 80-bit bytes `e1 7a 14 ae 47 e1 7a 9d 04 40` = **39.37**; VA `0x004C459C` / raw offset `0x000C399C` contains `ce 88 d2 de e0 0b 93 c9 fd 3f` = **0.3937**. This removes the earlier uncertainty about the floating constants themselves; the enum numeric assignments and higher-level unit interpretation remain separately qualified. This is consistent with conversion of inch-based units to centimeters under the enum's zero-based declaration order. The documentation page itself does not print explicit numeric assignments, so the enum-number interpretation remains a corroborated inference rather than a directly printed numeric declaration.

ImageGear documents resolution as rational X/Y values plus a unit; changing them does not resize pixels. This confirms that the Linux equivalent must preserve the four rational components and unit semantics, and must not implement this helper as a raster resize. The caption font scaling path is also bounded by the native instructions in `GetCaptionItems`: `FILD dword ptr [EBP-0x3C]` loads the integer font size, `FMUL dword ptr [EBP+8]` multiplies by a **32-bit IEEE-754 Single** scale, and the result is passed to the same `0x00401058` Round thunk. This means Linux must quantize the scale to binary32 before multiplication; applying Python's binary64 `float` directly can change half-boundary outcomes (for example, font size 5 with scale 0.1 or 0.7). The Linux resolver now mirrors the binary32 input and exact integer-times-binary32 product before ties-to-even rounding, with focused regression tests.

The integer conversion helper `0x00401058` is now identified: its first instruction is `FF 25 2C EE 62 00` (`jmp dword ptr [0x0062EE2C]`), and the independent import crosswalk in artifact `18120349479` maps IAT slot `0x0062EE2C` to `rtl230.bpl!@System@@ROUND$qqrv`. Therefore the native conversion uses Delphi `System.Round` semantics (nearest integer, ties to even), not truncation. The Linux resolver now explicitly quantizes the incoming scale to IEEE-754 binary32, forms the integer-times-binary32 product as an exact rational, and applies ties-to-even rounding with integer arithmetic. This avoids an intermediate binary64 multiplication changing half-boundary outcomes. The semantic purpose of the caller's returned X numerator remains open.

Official references:
- [IG_image_resolution_get — ImageGear v18.2 Linux](https://help.accusoft.com/ImageGear/v18.2/Linux/IGDLL-19-438.html)
- [IG_image_resolution_set — ImageGear v18.2 Linux](https://help.accusoft.com/ImageGear/v18.2/Linux/IGDLL-19-439.html)
- [enumIGResolutionUnits — ImageGear v18.2 Linux](https://help.accusoft.com/ImageGear/v18.2/Linux/IGDLL-19-832.html)


## Follow-up: GetCaptionItems selector is wrap-record metadata (2026-12-29)

The later exact-head producer trace (run `52470527233`, artifact `18123617748`) traces `WrapText` at `0x004C468C–0x004C49EB`, called directly by `ResizeBitmapCanvas` at `0x004C4A34`. It writes byte values `1` and `2` into the first byte of eight-byte-stride fragment entries. `ProcessWords` reads that byte at `0x004C54A6` and passes it to `GetCaptionItems` at `0x004C54B9`; the latter compares it with `2` at `0x004C2B85`.

Therefore the `GetCaptionItems` branch selector is not established as the raw `TDirection` enum ordinal. The earlier apparent mismatch between `cmp selector, 2` and RTTI `dRTL=1` is not a proven enum conflict; the selector is supplied by the wrap-record producer. Its exact meaning and the conversion from the caller's `TDirection` into this fragment metadata remain open. The RTTI mapping itself remains `Unknown=0, RTL=1, LTR=2`; no production resolver change is justified by this trace.


## Exact-head ImageEnIO/VCL crosswalk follow-up (2026-12-29)

The exact PR-head ImageEnIO crosswalk run `52482196614` completed successfully and produced artifact `18129260662`. It confirms the following imported VCL boundaries used by `ProcessWords`:

| VA thunk | Resolved imported method |
|---|---|
| `0x00404574` | `TCanvas.SetFont(TFont)` |
| `0x00404564` | `TCustomCanvas.TextWidth(UnicodeString)` |
| `0x0040455C` | `TCustomCanvas.TextHeight(UnicodeString)` |
| `0x00404654` | `TBitmap.GetCanvas()` |
| `0x00404614` | `TBitmap.Create()` |
| `0x004B031C` | `TImageEnIO.SetAttachedBitmap(TBitmap)` |

This makes the font assignment and text-measurement APIs explicit at the import boundary. It does **not** resolve the dynamic method selected by `SI=0xFFEC`: the receiver is still the `TImageEnIO` instance and the dispatch still goes through `System.CallDynaInst`. The external `PKIECtrl23.bpl` class metadata required to resolve the selector is not present in this artifact.

The same run attempted VMT recovery for `TStringList`, `TStrings`, `TBitmap`, `TCanvas`, and `TFont`. It found no usable concrete VMT candidate for these framework/package classes in the supplied `EmwatMethods.bpl1` image. Therefore the imported methods above are established by IAT crosswalk, while the canvas drawing call at `0x004C559F` through the canvas object's VMT slot `+0x90` remains unnamed. Do not assign `TextOut` (or another method) to that slot until the matching VCL VMT/type-library metadata is available.

The separate Range-bound trace run `52482196729` also completed successfully (artifact `18128956418`). It exposes two Delphi wrappers around the Word document interface's `+0x2C8` dispatch: a no-argument Range wrapper at `0x00431400`, a one-argument wrapper at `0x00431454`, and a two-argument wrapper at `0x004314D0`. The latter marshals two Variant arguments and an output interface before dispatch. This confirms distinct overload call boundaries, but the wrapper alone does not establish which pushed Variant is semantically Word `Start` versus `End`; the call-site ABI and Office typelib argument ordering must still be reconciled before changing anchor mapping.

The focused signature-image contract tests and LibreOffice UNO roundtrip both passed on exact head `3e816112285e8a2d89685c768c17c650a26e42e4` (runs `52482196635` and `52482196728`). These are contract/integration checks, not proof of visual signature parity or correct signer anchor association.


## 2026-12-29 audit: rational-resolution model is not yet a complete GEAR32PD mirror

The Python helper `normalize_gear32pd_resolution(x_resolution, y_resolution, unit_code)` and its current regression `test_gear32pd_resolution_units_normalize_to_dpi` accept only two scalar values and a unit code. The native `IG_image_resolution_get/set` ABI carries four rational components (X numerator/denominator and Y numerator/denominator) plus the unit code. Therefore the current helper/test cases validate the observed conversion constants on denominator-implicit examples only; they do not validate non-unit denominators, numerator/denominator normalization, or the numeric meaning of every unit enum. The function name and test name should be read as provisional shorthand, not proof of a complete rational-resolution implementation. Keep this helper out of production rasterization until the denominator flow, enum values, and native `System.Round` behavior for all four components are independently resolved. No raster resizing should be introduced: the native API changes resolution metadata, not pixel dimensions.


## 2026-12-29 external enum cross-check: native unit ordinals remain unresolved

A cross-check against the official ImageGear v18.2 documentation exposes a material ambiguity that prevents treating the unit-code interpretation as closed:

- The v18.2 Linux `enumIGResolutionUnits` page lists the members in this order: `NO_ABS`, `METERS`, `INCHES`, `CENTIMETERS`, `10_INCHES`, `10_CENTIMETERS`, `LAST` ([official Linux enum reference](https://help.accusoft.com/ImageGear/v18.2/Linux/IGDLL-19-832.html)).
- The v18.2 Windows ActiveX enum page independently lists the same named members ([official enum reference](https://help.accusoft.com/ImageGear/v18.2/Windows/ActiveX/IGAX-17-491.html)). The later ImageGear .NET v25.2 reference explicitly assigns numeric values `NO_ABS=0`, `METERS=1`, `INCHES=2`, `CENTIMETERS=3`, `TEN_INCHES=4`, and `TEN_CENTIMETERS=5` ([official numeric enum table](https://help.accusoft.com/ImageGear-PDF/v25.2/Windows/HTML/ImageGear.Core~ImageGear.Core.ImGearResolutionUnits.html)).
- The traced EmwatMethods binary instead branches on raw `nUnits` values 2 and 4, applies the 39.37 and 0.3937 conversion constants respectively to the four rational components, and writes raw value 3. If the published zero-based enum values are used unchanged, those raw values mean INCHES, TEN_INCHES, and CENTIMETERS; that interpretation does not line up with the current claim that this is a meters/centimeters-to-inches normalization path.

This is not enough evidence to change the Python helper or to assert that the binary's enum is one-based. Possible explanations still include a different enum contract/version at the EmwatMethods-to-GEAR32PD boundary, a caller-side unit translation, or an error in the earlier interpretation of the native arithmetic/branch operands. The exact runtime header/library version and the native register/stack values at `IG_image_resolution_get` and `_set` remain needed. Until then, retain raw selector values in diagnostics, label the helper provisional, and do not claim a fully resolved DPI/unit mapping. The existing test's decimal `118.11` input for unit 4 is also not a faithful representation of the documented integer numerator/denominator ABI; replace it only after the numeric contract is closed.


## Exact-head XML class VMT snapshot — receiver attribution remains open (2026-12-29)

The in-progress XML field-contract workflow `52529657863` emitted artifact `18149055331` (`emwat-xml-vmt-heads`). Its `WordConfigRequestXML` snapshots identify a concrete `TXMLCaptionType` VMT at VA `0x004766AC`: slot `+0x3C` is the TD32 method `TXMLCaptionType.Get_Item(Integer)` at `0x0047A52C`, while slot `+0x38` contains generic thunk `0x00401150`. The sibling `TXMLCaptionsType` VMT at `0x00476310` has `+0x3C = TXMLCaptionsType.Get_Encryption` and also `+0x38 = 0x00401150`.

This snapshot is useful as a concrete XML-class crosswalk, but it does **not** identify the receiver saved in `GetCaptionItemFont` local `[EBP-0x18]` or prove that this receiver is either XML class. Do not transfer the `TXMLCaptionType` slot mapping to the separate `TWordViwer` VMT candidate or to the local JPEG-path `TStringList`. The prior `TWordViwer` candidate's `+0x38` value `0x0F7C0000` remains outside the analyzed PE image and unresolved. Receiver identity must be established by the actual object-construction/assignment path before naming the virtual call at `0x004C2316`.

The same artifact is a workflow output while run `52529657863` is still in progress; it is not a completed full XML field-contract trace. No runtime behavior is inferred from this VMT snapshot.



## Exact-head ProcessWords canvas and measurement crosswalk (2026-12-29)

The completed ImageEnIO/VCL helper workflow on PR head `a8f6c414a5a619e1cec50b6b83a6f91a1557d2fd` (run `52530494702`, artifact `18149326568`) and the completed StrToAlign/Range-bound workflow (run `52530494600`, artifact `18147349370`) add the following bounded evidence:

- `ProcessWords` constructs a VCL `TBitmap` through the imported `vcl230.bpl!TBitmap.Create` thunk at `0x004C4ED4`, stores the returned object in local `[EBP-0x28]`, and later obtains its Canvas through the `TBitmap.GetCanvas` thunk at `0x004C50D6` and subsequent sites.
- The bitmap Canvas brush is configured through `TBrush.SetStyle` at `0x004C50E0`; the call is preceded by `GetCanvas` and a brush-property fetch at displacement `+0x48`. The brush-style argument is `1`. This is a concrete native drawing-state setup, not an inferred Writer property.
- For each caption fragment, `ProcessWords` calls `TCanvas.SetFont(TFont)` at `0x004C54C8`, using the font object returned by `GetCaptionItems` at `0x004C54B9`. It then measures the fragment with `TCustomCanvas.TextWidth(UnicodeString)` at `0x004C54EE`, `0x004C5510`, `0x004C5531`, and `0x004C55B0`; vertical metrics use `TCustomCanvas.TextHeight(UnicodeString)` at `0x004C5569`.
- The final per-fragment draw call at `0x004C559F` is an indirect Canvas VMT dispatch at slot `+0x90`, with the computed X/Y coordinates and a UnicodeString argument. Its call shape is consistent with a text-output operation, but the VCL Canvas VMT itself was not recovered from the archived package. Therefore do not name this slot as `TextOut` yet.
- After drawing, `ProcessWords` obtains the JPEG destination string from its saved input `[EBP-0x1C]` and invokes `TImageEnIO.SaveToFileJpeg` at `0x004C5684`. This preserves the established path identity: the per-fragment source list entry is the raster output filename subsequently enumerated by the Word-side AddPicture consumer.
- The new VMT sweep still finds no verified VMT candidate for `TCanvas`, `TBitmap`, `TFont`, `TStringList`, or `TStrings` through their RTTI class-name pointers. Imported method thunks identify the direct VCL helper calls above, but they do not recover the missing Canvas slot target or the local list's virtual `+0x3C` call.

This advances the native rasterizer contract: the relevant stages are now concretely identified as bitmap creation, Canvas/Brush setup, per-fragment font assignment, width/height measurement, an unresolved Canvas drawing dispatch, and JPEG encoding. It does **not** establish that the generated JPEG is the correct signer image, resolve the one-to-one fragment-to-graphic association, or prove the effective Word/Writer anchor. The separate TIFF `letterImages` pipeline remains excluded from this signData JPEG chain. No production renderer or Writer mutation was enabled.



## Exact-head wrap/measure/resize stage — run 52534221749 (2026-12-29)

The successful exact-head ImageEnIO artifact `18149648868` adds a more precise pre-draw stage boundary:

1. `ProcessWords` calls `ResizeBitmapCanvas` at `0x004C5259` (target `0x004C49EC`) after building its current line/fragment metrics.
2. `ResizeBitmapCanvas` copies the 32-byte `TCaptionItem`, initializes/clears the `TWrapRecord`, calls `WrapText` at `0x004C4A34`, and iterates its word/line/part arrays.
3. For each part it selects the prepared font via `TCanvas.SetFont` at `0x004C4AF7`, measures width via `TCustomCanvas.TextWidth` at `0x004C4B10`, measures height via `TCustomCanvas.TextHeight` at `0x004C4B2C`, and accumulates the measured widths/heights into line and total geometry. It checks accumulated line width against the available width and raises the native exception path on overflow.
4. `ProcessWords` then calls the helper at `0x004C533D` (target `0x004C4D64`) with the bitmap receiver, target width, and font/height metric. The helper configures the bitmap Canvas brush (style and color) and invokes the bitmap VMT slot `+0x6C`. The target of that slot is not recovered; do not rename it as SetSize or any other method without the owning VCL VMT.
5. The later per-part draw remains the separate Canvas VMT slot `+0x90` at `0x004C559F`; its exact method name is still unresolved.

The exact-head VMT sweep again found no verified class VMT for `TCanvas`, `TBitmap`, or `TFont`. It therefore does not identify either `+0x6C` or `+0x90`. The `WrapText` helper's structural use of the 12-byte word/line records is confirmed, but the Delphi UnicodeString delimiter/classification constants at `0x004C49AC` and `0x004C49CC` are not decoded by the current string-constant extractor; punctuation and token semantics remain open.

This closes a useful sequencing gap: wrapping and font-metric measurement precede bitmap adjustment and the final text-draw dispatch. It does not prove pixel parity, exact bitmap dimension setter semantics, or Writer anchor association. No production renderer or Writer mutation was enabled.


## 2026-12-29 exact-head WrapText character-mask decoding

The completed StrToAlign/Range trace on source head `7f62fba1d2dd1d80c23f7f0c5102d8557be7b4df` (run `52538125635`, artifact `18150189813`) includes the raw 32-byte tables at the two `WrapText` classifier callsites. Decoding each byte as a 256-bit ordinal membership mask (least-significant bit first) gives:

- Mask A at `0x004C49AC`: exactly ASCII `A–Z` and `a–z`.
- Mask B at `0x004C49CC`: ASCII space, `0–9`, `A–Z`, and `a–z`.

At `0x004C4803` and `0x004C48A9`, `WrapText` loads a UTF-16 code unit from the current UnicodeString and passes it in EAX together with the respective mask address in EDX to helper thunk `0x00403220`. That thunk resolves to `0x00234C0A`, outside the file-backed PE images available in this trace. The tables' membership contents are therefore exact, but the helper's full ordinal/range behavior is not independently disassembled.

This supersedes the earlier statement in this document that the two constants were undecoded. It narrows the tokenizer's classification inputs to ASCII Latin-letter and ASCII alphanumeric/space sets. It does **not** establish Unicode normalization, Persian/Arabic letter classes, punctuation policy beyond non-membership in these masks, bidi shaping, or the semantic meaning of the `TStrPart.dir` byte. Non-ASCII behavior remains dependent on the unresolved helper contract.

No production rasterizer or Writer mutation was changed.


## Exact-head GEAR image-resolution preflight and StrToAlign enum dispatch — 2026-12-29

The completed exact-head ImageEnIO helper crosswalk (run 52569193259, artifact 18165557657) and StrToAlign/Range trace (run 52569193026, artifact 18166306071) establish a separate source-image metadata stage that was not previously bounded:

- TWordViwer.EmbedTextToImage (0x004C436C–0x004C4653) receives a UnicodeString path and a dynamic array of TCaptionItem records. It converts the path to a narrow/native string form and calls GEAR32PD IG_load_file at 0x004C43C7. On a zero return, it calls IG_image_resolution_get at 0x004C43EE with the loaded image handle and four output-component pointers plus a unit selector.
- The returned resolution unit selector is branched on raw values 2 and 4. In each branch, all four rational components are individually divided by one of two embedded extended-precision constants and rounded through the native conversion helper. The routine then writes the first normalized component through its output pointer, sets the unit selector to raw value 3, calls IG_image_resolution_set at 0x004C44D7 with the four normalized components and selector 3, and deletes the loaded image handle through IG_image_delete at 0x004C44E0.
- This routine is therefore proven to perform a GEAR image-load / resolution-read / rational-normalization / resolution-write / delete sequence. Despite its symbol name, this bounded body does not show caption drawing or saving a modified image. The semantic names of raw GEAR unit values 2, 3, and 4 and the exact physical meaning of the two constants remain unresolved; do not map them to inches/cm/meters without confirming the linked GEAR32PD enum/version and ABI.
- GetImageResolution (0x004C2DE0–0x004C2EFB), called six times by StrToAlign, compares a supplied UnicodeString against six literal keys using the imported System.SysUtils.CompareText helper (0x00403248 → CompareText). It returns codes 1 through 6 for the six respective keys and 0 if none match. The current artifact does not decode those six string values, so the numeric dispatch is exact but its labels remain opaque.
- GetCaptionItemFont calls StrToAlign at 0x004C2156, calls EmbedTextToImage at 0x004C2186, and separately calls ProcessWords at 0x004C2259. The source-image GEAR metadata path and the caption-fragment JPEG raster path must therefore be treated as separate stages within the wider GetCaptionItemFont operation; the GEAR preflight is not itself proof of the JPEG output or the Writer insertion target.
- The same helper artifact confirms the earlier ImageEnIO import crosswalk: 0x004B014C resolves to PKIECtrl23.bpl TImageEnMIO.LoadFromFileAuto, while 0x004B030C resolves to TImageEnIO.SaveToFileJpeg. These imported method names identify the image I/O boundaries but do not resolve the missing Canvas VMT slots or the list +0x3C call.

Implementation consequence: a Linux parity rasterizer must model the native source-image resolution rational tuple and the caption rasterization as distinct concerns. The current scalar resolution helper is not a complete mirror of the four-component GEAR ABI, and no production code should consume it as such. This evidence does not establish image pixels, caption-to-JPEG identity, signer identity, or Writer anchor placement. No production renderer or Writer mutation was enabled.


## Exact-head VCL230 Canvas draw primitive: ExtTextOutW confirmed (2026-12-29)

The completed ImageEnIO/VCL crosswalk on exact source head `4313b87ef5362119ba48cce9c196f50f33c4a4e7` (run `52606103267`, artifact `18179439707`) resolves the previously unnamed Canvas slot `+0x90` draw operation:

- `ProcessWords` calls Canvas VMT slot `+0x90` at `0x004C559F`.
- The VCL230 target `0x509705D4` is the implementation reached by that slot.
- The implementation converts the Delphi UnicodeString argument to a wide-character pointer through `0x50961300`, whose thunk resolves to `rtl230.bpl!@System@@UStrToPWChar`.
- It then calls `0x50963278`; that thunk directly jumps through IAT `0x50BED200` to `gdi32.dll!ExtTextOutW`.
- The same method calls helper `0x5096FA04` around the draw, which in turn invokes Canvas VMT slot `+0x8C`. The precise semantic name of this measurement/helper slot remains unassigned.

This is direct call-target evidence, not merely an import-table inference. It supersedes the earlier statements in this document that Canvas slot `+0x90` remained unnamed or was only consistent with a text-output operation. The native reference rasterizer therefore uses a Unicode GDI `ExtTextOutW` draw primitive after VCL-side font selection and text measurement.

Boundaries remain important:

- This confirms the Windows API draw primitive and UnicodeString conversion; it does not prove pixel parity, exact HDC/options semantics, font fallback, Persian/Arabic shaping, bidi behavior, or clipping equivalence in the Linux renderer.
- The two ASCII-only WrapText classifier masks and the unresolved external classifier helper remain independent constraints; do not infer Unicode-aware wrapping or shaping from the use of `ExtTextOutW`.
- The separate `letterImages` TIFF pipeline remains distinct from this `signData` → `ProcessWords` → JPEG path.
- No production renderer, Writer graphic mutation, or package behavior was changed by this trace.

Detailed instruction/call-frame evidence is in [VCL230-TCANVAS-TEXTOUT-EXTTEXTOUTW-CALLFRAME-CONFIRMATION-2026-12-29.md](VCL230-TCANVAS-TEXTOUT-EXTTEXTOUTW-CALLFRAME-CONFIRMATION-2026-12-29.md).



## Exact-head line-height accumulator and VCL graphics VMT recovery (2026-12-29)

The completed StrToAlign/Range-bound trace on exact source head `8ac1d1269921d8179a700afc17aae83408f0305f` (run `52613567332`, artifact `18184332631`) resolves the helper previously left unnamed at `0x004035D0`:

- The thunk at `0x004035D0` jumps through IAT `0x0062F434` to `rtl230.bpl!System.Math.Max(Integer,Integer)`.
- In `ResizeBitmapCanvas`, after `TCustomCanvas.TextHeight` returns in EAX, the caller moves that value to EDX, loads the current `TWrapRecord.LineHeight` from `[EBX]` into EAX, calls `0x004035D0`, and stores the result back to `[EBX]`.
- Therefore `LineHeight` is the maximum of the existing line height and the current fragment's measured TextHeight. It is not a sum of fragment heights. Any earlier wording that implied additive line-height accumulation is corrected by this exact helper crosswalk.

The same-head ImageEnIO artifact (run `52613567259`, artifact `18182334217`) extracts the original VCL230 graphics VMT candidates and their slot bodies:

- The `TCanvas` candidate at `0x50969D60` has a matching self-pointer, instance size `0x5C`, and parent header identifying `TCustomCanvas`. Its slot `+0x90` points to `0x509705D4`, the already traced implementation that converts a UnicodeString using `UStrToPWChar` and calls `gdi32!ExtTextOutW`.
- The `TBitmap` candidate at `0x5096C698` has a matching self-pointer, instance size `0x44`, and parent header identifying `TGraphic`. Its slot `+0x6C` points to `0x50978410`. That method compares the requested width/height with the bitmap's current dimensions, copies a 21-dword internal state block when they differ, calls internal helper `0x50976320`, and then invokes virtual slot `+0x10`. This is a dimension/state-change path, but the semantic method name and the exact internal helper contract are not assigned without further call-frame evidence.
- The VMT scanner labels these entries as candidates rather than fully symbol-verified VMTs: their self-pointer and parent-header structure are strong corroboration, but no TD32 symbols are available in VCL230. Do not silently promote the bitmap slot to a named API.

The new evidence refines the native rendering contract: fragment width is measured and accumulated for horizontal line layout; line height is maintained as a maximum of measured fragment heights; the final text draw uses Unicode GDI `ExtTextOutW`. Bitmap geometry adjustment remains a separate step whose exact VCL method contract is still open. No Linux production rasterizer or Writer mutation was changed.



## LibreOffice Draw RTL-composite feasibility boundary (2026-12-30)

The real-UNO integration test `test_draw_uno_can_rasterize_signature_bitmap_with_rtl_caption` passed on code/test head `06fd5366d0079c5c34e8cc3679656e515aa02382` (UNO run `52615065172`; 56 tests total). The fixture creates a Draw page, places a vector signature-like source image, adds a Persian RTL text shape, and exports a JPEG.

Observed fixture contract:
- Page export: 760 × 260 pixels.
- JFIF density: 96 × 96 DPI.
- Font: DejaVu Sans (CI fallback).
- Image and text shapes are composited into one JPEG.

This is a renderer feasibility check only, not a native-equivalence result:
- The fixture uses synthetic SVG and a fixed page/shape geometry, not an Almas SignData capture.
- It does not derive text positions, line breaks, baseline, font/style selection, or output canvas bounds from native `TCaptionItem` / `WrapText` / `ProcessWords` inputs.
- DejaVu Sans does not validate the required optional Nazanin/Titr/Times New Roman metrics.
- Draw's fixed 96-DPI JPEG output differs from the native ImageEn output contract, which carries the image's DPI metadata.
- It does not verify actual glyph pixels, Persian shaping/bidi parity, or a segment-to-Word/Writer occurrence join.

Therefore Draw remains a viable experimental compositing backend, but it is not enabled as the production `rasterized_path` producer. Automatic SignData image replacement remains gated. The feasibility test and its limitations are explicitly retained rather than overstated.


## 2026-12-30 exact procedure-boundary correction

The earlier summary in this document that called `0x004C4D64` the `ResizeBitmapCanvas` helper is withdrawn. The exact TD32 procedure artifact identifies `0x004C4D64–0x004C4DB9` as `TWordViwer.ClearClipboard`; `ProcessWords` calls this entry at `0x004C533D`. Within that body, the candidate bitmap VMT slot `+0x6C` is invoked at `0x004C4D9E` and resolves in VCL230 to raw target `0x50978410`.

A separate raw VMT-pointer scan reports `ResizeBitmapCanvas` at `0x004C4D58`. The exact procedure entry and its relationship to the `ClearClipboard` symbol have not yet been reconciled. Consequently, the raw target's state-comparison/copy behavior is valid evidence, but it must not be described as a proven resize operation or width/height setter. The dedicated exact-entry trace has been added to the ImageEnIO helper workflow.

The source of the two integer values passed through this bitmap call also remains semantically unresolved; do not infer width/height until the caller frame and `0x004C4D58` boundary are reconciled.


## Exact PR-head validation checkpoint — 2026-12-31 (`530ed842a2e123aff59200a2faae9b5f36f8db8a`)

The focused signature/image contract tests completed successfully with **147 passed** (run `52914591944`). The StrToAlign/Word Range-bound trace (`52914591918`) and ImageEnIO/VCL helper crosswalk (`52914591937`) were still running when this note was written. The dedicated UNO integration run (`52914591912`) was installing Writer, Draw, and Python UNO dependencies; no result is claimed yet.

This CI checkpoint does not resolve the non-ASCII/Persian character-class behavior, bidi/shaping semantics, bitmap slot method contract, native font availability/metrics, DPI parity, or pixel-level equivalence. The LibreOffice Draw feasibility prototype remains experimental; no production rasterizer or Writer mutation is enabled.


## StrToAlign / Word Range trace completion — 2026-12-31

The exact-source-head StrToAlign/Word Range trace completed successfully (run `52914591918`) and uploaded artifact `18309366582` (806,974 bytes; SHA-256 `ce4736c21f8c3c0a8dd453273fb78d02d75812c40bf5e8ab6278bd195622e15d`). This establishes workflow completion and artifact availability, not semantic resolution of every helper. Until the artifact is independently reviewed, retain the existing open questions around character classification, bidi/shaping, Range.Start/End argument provenance, and Writer anchor correspondence. No production rasterizer behavior is changed.


## PR-head validation status refresh — 2026-12-31

The exact PR-head validation refresh recorded in docs/IMAGE-PIPELINE-CROSSROUTE-RECONCILIATION-2026-12-31.md applies to HEAD 55c6c4d173f8492dc4282706998fa1b44a5beb2f: focused signature/image contract **147 passed** (run 52915528385); dedicated LibreOffice UNO **56 passed** (run 52915528355); Python bridge **576 passed / 20 skipped** plus **18 diagnostics passed** (run 52915528393). These test results validate current contracts and integration fixtures, not native pixel parity.

The ImageEnIO (52915528477), XML field (52915528565), and StrToAlign/Word Range (52915528395) native trace workflows were still active at the recorded checkpoint. Their outputs have not been semantically reviewed. Therefore the unresolved native dynamic-dispatch target, VCL bitmap geometry contract, caption metrics/direction behavior, and SignData-to-Writer anchor association remain open. The Draw RTL composite remains a feasibility fixture only; it is not the production rasterizer. No production renderer or automatic Writer graphic mutation is enabled.


## ImageEnIO/VCL crosswalk completion — 2026-12-31

The PR merge-ref ImageEnIO/VCL helper workflow completed successfully: run `52941974498`, job `163910173708`, all 20 main trace steps completed. Artifact `18321026070` was uploaded (631,370 bytes; SHA-256 `6e8bcf9ffa2c0fd9eb8a15817f890f29d0eb2fa1c71d07eb94485e72b128bc0a`). Only job logs and artifact metadata were reviewed; the artifact payload was not downloaded or inspected.

The completed bounded VCL230 sweep followed the existing candidate slots to these raw targets: TCanvas `+0x90 → 0x509705D4`, `+0x8C → 0x50970810`, `+0x6C → 0x509703DC`, `+0x38 → 0x5096FC78`; TBitmap `+0x6C → 0x50978410`, `+0x38 → 0x50977C98`. It also traced eight internal VCL230 targets and emitted package-import crosswalk output. The run reports that TD32 debug signatures were not found for the relevant VCL230/RTL230 modules. These raw targets and caller traces do not, by themselves, establish source-level method names, argument semantics, pixel ownership, or equivalence to the native caption rasterizer. Existing candidate-VMT qualification therefore remains in force.

This completion adds no new proof of the SignData segment → ProcessWords raster output → Word InlineShape/range → Writer graphic anchor identity. The separate `letterImages` route remains separate. No production rasterizer or Writer graphic mutation was enabled; the fail-closed boundary is unchanged.
