# StrToAlign caption-record layout and dual-index contract — 2026-12-28

## Source and reproducibility

- Repository: `meicamghe/EMWAT-Linux`
- Feature branch: `fix/signature-sign-data-path-contract-20261219`
- StrToAlign trace workflow: `52251699904`
- Trace head: `356de87a0ee576904f1b2770e06fc32e0fab8d86`
- StrToAlign artifact: `18032581904` (`emwat-signature-strtoalign-range-trace`).
- RTL helper crosswalk workflow: `52251699920`
- RTL helper crosswalk head: `356de87a0ee576904f1b2770e06fc32e0fab8d86`
- RTL helper artifact: `18031528127` (`emwat-wordxp-com-helper-trace`).
- Primary trace files: `StrToAlign-procedure.md`, `GetCaptionItemFont-StrToAlign-callsite.md`, `GetCaptionItemFont-procedure.md`, `ProcessWords-procedure.md`.
- Helper crosswalk: `runtime-helper-windows.md`.
- TCaptionItem consumer trace workflow: `52252634021`
- Consumer trace head: `0ec97246d1a2d4a30df033f53f666b20c0f4ef13`
- Consumer trace artifact: `18032407737` (`emwat-captionitem-record-contract`), containing `procedure-004C2B20.md` (`GetCaptionItems`), `procedure-004C436C.md` (`EmbedTextToImage`), and the symbol index.
- Dynamic-array RTTI trace workflow: `52252960823`
- RTTI trace head: `0703aeeb332519e6be336ad14e52cbc160878ad9`
- RTTI trace artifact: `18034130000` (`emwat-signature-strtoalign-range-trace`), including raw record TypeInfo at `0x004B08AC` and dynamic-array TypeInfo at `0x004B09B8`.
- Earlier RTTI trace artifact: `18033615766` (`emwat-signature-strtoalign-range-trace`), including the initial `TCaptionItems` and `TDirection` raw TypeInfo dump.
- Alignment-token trace workflow: `52254288156`
- Alignment-token trace head: `3896dda80614619173dec03707daf02ad1befbaa`
- Alignment-token artifact: `18034095533`, containing `TCaptionItem-style-string-constants.md` with the six exact Align/VAlign tokens.

The field-reference scan returned zero class methods for `TCaptionItem`; that is expected for a record type and is not evidence that the record has no fields.



This is static x86/Delphi evidence. It does not substitute for a same-document Word/Writer runtime fixture.

## Two independent indices at the StrToAlign boundary

At the `GetCaptionItemFont → StrToAlign` callsite `0x004C2156`:

- ECX is loaded from EBX, the current accepted temporary-path loop index.
- EDX is loaded from the byte at `[EBP-0x2A]`, which is selected from the matched `signText` XML child lookup.
- EAX is the viewer/object argument.

At `StrToAlign` entry (`0x004C2EFC`):

- `[EBP-0x5]` receives CL, i.e. the accepted-path index from ECX.
- EBX receives EDX, i.e. the selected source XML child index.
- ESI receives EAX, the viewer/object argument.

The body uses these separately while traversing XML interfaces: it obtains XML objects through the viewer's `+0x40` root-interface member, then applies the two index values in separate interface calls. Neither value is a signer number or a Writer/Word field ordinal.

## Caption output record size and observed fields

The dynamic-array output built by `StrToAlign` is addressed with a 0x20-byte record stride. The disassembly repeatedly computes `index * 4` and then uses an x86 scaled index of 8, i.e. `index * 0x20`. `ProcessWords` uses the same stride when reading these records. Raw Delphi RTTI at `0x004B09B8` independently identifies the array as `TCaptionItems`, with element size `0x20` and element-type information pointer `0x004B08AC`. This confirms the 32-byte stride from type metadata, not just address arithmetic.

Observed record offsets:

| Offset | Observed operation | Safe conclusion |
|---|---|---|
| `+0x00` | Passed as the destination to thunk `0x00401348`, resolved to `rtl230.bpl!@System@@WStrToPWChar` | `fontNameRTL` (WideString in the native record) |
| `+0x04` | Same `WStrToPWChar` conversion pattern as `+0x00` | `fontNameLTR` (WideString in the native record) |
| `+0x08` | Written by thunk `0x00401240`, resolved to `rtl230.bpl!@System@@UStrAsg` | `fontStyleRTL` (UnicodeString) |
| `+0x0C` | Written by the same `UStrAsg` thunk | `fontStyleLTR` (UnicodeString) |
| `+0x10` | A dword returned by an XML interface call through slot `+0xB4` is stored here | `fontSizeRTL` (Integer) |
| `+0x14` | A second dword returned by an XML interface call through slot `+0xB4` is stored here | `fontSizeLTR` (Integer) |
| `+0x18` | Byte value written by StrToAlign; ProcessWords branches on it for horizontal placement | `Align` enum byte: right=1, center=2, left=3 |
| `+0x19` | Adjacent byte value written by StrToAlign; ProcessWords reads it in vertical placement/geometry branches | `VAlign` enum byte: top=4, middle=5, bottom=6 |
| `+0x1C` | ProcessWords reads it as the caption string; StrToAlign compares it through `rtl230.bpl!@System@@WStrEqual` | `Text` (UnicodeString) |

