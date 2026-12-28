# Native caption rasterization: TBitmap canvas drawing path (2026-12-27)

## Evidence

Static disassembly artifacts from workflow run `52071890591`, artifact `17960888363`, source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`:

- `ProcessWords-call-boundary.md`: procedure `0x004C4DBC–0x004C57D3`.
- `GetCaptionItemFont-call-boundary.md`: caller site `0x004C2259`.
- `helper-00404654.md`, `helper-00404574.md`, `helper-00404564.md`, `helper-0040455C.md`: exact VCL package import thunks.

## Confirmed bitmap construction and canvas setup

Inside `ProcessWords`:

1. `0x004C4EC0–0x004C4EC5` constructs `TImageEnIO` (package import identity).
2. `0x004C4ECF–0x004C4ED9` constructs a VCL `TBitmap` via class reference `[0x0062FB48]`; the returned object is retained at `[EBP-0x28]`.
3. `0x004C4EDC–0x004C4EE2` attaches that bitmap to the same `TImageEnIO` instance through the exact package method `TImageEnIO.SetAttachedBitmap(TBitmap)`.
4. The bitmap's canvas is obtained through `vcl230.bpl!TBitmap.GetCanvas` at calls including `0x004C50D6`, `0x004C5242`, and the repeated drawing loop.
5. The code sets canvas font using `vcl230.bpl!TCanvas.SetFont(TFont)` via thunk `0x00404574` at `0x004C50E0`.
6. The code queries text dimensions through exact VCL imports `TCustomCanvas.TextWidth(UnicodeString)` (`0x00404564`) and `TCustomCanvas.TextHeight(UnicodeString)` (`0x0040455C`). These are used repeatedly to calculate wrapping and placement.
7. The loop obtains caption/string fragments from the in-memory caption structure, measures them, computes X/Y positions, and dispatches a Canvas VMT method at `0x004C559F` with the Canvas receiver, two register-passed coordinate-like values, and a stack string argument. This is consistent with a text-render operation, but the VMT slot identity itself is not yet independently crosswalked; this note does not label it as `TextOut`.
8. At `0x004C567B–0x004C5684`, the same ImageEnIO instance calls exact package method `TImageEnIO.SaveToFileJpeg(WideString)` with the path in `[EBP-0xE4]`.

The source therefore establishes a real native rasterization stage: a fresh TBitmap canvas is configured with a font, caption strings are measured and placed, a canvas drawing dispatch receives those strings and coordinates, and ImageEnIO saves the attached bitmap as JPEG.

## Relationship to GetCaptionItemFont

`GetCaptionItemFont` calls `ProcessWords` at `0x004C2259`. Immediately before that call it passes:

- EAX = the current viewer instance (`ESI`);
- EDX = the value in `[EBP-0x10C]`, produced by the preceding interface call at `0x004C224B`;
- ECX = `[EBP-0x14]`;
- one stack argument = `[EBP-0x28]`.

Within `ProcessWords`, EDX is retained as `[EBP-0x1C]` and later copied to the output-path local `[EBP-0xE4]` before `SaveToFileJpeg`. Thus the caller-provided EDX value is the generated JPEG destination path, not evidence of a Word field's displayed text. The exact semantic name and origin of the interface-produced path value still need resolving.

## Consequence for the Linux signature-image work

This narrows the native parity target substantially. Linux cannot treat the decoded `signData` segment as the final displayed graphic merely because native code stages it with a `.jpg` suffix. The native path subsequently uses caption/font data to construct a TBitmap canvas and saves a new JPEG. The rendering inputs, font selection, line wrapping, alignment/placement, and generated path must be understood before implementing an equivalent transformation.

This still does **not** prove:
- the identity of the Canvas VMT method at `+0x90`;
- the exact semantic name/source of the output-path string returned by the interface call;
- how the resulting JPEG path is consumed by Word's field/document pipeline;
- a same-document mapping from that output to a Writer graphic anchor;
- signer identity.

Keep `_apply_staged_signature_graphics` fail-closed. No application code was changed by this trace. No package or release was built.

## Follow-up: constructor helper and bitmap-source boundary (2026-12-28)

The follow-up call-boundary trace resolves the constructor wrapper used at the bitmap creation site:
- `0x004C4ED4` loads class reference `[0x0062FB48]` and calls `0x00404614`; the helper thunk resolves through IAT `0x0062FAA0` to `vcl230.bpl!TBitmap.Create`. The returned TBitmap object is stored in `[EBP-0x28]`.
- The same object is passed to `TImageEnIO.SetAttachedBitmap(TBitmap)` at `0x004C4EE2`.
- The direct `ProcessWords` call graph contains no identified `TBitmap.LoadFromFile/LoadFromStream` or `TImageEnIO.LoadFromFile` call. The constructor thunk is specifically `TBitmap.Create`, not a loader. This is evidence against assuming that the staged raw `signData` file is loaded as the bitmap source, but it does not exclude a helper-side copy/assign path.
- `ProcessWords` also calls helper `0x004C4D64` at `0x004C533D`; this helper obtains bitmap graphics/font state and dispatches a graphics virtual method at `+0x6C`. Its receiver and method name are not yet proven.
- The Canvas drawing dispatch at `0x004C559F` remains a separate unresolved VMT call at `+0x90`.

A focused VMT trace now covers `TBitmap`, `TCanvas`, and `TFont` in addition to the XML/list classes. Until those slots are resolved, describe this as a caption-rasterization path with unresolved source-pixel provenance, not as proof that the bitmap is blank or that it contains the original signer image.


## Correction — native source image is loaded before caption rendering (2026-12-28)

The later exact dynamic-method crosswalk in `WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md` supersedes any earlier statement in this document that the staged file is not loaded by `ProcessWords`. At `0x004C4EFE`, the code dispatches dynamic method ID `-20` on the `TImageEnIO` instance with the current path as a WideString. The RTL dispatcher thunk resolves to `@System@@CallDynaInst`; the ImageEn dynamic-method signature crosswalk identifies this call as `TImageEnIO.LoadFromFileAuto(const FileName: WideString): Boolean`. It occurs after `TBitmap.Create` and `TImageEnIO.SetAttachedBitmap(TBitmap)`, and before caption drawing and `SaveToFileJpeg`. Therefore the source file at the accepted signData path is loaded into the attached bitmap before the caption overlay; the output JPEG is then saved to that same path. The earlier conclusion that the bitmap was merely a fresh caption canvas with unresolved source pixels is withdrawn.

This correction establishes the native input-load stage, not Linux ImageEnIO parity, pixel-identical rendering, signer identity, or the accepted-path occurrence → Word InlineShape → Writer graphic-anchor mapping. Production Writer mutation remains fail-closed.

### Exact VCL package import crosswalk

The BPL helper trace (artifact `18045400915`) resolves the graphics constructors/accessor used by the caption path:
- `0x00404614` → IAT `0x0062FAA0` → `vcl230.bpl!TBitmap.Create`.
- `0x00404654` → IAT `0x0062FA80` → `vcl230.bpl!TBitmap.GetCanvas`.

The callsite `0x004C4ED4` creates the bitmap, and `0x004C4EE2` attaches it to ImageEnIO. The later Canvas dispatch at `0x004C559F` uses VMT slot `+0x90` with X/Y and a UnicodeString argument, matching the `TCanvas.TextOut(Integer,Integer,string)` signature. Treat that as a signature-level method crosswalk; the exact external VCL VMT slot table is not present in the EmwatMethods BPL itself.
