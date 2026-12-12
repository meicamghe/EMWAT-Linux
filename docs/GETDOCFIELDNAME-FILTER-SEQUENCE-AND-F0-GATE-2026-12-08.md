# GetDocFieldName filter order and +0xF0 equality gate — 2026-12-08

## Scope and evidence

This note records the TD32 disassembly pass for
`TWordViwer.GetDocFieldName` at `0x004BB81C`, together with its direct
calls to `FillPrintOptionForm` and `FillPrintDocFields`. The relevant
instructions are present in the decoded portion of the procedure. The full
procedure is 0x954 bytes, of which the current Capstone trace decoded 1,317
bytes; this report makes no claim about the undecoded tail.

## Confirmed execution order

| VA | Instruction / call | Meaning supported by trace |
|---|---|---|
| `0x004BB894` | `call 0x004D1808` | Runs `FillPrintOptionForm` |
| `0x004BB8AE` | `call 0x004CB638` | Then runs `FillPrintDocFields` |
| `0x004BB99A` | load `[self+0x64]` | Begins examining the document-property map after both passes |
| `0x004BB99D` | `call 0x004D3F24` | Retrieves a map count/size value |
| `0x004BB9BB` | `call 0x004D4528` | Retrieves the current enumerated key |
| `0x004BB9C8` | `call 0x00403248` | Calls Delphi `System.SysUtils.CompareText` against `RtlDate` |
| `0x004BB9D1` | `mov byte ptr [self+0xF0], 1` | Sets the flag on the equal branch |
| `0x004BB9DE` | `call 0x004D45CC` | Advances the map enumerator |

The procedure initializes `self+0xF0` to zero at `0x004BB990`.
The comparison result is tested at `0x004BB9CD`; the nonzero branch skips
the flag write, while the zero/equal branch writes one. The loop then advances
the enumerator and repeats.

## Corrected gate semantics

The flag is enabled if at least one key still present in the
`TDocumentCProperty` map after **both** `FillPrintOptionForm` and
`FillPrintDocFields` compares equal to `RtlDate` under case-insensitive
`CompareText`.

This corrects two earlier assumptions:

1. The key condition is equality with `RtlDate`, not inequality.
2. The relevant key set is post-`FillPrintOptionForm` **and**
   post-`FillPrintDocFields`, because `GetDocFieldName` calls both before
   enumerating the map.

The `FillPrintOptionForm` body loops over a configuration-derived
list and calls the `+0x64` dictionary removal helper `0x004D3B78`.
`FillPrintDocFields` also contains repeated lookups and removal calls on the
same map. The exact business meaning of every removed key is not inferred.

## Code correction

`should_enable_native_special_field_transform()` was corrected to return
true when the supplied post-filter key collection contains `RtlDate`
case-insensitively. Regression tests now cover empty keys, exact/case-folded
`RtlDate`, unrelated keys, and mixed collections.

This helper remains a pure compatibility model. It is not connected to the
Writer open/update path, and the date/number transform remains disabled in
production until a sanitized matching Almas document + `wordConfig` fixture
establishes the Writer destination and expected visible output.

## Automated validation

The corrected predicate and bridge suite passed the GitHub Actions Python
regression run: **371 passed, 10 skipped, 359 subtests passed**. The Native
C++ regression suite also passed (5/5). This validates the Python predicate
and native helper contracts; it does not validate real Word/Almas template
behavior or Writer visual output.

## Evidence boundary

Static TD32 disassembly and direct callsite analysis only. No live Word,
Almas, LibreOffice, or Ubuntu document test was performed. No field mapping,
`letterId`, or `LetterRegistrationNo` semantics were changed.
