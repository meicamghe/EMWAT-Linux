# Native ProcessWords: confirmed Canvas.TextOut and caption raster layout (2026-12-27)

## Evidence

Source binary trace artifact `17960888363`, workflow run `52071890591`, source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`:

- `ProcessWords-call-boundary.md`, procedure `0x004C4DBC–0x004C57D3`.
- `GetCaptionItemFont-call-boundary.md`, call site `0x004C2259`.
- `helper-00404564.md`, `helper-0040455C.md`, `helper-00404574.md`, and `helper-00404654.md`, exact VCL BPL import thunks.

## Canvas method at VMT +0x90

The dispatch at `0x004C559F` can now be identified with high confidence as `TCanvas.TextOut(X, Y, Text)` from the receiver and argument ABI, rather than from a guessed symbol:

1. `TBitmap.GetCanvas` is called at `0x004C5594`; the returned Canvas object is in EAX.
2. The code reads its VMT into ESI at `0x004C559D`.
3. Immediately before the indirect call, ECX is restored from the stack as the first integer coordinate; EDX is loaded from `SI` as the second coordinate.
4. The caption string is pushed as the single stack argument at `0x004C555D` and remains on the stack through this call.
5. The call is `call dword ptr [esi + 0x90]` at `0x004C559F`.

This matches Delphi register-convention `TCanvas.TextOut(X, Y, Text)`: Canvas self in EAX, X/Y in ECX/EDX, and UnicodeString on the stack. The same loop calls the exact imported `TCustomCanvas.TextWidth(UnicodeString)` and `TextHeight(UnicodeString)` methods before placing the text. Therefore the native caption rasterizer is confirmed to draw text onto the bitmap Canvas, not merely to measure it.

## Confirmed rendering inputs and placement logic

- A new VCL `TBitmap` is created at `0x004C4ED4` and attached to `TImageEnIO` with `SetAttachedBitmap` at `0x004C4EE2`.
- Canvas font is assigned through exact import `TCanvas.SetFont(TFont)` at `0x004C50E0`.
- The loop extracts caption fragments from the in-memory caption structure and measures each fragment using `TextWidth` and `TextHeight`.
- It computes horizontal placement from the measured width, the current row/cell boundaries, a ten-pixel inset, and a per-item alignment/placement mode byte at caption-layout record offset `+0x18`.
- It computes vertical placement from measured height and the row's available height; one branch applies a floating-point scale factor read from constant `0x004C5BA4`.
- It draws each fragment through `TCanvas.TextOut` at `0x004C559F`, then increments the current horizontal position by the measured text width.
- The row/column loops update per-item layout extents using helper `0x004D2EB4`.
- Finally, `TImageEnIO.SaveToFileJpeg(WideString)` writes the composed bitmap at `0x004C5684`.

This is a concrete native caption-rendering algorithm and narrows the Linux parity work to font resolution, canvas metrics, line/row layout, alignment, and raster output.

## Output path boundary

`GetCaptionItemFont` calls `ProcessWords` at `0x004C2259`. Immediately before that call, at `0x004C224B`, it invokes slot `+0x0C` on the object in `[EBP-0x24]`, passing index EBX and an output string pointer `[EBP-0x10C]`. The same object is queried through slot `+0x14` for a count earlier in the loop. The object is constructed from class reference `[0x0062F810]` at `0x004C1AC2`; its concrete class and interface/property names are not yet established.

The returned indexed string is passed in EDX to `ProcessWords`. `ProcessWords` preserves entry EDX in `[EBP-0x1C]`, copies it into `[EBP-0xE4]`, and passes it to `TImageEnIO.SaveToFileJpeg`. This narrows the destination's origin to a caption-related indexed collection item supplied by `GetCaptionItemFont`; it is not constructed inside `ProcessWords`. The exact collection type, item semantics, and whether the value is a fully qualified filename or another path-like value remain unresolved. It is not the text value written by the separately traced Word `Field.Result.Text` path.

## Scope limits

This trace does not establish:
- exact font-family/size/style source or font fallback behavior;
- exact semantic names for caption layout record fields;
- how the resulting JPEG path is consumed by Word as a picture;
- a same-document join from this JPEG to a Writer graphic anchor;
- signer identity.

Keep Linux Writer graphic mutation fail-closed until those joins are proven. No application code was changed. No package or release was built.
