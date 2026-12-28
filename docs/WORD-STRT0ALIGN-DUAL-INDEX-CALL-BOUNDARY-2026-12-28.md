# StrToAlign call-boundary and dual-index contract (2026-12-28)

## Scope

This note records the fresh exact-head trace from workflow run 52227171903 on commit 54ec80b7c718af9161f682799cfe398e79c10530. It is analysis/documentation only; no production mapping or image mutation is enabled.

## Exact native callsite

The sole direct caller of `StrToAlign` at `0x004C2EFC` is `GetCaptionItemFont`, at `0x004C2156`.

The call frame is:

- `EAX = ESI`: current `TWordViwer` instance.
- `ECX = EBX`: current outer loop index.
- `EDX = zero-extended byte [EBP-0x2A]`.
- Stack argument: address `[EBP-0x14]`, used as an output location after return.

Earlier in the same procedure, `[EBP-0x2A]` is assigned from `BL` at `0x004C201A`, on the branch where `[EBP-0xC8]` is nonzero. The procedure has nested loops and distinct counters; the register values must not be collapsed into a single signer ordinal. The safest description is an outer index plus a separately retained byte index.

Immediately after `StrToAlign` returns, `GetCaptionItemFont` passes the output at `[EBP-0x14]` to the Delphi dynamic-array length helper `0x004013E0`, then tests whether the resulting length is positive. Thus the output is a managed dynamic-array-like value, not a Boolean return or a filename.

## Downstream path-list processing

After the positive-length gate, `GetCaptionItemFont` reads an indexed string from the `TStringList` held at `[EBP-0x24]` using slot `+0x0C` and the outer index `EBX` (call at `0x004C224B`). That string is passed in `EDX` to `ProcessWords` at `0x004C2259`. The latter path continues through the previously documented native raster stage and `TImageEnIO.SaveToFileJpeg`.

The order matters: `StrToAlign` produces a nonempty dynamic-array result before the indexed path is fetched and processed. This is a gate/selection contract, but the present trace does not prove that the array element itself is a filename or identify its exact element semantics.

## What this establishes

1. `StrToAlign` is not an unused helper: it has one direct callsite in `GetCaptionItemFont`.
2. Its callsite receives two distinct index-like values: `ECX=EBX` and `EDX=byte [EBP-0x2A]`.
3. Its output is consumed as a dynamic array and checked for positive length.
4. Only after that gate does the caller fetch the outer-indexed `TStringList` item and pass it to `ProcessWords`.

## What remains unresolved

- Exact semantic names for the two index-like arguments and the dynamic-array element type.
- Whether the byte index is exactly a `signText` child ordinal in every branch; it is retained from a nested-loop byte, but should not be promoted to signer identity.
- The exact relationship between each array element and the subsequent path-list item.
- The exact Range-bound derivation for each `AddPicture` call and the final same-document Word InlineShape to Writer graphic-anchor crosswalk.
- Any production mapping from technical indices to a signer identity.

No image order, array order, path-list order, suffix, payload size, or technical index is accepted as signer identity. Writer graphic mutation remains disabled pending an explicit same-document field/anchor proof.

## Reproducible source artifacts

- Workflow run: https://github.com/meicamghe/EMWAT-Linux/actions/runs/52227171903
- Exact source commit: https://github.com/meicamghe/EMWAT-Linux/commit/54ec80b7c718af9161f682799cfe398e79c10530
- Trace archive artifact: 18021783453 (`emwat-signature-strtoalign-range-trace`)
- Relevant files: `StrToAlign-procedure.md`, `StrToAlign-callers.md`, `GetCaptionItemFont-StrToAlign-callsite.md`, and `GetCaptionItemFont-procedure.md`.
