# Native caption font construction and text-layout inputs (2026-12-27)

## Evidence

Static trace artifact `17960888363`, workflow run `52071890591`, source head `2bea60f1da1e3cbe303890a79a92e04cd008990a`:

- `ProcessWords-call-boundary.md`, `0x004C4DBC–0x004C57D3`.
- `helper-004C2B20.md`, `0x004C2B20`.
- `caption-and-raster-string-constants.md`.

## Font object construction

`ProcessWords` calls `0x004C2B20` before drawing each caption fragment. The helper receives a pointer to a 32-byte caption-layout record in EDX, a mode byte in ECX, and a floating-point scale factor as its stack argument.

The helper:

1. Constructs a VCL `TFont` object.
2. Selects one of two name/size pairs from the caption record based on whether the mode byte equals 2. This is a concrete two-branch RTL/LTR-style selection mechanism, but the record offsets are not assigned semantic names here.
3. If the selected font-name string is empty, uses the literal fallback `Tahoma`.
4. Reads optional style strings and checks exact literals `bold`, `italic`, and `underline`; matching flags are ORed into the font style.
5. Reads the current font size. If it is zero, substitutes 8. It multiplies that integer size by the supplied floating-point scale factor, converts the result to an integer, and sets the font size.
6. Returns the configured font object to the caller, which assigns it to the bitmap Canvas using the exact VCL import `TCanvas.SetFont(TFont)`.

This proves the native rasterizer does not simply use a fixed font. It constructs a font per caption/layout mode, with a Tahoma fallback, optional bold/italic/underline/strikeout flags, and a scaled point-size-like integer passed to VCL.

## Text layout

After font assignment, `ProcessWords` measures each text fragment with VCL `TCustomCanvas.TextWidth(UnicodeString)` and `TextHeight(UnicodeString)`. It computes the drawing position and calls `TCanvas.TextOut(X,Y,Text)` at `0x004C559F`. The current horizontal cursor advances by the measured width. The vertical coordinate uses row height and a scale calculation based on the floating-point constant at `0x004C5BA4`.

## Linux parity implications

A correct Linux equivalent must use the selected RTL/LTR font name (including the Tahoma fallback), preserve style flags, apply the native scale factor, and measure text with metrics compatible with the target font. A generic default font or direct insertion of the staged source bytes cannot reproduce this rasterization.

## Limits

The 32-byte record's mode-byte semantics, source of the scale factor, precise pixel/DPI relationship, and font fallback behavior across Windows/LibreOffice remain unresolved. Its RTTI field offsets are separately documented in `WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md`. Do not equate the per-fragment mode byte to RTL or LTR beyond the observed two-pair selection. No signer identity or Word-to-Writer image anchor mapping is established.

No application code was changed. No package or release was built.


## 2026-12-29 correction: fourth native font-style flag and enum

The refreshed complete `GetCaptionItems` disassembly (`0x004C2B20–0x004C2DDF`, workflow run `52527656538`) adds a fourth explicit style lookup omitted from the earlier summary: `strikeout`. The routine checks the exact string keys `bold`, `italic`, `underline`, and `strikeout`; when present, it ORs the corresponding style bit into the current font-style byte. The observed bit values are 1, 2, 4, and 8 respectively. The selected font-name fallback remains `Tahoma`; a zero font-size is replaced by 8 before multiplication by the supplied scale and Delphi integer rounding.

The `TDirection` RTTI enum is separately confirmed as `dUnknown=0`, `dRTL=1`, `dLTR=2`. `GetCaptionItems` chooses the alternate font name/size pair only when its mode byte equals 2; all other values use the first pair. The mapping of those record offsets to named RTTI properties is not yet fully proven, so the enum confirmation must not be used to overstate the exact field-offset mapping.


## 2026-12-29 documentation consistency check

The complete style-key trace and focused regression `test_native_font_style_words_are_case_insensitive_substrings` establish all four native style keys: `bold`, `italic`, `underline`, and `strikeout` (bits `0x01`, `0x02`, `0x04`, `0x08`). Earlier wording that listed only bold/italic/underline was incomplete and is corrected above. The focused regression also confirms the `dUnknown=0` fallback selects the RTL triplet in the current resolver; see `test_native_font_defaults_and_unknown_direction_select_rtl`. This does not resolve the caller-side semantic mapping of the incoming direction argument, so do not infer direction from a Word Fields index.
