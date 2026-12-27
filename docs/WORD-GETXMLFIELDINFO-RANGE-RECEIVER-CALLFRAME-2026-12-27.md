# GetXmlFieldInfo Range receiver call-frame correction — 2026-12-27

## Source
- Trace source head: `a0d163ea37648f27fd610098e37544c6d6eadfa3`
- XML trace artifact: `17964329719`, workflow run `52080699472`
- Procedure: `GetXmlFieldInfo`, `0x004BCA88–0x004BFC17`

## Confirmed receiver provenance
At `0x004BE8E0`, `GetXmlFieldInfo` calls `_Document+0x2C8` with two OleVariant-like arguments and an output-interface local. The corresponding `TWordDocument.Range(var Start: OleVariant; var End: OleVariant)` wrapper at `0x00431519` calls the same slot on the same default `_Document` interface. This is a strong direct match for `Document.Range(Start, End)`.

The returned interface is stored in local `[EBP-0x0C]`. The later call sites `0x004BE979`, `0x004BE9BC`, `0x004BEC45`, `0x004BEC92`, and `0x004BED60` load that same local as receiver before dispatch. Thus these calls are made on the Range-shaped returned interface, not on an independently acquired InlineShapes collection.

## Exact path-string call frame
At `0x004BED60`:
- `[EBP-0x53C]` is populated from a TStringList item by `WStrFromUStr` at `0x004BED42`.
- The resulting WideString is pushed at `0x004BED4D`.
- An output-interface local address `[EBP-0x544]` is prepared and pushed at `0x004BED54`.
- The receiver `[EBP-0x0C]` is pushed at `0x004BED5A`.
- The call is made through receiver vtable slot `+0x164` at `0x004BED60`.
- The returned interface in `[EBP-0x544]` is then called through slot `+0x34` at `0x004BED74`, with no additional explicit argument pushed between the two calls.

This is direct evidence that a path WideString is passed to a method on the Range-shaped receiver at slot `+0x164`, which returns another interface that is then invoked at slot `+0x34`. It is not evidence that slot `+0x164` is the InlineShapes property getter, nor that the call is `InlineShapes.AddPicture`.

## Repeated +0x164 pattern
The same Range receiver uses +0x164 at:
- `0x004BE979`, with output-interface and scalar output locals, followed by returned-interface +0x28 at `0x004BE98D`.
- `0x004BE9BC`, with an integer literal `1` and output-interface local, followed by returned-interface +0x30 at `0x004BE9D0`.
- `0x004BED60`, with the generated path WideString and output-interface local, followed by returned-interface +0x34 at `0x004BED74`.

The call signatures differ by supplied arguments and subsequent returned-interface methods. They may be overloads on a shared COM interface or generic dispatch wrappers; the exact method names cannot be assigned from the displacement alone.

## Correction to prior interpretation
Do not describe the proven path as `Range → InlineShapes → AddPicture`. What is proven is:
`Document.Range(Start, End) → Range-shaped receiver slot +0x164(path WideString, out interface) → returned interface slot +0x34()`.

The WordXP typelib method order / interface IID mapping must be used to identify these slots and returned interfaces. Keep Linux image mutation fail-closed until the method identity and Writer-anchor join are established.

## Superseding correction — Range +0x164 / returned +0x34 are proven Word picture insertion

The prior conservative interpretation missed the stack layout. `GetXmlFieldInfo` stages the complete `InlineShapes.AddPicture` argument frame before calling the `Range.Get_InlineShapes` getter. The getter consumes only its own output-interface argument; the previously pushed AddPicture FileName, three optional OleVariants, and hidden result pointer remain on the stack for the subsequent call.

At `0x004BECF0`, hidden AddPicture result `[EBP-0x10]` is pushed. The three `EmptyParam` OleVariants are pushed at `0x004BED01`, `0x004BED13`, and `0x004BED25` in reverse formal order (Range, SaveWithDocument, LinkToFile). The TStringList item is converted to WideString and pushed as FileName at `0x004BED4D`. The getter's own output pointer `[EBP-0x544]` is pushed at `0x004BED54`, then Range receiver `[EBP-0x0C]` is called at `0x004BED60` through `+0x164`. The returned InlineShapes receiver is called at `0x004BED74` through `+0x34`, consuming the staged AddPicture frame. Its returned InlineShape is selected through `+0x8C` at `0x004BED8F`.

Office 10 WordXP.pas exact interface crosswalk:
- Range IID `0002095E-0000-0000-C000-000000000046`, method index 82 `Get_InlineShapes`, offset `+0x164`.
- InlineShapes IID `000209A9-0000-0000-C000-000000000046`, method index 6 `AddPicture`, offset `+0x34`.
- InlineShape IID `000209A8-0000-0000-C000-000000000046`, method index 28 `Select`, offset `+0x8C`.

Thus the proven native chain is `Document.Range → Range.Get_InlineShapes → InlineShapes.AddPicture → InlineShape.Select`. The previous statement in this note that the call frame rules out this pair is superseded and withdrawn. The remaining unresolved join is from this exact Word InlineShape/Range to its corresponding LibreOffice Writer TextFrame/graphic anchor.
## Range-bound argument materialization — integer variants confirmed

