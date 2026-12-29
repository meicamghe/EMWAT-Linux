# Native Word picture insertion and signData range-bound trace (2026-12-28)

## Source and validation identity

- Repository: `meicamghe/EMWAT-Linux`
- PR: #81, Draft/open/unmerged.
- Branch: `fix/signature-sign-data-path-contract-20261219`
- Exact analyzed source head: `22d383850208776e8fa2ca02e61ab14928f67d7a`
- XML trace workflow run: `52243430480`, success, all 31 steps completed; artifact `18030620609`.
- WordXP dispatch workflow run: `52243428041`, success; artifact `18027888977`.
- StrToAlign/Range-bound workflow run: `52243427986`, success; artifact `18028853211`.
- Signature contract tests: run `52243427878`, success.
- Python bridge transport: run `52243427883`, success.
- LibreOffice UNO integration: run `52243427853`, success.
- Package-producing workflows remain skipped by project guardrail. No final package or release was built.

## 1. Word picture insertion call is now directly established

The full `GetXmlFieldInfo` body (`0x004BCA88–0x004BFC17`) contains the following typed WordXP calls at `0x004BED60–0x004BED95`:

1. `0x004BED60`: receiver is the Range interface in local `[EBP-0xC]`; slot `+0x164` returns the Range's InlineShapes collection into `[EBP-0x544]`.
2. `0x004BED74`: receiver is that InlineShapes collection; slot `+0x34` is `InlineShapes.AddPicture`.
3. Before the AddPicture call, the routine stages the file-name argument and three optional OleVariant arguments as `EmptyParam`; the hidden result interface pointer is `[EBP-0x14]`.
4. `0x004BED8F`: receiver is the returned InlineShape in `[EBP-0x10]`; slot `+0x8C` is `InlineShape.Select`.

The method identities are cross-checked against the Office 10 WordXP typelib generated from `MSWORD.OLB`: Range.Get_InlineShapes slot `+0x164`, InlineShapes.AddPicture slot `+0x34`, and InlineShape.Select slot `+0x8C`.

This is a direct native Word picture-insertion sequence, not a TD32-name inference. The earlier conclusion that no AddPicture call had been established is superseded.

## 1B. Caption-to-Word caller chain — exact shared path-list identity

The caller and callee stack frames close the path-list identity join:

- `AddImagesToDoc` (`0x004C0410–0x004C054F`) directly calls `GetCaptionItemFont` at `0x004C048C`.
- `GetCaptionItemFont` creates the `TStringList` in local `[EBP-0x24]` and adds each accepted native signData temporary path to it.
- At `0x004C224B`, the current item is fetched from that list into `[EBP-0x10C]`; at `0x004C2259`, this exact path is passed in EDX to `ProcessWords`.
- Before the later `GetXmlFieldInfo` call at `0x004C2329`, the caller pushes the same `[EBP-0x24]` list as the third stack argument (after the two open-array stack arguments). At callee entry this is `[EBP+0x10]`.
- The separate local `[EBP-0x114]` is passed in ECX as the `IXMLFieldType` register parameter. It is not the AddPicture filename and must not be confused with the path list.

The stack order is independently visible in the complete `GetCaptionItemFont` trace at `0x004C22E6–0x004C2329`; the callee's `[EBP+0x10]` use is visible at `0x004BE533–0x004BE6A9` and `0x004BECD3–0x004BED42`. Therefore the list populated with accepted signData paths is the same list that `GetXmlFieldInfo` enumerates for AddPicture.

## 1A. AddPicture filename provenance — the same accepted signData path list

The `GetXmlFieldInfo` parameter at `[EBP+0x10]` is the caller's `TStringList`, not an unidentified XML interface:

- `0x004BE533–0x004BE545` obtains Count through slot `+0x14` on the object at `[EBP+0x10]`.
- `0x004BED2E–0x004BED36` obtains the indexed item through slot `+0x0C`, using the current loop index in EBX. The returned UnicodeString is stored in `[EBP-0x540]`.
- `0x004BED3C–0x004BED42` converts that UnicodeString through helper `0x00401358` to the WideString local `[EBP-0x53C]`.
- `0x004BED4D` pushes that WideString as the AddPicture FileName immediately before Range.Get_InlineShapes / InlineShapes.AddPicture at `0x004BED60–0x004BED74`.

The `IXMLFieldType` interface is a separate register parameter: the caller passes it in ECX from `[EBP-0x114]`, and the callee saves ECX at `[EBP-0x8]`. It is not the `[EBP+0x10]` list. This distinction corrects the earlier interface-item interpretation.

