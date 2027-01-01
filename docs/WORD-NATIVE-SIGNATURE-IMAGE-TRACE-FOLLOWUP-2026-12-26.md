# Native Word signature-image trace follow-up — 2026-12-26

## Trace completion

The expanded trace was completed on the current PR head `30849a30f2d429272f3a813f3a9e07c9a1e31d53`.

- GitHub Actions run: `51991399577`
- Job: `160750246956` (`trace-xml-field-contract`)
- All 24 trace steps completed successfully; artifact upload also succeeded.
- Artifact: `17929590361` (`emwat-signature-xml-trace`).

The artifact contains the full `LoadDocument`, `GetXmlFieldInfo`, `FillImageField`, and Word-side dispatch traces, plus interface-slot scans and symbol/caller inventories.

## Confirmed field writer boundary

The completed trace continues to support the established distinction:

- `FillTextField` dispatches empty and `text/plain` descriptors to `FillImageField`.
- `FillImageField` performs Word `Field.Get_Result` → `Range.Set_Text(value)` → `Field.Set_Locked(True)`, with document Unprotect/Protect bracketing on the protected branch.
- This is a field-result text/property write. It is not evidence of `InlineShapes.AddPicture` or direct graphic replacement.

The WordXP Field/Range slot interpretation is already grounded in the Office 10 type-library crosswalk in `WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md`.

## New bounded observation: Word Fields +0xDC

The current artifact records eight indirect calls through displacement `+0xDC` in the ScanRequestXML module. The callsites include:

- `GetFieldIndexInList`: `0x004CB375`
- `OnControlerNotify`: `0x004BB516`
- `GetDocFieldName`: `0x004BBC95`
- `BGPrintWithGamPrintOptions`: `0x004C6F85`, `0x004C70E9`
- `WordAppNewDocument`: `0x004CD606`, `0x004CD69B`, `0x004CD6F9`

Each listed callsite pushes `-1` before dispatching through the interface pointer. This repeated argument shape is useful evidence for the next WordXP type-library crosswalk, but the current artifact does not identify the concrete interface IID and imported member declaration for these receivers. Therefore the method name and contract remain unresolved. In particular, do not label this slot `Fields.Update`, `Fields.Locked`, or any other member until the exact receiver interface and Office 10 method order are proven.

## Picture insertion boundary

The completed bounded symbol scan finds:

- `TWordDocument.Get_InlineShapes` at `0x0042CA50`;
- no direct TD32-bounded callers of that getter;
- no `InlineShapes.AddPicture`, `InsertPicture`, or equivalent picture-insertion symbol in the scanned module inventory.

This is bounded negative evidence only. It does not exclude Word's internal evaluation of `INCLUDEPICTURE`, indirect calls outside the scanned set, or code in another module.

## Required next trace

1. Resolve the exact interface pointer/IID used by each `+0xDC` callsite, then map its Office 10 WordXP vtable declaration and argument signature.
2. Trace the nested XML collection/item object at `[ESI+0x40]` in `GetCaptionItemFont` through each concrete VTable transition.
3. Preserve the originating Word field-code key while following each decoded `signData` segment through temporary-file staging, ImageGear processing, and its final Word field/graphic consumer.
4. Build a two-signer fixture only when both segment-to-anchor chains are independently evidenced, with signer identity derived solely from explicit same-document signer metadata and exact anchor association.

## Safety and release boundary

- No signer identity is inferred from image order, size, index, technical twin labels, or visual position.
- No production Writer graphic mutation is enabled while segment-to-anchor association remains unproven.
- The two-signer UNO fixture remains a technical range-to-cached-graphic test only; it does not prove payload-to-graphic or signer mapping.
- No physical Almas/Ubuntu end-to-end signature-display test is claimed.
- Debian package and Ubuntu offline-installer workflows remain skipped on this PR head. No final Linux package, offline installer, or Release is to be built before explicit user authorization.
- PR #81 remains Draft and unmerged.
