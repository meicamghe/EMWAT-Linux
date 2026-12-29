# SignData WrapText byte-set classifier trace — 2026-12-29

## Exact-head provenance

This note records the StrToAlign/WrapText and ImageEnIO artifact review associated with PR #81 head `7c3e098f8058b533b098be25a0df75eaa5200f8f`. It is analysis-only; no production code or rendering behavior was changed.

## Resolved helper identity

At `WrapText` callsites `0x004C4803` and `0x004C48A9`, the code calls helper `0x00403220`. Its PE disassembly is an indirect jump through IAT slot `0x0062F308`. The package import table resolves that slot to:

`rtl230.bpl!System.Sysutils.CharInSet(Byte, TSysCharSet)`

The decorated import signature encodes a byte-sized character argument (`br`), not a UnicodeString/code point parameter.

At both callsites the caller loads a UTF-16 code unit with `movzx eax, word ptr [...]` immediately before invoking the helper. Thus the value supplied to the byte-typed helper is not passed as a full Unicode code point; the helper's byte argument observes the low byte. This is a material width mismatch in the native classifier path.

## Exact set contents

The 32 bytes beginning at `0x004C49AC` (set A) decode as a 256-bit set containing:
- ASCII `A-Z` (0x41–0x5A)
- ASCII `a-z` (0x61–0x7A)

The 32 bytes beginning at `0x004C49CC` (set B) decode as:
- ASCII space (0x20)
- ASCII digits `0-9` (0x30–0x39)
- ASCII `A-Z` (0x41–0x5A)
- ASCII `a-z` (0x61–0x7A)

The sets are byte-oriented ASCII classes. They do not contain a Unicode Arabic/Persian alphabet range.

## Consequence for Arabic/Persian text

Because the caller supplies a UTF-16 code unit to a byte-typed classifier, membership can depend on the low byte rather than the actual character. Examples:
- U+0630 (`ذ`) has low byte 0x30, which is treated as ASCII digit `0` by set B.
- U+0641 (`ف`) has low byte 0x41, which is treated as ASCII letter `A` by set A.
- U+06A9 (`ک`) has low byte 0xA9, which belongs to neither ASCII set.

This proves that the native WrapText classification is not Unicode-aware at these callsites and can classify different Arabic/Persian letters inconsistently according to their low bytes. It does **not** by itself prove the full line-break outcome for every caption, nor does it establish bidi shaping, glyph order, or final pixel behavior.

## Implication for Linux parity

A Unicode-aware Linux word-break implementation would not automatically reproduce this native Windows classifier. However, copying the byte-truncation behavior blindly would preserve a likely native defect and may not be desirable. Before changing the Linux renderer, build a differential corpus from real caption inputs and compare:
1. UTF-16 code units and the low-byte class result;
2. native fragment/line records emitted by `WrapText`;
3. resulting JPEG dimensions and pixel output;
4. Writer placement separately from raster output.

No production change is authorized by this trace alone. Keep the current image mutation fail-closed until the field-to-JPEG-to-Writer mapping is independently proven.
