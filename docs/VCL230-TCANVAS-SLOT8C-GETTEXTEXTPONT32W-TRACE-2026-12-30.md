# VCL230 TCanvas slot +0x8C: GetTextExtentPoint32W measurement trace (2026-12-30)

## Scope and confidence

This note records the new trace for the method target stored at the candidate TCanvas VMT slot +0x8C. The VMT candidate at `0x50969D60` remains **unverified** because the archived VCL230 package has no TD32 symbols for this class. Its self-pointer, instance size (`0x5C`), parent VMT (`0x50968D18`, identified as TCustomCanvas), and executable slot targets are mutually consistent, but this is not equivalent to a symbol-confirmed class declaration.

## Target and direct API evidence

The candidate VMT slot +0x8C contains `0x50970810`. The method:

1. Saves the caller's output-record pointer from ECX and the UnicodeString argument from EDX.
2. Calls the Canvas virtual method at slot +0x2C, passing the byte flag at `0x50970860`. The semantic name of slot +0x2C is not assigned here.
3. Clears the two DWORDs in the output record.
4. Reads the UnicodeString length from the managed-string header (pointer minus four).
5. Converts the Delphi UnicodeString to a PWChar through `0x50961300` (`rtl230.bpl!@System@@UStrToPWChar`).
6. Calls `0x50963338`, a thunk that jumps through VCL230 IAT `0x50BED1A0`; the VCL230 import table resolves that IAT entry to `gdi32.dll!GetTextExtentPoint32W`.

The call arguments staged immediately before the thunk are the HDC returned in ESI, the PWChar, the UTF-16 code-unit count, and the output-record pointer. This is direct call-target and call-frame evidence that the slot +0x8C implementation obtains a Unicode text extent using the Win32 GDI `GetTextExtentPoint32W` API.

## Relation to the previously traced slot +0x90

The same candidate TCanvas VMT has slot +0x90 = `0x509705D4`. Its body converts a Delphi UnicodeString to PWChar and calls `gdi32.dll!ExtTextOutW`. It then invokes helper `0x5096FA04` twice; that helper dispatches through the receiver's slot +0x8C and returns the first DWORD of the output record.

The paired evidence therefore establishes two distinct operations in the native caption rasterizer:

- Slot +0x8C: text-extent measurement through `GetTextExtentPoint32W`.
- Slot +0x90: text drawing through `ExtTextOutW`.

The helper's return of only the first DWORD is consistent with the width component being consumed by the caller, but this note does not assign a formal Delphi method name to slot +0x8C or infer the meaning of the second output DWORD beyond the observed two-DWORD output record.

## What this proves—and does not prove

Proved at the PE call-target/call-frame level:

- The slot +0x8C candidate implementation uses `GetTextExtentPoint32W`.
- The slot +0x90 candidate implementation uses `ExtTextOutW`.
- Both methods operate on Delphi UnicodeString input converted to PWChar.
- The +0x90 drawing method calls the +0x8C measurement helper twice.

Not proved:

- Symbol-level identity of the candidate TCanvas VMT or formal Delphi method names.
- Exact HDC state, selected font, flags, clipping, transforms, or all GDI arguments at runtime.
- Pixel equivalence with the Linux renderer.
- Persian/Arabic shaping, bidi behavior, glyph fallback, or line-break parity.
- The remaining signData segment → Word InlineShape → Writer graphic anchor mapping.

No production renderer, decoder, payload gate, or Writer graphic mutation was changed as a result of this trace.