Combining this callee mapping with the caller's push order proves that the AddPicture filename is fetched from the same `TStringList` populated with accepted signData paths and used to supply ProcessWords. This is static path identity; it does not yet prove the resulting Word InlineShape's Writer counterpart or signer identity.

## 2. What is now closed, and what remains distinct

The native signData path is now closed at the filename level:

`accepted signData segment → GetCaptionItemFont TStringList → ProcessWords input path → SaveToFileJpeg(same path) → GetXmlFieldInfo(same TStringList) → AddPicture FileName`.

The `letterImages` XML extraction/TIFF path and the Word field-refresh / `FillImageField` path remain separate mechanisms. Do not merge them with the signData raster path.

The path identity does **not** prove which Word Range/InlineShape corresponds to which Writer graphic, whether both AddPicture loops execute in a given document, or which signer owns a given segment. Those require same-document anchor and signer-metadata evidence.

## 3. Range-bound arguments and native association

The exact-head StrToAlign trace confirms the caller at `GetCaptionItemFont`:

- `0x004C201A` stores the matched `signText` XML field index in `[EBP-0x2A]`.
- The caller iterates accepted temporary paths using `EBX`.
- At `0x004C2156`, it calls `StrToAlign` with the matched signText field index in EDX and the current accepted-path index in ECX.
- At `0x004C224B`, it obtains the current path from the path list.
- At `0x004C2259`, it calls `ProcessWords` with that path and the caption array returned by StrToAlign.

Inside `StrToAlign`, the original child index is used to select the corresponding XML child. Empty text children are skipped when building the compact output caption array. Consequently:
- accepted-path index and original XML child index are different concepts;
- compact non-empty caption-array index is a third concept;
- none of these is a signer identity or a Word/Writer field ordinal.

The Range-bound and AddPicture argument traces identify the native insertion receiver and returned InlineShape. The accepted-path list now proves the filename-level join for each iterated entry; what remains unproven is the semantic one-to-one association between that entry, its exact Word Range/InlineShape anchor, and the corresponding Writer graphic.

## 4. Word Field result writer remains a separate native mechanism

`FillImageField` (`0x004BC30C–0x004BC97F`) has a separate branch that:
- obtains `Field.Result` via Word Field slot `+0x40` at `0x004BC5A8`;
- writes the prepared string to `Range.Text` via Range slot `+0x20` at `0x004BC5B6`;
- applies field locking, with document unprotect/protect around the write where required.

Do not conflate this Field.Result.Text operation with the Range.Get_InlineShapes → InlineShapes.AddPicture operation. They are separate native paths; a runtime document fixture is still needed to determine which branch supplies the visible image for the target letter and how Word subsequently evaluates or associates it.

## 5. Linux implementation boundary

The current Linux adapter still deliberately reports `skipped_no_exact_mapping` from `_apply_staged_signature_graphics`. It does not mutate Writer graphics based on accepted-segment ordinal, source child ordinal, descriptor index, filename, image order, or visual position.

The next acceptance fixture must capture, within the same document invocation:
1. exact Word field-code key and matching FieldsList descriptor;
2. selected ImgFieldsList/XML field item;
3. accepted signData segment and original signText child index;
4. generated JPEG path and AddPicture filename argument;
5. resulting Word InlineShape/Range anchor;
6. exact Writer graphic anchor measured independently.

For a two-signer letter, each full chain must be proven independently. Signer identity must come only from explicit same-document signer metadata plus the verified field/anchor association.

## Guardrails

- No production Writer graphic mutation enabled.
- No signer identity inferred from ordinal/index/order/size/technical marker.
- PR #81 remains Draft/open/unmerged pending explicit authorization.
- Debian package and Ubuntu offline-installer workflows remain skipped.
- No final Linux package, offline installer, or Release artifact was built.


## Runtime-helper crosswalk for the GetXmlFieldInfo handoff (2026-12-29)

The fresh helper trace (WordXP COM helper run `52473939909`, artifact `18125021744`; StrToAlign/helper run `52473940028`, artifact `18124327754`) resolves two adjacent helper calls and leaves one deliberately unnamed:

