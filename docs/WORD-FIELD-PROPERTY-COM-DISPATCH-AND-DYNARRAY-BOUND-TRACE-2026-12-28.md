# Word field property write dispatch and native array-bound handoff — 2026-12-28

## Evidence

This addendum uses exact-head PR trace artifacts from commit `75f75ba1b1597e6c230ab74dacb68fdb9e328d13`:

- Word field print-refresh run `52242040242`, artifact `18028103855`.
- WordXP document dispatch run `52242040309`, artifact `18028516666`.
- signData StrToAlign/Range-bound run `52242040328`, artifact `18029455025`.
- XML/signature trace run `52242040334`, artifacts `18029046202` and `18028232048`.

This note separates callsite facts from interface-method naming. It does not claim that a native field index identifies a signer or a Writer graphic.

## FillImageField: document receiver and two late-bound dispatches

TD32 decorates `FillImageField` at `0x004BC30C` with parameters including `Wordxp._Document`, `Wordxp.Field`, a UnicodeString, and a TStringList. Within that procedure:

1. At `0x004BC4FB–0x004BC504`, the code loads the saved receiver from the stack-local document argument `[EBP+8]-0x1C`, pushes it as the interface receiver, and calls its VTable slot `+0x2F0`. It also pushes the viewer value at `+0x100`.
2. The routine then converts the field-name argument at the procedure argument record's `+0x08` to a WideString and performs a late-bound operation on the separate receiver at `[EBP+8]+0x10`, using slots `+0x40` and `+0x20`.
3. At `0x004BC549–0x004BC577`, it prepares another value from viewer `+0xFC`, the document receiver, and a temporary WideString, then calls the same document receiver through slot `+0x2EC`.

The two document dispatches are therefore distinct from the `+0x40/+0x20` operations on the other receiver. The native strings near the procedure include:
- `"document protected."` at `0x004BFA50`
- `"document unprotected."` at `0x004BF9DC`
- `"field value stored in CustomDocumentProperties[%d]"` at `0x004BC82C`
- `"field value stored on Field.Result.Text area."` at `0x004BC8A8`

These strings establish the procedure's protection/property-result context, but they do not by themselves prove the semantic name of either late-bound slot. The TD32 wrapper-symbol index contains similarly named `TWordDocument.Protect` and `TWordDocument.Unprotect` wrappers, but the available callsite set has overlapping slot use across decorated wrappers and does not provide a clean, single-method crosswalk for both calls. Therefore this note deliberately leaves the `+0x2F0` and `+0x2EC` target names unresolved.

## Same displacement, different receiver: GetXmlFieldInfo

In `GetXmlFieldInfo` (`0x004BCA88`), the calls through `+0x2F0` and `+0x2EC` use the interface receiver in `[EBP-0x04]`, which the procedure signature and local trace identify as WordConfigRequestXML `IXMLFieldType`. This is not the `Wordxp._Document` receiver used by `FillImageField`.

Consequently, a global slot-displacement scan must not transfer a method name from one callsite to another:
- `FillImageField`: receiver is the WordXP document argument.
- `GetXmlFieldInfo`: receiver is a WordConfig `IXMLFieldType` field-item interface.

The same numerical VTable displacement does not imply the same method or interface contract.

## Dynamic-array high-bound reads in GetCaptionItemFont

The exact `GetCaptionItemFont` trace resolves helper `0x004013E8` through the RTL import table to `System.DynArrayHigh`.

Two callsites use it on the dynamic-array pointer held at `[EBP-0x10]`:
- `0x004C2282`, immediately before the call to `FillMSWFields` at `0x004C2294).
- `0x004C22FA`, immediately before the later `GetXmlFieldInfo` call at `0x004C2329).

This confirms that the native routine passes a high-bound/count-related value derived from that same dynamic array into both downstream branches. It does not establish that the array's index is a signer number, a Word field ordinal, or a Writer graphic occurrence. The array's element semantics remain governed by the separately documented record/typeinfo traces.

## Remaining join boundary

The new evidence strengthens the native Word field/property lifecycle and confirms the dynamic-array bound handoff, but it does not bridge:
`signData segment → generated JPEG → Word InlineShape → Writer graphic anchor`.

No automatic Writer graphic mutation is authorized by these facts. Production remains fail-closed until a same-document fixture proves the exact association using explicit metadata and exact anchors.

## Related notes

- [Native custom-document-property index map](WORD-CUSTOM-DOCUMENT-PROPERTY-INDEX-MAP-TRACE-2026-12-28.md)
- [CaptionItem and same-invocation signText selection](WORD-CAPTIONITEM-SIGNTEXT-NESTED-SELECTION-TRACE-2026-12-28.md)
- [Paragraphs-rooted dispatch versus the proven Range.Get_InlineShapes path](WORD-PARAGRAPHS-ROOTED-0164-DISPATCH-SEPARATION-2026-12-28.md)
- [StrToAlign and ProcessWords record layout](WORD-STRTOALIGN-PROCESSWORDS-LOWERCASE-AND-RASTER-RECORD-2026-12-28.md)
