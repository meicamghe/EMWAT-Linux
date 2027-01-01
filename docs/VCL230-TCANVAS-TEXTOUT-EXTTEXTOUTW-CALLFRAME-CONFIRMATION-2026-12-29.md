# VCL230 TCanvas.TextOut direct GDI call-frame confirmation

- Repository: `meicamghe/EMWAT-Linux`
- Branch: `fix/signature-sign-data-path-contract-20261219`
- Evidence source commit: `4313b87ef5362119ba48cce9c196f50f33c4a4e7`
- Workflow run: `52606103267` (success)
- Artifact: `18179439707`
- Scope: static PE disassembly of the archived VCL230 package; no runtime behavior is inferred beyond the observed call chain.

## Result

The previously identified `TCanvas.TextOut` VMT slot `+0x90`, target `0x509705D4`, is now tied directly to **`gdi32.dll!ExtTextOutW`**.

This is stronger than import-table evidence: the target body itself calls the VCL230 thunk `0x50963278`, and that thunk jumps through IAT `0x50BED200` to `gdi32.dll!ExtTextOutW`.

## Call chain

1. `ProcessWords` calls Canvas VMT slot `+0x90` at `0x004C559F`.
2. VCL230 target `0x509705D4` is the implementation reached by that slot.
3. It reads Canvas state:
   - `[ebx+0x38]` into local `[ebp-0x0C]`;
   - `[ebx+0x18]` into local `[ebp-0x10]`.
4. It obtains the input string pointer from the TextOut argument and reads the Delphi UnicodeString length from the preceding length cell.
5. It calls `0x50961300`, whose thunk resolves to `rtl230.bpl!@System@@UStrToPWChar`, converting the UnicodeString to a wide-character pointer.
6. It pushes the prepared arguments and calls `0x50963278`.
7. `0x50963278` is an indirect-jump thunk to `gdi32.dll!ExtTextOutW`.
8. After drawing, the routine calls `0x5096FA04` twice. That helper performs a virtual call through Canvas slot `+0x8C`; its precise semantic name is not assigned here.
9. The routine then calls another Canvas virtual slot `+0x64` and exits with `ret 4`.

## Important boundaries

- The GDI draw primitive is confirmed as `ExtTextOutW`; it is not merely inferred from the package import table.
- The input to the GDI call is a Delphi UnicodeString converted by `UStrToPWChar`.
- This establishes a native Windows Unicode GDI text-output path in the reference implementation. It does **not** prove equivalent glyph shaping, bidi behavior, font fallback, clipping, or pixel parity in LibreOffice/UNO.
- It does not by itself identify the correct Linux renderer or justify a production renderer change.
- The separate `letterImages` TIFF pipeline remains distinct from the `signData` → `ProcessWords` → JPEG → Word InlineShape path.
- The `0x5096FA04` helper is only described by its observed slot `+0x8C` call; no speculative API name is assigned.

## Reproduction evidence

From `VCL230-TCanvas-slot-90-target-509705D4.md`:

```asm
5097062F  mov      eax, edi
50970631  call     0x50961300
50970636  push     eax
50970637  push     0
50970639  mov      eax, dword ptr [ebp - 0x10]
5097063C  push     eax
5097063D  mov      eax, dword ptr [ebp - 8]
50970640  push     eax
50970641  mov      eax, dword ptr [ebp - 4]
50970644  push     eax
50970645  mov      eax, dword ptr [ebp - 0xc]
50970648  push     eax
50970649  call     0x50963278
```

From `VCL230-internal-50963278.md`:

```asm
50963278  jmp      dword ptr [0x50bed200]
```

The resolved IAT target is `gdi32.dll!ExtTextOutW`.

## Consequence for the signature-image investigation

The rasterizer comparison now has a concrete Windows reference primitive: a VCL `TCanvas.TextOut` implementation that reaches `ExtTextOutW` with a wide-character string. Future Linux parity work should compare text placement, font metrics, clipping, and shaping against this call boundary, while preserving the existing per-path JPEG and Word InlineShape contract. No production code was changed by this trace.
