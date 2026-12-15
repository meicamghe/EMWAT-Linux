# SetFieldValue encoding transform and caller role — 2026-12-08

## Finding

`TWordViwer.SetFieldValue` at `0x004BFDB0` is a value-normalization
helper, not the Word/Writer document setter. Its TD32 signature is
`SetFieldValue(var TXmlWordConfigField, UnicodeString)`. The body compares
a configuration string against the exact markers `urlencoded` and
`base64`, then transforms the supplied UnicodeString into an output
string. If neither marker matches, it copies the input through unchanged.

## Branch behavior established by disassembly

| Marker | Branch | Observed transformation chain | Safe description |
|---|---|---|---|
| `urlencoded` at `0x004BFDE2` | equality branch | String conversion / decode helpers at `0x00455314`, `0x00401348`, `0x00403268`, `0x00401350` | URL-decoding/normalization path; exact character-set edge cases need runtime fixtures |
| `base64` at `0x004BFE49` | equality branch | Helpers at `0x00455108`, `0x004735D0`, then output assignment | Base64 decode path; malformed-input behavior needs runtime fixtures |
| any other marker | fall-through at `0x004BFE80` | `0x00403268` copies/converts input to output | Pass-through conversion |

The strings are confirmed by the extracted field-descriptor string inventory:
`0x004BFEE8 = urlencoded`, `0x004BFF0C = base64`.

## Caller context

The direct-call scan shows the main field-processing caller is
`GetDocFieldIndex` (`0x004C0550)), with callsites at:
- `0x004C0BA2`
- `0x004C0CE4`
- `0x004C0D98`

The same helper is also used by caption/print-option routines. This reuse
supports classifying it as a generic configured-value transform rather
than a Word field writer.

At `GetDocFieldIndex` callsite `0x004C0BA2`, the helper is invoked after
a COM interface call at `+0x50` and before a diagnostic/logging call.
At the other two callsites, it similarly transforms an intermediate
string before subsequent processing. The helper itself has no Word
`Document`, `Field`, `Range`, or LibreOffice UNO interface argument.

## Consequences for native bridge work

1. Preserve the configured encoding marker and apply its transformation
   before handing the value to the document-writing layer.
2. Do not treat `SetFieldValue` as evidence that the final Word field
   value was assigned.
3. Do not apply URL decode or Base64 decode globally; it is conditional
   on the field's own configuration marker.
4. Add fixtures for percent-encoded Persian UTF-8, plus signs, literal
   percent signs, Base64 Persian text, empty values, and malformed
   payloads before implementing the same behavior in Python/UNO.
5. Keep `letterId` separate from `LetterRegistrationNo`; no date
   reversal rule follows from this helper.

## Evidence boundary

Static disassembly and TD32 names only. The exact conversion semantics
inside the helper calls, error behavior, and encoding/locale assumptions
have not been runtime-tested. No production code or mapping changed.