The occupied offsets and semantic names are now confirmed by the raw Delphi `TCaptionItem` record RTTI at `0x004B08AC`; the enum ordinals are independently confirmed by the native string-to-byte converter and its decoded constants.

## Direction-specific font selection and scaling

The native `GetCaptionItems` routine is `0x004C2B20–0x004C2D27`. It copies the 0x20-byte `TCaptionItem` record, creates a VCL `TFont`, and selects the LTR fields only when the direction enum is exactly `2`; direction values `0` (unknown) and `1` (RTL) use the RTL fields.

The VCL package import crosswalk resolves the relevant calls:

| Thunk | Imported method |
|---|---|
| `0x004044FC` | `TFont.Create` |
| `0x0040450C` | `TFont.SetName` |
| `0x0040451C` | `TFont.SetSize` |
| `0x00404514` | `TFont.GetSize` |
| `0x00404524` | `TFont.GetStyle` |
| `0x0040452C` | `TFont.SetStyle` |
| `0x00403230` | RTL `LowerCase(UnicodeString)` |
| `0x00401398` | RTL `Pos(UnicodeString, UnicodeString, Offset)` |

The actual callsites select the direction-specific font name, size, and style string. An empty font name is replaced with `Tahoma`. A zero font size is replaced with `8`; the selected size is multiplied by the ProcessWords scale and passed through Delphi `System.Round` before `TFont.SetSize`.

The style string is lowercased and searched with RTL `Pos` (starting at offset 1), so style tokens are case-insensitive substrings, not exact whole-string matches. The native VCL style bits are ORed into the current `TFont.Style` value:

| Token | VCL style bit |
|---|---:|
| `bold` | `0x01` |
| `italic` | `0x02` |
| `underline` | `0x04` |
| `strikeout` | `0x08` |

A pure Python mirror, `resolve_sign_text_font_settings()`, implements the native direction choice: only enum value 2 selects LTR; unknown (0), RTL (1), and other values select RTL. It also mirrors Tahoma/8 defaults, scale multiplication with ties-to-even rounding, and case-insensitive substring style flags. Focused tests cover RTL/LTR selection, the unknown-direction RTL fallback, all four style flags, and rounding. This helper is metadata-only; it is not yet connected to a Linux rasterizer or Writer graphic mutation.

## Alignment string-to-enum conversion

The TD32 symbol at `0x004C2DE0` is named `GetImageResolution`, but its actual body in this call path is a string-to-byte alignment enum mapper. Each token check calls thunk `0x00403248`, which jumps through IAT `0x0062F2F4`. The Delphi BPL `.idata` package-descriptor crosswalk for the exact input binary resolves that IAT slot to `rtl230.bpl!@System@Sysutils@CompareText`. The helper therefore performs case-insensitive exact string comparison: a zero return means equal, and the caller then returns that token's ordinal. It does not perform substring matching.

The exact token checks are in this order, and return the listed ordinal (or 0 when no exact case-insensitive token matches):

| Token | Enum value | Field |
|---|---:|---|
| `right` | 1 | Align |
| `center` | 2 | Align |
| `left` | 3 | Align |
| `top` | 4 | VAlign |
| `middle` | 5 | VAlign |
| `bottom` | 6 | VAlign |

`StrToAlign` calls it for both horizontal and vertical values and stores the returned byte at `+0x18` (`Align`) and `+0x19` (`VAlign`), respectively. When no value is present, it writes defaults `Align=2` (center) and `VAlign=6` (bottom). An unknown token produces zero. The literal strings are decoded from the binary at `0x004C2E70` through `0x004C2EEC`; the TD32 routine name is not used as semantic proof.

A pure Python mirror, `resolve_sign_text_alignment_values()` in `python/src/emwat_linux/word_assets.py`, now implements the same case-insensitive exact comparison, absent-value defaults, and unknown-value result. Tests cover upper-case tokens and reject substring-only values such as `left-right` and `bottom-middle`. The helper is metadata-only and is not wired to rasterization or Writer graphic mutation.

The exact binary used for the package import crosswalk is `analysis-input/EmwatMethods.bpl1`, Git blob SHA `9b1943c6f9bef982e93bb635f7db6ef732e56d36`. The `.idata` descriptor walk identifies `0x0062F2F4` as an IAT entry under `rtl230.bpl`, with import name `@System@Sysutils@CompareText$qqrx20System@UnicodeStringt1`.

## High-confidence semantic field grouping from the typed consumer

The separate `GetCaptionItems` consumer at `0x004C2B20` copies exactly eight dwords from a `TCaptionItem` record and uses the `TDirection` argument to select one of two parallel font-property groups:

