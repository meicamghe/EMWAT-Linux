# Word Text Writer Trace — 2026-12-08

## Executive result

The analyzed `EmwatMethods.bpl1` code does **not** expose a confirmed general-purpose writer for plain-text Word fields. The methods previously suspected as writers are value decoders, dictionary builders, field readers, print-option handlers, or lifecycle callbacks. A TD32-bounded indirect-vtable scan found no application-level call to the Word `Field.Set_Result` / `WordRange.Set_Text` candidate slots in `TWordViwer` or `TEmwatDocPrintHandler`.

This is a negative but actionable result: do not add a guessed `wordConfig.fields[i] -> Writer property` production mapping on the basis of these methods. The write operation appears to occur upstream (Almas/request preparation) or in another binary/module not present in the analyzed BPL input.

## Verified method classifications

| Method | VA | Verified role | Text writer? |
|---|---:|---|---|
| `TWordViwer.FillField` | `0x004BC2C4` | Appends a UnicodeString to the internal `TWordViwer+0x60` collection | No |
| `TWordViwer.FillTextField` | `0x004BC980` | Dispatches empty and `text/plain` descriptors to `FillImageField`; non-equal non-empty descriptors skip that call | No setter identity proven in this dispatcher |
| `TWordViwer.FillImageField` | `0x004BC30C` | Reads Word `Field.Result` / `Range.Text`; queries the `+0x64` map by key and retrieves the associated `TDocumentCProperty.Index` | No setter confirmed |
| `TWordViwer.SetFieldValue` | `0x004BFDB0` | Decodes field value according to the XML `encryption` attribute (including Base64 and URL-encoded forms) and updates the `TXmlWordConfigField` model | No; model update only |
| `TWordViwer.GetFieldValue` | `0x004BFD38` | Reads the internal XML-field dictionary at `self+0x68` | No; dictionary getter |
| `TWordViwer.GetDocFieldIndex` | `0x004C0550` | Enumerates Word fields and resolves them against active XML/twin-field metadata | No setter confirmed |
| `TWordViwer.FillPrintDocFields` | `0x004CB638` | Populates `TWordViwer+0x64` with Word-field-derived `TDocumentCProperty` entries; four Add callsites confirmed | No COM text setter confirmed |
| `TWordViwer.LoadDocument` | `0x004B7724` | Opens the document and builds XML/custom-property dictionaries | No setter found |
| `TWordViwer.OnTmrAutoSave` | `0x004B8A84` | Reads field/model values and calls `SetFieldValue` to update the XML model | No Word text setter confirmed |
| `TWordViwer.PreparePrintDocument` | `0x004CB108` | Applies document/print setup; direct caller is the before-save lifecycle path | No |
| `TWordViwer.WordAppDocumentBeforePrint` | `0x004CDC2C` | Reads/checks document and field state before printing | No setter found |
| `TWordViwer.WordAppDocumentBeforePrintBGPrint` | `0x004CE030` | Background-print lifecycle and document-state checks | No setter found |
| `TWordViwer.WordAppDocumentBeforeSave` | `0x004CD154` | Calls print/document setup and save lifecycle logic | No setter found |
| `TWordViwer.WordAppDocumentBeforeClose` | `0x004CCBBC` | Field metadata/finalization path | No setter found |
| `TEmwatDocPrintHandler.ForgotMe` | `0x004A8E58` | Sends a value through the `IEDPController` interface | Controller notification, not Word COM write |
| `TWordViwer.OnControlerNotify` | `0x004BB3B0` | Receives controller notifications | No text setter confirmed |
| `TWordViwer.RollBackOriginalOptions` | `0x004CA4B0` | Restores original document/print options | The observed `+0x24` call is a getter-shaped call; not a text setter |
| `ScanRequestXML.ProcessWords` | `0x004C4DBC` | Helper called directly by `GetCaptionItemFont`; processes word/caption data | Not a document text writer |

## COM/vtable evidence

- The Word `Field.Result` and `Range.Text` accesses observed in `FillImageField` use getter-shaped calls.
- The TD32-aware vtable scan covered `EmwatConsts`, `ScanRequestXML`, and `frmWordPrintOptionUnit`, checking slots `+0x20`, `+0x24`, `+0x40`, and `+0x44`.
- In the application modules, no `+0x44` call corresponding to the `Field.Set_Result` candidate was found.
- The only `+0x24` calls in the relevant application code were in `TWordViwer.RollBackOriginalOptions` and `ScanRequestXML.ProcessWords`; their call shapes and contexts are getter/helper operations, not a BSTR text assignment.
- Other `+0x24` / `+0x44` hits in the complete raw scan belong to unrelated Word/COM wrapper procedures and are not evidence that the application invokes a text setter.

## What is mapped

1. XML field nodes and their attributes/order/duplicates are preserved by the bridge parser.
2. The XML `encryption` attribute controls value decoding; `SetFieldValue` is the native model-side conversion stage, not the Word destination stage.
3. `text/plain` is distinguished by `FillTextField`, but the corrected branch trace shows that an equal `text/plain` descriptor calls `FillImageField`. This establishes dispatch only, not a setter or successful text assignment.
4. The XML-field dictionary (`TWordViwer+0x68`) and custom-document-property dictionary (`TWordViwer+0x6C`) are separate name-keyed stores.
5. The native index path associates `wordConfig.fields[i]` with Word `CustomDocumentProperties.Item(i)`. This does not prove that LibreOffice UNO enumerates custom properties in the same order; a Linux implementation must resolve the exact property names from the DOCX custom-properties XML rather than assume UNO index parity.
5. The special IDs `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps` have a special `FillImageField` read path that bypasses the normal custom-property dictionary lookup and reads Word field-result text.
6. `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate` use the existing conditional component-reversal helper; it is not a locale-aware date parser.
7. `letterId` remains a separate identifier and must not be merged with `LetterRegistrationNo`.

