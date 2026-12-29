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


## GetCaptionItemFont path-list versus signText selector — exact call-frame proof

The exact `GetCaptionItemFont` procedure trace (`0x004C19C0–0x004C25xx`) resolves the two selectors passed to `StrToAlign` as genuinely independent:

1. A local `TStringList` is created at `0x004C1AC7`. Successful `PrintWordDoc` results are appended as temporary file paths through the list's `+0x3C` method callsites (`0x004C1C01` and `0x004C1CD2`).
2. The later path loop obtains list Count through slot `+0x14` at `0x004C207E`, resets `EBX` to zero at `0x004C2090`, and obtains the current path through slot `+0x0C` at `0x004C209F`.
3. Separately, the earlier XML scan saves the selected signText item index in local byte `[EBP-0x2A]` at `0x004C201A`.
4. At the `StrToAlign` call (`0x004C2156`), the caller sets `ECX=EBX` (current generated-path-list index) and `EDX=[EBP-0x2A]` (previously selected signText item index).

The registers are not aliases: between saving `[EBP-0x2A]` and the call, `EBX` is overwritten with an interface pointer and then reset to zero for the separate TStringList traversal. `StrToAlign` stores the two inputs separately (EDX in EBX; ECX in `[EBP-0x05]`).

Therefore:
- EDX selects the matched signText item.
- ECX selects the generated temporary-path list entry and its corresponding path-specific nested caption collection.
- The original child index within that nested collection remains distinct from the compacted non-empty caption-record index.

This proves the selector separation, but the TStringList itself stores filenames, not an explicit original Word Fields index. The exact reverse join from each compact path-list entry to the original Word field must be reconstructed from the successful `PrintWordDoc` producer order and its field index; it must not be inferred from the signData segment ordinal. No production mapping change is made here.


## SignData segment splitting and compact path index

The `GetCaptionItemFont` trace also identifies the native segment-splitting primitives and their source:

- The delimiter/separator is read from the current `IXMLFieldType` through interface slot `+0xB8`; the encryption selector is read through slot `+0xB4`.
- Helper `0x00401398` is an import thunk to `rtl230.bpl!System.Pos(UnicodeString, UnicodeString)`.
- Helper `0x00401388` is `rtl230.bpl!System.UStrCopy`.
- Helper `0x00401390` is `rtl230.bpl!System.UStrDelete`.

At the split loop, `Pos(separator, signData)` locates the next separator, `UStrCopy` extracts the current segment, and `UStrDelete` removes that segment plus its separator before the next iteration. Each extracted segment is passed to `SetFieldValue` with the field's encryption selector. The decoded UnicodeString is then checked with `UStrLen` against `0x400` before the print-to-image path proceeds.

The generated-path `TStringList` is therefore a compacted output list, not a direct alias for the original SignData segment sequence: segments that do not pass the native length gate or do not yield a path do not contribute a corresponding list item. The later `StrToAlign` ECX selector indexes this compacted path list, while the original segment ordinal must be retained separately to reconstruct the join.

The exact return polarity of the `PrintWordDoc` helper at `0x004C17CC` is being traced separately; this note deliberately does not label its Boolean result as success or failure yet. The Linux implementation must preserve an explicit `path_index -> original_segment_index` mapping rather than assume the two indices are identical.


## PrintWordDoc return polarity and path admission

The `PrintWordDoc` procedure at `0x004C17CC` is TD32-identified as `Createtiff.PrintWordDoc(UnicodeString)`. Its normal path leaves the result byte at zero. Its exception handler sets the result byte to `6` before unwinding. The caller at `GetCaptionItemFont` checks this result at `0x004C1BE1` and `0x004C1CB2`:
- result `0`: append the generated temporary path to the local `TStringList` via slot `+0x3C`;
- nonzero result: do not append that path.

This confirms the path list is compacted by both the native decoded-length gate and the `PrintWordDoc` return status. A faithful Linux mapping needs to retain each original segment ordinal only when its decoded UnicodeString length meets the native threshold and the corresponding PrintWordDoc-equivalent image generation succeeds. The compact path index is the ordinal in that filtered list.


The `PrintWordDoc` procedure's string crosswalk identifies the generated extension literal at `0x004C1924` as `.jpg`, and the adjacent status text at `0x004C193C` as `image file created.`. Thus the compact list is specifically a list of generated JPEG paths, not generic temporary file paths.


The final no-more-separator remainder follows the same path: it is passed through `SetFieldValue`, checked with `UStrLen` against `0x400`, and sent to `PrintWordDoc` only when the threshold is met. A shorter decoded value takes the diagnostic branch whose literal is `Image files have have invalid format, Length of buffer is : %d` at `0x004C2730`. Thus the split loop handles both delimited segments and the final tail; it does not silently drop the tail merely because no further separator exists.


## StrToAlign nested XML selector chain

A closer read of `StrToAlign` (`0x004C2EFC–0x004C436B`) shows why the direct-child parser is not yet a complete native mapping:

- It obtains the top-level collection from the WordViewer XML document at `self+0x40` through interface slot `+0xC0).
- It selects the signText item using the saved EDX selector through another `+0xC0) call.
- On that selected node it calls `+0xC4) to obtain a child collection.
- It uses the compact generated-path index (saved from ECX) through `+0xC4) on that collection to select a path-specific child node.
- It then traverses another nested collection and uses the separate source-child index (local `[EBP-0x0B]`) through `+0xC0) to select the caption child. The compacted non-empty caption-record index is maintained separately in `[EBP-0x0C]`.

The same procedure repeats this indexed collection access at several branches. Exact semantic names for these generated XML interface slots are still pending the IXMLFieldType/IXMLAttributeType accessor crosswalk; the note therefore records offsets and selector roles without assigning guessed property names.

The routine at `0x004C2B20`, TD32-named `TWordViwer.GetCaptionItems`, is not this XML enumerator: it copies an eight-DWORD `TCaptionItem` record and constructs font state. The XML traversal is in `StrToAlign`.

Consequently, parsing only the direct children of a signText node is provisional. The full structure is at least signText item → path-indexed child collection → source-child-indexed nested item. The Python helper now explicitly warns that its direct-child lookup is not yet the final native source-child mapping. No rendering or Writer mapping is allowed to rely on that provisional lookup.
