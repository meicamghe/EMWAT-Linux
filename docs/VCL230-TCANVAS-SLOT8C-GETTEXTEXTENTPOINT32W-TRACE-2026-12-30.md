# VCL230 TCanvas slot +0x8C: GetTextExtentPoint32W measurement trace (2026-12-30)

## Evidence

The candidate TCanvas VMT at `0x50969D60` remains unverified at symbol level: VCL230 has no TD32 symbols for this class. Its self-pointer, instance size `0x5C`, parent VMT `0x50968D18` (TCustomCanvas), and executable slot targets are mutually consistent.

Slot +0x8C contains `0x50970810`. The method saves the output-record pointer from ECX and UnicodeString from EDX; calls the Canvas virtual method at +0x2C with the byte flag at `0x50970860` (semantic name unresolved); clears two DWORDs in the output record; reads the managed UnicodeString length; converts the string to PWChar through `0x50961300` (`rtl230.bpl!@System@@UStrToPWChar`); and calls `0x50963338`. That thunk jumps through VCL230 IAT `0x50BED1A0`, resolved to `gdi32.dll!GetTextExtentPoint32W`.

The staged arguments are the HDC returned in ESI, PWChar, UTF-16 code-unit count, and output-record pointer. This is direct call-target and call-frame evidence that slot +0x8C obtains a Unicode text extent through Win32 GDI `GetTextExtentPoint32W`.

## Relation to slot +0x90

The same candidate VMT has slot +0x90 = `0x509705D4`. Its body converts Delphi UnicodeString to PWChar and calls `gdi32.dll!ExtTextOutW`. It then invokes helper `0x5096FA04` twice; that helper dispatches through receiver slot +0x8C and returns the first DWORD of the output record.

Thus the native caption rasterizer uses distinct operations: +0x8C measures text through `GetTextExtentPoint32W`; +0x90 draws text through `ExtTextOutW`. The helper's return of the first DWORD is consistent with the width component being consumed, but no formal Delphi method name is assigned and the second output DWORD is not semantically identified.

## Limits

The VMT candidate remains unverified at symbol level. The trace does not establish exact runtime HDC/font/flags/clipping/transforms, pixel equivalence with Linux, Persian/Arabic shaping, bidi behavior, glyph fallback, line-break parity, or the remaining signData segment → Word InlineShape → Writer graphic anchor mapping. No production renderer, decoder, payload gate, or Writer graphic mutation was changed.