The follow-up `range-addpicture-arguments` trace on source head `86c35fbabf135d28918d37877dd696c399b4d4db` resolves helper `0x004034E8` through IAT `0x0062F3B4` to `rtl230.bpl!@System@Variants@@OleVarFromInt`. Therefore the two values prepared immediately before the `_Document.Range` call are integer-valued OleVariants, not strings or interface pointers:

- At `0x004BE83A–0x004BE843`, local `[EBP-0x28]` is set from `[EBP-0x60] + 1`.
- At `0x004BE877–0x004BE882`, local `[EBP-0x38]` is set from `[EBP-0x60] - 0x2A`.
- At `0x004BE8D2–0x004BE8E0`, the caller pushes `[EBP-0x38]` then `[EBP-0x28]` before invoking `_Document` slot `+0x2C8`; under the two-argument `Document.Range(Start, End)` ABI, `[EBP-0x28]` is the first argument and `[EBP-0x38]` is the second.

The source value `[EBP-0x60]` is still not semantically resolved. It is populated by a nested interface/property chain earlier in `GetXmlFieldInfo`; do not identify it as `Field.Result.Start`, `Field.Result.End`, or a document offset until that receiver chain is crosswalked. The old `Field.Result.Start - 42` interpretation remains withdrawn. This trace only establishes the arithmetic and OleVariant types of the actual Range arguments.

The `AddPicture` frame remains independently proven: three `EmptyParam` OleVariants, the generated JPEG path as FileName, `Range.Get_InlineShapes`, `InlineShapes.AddPicture`, and returned `InlineShape.Select`.
## Exact source of the numeric Range-bound value at 0x004BE8E0

The value in `[EBP-0x60]` immediately before the direct `_Document.Range` call at `0x004BE8E0` is now identified as **`Word.Field.Result.End`**. The receiver chain is separate from the `Document.Paragraphs → TabStops` branch traced elsewhere in this overloaded routine; the stack slot is reused across branches, so its earlier Paragraphs-chain interpretation must not be applied to this call site.

Call-frame evidence:

1. `GetXmlFieldInfo` saves its `ECX` interface argument in `[EBP-0x08]` at `0x004BCABC`.
2. Both active callers supply that argument from `Wordxp.Fields.Item(index)`: `GetCaptionItemFont` at `0x004C2316–0x004C2329` returns the item into `[EBP-0x114]`, then passes it in `ECX`; `WordAppDocumentBeforeClose` at `0x004CCCB0–0x004CCCC9` returns the item into `[EBP-0x10]`, then passes it in `ECX`.
3. The typed receiver is therefore `Wordxp.Field` (IID `0002092F-0000-0000-C000-000000000046`). At `0x004BE81F`, `[EBP-0x08]` is called through slot `+0x40`, which the WordXP Field typelib identifies as `Field.Get_Result`.
4. The returned interface is a Word `Range` (IID `0002095E-0000-0000-C000-000000000046`). At `0x004BE832`, its slot `+0x34` is `Range.Get_End`.
5. The returned integer is stored at `[EBP-0x60]`; immediately after the getter, the code derives two OleVariants from it: `n+1` at `0x004BE83A–0x004BE843` and `n-0x2A` at `0x004BE877–0x004BE882`.

Thus `n = Field.Result.End` is proven by the exact receiver chain, not inferred from field enumeration or image ordering:

```text
Wordxp.Fields.Item(index)
  → Wordxp.Field.Get_Result
  → Wordxp.Range.Get_End
  → n
```

The direct `_Document.Range` call at `0x004BE8E0` receives the two staged OleVariants in the same stack order established by the generated one-argument `TWordDocument.Range` wrapper at `0x004314D0`: the wrapper pushes its explicit `EDX` argument after the optional second argument (`EmptyParam`), then pushes the document receiver. Matching that wrapper's order to the direct call establishes `Start = n+1` and `End = n-0x2A` (with `n = Field.Result.End`). Microsoft documents the formal order as `Range(Start, End)`. This is a reversed pair (`Start` exceeds `End` by 43); Word's exact normalization/returned insertion point for this direct COM call still needs runtime confirmation. Do not silently normalize it in Linux code. The prior `Field.Result.Start - 42` hypothesis is superseded and withdrawn. Microsoft documents `Document.Range(Start, End)` and separately documents that setting `Range.Start` beyond `Range.End` collapses End to Start, while setting End below Start collapses Start to End. Those property rules do not by themselves establish which normalization order `Document.Range` uses during construction; this is why the effective insertion point remains a Windows Word runtime-validation item. References: https://learn.microsoft.com/en-us/office/vba/api/word.document.range ; https://learn.microsoft.com/en-us/office/vba/api/word.range.start ; https://learn.microsoft.com/en-us/office/vba/api/word.range.end.

## Superseding correction — TWordDocument.Range wrapper is one-argument

