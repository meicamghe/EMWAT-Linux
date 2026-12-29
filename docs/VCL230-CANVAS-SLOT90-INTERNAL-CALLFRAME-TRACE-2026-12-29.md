# VCL230 Canvas slot +0x90 internal call-frame and follow-up trace — 2026-12-29

## Provenance

- PR #81 analysis branch: `fix/signature-sign-data-path-contract-20261219`.
- Base binary: archived `vcl230.bpl` extracted by the ImageEnIO helper workflow.
- ImageEnIO helper artifact: `18180936719`, workflow run `52604447384`.
- StrToAlign/WrapText artifact: `18180201577`, workflow run `52604447001`.
- Exact source revision represented by these current-head runs: `e42d884c4b03a8b2b31bf630a3025723119a9774`.
- The VCL230 Canvas VMT candidate and slot target are independently documented in `docs/VCL230-TCANVAS-VMT-SLOT90-TRACE-2026-12-29.md`.

## Callsite and receiver

In ScanRequestXML `ProcessWords`, the drawing call at `0x004C559F` loads the Canvas VMT and dispatches through slot `+0x90`:

```asm
004C5591  mov eax, [ebp-0x28]    ; TImageEnIO instance
004C5594  call 0x00404654       ; TBitmap.GetCanvas
004C5599  movzx edx, si
004C559C  pop ecx
004C559D  mov esi, [eax]
004C559F  call dword ptr [esi+0x90]
```

The VCL230 TCanvas candidate has method-table base `0x50969D60`; slot `+0x90` points to `0x509705D4`. This is a concrete Canvas virtual target, not a guessed application helper.

## Target entry and argument shape

The target `0x509705D4` has a normal method prologue and captures:
- `EAX` as the Canvas instance (`EBX`);
- `EDX` in local `[EBP-4]`;
- `ECX` in local `[EBP-8]`;
- the first stack argument `[EBP+8]` in `EDI`.

It then:
1. invokes Canvas virtual methods at offsets `+0x28`, `+0x2C`, and `+0x0C`;
2. conditionally calls internal helper `0x5096FA04`;
3. passes the stack argument through helper `0x50961300`;
4. calls internal helper `0x50963278` with several values including the captured coordinates/state;
5. calls `0x5096FA04` again and dispatches another Canvas virtual method at `+0x64`;
6. returns with `ret 4`.

This shape is consistent with a Canvas operation accepting a stack-passed string-like argument and coordinate/state values. It is not yet enough to assign a public Delphi method name.

## GDI naming boundary

The VCL230 package imports include `TextOutA`, `ExtTextOutW`, `GetTextExtentPoint32W`, `GetTextMetricsW`, `SetTextColor`, and related GDI APIs. Import presence is not proof that this target calls any one of them.

A follow-up workflow step has been added to disassemble the three internal VCL230 targets:
- `0x50961300`
- `0x50963278`
- `0x5096FA04`

The new trace is required to identify any direct or indirect GDI import calls. Until that result is available, retain the neutral label **TCanvas VMT slot +0x90 target**; do not relabel it `TextOut`, `TextRect`, or `ExtTextOutW`.

## Independent SignData selector and admission findings

The matching StrToAlign artifact independently confirms:
- the selected `signText` item index and the compact generated-JPEG path-list index are separate arguments to `StrToAlign`;
- the path list is compacted: only segments meeting the native `UStrLen >= 0x400` gate and successful `PrintWordDoc` results are appended;
- normal `PrintWordDoc` return is zero, and only zero-result paths are appended;
- the final no-separator remainder follows the same length and image-generation path;
- the original SignData segment ordinal, compact JPEG path index, selected signText index, source nested-child index, and compacted caption-record index must remain separate selectors.

These are selector/producer facts, not signer identity. A path's list position must not be used as a signer ID or original segment ordinal.

## Remaining proof and safety

- Disassemble the three internal VCL230 helpers and identify actual GDI calls.
- Confirm the exact Canvas draw method semantics and its coordinate/clip/font behavior.
- Compare native JPEG output and Linux rendering with a differential corpus, including Persian/Arabic captions and font fallback.
- Separately resolve the Word InlineShape/Range to Writer graphic-anchor mapping.

No production renderer/decoder change is made by this trace. The Linux image mutation path remains fail-closed until the document-field-to-Writer-anchor join is demonstrated. No package, installer, merge, or release is produced.


## Superseding clarification — Canvas slot +0x90 is TextOut-shaped and identified as TCanvas.TextOut

The neutral label above is intentionally superseded after reconciling this target with the earlier exact ProcessWords call-frame note, `docs/WORD-NATIVE-PROCESSWORDS-CANVAS-TEXTOUT-LAYOUT-2026-12-27.md`.

At `0x004C559F`, the Canvas receiver is returned by `TBitmap.GetCanvas`; the caption UnicodeString is already staged on the stack, while the two integer coordinate arguments are placed in ECX and EDX immediately before dispatch. This matches the Delphi register ABI for `TCanvas.TextOut(X, Y, Text)`. The same rendering loop measures that exact caption fragment with the imported `TCustomCanvas.TextWidth` and `TextHeight` calls before invoking slot `+0x90`. The VCL230 class/VMT scan then confirms that the concrete TCanvas slot target is `0x509705D4`.

Accordingly, the semantic method identity is **high-confidence `TCanvas.TextOut(X, Y, Text)`** from the call-frame/receiver ABI, not from the presence of a GDI import. The three internal helpers (`0x50961300`, `0x50963278`, `0x5096FA04`) still need disassembly to establish which GDI text API is ultimately invoked and how clipping, font state, and text flags are applied. Do not equate `TCanvas.TextOut` with a proven direct `ExtTextOutW` call until that helper trace completes.
