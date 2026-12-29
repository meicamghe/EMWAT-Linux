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

## 1B. Caption-to-Word caller chain — shared routine, distinct path values

The TD32 caller trace adds an important link without completing the file identity join:

- `AddImagesToDoc` (`0x004C0410–0x004C054F`) directly calls `GetCaptionItemFont` at `0x004C048C`.
- Within `GetCaptionItemFont`, the current image path is passed to `ProcessWords` at `0x004C2259`.
- The same `GetCaptionItemFont` invocation later calls `GetXmlFieldInfo` at `0x004C2329`, which contains the Word `Range.Get_InlineShapes → InlineShapes.AddPicture` sequence.

Thus ProcessWords and AddPicture are on one native caller chain. However, the callsite uses a separately obtained local string at `[EBP-0x114]` for the `GetXmlFieldInfo` call, while the ProcessWords input path was obtained earlier into `[EBP-0x10C]`. Static instructions currently do not prove these strings are the same path, that the first is ProcessWords' JPEG output, or that the interface item later passed to AddPicture is that output. Treat the caller chain as established but the path identity as unresolved.

## 1A. AddPicture filename provenance — XML-field collection item, not yet signData

A closer read of the same `GetXmlFieldInfo` body narrows the filename source at the AddPicture callsite:

- `0x004BED31` invokes the `+0x0C` item getter on the interface argument addressed at `[EBP+0x10]` (its exact source-level identity is not assigned by this callsite alone), using the current loop index in EBX; the returned interface/value is stored in `[EBP-0x540]`.
- `0x004BED3C–0x004BED42` passes that item to helper `0x00401358`, which produces the local string at `[EBP-0x53C]`.
- `0x004BED4D` pushes that local string immediately before the Range `Get_InlineShapes` / InlineShapes `AddPicture` call sequence at `0x004BED60–0x004BED74`.

Therefore the AddPicture filename is derived from the current item returned by the interface argument addressed at `[EBP+0x10]`. The static call boundary does **not** show that this item is one of the accepted `signData` segments, a `ProcessWords` JPEG output, or a `letterImages` payload. The earlier wording “direct native Word picture-insertion sequence” remains accurate, but it must not be used as evidence that the signData rasterizer output reaches this AddPicture call. The interface item’s exact producer and runtime contents remain to be traced.

## 2. Important distinction: this insertion branch is not yet a complete signData-to-Writer join

The AddPicture call above is inside `GetXmlFieldInfo`, but static evidence alone does not establish that every generated `signData` JPEG is passed to this call or which existing Writer graphic is its counterpart.

The native paths that must remain distinct:

- Caption/raster path: accepted `signData` segment → temporary path → `signText`/caption metadata → ImageGear DPI handling → `ProcessWords` → JPEG output.
- XML image path: `letterImages` → XML image extraction → URL/Base64 decode → temporary image file.
- Word field refresh path: Word `Field.Code.Text` → normalized active-field key → `FieldsList` descriptor → optional `ImgFieldsList` link → XML field resolution / `FillImageField`.

A direct AddPicture sequence in one routine does not prove which of these paths supplied its filename in a particular execution.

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

The new workflow's final step specifically resolves the Word Range bounds and AddPicture argument frame. Its artifact contains the complete caller body and helper crosswalk. The call-frame staging identifies the Range receiver and returned InlineShapes collection, but does not by itself prove a one-to-one mapping between one signData segment and one Word Range/InlineShape.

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