## What is not yet a safe production mapping

The BPL analysis does not prove a general text assignment from an XML field to a Word field or Writer property. It also does not prove that LibreOffice's custom-property enumeration order matches Word's COM collection order. Therefore:

- Do not infer a positional UNO property map from XML order alone.
- Do not treat `SetFieldValue` as a Word field setter.
- Do not treat `FillImageField`'s `Field.Result.Text` reads as writes.
- Do not globally reverse date components or conflate `letterId` with `LetterRegistrationNo`.
- No production mapping or runtime behavior was changed as part of this trace.

## Evidence runs

- Word property/callback trace: [run 47993085667](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47993085667)
- XML field value setter/getter trace: [run 47993248786](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47993248786)
- Document load/print preparation trace: [run 47993576097](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47993576097)
- Print-event writer candidate trace: [run 47993805603](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47993805603)
- TD32-aware COM vtable scan: [run 47994390985](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47994390985)
- Rollback/ProcessWords follow-up: [run 47994641628](https://github.com/meicamghe/EMWAT-Linux/actions/runs/47994641628)

## Next investigation boundary

The next source to inspect is the Almas-side request/document preparation path or any additional binary loaded alongside `EmwatMethods.bpl`. The current BPL evidence points to field discovery, value decoding, metadata association, read-back, and print lifecycle handling—not the initial plain-text assignment into the DOCX.


## Control-flow correction — 2026-12-08

The initial interpretation in this report that the `text/plain` branch bypasses
`FillImageField` is superseded by
[`FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md](FILLTEXTFIELD-CONTROL-FLOW-CORRECTION-2026-12-08.md)
and
[`FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md](FILLTEXTFIELD-CALLCHAIN-REASSESSMENT-2026-12-08.md).

The decisive sequence compares the descriptor to `text/plain` with
`System.Sysutils.CompareText`; equality returns zero, so the conditional
branch falls through to `FillImageField`. The empty-descriptor path also
calls `FillImageField`. Only a non-equal, non-empty descriptor skips it.

This does not change the report's main negative conclusion: the analyzed BPL
does not yet expose a proven general-purpose text setter. The call destination,
COM interface slot, and value dataflow inside `FillImageField` remain separate
proof obligations. No production field mapping is authorized by this
control-flow correction.


## +0x64 map producer and consumer correction — 2026-12-08

The prior table's generic dictionary method labels were misleading. The extended body traces prove:
- `FillPrintOptionForm` inserts option-form entries into `TWordViwer+0x64`.
- `FillPrintDocFields` inserts Word-field-derived entries into the same map (four callsites to `0x004D3B78`).
- `0x004D3B78` is an Add wrapper by body behavior, although TD32 labels it `Remove`.
- `0x004D3DF8` behaves as `ContainsKey(UnicodeString)`, although TD32 labels it `ContainsValue(TDocumentCProperty)`.
- `0x004D34B0` behaves as `GetItem(UnicodeString)`, although TD32 labels it `SetItem`.

This resolves the map producer and the lookup semantics; it does **not** resolve the final COM setter. The calls to Word `Field.Result` and `Range.Text` observed in `FillImageField` remain getter-shaped, and the exact property setter/input value flow remains open. See [the full correction and disassembly evidence](TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md).



## Active-field and DOCPROPERTY parser correction — 2026-12-08

The new active-field trace separates two previously conflated structures:
- `TWordViwer+0x60` is a dynamic array of active-field strings. `FillField` (`0x004BC2C4`) appends a string to it; `AddFieldInActivefields` (`0x004BC278`) actually checks membership.
- `FindFieldInActivefields` (`0x004BC170`) parses a Word field-code string. When it sees `DOCPROPERTY`, it extracts the property-name token after the command; otherwise it returns the original string. `FillPrintDocFields` uses that normalized key against the separate `+0x64` dictionary.

`FillImageField` consumes a caller-supplied key, queries `+0x64`, and reads the associated `TDocumentCProperty.Index`. Its decoded log text includes `"%s" field value stored in CustomDocumentProperties[%d]`. Separately, it reads `Field.Result` and `Range.Text` via getter-shaped calls; when its `+0xFC` index is present it also calls document-interface slots `+0x2F0` and `+0x2EC`, then logs `field value stored on Field.Result.Text area.` The exact COM semantics/direction of those document-interface calls remain unproven pending WordXP type-library confirmation. The field-interface `+0x38` call receives `-1` immediately before the `field locked.` log.

These findings refine the dataflow but do not change the main boundary: no general-purpose Word text setter or complete Almas-to-Writer mapping is yet proven. See [the active-field parser and COM boundary report](WORD-ACTIVE-FIELD-INDEX-AND-DOCPROPERTY-PARSER-2026-12-08.md).


## Word XP type-library resolution — 2026-12-08

The Office 10 WordXP.pas import unit now resolves the native COM writer:
Field +0x40 is Get_Result; Range +0x20 is Set_Text; Field +0x38 is
Set_Locked. The prepared text argument is pushed before Get_Result and is
consumed by the subsequent Set_Text call. The earlier “no setter confirmed”
row is superseded.

The +0x64 TDocumentCProperty lookup path that logs
CustomDocumentProperties[index] is an early-return diagnostic path, not a
proven custom-property setter. See
[the complete slot and callsite proof](WORDXP-TYPELIB-FIELD-RANGE-SETTER-TRACE-2026-12-08.md).
