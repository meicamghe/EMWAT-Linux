# StrToAlign call-boundary and dual-input ProcessWords contract (2026-12-28)

## Scope
Fresh exact-head trace from workflow run 52227171903 on source commit 54ec80b7c718af9161f682799cfe398e79c10530. Analysis/documentation only; no production mapping or image mutation is enabled.

## Exact native callsite
The sole direct caller of `StrToAlign` at `0x004C2EFC` is `GetCaptionItemFont`, at `0x004C2156`.

Call frame:
- `EAX = ESI`: current `TWordViwer` instance.
- `ECX = EBX`: current outer loop index.
- `EDX = zero-extended byte [EBP-0x2A]`.
- Stack argument: address `[EBP-0x14]`, used as an output location after return.

Earlier in the same procedure, `[EBP-0x2A]` is assigned from `BL` at `0x004C201A`, on the branch where `[EBP-0xC8]` is nonzero. The procedure has nested loops and distinct counters; these register values must not be collapsed into a single signer ordinal.

Immediately after `StrToAlign` returns, `GetCaptionItemFont` passes the output at `[EBP-0x14]` to the Delphi RTL `DynArrayLength` helper at `0x004013E0`, then tests whether the resulting length is positive. The output is a managed dynamic-array value, not a Boolean return or a filename.

## Observed dynamic-array record layout
Inside `StrToAlign`, `DynArraySetLength` is called through helper `0x004013F0` at `0x004C320E`. The call uses:
- array output address: `[EBP+8]`
- element type-info pointer: `0x004B09B8`
- dimension count: `1`
- requested element count: `byte [EBP-0x0C] + 1`

The procedure indexes the returned array with a repeated `index * 0x20` address calculation. Observed writes/calls target these element offsets:
- `+0x00`, `+0x04`: helper `0x00401348` is called with each address and a source string value.
- `+0x08`, `+0x0C`: helper `0x00401240` is called with each address and a source value.
- `+0x10`, `+0x14`: 32-bit values are written directly.
- `+0x18`, `+0x19`: byte values are written directly.
- `+0x1C`: helper `0x00401350` is called with the element address and a source value.

This supports a 0x20-byte per-element record stride and a partially observed 32-byte layout. The field types/names are not assigned here: helper identities at 0x00401348, 0x00401240, and 0x00401350, plus the type-info block at 0x004B09B8, still need exact crosswalk. Do not treat the byte fields or record index as signer identity.

## Exact hand-off into ProcessWords
After the positive-length gate, `GetCaptionItemFont` reads an indexed string from the `TStringList` held at `[EBP-0x24]` using slot `+0x0C` and the outer index `EBX` (call at `0x004C224B`). It then calls `ProcessWords` at `0x004C2259` with two distinct inputs:
- `EDX = [EBP-0x10C]`: the retrieved path string.
- `ECX = [EBP-0x14]`: the dynamic-array result returned by `StrToAlign`.
- `EAX = ESI`: current `TWordViwer` instance.

This is stronger than a simple nonempty gate: the `StrToAlign` result is explicitly carried into the native raster routine alongside the selected temporary path. The earlier wording that left the array/path relationship wholly unconnected is superseded by this call-frame evidence.

The previously traced `ProcessWords` routine (`0x004C4DBC–0x004C57D3`) constructs a VCL `TBitmap`, draws caption text through `TCanvas.TextOut`, and saves through `TImageEnIO.SaveToFileJpeg`. The current evidence proves the dynamic-array object is passed as ECX into that routine; it does not yet decode the exact array element type or prove which element controls each drawn fragment/coordinate.

## Established
1. `StrToAlign` has one direct callsite in `GetCaptionItemFont`.
2. Its callsite receives two distinct index-like values: `ECX=EBX` and `EDX=byte [EBP-0x2A]`.
3. Its output is a managed dynamic array; `DynArrayLength` is checked for a positive value.
4. The array uses a 0x20-byte record stride, with observed writes/managed-string helper calls at offsets listed above.
5. The dynamic-array result is passed as `ECX` into `ProcessWords`.
6. A separately retrieved `TStringList` item is passed as `EDX` into the same `ProcessWords` call.
7. `ProcessWords` is the native bitmap/caption raster stage and saves a JPEG using `TImageEnIO.SaveToFileJpeg`.

## Unresolved
- Exact semantic names/types for the two index-like arguments and all fields in the 0x20-byte record.
- Exact type-info and helper crosswalk for the dynamic-array element record.
- Whether the byte index is exactly a `signText` child ordinal in every branch; it is retained from a nested-loop byte, but must not be promoted to signer identity.
- Exact mapping from dynamic-array elements to the caption fragments/coordinates drawn by `ProcessWords`.
- Exact per-path/per-array-element association to the later Word `Range.Get_InlineShapes → InlineShapes.AddPicture` result and final Writer graphic anchor.
- Any production mapping from technical indices to signer identity.

No image order, array order, path-list order, suffix, payload size, or technical index is accepted as signer identity. Writer graphic mutation remains disabled pending explicit same-document field/anchor proof.

## Reproducible source artifacts
- Workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/52227171903
- Exact source commit: https://github.com/meicamghe/EMWAT-Linux/commit/54ec80b7c718af9161f682799cfe398e79c10530
- Trace archive artifact: 18021783453 (`emwat-signature-strtoalign-range-trace`)
- Relevant files: `StrToAlign-procedure.md`, `StrToAlign-callers.md`, `GetCaptionItemFont-StrToAlign-callsite.md`, and `GetCaptionItemFont-procedure.md`.