- The first/second dword pair at `+0x00` and `+0x04` is used as the direction-selected font name.
- The UnicodeString pair at `+0x08` and `+0x0C` is used as the direction-selected font style. The consumer compares the selected style string against four static constants and sets the corresponding TFont style flags.
- The dword pair at `+0x10` and `+0x14` is passed to the font-size setter for the selected direction.
- The bytes at `+0x18` and `+0x19` are produced by separate calls to helper `0x004C2DE0`, after the respective XML values are converted through `WStrToPWChar`; ProcessWords reads them for horizontal and vertical placement. Exact tokens and enum ordinals are listed above.
- The string at `+0x1C` is read by ProcessWords as the caption text.

The raw Delphi RTTI dump at `0x004B09B8` also contains the `TDirection` enum TypeInfo at `0x004B0A80`. Its enumerators are ordered `dUknown=0`, `dRTL=1`, and `dLTR=2` (the binary spells the first name `dUknown`). The `GetCaptionItems` branch compares the direction with `2`; therefore value `2` selects the second/LTR member of each pair, while `dRTL` and `dUknown` select the first/RTL member.

The raw Delphi record RTTI at `0x004B08AC` identifies the type as `TCaptionItem`, gives record size `0x20`, and lists all nine field names with exact offsets and type-info pointers:

| Offset | RTTI field name | Type-info pointer | Native type |
|---|---|---:|---|
| `+0x00` | `fontNameRTL` | `0x0062EEC4` | UnicodeString |
| `+0x04` | `fontNameLTR` | `0x0062EEC4` | UnicodeString |
| `+0x08` | `fontStyleRTL` | `0x0062EEC4` | UnicodeString |
| `+0x0C` | `fontStyleLTR` | `0x0062EEC4` | UnicodeString |
| `+0x10` | `fontSizeRTL` | `0x0062EF04` | Integer/dword |
| `+0x14` | `fontSizeLTR` | `0x0062EF04` | Integer/dword |
| `+0x18` | `Align` | `0x004B0848` | Shared alignment enum |
| `+0x19` | `VAlign` | `0x004B0848` | Shared alignment enum |
| `+0x1C` | `Text` | `0x0062EEC4` | UnicodeString |

The record RTTI also lists five managed UnicodeString fields at offsets `0x00`, `0x04`, `0x08`, `0x0C`, and `0x1C`. This is direct field-name/type metadata, not merely an inference from the consumer or Python parser.

This exactly matches the independent Python signText metadata model (`font_name_rtl/ltr`, `font_style_rtl/ltr`, `font_size_rtl/ltr`, `align`, `valign`, `text`). The native `TDirection` enum and consumer branch establish the RTL/LTR selection order.

The same consumer applies the floating-point scale parameter to the selected font-size dword before setting the font size. If the selected size resolves to zero, it substitutes a default size of 8. If the selected font-name field is empty, it substitutes `Tahoma`.

Style handling is string-driven, and the constant-decoding trace resolves the exact values:

| Caption style token | TFont style bit |
|---|---:|
| `bold` | `0x01` |
| `italic` | `0x02` |
| `underline` | `0x04` |
| `strikeout` | `0x08` |

The native code searches the selected style string for each token and ORs the corresponding bit into the TFont style set. These are the observed values from the binary's static constants, not assumed VCL defaults.

## Compact output index is a third coordinate

`StrToAlign` maintains `[EBP-0x0C]` as its compact output-record index. It increments this byte after emitting a non-empty caption record. This is distinct from both inputs:

1. accepted temporary-path index (ECX / `[EBP-0x05]`);
2. original selected signText child index (EDX / EBX);
3. compact non-empty caption-record index (`[EBP-0x0C]`).

Empty caption entries can therefore be skipped in the compact output without shifting the original XML child index. None of these indices is a signer identity.

## ProcessWords consumption

`ProcessWords` (`0x004C4DBC–0x004C5CDB`) receives:

- ECX: the caption-record dynamic array;
- EDX: the current path string;
- EAX: the viewer/object argument.

It indexes the same 0x20-byte caption records. It reads the string at `+0x1C` and the two control bytes at `+0x18` and `+0x19` in its text/geometry preparation loops. It then invokes native helpers including `0x004B02FC`, `0x004B0304`, and `0x004B030C`. Their complete input/output and file-format contracts remain unresolved; this record trace does not prove which helper writes the final JPEG or how that path is returned to the AddPicture collection.

## Remaining unknowns

- Exact Delphi record type name and semantic names for offsets `+0x00` through `+0x1C`.
- Exact type/meaning of the two control bytes at `+0x18` and `+0x19`.
- Full contracts of helpers `0x004B02FC`, `0x004B0304`, and `0x004B030C`.
- Whether ProcessWords' output path is inserted into the collection later enumerated by `GetXmlFieldInfo` for `InlineShapes.AddPicture`.
- Same-document association of each AddPicture InlineShape with a Writer graphic anchor.
- Signer identity; no inference is allowed from either index or record order.

Production Writer graphic mutation remains disabled. No final Linux package, offline installer, or release is built.