- `0x004013E8` resolves to `rtl230.bpl!@System@@DynArrayHigh`. At `0x004C22FA`, it obtains the high bound of the dynamic-array local at `[EBP-0x10]`; it is not an interface getter or returned interface.
- `0x00401478` resolves to `rtl230.bpl!@System@@CheckAutoResult`. The calls after the COM interface dispatches are HRESULT checks; do not describe this helper as releasing an interface or cleaning the caller's stack.
- `0x00401420` jumps through IAT `0x0062EC48` to runtime address `0x00231368`, which is not mapped to a file-backed section in the supplied BPL1. At `0x004C2306` it is called with the address of local `[EBP-0x114]`; the result is then staged as an output argument for the interface call at `0x004C2316`. The helper's exact RTL symbol is unresolved; do not label it `IntfClear`, `IntfCopy`, or an initializer without the matching `rtl230.bpl` export/package metadata.

The call at `0x004C2316` dispatches through slot `+0x38` on the receiver in `[EBP-0x18]`, and the output local `[EBP-0x114]` is then passed in ECX to `GetXmlFieldInfo` at `0x004C2329`. TD32's `GetXmlFieldInfo` signature identifies the register parameter as `IXMLFieldType`, but the exact IID/member behind the preceding `+0x38` call remains un-crosswalked. This does not alter the proven `TStringList` filename path described above.


## 1C. Explicit GetXmlFieldInfo ABI map and independent root-document IID (2026-12-29)

The completed XML trace (run `52473940144`, artifact `18126085911`) allows the call boundary to be stated without conflating the open-array and interface parameters:

- At `GetXmlFieldInfo` entry, `[EBP+0x8]` and `[EBP+0xC]` are the Delphi open-array bounds/data pair. The prologue copies the open-array elements to its local stack area and rewrites `[EBP+0xC]` to that local copy.
- `[EBP+0x10]` is the separate `TStringList` argument. The body reads its Count at `0x004BE533–0x004BE545` and obtains each indexed item at `0x004BED2E–0x004BED42`.
- ECX is the Word `Field` interface used by the `Field.Get_Result → Range.Get_End` bound path; the callee saves it in `[EBP-0x8]`. The separate `IXMLFieldType` parameter is the stack interface at `[EBP+0x1C]`. Neither interface is the path list.
- At the caller, `GetCaptionItemFont` stores the accepted signData paths in `[EBP-0x24]`; it fetches the current entry into `[EBP-0x10C]` for `ProcessWords`. In the later call frame, the open-array pair is passed separately, the same `[EBP-0x24]` list occupies the `[EBP+0x10]` parameter slot, and the two interfaces occupy their own register/stack slots. This confirms the path-list identity join; it does not depend on equating either interface parameter with the list.

A separate IID decode at `LoadDocument` callsite `0x004B8348` yields `12f16c52-65a9-4a8d-b52b-8b9945407aa3`. The Delphi interface table identifies this IID as `IXMLWorddocumentType`, implemented by `TXMLWorddocumentType` with interface VTable `0x00473F28` and IOffset `0x50`. `LoadDocument` accesses the interface through `TWordViwer +0x40`, including slots `+0xAC` and `+0xC4`. This establishes the concrete root-document interface identity for that field. It does not by itself identify the separate `IXMLFieldType` output produced in `GetCaptionItemFont`.

The interface vtable entries `+0xAC` through `+0xCC` are compiler thunks at `0x00473D81–0x00473DC1`; their underlying helper targets still require PE thunk/import crosswalk. Do not assign property names to those slots from their displacement alone.


## Exact-head Word Range wrapper ABI follow-up (2026-12-29)

The exact PR-head Range-bound trace run `52482196729` completed successfully; artifact `18128956418` contains three wrappers around the Word document interface dispatch slot `+0x2C8`:

- `0x00431400`: no-argument Range wrapper; acquires the document interface and dispatches through slot `+0x2C4` (the separate no-argument Range member).
- `0x00431454`: one-argument Range wrapper; prepares a Variant argument and an output interface, then dispatches through `+0x2C8`.
- `0x004314D0`: two-argument Range wrapper; receives two register arguments (EDX and ECX), converts/prepares them as Variant values, then dispatches through `+0x2C8` with an output interface.

This corroborates that the native binary has distinct no-argument, one-argument, and two-argument document Range call boundaries. It does not by itself prove the semantic order of the two arguments at the `GetXmlFieldInfo` callsite (`0x004BE8E0)); the COM/typelib argument declaration and Delphi wrapper parameter mapping must still be aligned before labeling the values as Word `Start` and `End`. Keep the current native values (`n+1` and `n-42`) as observed raw bounds only. No Linux anchor offset or reversal change is justified yet.

The same exact-head run's `ProcessWords` trace confirms the final AddPicture filename originates from the accepted signData path list, while the actual Word Range/InlineShape to Writer graphic anchor association remains unproven. Continue to fail closed in `_apply_staged_signature_graphics` until a same-document fixture proves that association for each signer independently.