The fresh WordXP wrapper trace at `0x004314D0–0x0043154F` resolves TD32 symbol `TWordDocument.Range$qqrrx17System@OleVariantt1`. Its actual ABI is a one-explicit-argument convenience wrapper with an interface result:

- `EDX` is saved as the single explicit `OleVariant` argument.
- `ECX` is saved as the output-interface result pointer.
- The wrapper initializes a local Variant with `EmptyParam` and passes that as the second COM Range argument.
- It then calls `_Document` slot `+0x2C8` with the explicit first argument and `EmptyParam`.

Therefore, the earlier wording that this wrapper is a two-explicit-argument `Range(var Start, End)` method is withdrawn. The wrapper confirms the `_Document.Range` dispatch slot and the first-argument path, but it does not independently confirm the second-argument ordering used by `GetXmlFieldInfo`.

`GetXmlFieldInfo` at `0x004BE8E0` is a direct interface call and stages two integer OleVariants itself: `[EBP-0x28] = n+1` and `[EBP-0x38] = n-0x2A`, both constructed by `OleVarFromInt`. Its stack setup is: push `[EBP-0x38]`, then `[EBP-0x28]`, then the document receiver, followed by the call through `_Document` slot `+0x2C8`. The one-argument Delphi convenience wrapper confirms this slot is `Document.Range` but does not independently establish the formal argument order for this direct call. Until the Office10 typelib call-frame is matched against the compiler's COM ABI at this exact site, do not label either staged value as `Start` or `End`. The semantic origin of `n` also remains open; do not infer `Field.Result.Start/End` from the convenience wrapper.
## WordXP Paragraphs/TabStops/Paragraph chain crosswalk

The Library Office 10 WordXP method sequence resolves the first three nested interface calls in the `[EBP-0x60]` source chain:

1. `_Document +0x70` is `Document.Paragraphs` (the `TWordDocument.Get_Paragraphs` wrapper independently dispatches the same slot).
2. `Paragraphs +0x40` is `Paragraphs.Get_TabStops`: the collection method sequence places `Get__NewEnum`, `Get_Count`, `Get_First`, `Get_Last`, `Get_Application`, `Get_Creator`, and `Get_Parent` before `Get_Format`, `Set_Format`, and `Get_TabStops`.
3. `TabStops +0x38` is `TabStops.Get_Parent`: the `TabStops` sequence starts `ClearAll`, `Before`, `After`, `Get__NewEnum`, `Get_Count`, `Get_Application`, `Get_Creator`, `Get_Parent`.
4. The returned parent is a `Paragraph` interface; `Paragraph +0x30` is `Paragraph.Get_Range` because the Paragraph sequence starts `Get_DropCap`, `Get_IsStyleSeparator`, `SelectNumber`, `DropCap`, `IsStyleSeparator`, then `Get_Range`.

Thus the proven prefix is:

```text
_Document.Paragraphs
  → Paragraphs.Get_TabStops
  → TabStops.Get_Parent
  → Paragraph.Get_Range
```

The next calls are `+0x28` on that returned Range, then `+0x88`, then `+0x28` on successive returned interfaces. Their exact receiver IIDs/member names remain unresolved. The scalar `[EBP-0x60]` is therefore derived through a paragraph/tab-stop/range chain; it must not be labeled `Field.Result.Start` or a document field offset without identifying those remaining receivers.

Method-order source: personal Library `EmwatMethods-Strings.txt`, Paragraphs sequence lines 133739–133745, Paragraph sequence lines 133817–133823, TabStops sequence lines 133976–133985.
## Runtime helper crosswalk used to read the call frame

The follow-up Delphi BPL package-descriptor scan resolves several helpers used by this procedure and its caller. These identities come from the `rtl230.bpl` package IAT, not from nearby symbol names:

- `0x00401420` → `rtl230.bpl!@System@@IntfClear`: initializes/clears the interface-result locals before the nested getter chain. This is why `[EBP-0x60]` must not be casually described as a plain scalar throughout the whole procedure; the compiler reuses the same stack slot in different phases.
- `0x00401478` → `rtl230.bpl!@System@@CheckAutoResult`: checks the result of the Delphi safecall dispatches.
- `0x00401358` → `rtl230.bpl!@System@@WStrFromUStr`: converts the indexed `TStringList` item to `WideString` before the native downstream interface call.
- `0x004013E0` → `rtl230.bpl!@System@@DynArrayLength`; `0x004013E8` → `rtl230.bpl!@System@@DynArrayHigh`; `0x004013F0` → `rtl230.bpl!@System@@DynArraySetLength`.

At `GetCaptionItemFont` call site `0x004C2156`, `StrToAlign`'s byte return is saved and tested independently. The following `0x004013E0` call operates on a dynamic-array local and is `DynArrayLength`; it is not a conversion of the `StrToAlign` return into a Word Range position. The `StrToAlign` helper path therefore remains separate from the unresolved `Document.Range` bound source.

Package import evidence: `emwat-signature-strtoalign-range-trace` artifact from workflow run `52118256544` (source head `88c51f4e32e8f8e2d8de1a88f419861398e1e891`).