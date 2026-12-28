# StrToAlign / ProcessWords: normalized XML strings and raster layout record

Date: 2026-12-28

Source evidence: GitHub Actions artifact `emwat-signature-strtoalign-range-trace`, run `52229042708`, source commit `26166dd8b13ae72a6ce134a942eb332797d66528`. The workflow completed successfully. This note records static disassembly and Delphi BPL import crosswalks; it does not claim runtime validation against a live Almas document.

## 1. Helper 0x00403230 is LowerCase

The Delphi package import crosswalk maps thunk `0x00403230` through IAT `0x0062F300` to:

`rtl230.bpl!@System@Sysutils@LowerCase$qqrx20System@UnicodeString`

In `StrToAlign`, calls at `0x004C34C8` and `0x004C3556` normalize two UnicodeString values with this helper. The resulting strings are stored in the current 0x20-byte dynamic-array record at offsets `+0x08` and `+0x0C`, respectively, using `UStrAsg` (`0x00401240`). The source values are obtained through the XML/interface access chain immediately preceding each call; the exact property names and business semantics of those interface slots remain unresolved.

This is a concrete case-normalization step in the native signature layout preparation. It must not be generalized into a claim that signer identity is case-insensitive: the two normalized strings' meanings have not yet been proven.

## 2. Record layout confirmed by helper crosswalk

The dynamic-array element stride is `0x20` bytes. The current trace establishes these fields:

| Offset | Observed operation | Safe interpretation |
|---|---|---|
| `+0x00`, `+0x04` | `UStrFromLStr` | Two UnicodeString destinations populated from AnsiString sources |
| `+0x08`, `+0x0C` | `UStrAsg` | Two UnicodeString fields; the traced StrToAlign branches store LowerCase results here |
| `+0x10`, `+0x14` | 32-bit writes | Scalar fields; semantics unresolved |
| `+0x18`, `+0x19` | byte writes, including constants 2 and 6 in one branch | Layout/control bytes; exact enum names unresolved |
| `+0x1C` | `UStrFromWStr` in StrToAlign; later `UStrAsg` in ProcessWords | UnicodeString field; source content and semantic name unresolved |

The layout is evidence of a mixed string/scalar/control record, not a signer ordinal. Neither byte fields nor array position may be used to infer which signer a record represents.

## 3. ProcessWords consumes more of the record than the earlier bounded trace showed

The expanded complete procedure is `0x004C4DBC–0x004C5CDB` (the earlier `0x004C57D3` endpoint was incomplete).

Observed operations include:

- At `0x004C4F72–0x004C4F85`, ProcessWords reads each record's `+0x1C` UnicodeString and passes it to a TStringList-shaped receiver through slot `+0x30`. The exact VMT member name is not independently crosswalked here.
- At `0x004C5076–0x004C5095`, it retrieves indexed strings from that list and assigns them back into record `+0x1C` fields via `UStrAsg`.
- At `0x004C524A–0x004C5278`, it passes record-indexed nested data and a per-record nested-array address to helper `0x004013D0`; exact helper semantics remain unresolved.
- At `0x004C5280`, `0x004C53D2`, `0x004C55ED`, and related sites, it reads record byte `+0x19` to select among layout/accumulation branches.
- At `0x004C54D3`, it reads record byte `+0x18` to select horizontal-position calculations.
- At `0x004C5489–0x004C54B9`, it retrieves nested strings/scalars and calls `TFont` construction helper `0x004C2B20`; then assigns the font to a Canvas and measures/draws text.
- At `0x004C559F`, the typed Canvas call remains identified as `TCanvas.TextOut(X,Y,Text)` from receiver type and Delphi register ABI.
- At `0x004C567B–0x004C5684`, the ImageEnIO instance saves the resulting bitmap as JPEG.

This confirms the array is an input to native text-layout/raster processing, not merely a boolean gate. It does not yet identify the exact semantic meaning of each record field or join an individual output JPEG to a specific Word field and Writer graphic anchor.

## 4. Call boundary

`GetCaptionItemFont` calls `StrToAlign` at `0x004C2156`. The returned dynamic array is passed as ECX to `ProcessWords` at `0x004C2259`, while EDX carries the selected temporary path retrieved from the signature-path TStringList. The array length is checked before the call.

The proven boundary is therefore:

`XML/interface-derived values → StrToAlign (including LowerCase normalization) → 0x20-byte records → ProcessWords(records + selected temporary path) → TBitmap Canvas text layout → ImageEnIO.SaveToFileJpeg`

The exact identity association and Word/Writer insertion destination remain open questions. Do not patch production image mapping until those joins are proven.

## 5. Next trace targets

1. Resolve the VMT receiver and semantic names for the XML getters feeding the two LowerCase calls.
2. Resolve `0x004013D0` and the nested-array element layout used by ProcessWords.
3. Identify the source and purpose of record `+0x1C` across the full StrToAlign and ProcessWords dataflow.
4. Continue the exact Word field → returned interface → image insertion → Writer graphic-anchor join.
