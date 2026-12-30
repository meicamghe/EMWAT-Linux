# VCL230 TBitmap resize-dispatch callframe — 2026-12-30

## Scope and provenance

This note extends the native signature rasterizer trace only. It follows the bitmap-adjustment call made from `ProcessWords` through the VCL230 `TBitmap` candidate VMT and records the concrete method target. It does not assign a Delphi method name where TD32 symbols are absent.

Primary artifact:
- ImageEnIO/VCL helper crosswalk run `52686912947`, artifact `18214970569`, source head `53b752d4e0a4d523c0786521a67daef46e2d5d1d`.
- Artifact files: `VCL230-graphics-VMT-slots.md`, `VCL230-TBitmap-slot-6C-target-50978410.md`, `helper-004C4D64.md`, and `callers-004C4D64.md`.

## Application call chain

The TD32-bounded `ResizeBitmapCanvas` helper is `0x004C4D64`. Its only direct callsite is in `ProcessWords` at `0x004C533D`.

The callsite stages:
- EAX = `[EBP-0x28]` (the bitmap receiver saved earlier in `ProcessWords`);
- EDX = `[EBP-0x24]`;
- ECX = `[EBP-0x30]`;
- one stack argument `0x00FFFFFF`.

Inside `ResizeBitmapCanvas`:
1. It calls `0x00404654` (`TBitmap.GetCanvas`).
2. It dispatches two operations through the returned Canvas object's field at `+0x48), using helpers `0x0040544C` and `0x00405444`. Their exact method names/semantics are not asserted here.
3. It dispatches through the bitmap receiver's VMT slot `+0x6C` at `0x004C4D9E`.
4. It obtains the Canvas again and calls `0x0040544C` with EDX=1.

This closes the application-side callsite to a concrete VMT displacement. It does not by itself identify the slot's source-level Delphi method name.

## VCL230 target

The VCL230 scan found an **unverified** `TBitmap` VMT candidate at `0x5096C698`:
- self pointer matches the candidate VMT;
- instance size is `0x44`;
- parent VMT is `0x5096ABD4`, whose class header identifies `TGraphic`;
- candidate slot `+0x6C` points to `0x50978410`.

No TD32 method symbol is available for this package method, so the candidate remains explicitly unverified.

The target `0x50978410` has the following observed behavior:
- saves EAX as the bitmap receiver, EDX and ECX as two input values;
- calls `0x50976F28` on the receiver;
- reads the bitmap's internal record through `[self+0x28]`;
- compares the two inputs against internal values at offsets `+0x1C` and `+0x20`;
- when both values already match, skips the copy/update branch;
- otherwise copies a 21-DWORD state record, calls `0x50976320`, and then dispatches the bitmap VMT slot `+0x10`.

The helper `0x50976F28` checks internal bitmap-state pointers and temporarily clears/restores two receiver fields at `+0x10` and `+0x14` around another virtual dispatch at `+0x5C`. The complete semantics of these internal fields and helper calls remain unresolved.

## Rasterizer implications

The bitmap-adjustment stage is no longer an unknown address-only dispatch: the `ProcessWords → ResizeBitmapCanvas → TBitmap VMT +0x6C → 0x50978410` chain is established at the callframe/target level.

This is useful for a native-compatible implementation because it identifies a dimension-sensitive bitmap operation and a branch that skips work when the requested dimensions match the existing internal state. It is not yet enough to reproduce the bitmap allocation, pixel copy, background fill, clipping, or alpha behavior. Do not label `0x50978410` as `SetSize`, `SetDimensions`, or another guessed method.

The separate Canvas drawing chain remains:
- `TCanvas` candidate VMT `0x50969D60`, slot `+0x90` → `0x509705D4` → `gdi32!ExtTextOutW`;
- slot `+0x8C` → `0x50970810` → `gdi32!GetTextExtentPoint32W`.

Together these confirm native text measurement/drawing and the bitmap adjustment dispatch, but not Linux pixel parity, Persian/Arabic shaping, line-break parity, font fallback, or exact image DPI metadata.

## Next bounded probes

1. Trace `0x50976320`, `0x50975888`, and `0x5097734C` far enough to identify the bitmap-state copy/resize operation and its pixel-buffer ownership without inventing method names.
2. Resolve the two Canvas field/helper calls `0x0040544C` and `0x00405444` in the `ResizeBitmapCanvas` sequence.
3. Reconcile the native bitmap adjustment with the `ProcessWords` dimensions and source-DPI path before implementing a Linux rasterizer.
4. Keep the existing UNO Draw prototype as feasibility evidence only; do not wire it into automatic SignData graphic mutation until the native layout and occurrence-to-anchor joins are proven.

Static analysis only. No production code, package, installer, merge, or Release changed.
