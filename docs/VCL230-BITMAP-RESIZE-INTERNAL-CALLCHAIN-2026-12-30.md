# VCL230 bitmap resize internal call chain — 2026-12-30

## Provenance

- Source head for the parent ImageEnIO/VCL crosswalk: `53b752d4e0a4d523c0786521a67daef46e2d5d1d`.
- Workflow run: `52686912947`; artifact: `18214970569`.
- Relevant artifact files: `VCL230-TBitmap-slot-6C-target-50978410.md`, `VCL230-internal-50976320.md`, and `VCL230-internal-50976F28.md`.
- The later exact-head workflow extension is run `52688010481` and is still in progress at the time of this note; it is intended to trace the internal helpers independently.

## Application entry

The exact TD32 symbol at `0x004C4D64` is `TWordViwer.ClearClipboard` (`0x004C4D64–0x004C4DB9`), and its only direct callsite is `ProcessWords` at `0x004C533D`. This procedure obtains the bitmap Canvas, performs two Canvas-state dispatches, and invokes bitmap VMT slot `+0x6C` at `0x004C4D9E`. The separate address `0x004C4D58` has been labelled `ResizeBitmapCanvas` by a raw VMT-pointer scan, but its exact procedure boundary and relation to the `ClearClipboard` entry are not yet reconciled; a dedicated exact-entry trace has been added to the workflow.

The candidate VCL230 `TBitmap` VMT is `0x5096C698`, and its `+0x6C` entry points to `0x50978410`. This VMT is a raw-layout candidate, not TD32-symbol verified.

## Target behavior and internal calls

The target `0x50978410` receives the bitmap in EAX, one requested value in EDX, and the other in ECX. It calls `0x50976F28`, reads the bitmap state record through `[self+0x28]`, and compares the two values against record offsets `+0x1C` and `+0x20`. If both match, it returns without the update branch. Although the surrounding call site is reached from `ProcessWords`, do not call this operation a resize or assign the two values as width/height until the `0x004C4D58` entry and VMT method identity are reconciled.

If either differs, it copies a 21-DWORD state record from `[record+0x18]`, stages the two requested values into the temporary record, and calls `0x50976320`. It then invokes bitmap VMT slot `+0x10`.

The helper `0x50976320`:
1. Copies the supplied 21-DWORD record to a local temporary buffer.
2. Calls `0x50976F18` on the bitmap receiver.
3. Normalizes/retains one of its input interface-like values using a comparison against global `0x50BD603C`, otherwise calling `0x50975EEC`.
4. Calls `0x50975888` with the temporary record, a receiver field at `[bitmap+0x2C]`, and the normalized inputs.
5. Saves the return value from `0x50975888`.
6. Calls `0x5097734C` with the receiver, saved return value, normalized interface-like value, a zero argument, a byte from `[bitmap-state+0x71]`, and the temporary record.
7. Has an exception-cleanup path that calls `0x5096DB48` and conditionally releases the saved result through `0x50963220`.

These callframes show that the slot is not merely assigning two integer fields: it delegates a larger bitmap-state update using a 21-DWORD record and two helper stages. The exact record type and method names remain unresolved.

## State cleanup helper

`0x50976F28` checks fields in the bitmap state record at offsets `+0x08`, `+0x14`, and `+0x6C`. When the latter pointer is nonzero and the earlier checks permit the branch, it calls `0x5096646C` with two zero arguments. It then saves the bitmap object's fields at `+0x10` and `+0x14`, temporarily clears both, invokes bitmap VMT slot `+0x5C` with the pointer at state-record offset `+0x6C`, and restores the saved fields in its cleanup path.

This is consistent with a guarded state/resource transition around the bitmap operation, but it does not identify the resource as a pixel buffer, device context, palette, or scanline allocation. Those labels remain unproven.

## What this adds to the rasterizer model

The chain now establishes:

```text
ProcessWords
  → TWordViwer.ClearClipboard (0x004C4D64; caller/argument semantics still under review)
  → candidate TBitmap VMT +0x6C
  → 0x50978410
      → 0x50976F28 (guarded state cleanup)
      → 21-DWORD state copy
      → 0x50976320
          → 0x50975888
          → 0x5097734C
      → TBitmap VMT +0x10
```

This is materially deeper than a two-dimension setter hypothesis. It still does not establish exact pixel-buffer allocation/copy semantics, color depth, alpha handling, clipping, DPI preservation, or output pixel parity. Do not assign source-level method names to these raw targets.

## Next bounded probes

1. Read the exact-head output of workflow `52688010481` for `0x50975888`, `0x5097734C`, and `0x5096646C`.
2. Resolve `0x50976F18`, `0x50975EEC`, and `0x5096DB48` only if their implementations are required to establish state ownership or exception cleanup.
3. Correlate the resulting bitmap dimensions/state with `ProcessWords`'s width, DPI, and line-layout inputs before implementing any Linux rasterizer.

No production code changed. No package, installer, merge, or Release was performed.


## Procedure-boundary correction (2026-12-30)

The earlier label `ResizeBitmapCanvas` for `0x004C4D64` is withdrawn. The exact TD32 symbol-index/procedure artifact identifies that entry as `TWordViwer.ClearClipboard`. The raw VMT-pointer scan separately reports a `ResizeBitmapCanvas` pointer at `0x004C4D58`; this may be an adjacent entry/alias, but that relationship is not yet established. The bitmap VMT +0x6C target behavior remains accurately described above, but its semantic method name and dimension interpretation are intentionally left unresolved until the exact `0x004C4D58` entry trace is available.
