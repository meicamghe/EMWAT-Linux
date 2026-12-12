# FillImageField COM dispatch and dataflow boundary — 2026-12-08

## Scope

This note narrows what can safely be claimed from the archived TD32/Capstone
trace of `TWordViwer.FillImageField` at `0x004BC30C`. It follows the
`text/plain` dispatcher correction and deliberately separates field reads,
custom-property access, state changes, logging, and actual value writes.

Evidence inputs:
- artifact `15467540277`, `procedure-004BC30C.md` and
  `field-processing-strings.md`;
- artifact `15467201854`, `004BC30C-td32.md`;
- artifact `15467156479`, caller and TD32 symbol cross-checks.

This is static evidence from `analysis-input/EmwatMethods.bpl1`; no live
Word/Almas or Ubuntu/LibreOffice test was performed.

## Confirmed typed receiver and call shapes

The TD32 signature identifies the routine arguments as:
- `Wordxp._Document`;
- `Wordxp.Field`;
- `UnicodeString`;
- `TStringList`;
- additional scalar arguments.

The following indirect calls are visible in the bounded disassembly:

| VA | Receiver established by local dataflow | Byte offset | Observed call shape | Safe interpretation |
|---|---|---:|---|---|
| `0x004BC533` | `Wordxp.Field` argument | `+0x40` | Calls with an output/interface temporary; result is retained in local `[ebp-0x38]` | Interface/property retrieval; exact member name awaits WordXP type-library mapping |
| `0x004BC541` | Interface returned by the preceding `Field +0x40` call | `+0x20` | Calls with returned Range interface; text argument was pushed earlier at `0x004BC51D` | `Range.Set_Text` — exact WordXP slot mapping proves this is the native text setter |
| `0x004BC5D8` | `Wordxp.Field` argument | `+0x38` | Literal `-1` is pushed before the call | `Field.Set_Locked(True)` — exact WordXP slot mapping |
| `0x004BC504` | `Wordxp._Document` first argument at parent `[ebp-0x1c]` | `+0x2F0` | One by-reference password pointer is pushed | `_Document.Unprotect(var Password)`; method identity and receiver are resolved |
| `0x004BC577` | Same `Wordxp._Document` receiver | `+0x2EC` | Temporary variant and `+0xFC` value are pushed | `_Document.Protect`; method identity is resolved, but full three-parameter mapping remains open |

The exact Office XP WordXP.pas imported interface declarations now resolve
this sequence as a setter. Wordxp.Field +0x40 is Get_Result (returns a Range
interface); Range +0x20 is Set_Text. The string argument is pushed before
the Get_Result call at 0x004BC595 and remains for the subsequent Range.Set_Text
call at 0x004BC5B6. The earlier report missed it because it was not pushed
immediately before the Range call. Therefore FillImageField does assign the
field result text on this path. See
[the exact WordXP type-library crosswalk](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).

## Logging is not a substitute for setter evidence

The routine references these strings:
- `0x004BC8A8`: `field value stored on Field.Result.Text area.`
- `0x004BC910`: `field locked.`
- `0x004BC82C`: format string associated with the custom-property path,
  corroborated by the extracted field-processing string report.

The log message at 0x004BC8A8 follows the now-resolved Range.Set_Text call.
Its wording is corroborative; the setter proof comes from the matching WordXP
interface slots and the BSTR argument on the stack.

The -1 argument at Field +0x38 is now resolved by the same imported unit as
Field.Set_Locked(True).

## Relationship to the corrected text/plain route

The separate control-flow correction establishes that FillTextField calls
FillImageField for an empty descriptor and for a descriptor equal to
text/plain. Combined with the type-library slot crosswalk, this proves that
the plain-text route writes the value through Field.Get_Result followed by
Range.Set_Text, then locks the field.

Current confidence:
- **Confirmed:** `text/plain` reaches `FillImageField`.
- **Confirmed:** Field +0x40 is Get_Result; it returns a Range interface.
- **Confirmed:** returned Range +0x20 is Set_Text; the prepared string is
  supplied as its argument.
- **Confirmed:** Field +0x38 is Set_Locked and receives -1 (True).
- **Confirmed:** the empty/text/plain dispatch route reaches this setter.
- **Confirmed:** +0x2F0 is `_Document.Unprotect` before the text write; +0x2EC is `_Document.Protect` after it.
- **Confirmed:** Protect.Type receives TWordViwer+0xFC; Protect.NoReset receives the local OleVariant at [EBP-0x48]; Protect.Password receives TWordViwer+0x100.
- **Unresolved:** the semantic value/initialization of NoReset and the producer/value semantics of the +0xFC/+0x100 fields.
- **Unresolved:** complete field-ID-to-Word.Field association and the
  equivalent LibreOffice UNO target for each template.

## Next decisive work

1. Resolve the three Protect parameters (Type_, NoReset, Password) against the observed stack/register setup at +0x2EC.
2. Trace the producer/value semantics of TWordViwer+0xFC (passed as Protect.Type) and +0x100 (passed as Password); the callsite roles are known, but their values are not.
3. Recover the exact `0x004CCBxx` constructor format strings for `TDocumentCProperty.Index` and `Prop`.
4. Cross-check the `+0x64` map producers and consumers while keeping their index domain separate from `+0x68` and `+0x6C`.
5. Obtain a sanitized real DOCX plus its exact matching `wordConfig` and expected output to build a fixture-backed Word.Field-to-Writer-XTextRange mapping.

Do not merge `letterId` with `LetterRegistrationNo`. Do not enable global
date reversal. No production code or field mapping is changed by this note.


## Word XP type-library setter resolution — supersedes earlier boundary

The public Office 10 WordXP.pas import unit was located and checked against
the BPL's Wordxp.Field IID. Its method order proves:
- Field +0x40 = Get_Result;
- Range +0x20 = Set_Text;
- Field +0x38 = Set_Locked.

The string argument is pushed before the Get_Result call and is consumed by
the subsequent Range.Set_Text call. This corrects the earlier claim that no
BSTR argument was present. Full callsite and slot evidence:
[WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).


## Document protection slot resolution

The receiver is the Wordxp._Document first parameter identified by the TD32
FillImageField signature. The WordXP.pas import unit maps +0x2F0 to
_Document.Unprotect and +0x2EC to _Document.Protect. The routine therefore
unprotects the document before the text setter and protects it again after.
Unprotect's by-reference password argument is passed from TWordViwer+0x100.
The Protect call's full three-parameter mapping remains unresolved.
See the Word XP type-library crosswalk.
