# Scanner XML serialization contract — 2026-11-28

## Evidence

- Contract-closure workflow run: `46117085322`, scanner artifact `15252222043`.
- String-constant recovery workflow run: `46117637962`, artifact `15252222334`.
- Accessor symbols and callsites are from `analysis-input/EmwatMethods.bpl1`; the serialized constants are UTF-16LE and were decoded from the actual addresses passed by the generated setters.

## Root and child names

`ScanResponseXML.NewScanDocument` at `0x004E9D5C` passes the UTF-16LE root name:

- `scan-document`

The output object's constraints child is:

- `constraints`

## Exact UTF-16LE serialized keys

The generated setters pass these exact property keys to the XML helper layer:

| XML object/property | Serialized key |
|---|---|
| `TXMLConfigType.Type` | `type` |
| `TXMLConfigType.DriverDialog` | `driverDialog` |
| `TXMLConfigType.ImageEditor` | `imageEditor` |
| `TXMLConfigType.MultiJpegSupport` | `multiJpegSupport` |
| `TXMLConfigType.PreviousImageName` | `previousImageName` |
| `TXMLOutputType.ForceSinglePageFiles` | `forceSinglePageFiles` |
| `TXMLOutputType.Constraints` child | `constraints` |
| `TXMLConstraintsType.ColorDepth` | `colorDepth` |
| `TXMLConstraintsType.MinResolution` | `minResolution` |
| `TXMLConstraintsType.MaxResolution` | `maxResolution` |
| `TXMLConstraintsType.MaxFileSize` | `maxFileSize` |

The property names are case-sensitive as shown in the UTF-16LE data. Do not change capitalization or introduce alternate spellings in an eventual serializer.

## Known value semantics

- `ColorDepth` selector values are 1, 4, 8 and 24, with labels already recovered in the Run-22 scanner report.
- `MinResolution` and `MaxResolution` feed the corresponding resolution constraints.
- `MaxFileSize` is interpreted in KiB: `TScanCommand.Finalization` multiplies the configured integer at object offset `+0x14` by 1024 (`shl eax, 10`) before comparing it with the 64-bit image-size value returned by `0x004ECD60`. The helper's exact stream/file source is being cross-checked, but the 1024-byte unit convention is explicit in the comparison.
- `ForceSinglePageFiles` is a separate output-level property, not a constraint field.

## Still open

1. Exact root document schema/version attributes and whether the XML helper serializes any namespace metadata.
2. Runtime XML samples for the complete request and output, including omitted/default-property behavior.
3. Exact `MaxFileSize` unit/conversion and the meaning of the opaque threshold comparison.
4. How `TXMLConfigType` properties are used by the scanner driver/Almas caller.

## Guardrails

These names are static-analysis evidence. Do not implement a serializer solely from the key list until root metadata, defaults, and runtime request/response samples are also recovered.


## Unit conversion cross-check (run 46118668134)

- `TResultImage.GetFileStream` at `0x004ECD60` returns the underlying stream's 64-bit `TStream.Size` value (bytes).
- `TScanCommand.Finalization` compares that byte count against `MaxFileSize << 10`; therefore `MaxFileSize` is definitively KiB (1024-byte units).
- `TGearImgProc.GearType` uses x87 constants 39.37008 and 0.3937. Selector 2 divides resolution by 39.37008; selector 3 leaves it unchanged; selector 4 divides by 0.3937. This is consistent with normalizing metric resolution units to DPI, but exact ImageGear enum labels and rounding need confirmation. See `docs/SCANNER-RESOLUTION-AND-FILESIZE-UNITS-2026-11-28.md`.


## XML root/property string closure (run 46120998177)

Recovered exact names: root `scan-document`; constraints object `constraints`; fields `colorDepth`, `minResolution`, `maxResolution`, `maxFileSize`; error property `error`. The error prefix is `<ScanDoc HasError>. ErrorXML: `. The root string is passed by `NewScanDocument` to XML interface slot +0x8C. See `docs/SCANNER-XML-ROOT-AND-PROPERTY-NAMES-2026-11-28.md`.

## Run 29 — generated getter helper crosswalk

Review of the scanner contract artifact `15252222043` confirms these helper call families:

| Generated getter | Helper call |
|---|---|
| `TXMLConfigType.Get_Type` (`0x004E9FFC`) | `0x0044B4D8` |
| `Get_DriverDialog` (`0x004EA164`) | `0x0044B4C0` |
| `Get_ImageEditor` (`0x004EA2AC`) | `0x0044B4C0` |
| `Get_MultiJpegSupport` (`0x004EA400`) | `0x0044B4C0` |
| `Get_PreviousImageName` (`0x004EA55C`) | `0x0044B4C0` |
| `TXMLOutputType.Get_ForceSinglePageFiles` (`0x004EA760`) | `0x0044B508`, followed by conversion helper `0x00401448` |

`Get_ForceSinglePageFiles` passes a zero-valued argument to `0x0044B508`; this alone does not establish the helper's absent-attribute default. The helper implementations/semantics remain to be resolved before claiming a Boolean default.

`VerifyConstraints` contains the literals `none`, `jpg`, `yes`, and `no` in several comparison branches. The current trace does not conclusively assign each pair to a specific XML property; do not map these values to `type`, `multiJpegSupport`, `driverDialog`, or `imageEditor` by adjacency or intuition.

The numeric getters remain a distinct case: they explicitly test `HasAttribute`, and absent numeric fields return zero before conversion. Present malformed/empty numeric values still enter Variant-to-integer conversion. String-field defaults, requiredness, empty-value behavior, and XML serialization order remain open.

## Run 30 helper map — superseded by Run 32 call-shape cross-check

The initial Run 30 label set assigned `0x0044B488` to GetAttribute and `0x0044B4C0` to SetAttribute. Run 32 rechecked the actual generated getter/setter callsites and found that assignment too coarse. Use the corrected Run 32 map below instead.

TD32 names in this generated accessor range are not reliable for getter/setter direction. The callsite behavior and interface return types are more reliable than the symbol labels. The exact property keys remain those listed above.

`0x0044B508` is still used by `Get_ForceSinglePageFiles`; its missing-attribute/default and conversion semantics remain unresolved. No Boolean/string defaults should be inferred from the current call shape.


## Run 31 — XMLRTL child-node call chain cross-check

The `Get_ColorDepth` path at `0x004EA94C` calls `0x0044B4D8` with the current `IXMLNode` and an output interface slot. The returned interface is then called through its first custom-method slot with the literal node name `constraints`, and the result is retained as an `IXMLNode` interface. This call shape matches the XMLRTL chain:

1. `IXMLNode.ChildNodes` returns an `IXMLNodeList`.
2. `IXMLNodeList.FindNode(NodeName)` resolves and returns the named child `IXMLNode`.

The literal `constraints` and the interface return shape support identifying the second dispatch as `FindNode`; the official XMLRTL contracts confirm that `ChildNodes` is an `IXMLNodeList` and `FindNode` accepts a `NodeName` and returns the matching `IXMLNode`. References: [IXMLNode.ChildNodes](https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.ChildNodes) and [IXMLNodeList.FindNode](https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNodeList.FindNode).

This closes the practical `constraints` navigation chain. It does not identify the internal implementation split inside helper `0x0044B4D8` beyond its ChildNodes-return role. The `0x0044B508` ForceSinglePageFiles helper remains unresolved: the generated accessor supplies the key `forceSinglePageFiles`, a global interface/context argument, and a zero-valued fallback argument before Boolean conversion. Do not claim that missing attributes necessarily resolve to false until that helper's implementation is traced.


## Run 32 — XMLRTL node-list and attribute access crosswalk

Reinspection of the scanner accessor artifact distinguishes attribute-list access from child-node access:

| Helper | Observed call shape | Best-supported XMLRTL role | Confidence |
|---|---|---|---|
| `0x0044B498` | node + property-name; Boolean in AL | `IXMLNode.HasAttribute(Name)` | High |
| `0x0044B488` | node + out interface; returned list receives `FindNode(name)` | `IXMLNode.AttributeNodes` getter | High |
| `0x0044B4C0` | node + property-name + out value in generated getters | `IXMLNode.GetAttribute(AttrName)`-style value getter | Medium-high |
| `0x0044B4D8` | node + out interface; returned list receives `FindNode("constraints")` | `IXMLNode.ChildNodes` getter | High |
| `0x0044B508` | ForceSinglePageFiles key + context/default arguments, then Boolean conversion | unresolved specialized getter/default wrapper | Open |

Why the distinction matters: the numeric accessors test HasAttribute, obtain AttributeNodes, find the named attribute node, and read its value. The string-property setter traces similarly obtain the attribute-node list and find the named node before operating on its value. By contrast, the Get_ColorDepth path obtains ChildNodes and resolves the nested `constraints` element. Embarcadero explicitly documents AttributeNodes as an IXMLNodeList of attribute nodes and notes that attributes are not child nodes; this matches the separate helper addresses and call paths.

The 0x0044B4C0 identification as GetAttribute is based on generated getters passing the literal property key and an output-value slot; it should remain medium-high rather than absolute until the helper body is directly disassembled. No direct SetAttribute helper is proven in this range: the observed setter paths navigate AttributeNodes.FindNode(name) and operate on the returned attribute node.

References:
- [IXMLNode.AttributeNodes](https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.AttributeNodes)
- [IXMLNode.HasAttribute](https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.HasAttribute)
- [IXMLNode.GetAttribute](https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNode.GetAttribute)
- [IXMLNode.ChildNodes](https://docwiki.embarcadero.com/Libraries/Alexandria/en/Xml.XMLIntf.IXMLNode.ChildNodes)
- [IXMLNodeList.FindNode](https://docwiki.embarcadero.com/Libraries/Athens/en/Xml.XMLIntf.IXMLNodeList.FindNode)


## Run 51 — exact ColorDepth selector mapping

The successful deep scanner artifact from run `46146595651` (artifact `15263439921`) contains complete callsite traces for `TScanCommand.VerifyConstraints` at `0x004F2C4C` and `TScanCommand.Finalization` at `0x004F32F4`. Cross-reading both directions closes the internal selector mapping:

| `colorDepth` numeric selector | Internal byte at `TScanCommand+0x08` | Finalization label |
|---:|---:|---|
| 1 | `1` | `سياه/سفيد` (black/white) |
| 4 | `4` | `طيف سياه و سفيد` (grayscale) |
| 8 | `8` | `طيف سياه و سفيد يا 256 رنگ` (grayscale or 256 colours) |
| 24 | `0x18` | `رنگي 24 بيت` (24-bit colour) |

Evidence chain:

- `VerifyConstraints` reads the XML constraint value and writes exactly `1`, `4`, `8`, or `0x18` to byte offset `+0x08`; the unmatched/default branch writes zero (`0x004F2F34–0x004F2F67`).
- `Finalization` reads that same byte and maps the four values back to the four string globals at `0x00628260`, `0x00628264`, `0x00628268`, and `0x0062826C` (`0x004F334A–0x004F33B2`).
- The selector is therefore a numeric value, not an ordinal 0–3 enum. Preserve the exact values 1/4/8/24. Do not normalize them to 0/1/2/3.
- Zero is the no-match/default representation in this code path; it is not one of the four supported colour labels. Do not silently treat it as a valid colour depth.

The four contiguous option values begin at `TScanCommand+0x08`: colour selector byte at `+0x08`, minimum resolution at `+0x0C`, maximum resolution at `+0x10`, and maximum file size at `+0x14`. `VerifyConstraints` stores the latter three values at those exact offsets. This agrees with the previously recovered KiB conversion for MaxFileSize and the constraint property names.

`FHasConstraints` at `+0x38` is computed by summing the colour byte and the three numeric option values and testing whether the sum is positive. This is the literal implementation; do not replace it with a guessed null/empty policy without checking signed-value behavior and upstream validation.

This is static callsite evidence, not a live scanner capture. It closes the numeric selector mapping but does not prove the physical scanner driver's accepted modes, bit-depth behavior, or SANE backend equivalence.

## 2026-11-29 — ForceSinglePageFiles default correction

The later XMLRTL helper/callsite cross-check supersedes the earlier “default unresolved” notes above. The output attribute `forceSinglePageFiles` is resolved by the getter-shaped body at `0x004EA7A8` (TD32 labels are shifted): it initializes an AnsiString output to the literal `no` through `rtl230.bpl!@System@@LStrAsg`, then reads and converts the attribute if it is present. If absent, the value remains the string `no`. This is a lexical string default, not Boolean false; preserve it as text until the accepted non-default values and caller contract are captured.

The body at `0x004EA760` registers the `constraints` child node and calls AfterConstruction; it is not the ForceSinglePageFiles getter. The `none/jpg/yes/no` comparisons in `VerifyConstraints` traverse nested XML interfaces, so their exact owning properties remain unresolved. See `docs/XMLRTL-HELPER-AND-SCHEMA-ACCESS-CROSSWALK-2026-11-28.md` and the final correction in `docs/PARALLEL-REVERSE-ENGINEERING-FOLLOWUP-2026-11-29.md`.

## 2026-11-29 — ForceSinglePageFiles getter/setter label conflict

A fresh trace supersedes the previous default claim:

- TD32 labels `0x004EA760` as `Get_ForceSinglePageFiles`, but the body passes literal `constraints` at `0x004EA790` to helper `0x0044B508`, then calls `0x00401448`. The symbol label is inconsistent with the requested key.
- TD32 labels `0x004EA7A8` as `Set_ForceSinglePageFiles`; this body uses `forceSinglePageFiles` at `0x004EA87C`, tests HasAttribute, gets AttributeNodes, finds the named node, and writes NodeValue.
- The literal `no` at `0x004EA86C` is passed through helper `0x00401250` before the setter's attribute test. Its semantics are not yet known.
- Therefore the previous assertion that a missing `forceSinglePageFiles` attribute defaults to AnsiString `no` is withdrawn. The key and setter path are established; the getter ownership and absent/empty default are unresolved.

Do not Boolean-coerce the value or implement a serializer default until helper `0x00401250`, getter ownership, and real XML samples are resolved.

## Final ForceSinglePageFiles default — 2026-11-29

The completed package-import analysis from workflow `46184004625`, artifact `15279400408`, resolves IAT `0x0062ED30` to `rtl230.bpl!@System@@LStrAsg`. In the body at `0x004EA7A8`, ESI is the output AnsiString address and the call at `0x004EA7CF` assigns the literal `no` before the `HasAttribute(forceSinglePageFiles)` check. When the attribute is absent, the output remains the string `no`; when present, the attribute is read and converted to the output string. This is a string default, not Boolean false.

The TD32 labels are stale/swapped: `0x004EA7A8` is getter-shaped despite `Set_ForceSinglePageFiles`; `0x004EA760` registers the `constraints` child via XMLRTL and calls `AfterConstruction` despite `Get_ForceSinglePageFiles`. Preserve raw lexical values; accepted non-default values and exact conversion behavior remain open.

## 2026-11-29 — Constraint enum and output path closure

`colorDepth` values are 1=`سياه/سفيد` (black/white), 4=`طيف سياه و سفيد` (grayscale), 8=`طيف سياه و سفيد يا 256 رنگ` (grayscale/256 colors), 24=`رنگي 24 بيت` (24-bit color). Command fields: minResolution +0x0C, maxResolution +0x10, maxFileSize +0x14 KiB; size comparison is bytes vs maxFileSize*1024. Next-page output suffix table: .tif, .jpg, .bmp. TFaxDocument.PerformMethod calls euGetASFileName for a non-colliding path and TScanCommand.GetNextPage before returning the image name through response-scan.

ForceSinglePageFiles getter-shaped routine 0x004EA7A8 defaults output AnsiString to `no` via rtl230 @LStrAsg; if attribute exists, it reads/converts it. Setter-shaped routine 0x004EA8A8 calls XMLRTL SetAttribute. 0x004EA760 registers child `constraints`. Preserve `no` as text. Nested none/jpg/yes/no property ownership remains unresolved.

## 2026-11-29 — Config property values and internal state

The config interface property order used by VerifyConstraints is +0xAC Type, +0xB0 DriverDialog, +0xB4 ImageEditor, +0xB8 MultiJpegSupport, +0xBC PreviousImageName.

- `type=none` maps to default TIFF index 1; `type=jpg` maps to JPEG index 2 (TScanCommand +0x1D; explicit-none flag +0x1B).
- `driverDialog=none/yes` maps to mode 1/2 (TScanCommand +0x1E; companion +0x1C; yes flag +0x18).
- `imageEditor=no` disables editor; any other value, including empty, enables +0x19.
- `multiJpegSupport=no` disables multi-JPEG; any other value, including empty, enables +0x1A.
- `previousImageName` is copied to +0x2C and FileExists controls +0x29.

The output `forceSinglePageFiles` attribute is separate and defaults to AnsiString `no`; its setter/getter are resolved, but the full downstream single-vs-multipage behavior remains unproven.

## 2026-11-29 — Result-image factory boundary

`TResultImage` factory at `0x004EC8B4` receives type index +0x1D and driverDialog mode +0x1E. Type index 1 dispatches DeleteAllImages for mode 1 and DeleteImageFile for mode 2; indices 2/3/4 create TSetOfMultiPageImages. The TSetOfSinglePageImages constructor is only directly called from unit Finalization in the traced binary. This does not prove the output `forceSinglePageFiles` attribute controls the factory; its downstream effect remains open.

## Final accessor/response contract correction — 2026-11-29

This section supersedes earlier tentative getter/setter assignments in this historical note. The method bodies establish:
- `0x004EA760`: Get `constraints` child (registers the child node).
- `0x004EA7A8`: Get `forceSinglePageFiles`; absent attribute returns AnsiString `no`.
- `0x004EA8A8`: Set `forceSinglePageFiles` via XMLRTL `TXMLNode.SetAttribute`.

The TD32 labels are shifted. Preserve the value as a string; it is not a Boolean. Its downstream effect remains unproven.

The distinct response document is XML v1.0 with root `response-scan`, attributes `status` and string-valued `errorCode`, child `scaned-image`, and child attributes `imageName` and `encoding`. The Base64 payload is the child text value, not a separate data attribute. The success path sets `status=success` and `encoding=base64`. The literal child spelling is `scaned-image`.



## 2026-11-29 — ColorDepth enum and response-state trace

### Exact ColorDepth mapping

The output-side TScanCommand.Finalization trace at 0x004F32F4 maps the numeric colorDepth selector to four labels and writes the selected label into XML. The request path stores the same numeric values in TScanCommand+0x08:

| Numeric value | Meaning |
|---:|---|
| 1 | Black and white |
| 4 | Grayscale |
| 8 | Grayscale or 256 colors |
| 24 | 24-bit color |
| 0 / other | No recognized label / default branch |

Do not collapse 4 and 8: the binary preserves them as distinct selectors and emits different labels. This is a static contract; device support for each mode remains hardware/driver dependent.

### GetNextPage response construction — state labels still open

TScanCommand.GetNextPage (0x004F2558–0x004F2A93) calls VerifyConstraints and LoadRequestXML, then branches on the byte at command offset +0x28. Observed values 1–4 select distinct response-building branches. The common path dispatches XML interface methods through slots +0xB8, +0xB4, +0x68, and image/result interface slots +0x08, +0x18, +0x1C.

For state 2, the result-image path passes the image object at +0x20 through helper 0x004ECE2C and conversion/copy helper 0x004735C4; states 3 and 4 initialize the local response string through the RTL string-clear helper. Response-node/property key candidates at 0x004F2A28, 0x004F2A78, 0x004F2A8C, 0x004F29A0, and 0x004F29F4 are now included in the XML string workflow. Their decoded values and semantic names for states 1–4 remain open.

The previous generated next-page-state-table.md artifact is not a reliable state table: it read a static pointer-table location whose entries are not the live state table. Do not use it to assign page-state meanings.

### DoRequest state assignment

TScanCommand.DoRequest (0x004F22E4–0x004F2557) calls VerifyConstraints at 0x004F23B4. It writes state byte +0x28 with values 1, 2, or 3 along distinct branches, including constraints-validation success/failure and retry/cancel handling. Do not name those values success/error/next-page without the response contract and live request samples.
## 2026-11-29 — GetNextPage response fields and error path

The completed XML string-closure artifact (workflow run 46245133763, artifact 15303378823) decodes the five targeted response/diagnostic strings and the callsite trace assigns their roles:

| Address | Exact text | Role supported by callsite |
|---|---|---|
| 0x004F29A0 | SCAN: NextPage Requested. | Diagnostic log emitted at entry to GetNextPage |
| 0x004F29F4 | SCAN: NewDocument. | Diagnostic log emitted on the alternate new-document branch |
| 0x004F2A28 | Operation failure. Unknown Error! | Fallback error text used by the state-1 error branch |
| 0x004F2A78 | success | XML response property key |
| 0x004F2A8C | base64 | XML response property key |
| 0x004F2BF8 | error | XML error property key consumed by LoadRequestXML |

The response builder obtains the response XML interface from TScanCommand+0x34 and dispatches through its vtable slots +0xB8, +0xB4, and +0x68 with the literal keys success and base64. LoadRequestXML uses the literal error with its response/error interface path and emits the diagnostic prefix "<ScanDoc HasError>. ErrorXML: ". The exact XML root name and success property's serialized value/type are still not established by these string/callsite facts alone.

The previous five response-key candidates were therefore over-broad: 0x004F29A0 and 0x004F29F4 are log messages, and 0x004F2A28 is a fallback error message, not an XML field. Only success, base64, and error are currently proven property keys. The response-state byte at +0x28 still has four observed branches; do not assign human-readable state names without the caller/consumer contract.

## 2026-11-29 — Generated response XML object model recovered

The scanner XML interface workflow (run 46245133717, artifact 15303319939) recovered the response class model from TD32 symbols and constructor/accessor callsites:

- TScanCommand constructs TXMLResponseScanType at 0x004EB7F4 and stores the resulting interface at TScanCommand+0x34.
- TXMLResponseScanType exposes Status (getter 0x004EB8BC / setter 0x004EB908), ErrorCode (getter 0x004EB9C0 / setter 0x004EBA48), and Scanedimage (getter 0x004EBB04).
- TXMLScanedImageType exposes ImageName (getter 0x004EBB90 / setter 0x004EBC50) and Encoding (getter 0x004EBD0C / setter 0x004EBD98).
- The response root constructor registers a node name through interface slot +0x8C using a string pointer at 0x004EB890. The child/property accessors use string pointers at 0x004EB8EC, 0x004EBA38, 0x004EBB7C, 0x004EBC24, 0x004EBC40, 0x004EBCF8, 0x004EBD84, and 0x004EBE40.

The exact lexical root and property names are now included in the next string-closure workflow. Do not infer them from Delphi property symbols alone: the GetNextPage callsite separately proves literal XML keys "success" and "base64", while LoadRequestXML proves "error". The accessor-to-wire-name mapping, especially whether Status maps to success and Encoding maps to base64, awaits the decoded literal bytes. This response class model is distinct from the request-side TXMLScanDocumentType with Config/Output/Constraints.

## Final semantic correction — response XML property values vs names (2026-11-29)

The prior note that called the strings "success" and "base64" response property keys was imprecise and is superseded.

- TScanCommand+0x34 is a TXMLResponseScanType object, not a generic untyped response node.
- The generated response model is XML v1.0 root response-scan, with status and errorCode attributes and a scaned-image child. The child has imageName and encoding attributes; the image Base64 payload is its text.
- In GetNextPage, literal "success" is passed as the **value** for Status; literal "base64" is passed as the **value** for the child Encoding field. They are not XML property names.
- The property names are supplied by the generated accessors: status, errorCode, scaned-image, imageName, and encoding. The response string workflow now dumps the underlying addresses to independently verify these spellings.
- The literal "error" at 0x004F2BF8 belongs to LoadRequestXML's request-side error parsing/diagnostic path; it must not be conflated with the response model's ErrorCode attribute.
- The fallback text "Operation failure. Unknown Error!" remains an error message, not a field name. "SCAN: NextPage Requested." and "SCAN: NewDocument." are diagnostic log strings.

The response state byte +0x28 still has four observed branches. The exact status/errorCode values for every branch and the complete error mapping remain to be correlated.

## Final response XML wire schema — string bytes decoded (2026-11-29)

Workflow run 46245828238, artifact 15304275131, decodes the response-root and accessor literals directly from the BPL:

| VA | UTF-16LE value | Wire role |
|---|---|---|
| 0x004EB890 | response-scan | response document root |
| 0x004EB9B0 / 0x004EBA38 | status | response status attribute |
| 0x004EBAF0 / 0x004EBB7C | errorCode | response errorCode attribute |
| 0x004EB8EC / 0x004EBC24 | scaned-image | child element (literal spelling has one n in scaned) |
| 0x004EBCF8 / 0x004EBD84 | imageName | child image-name attribute |
| 0x004EBE40 | encoding | child encoding attribute |

The successful GetNextPage path supplies the values status=success and encoding=base64; the Base64 payload is the scaned-image element text. The errorCode is a string field. The literal error at 0x004F2BF8 belongs to LoadRequestXML's separate request-side error parsing path, not the response's errorCode attribute.

Several TD32 accessor labels are shifted relative to their bodies: e.g. the body at 0x004EBD0C reads imageName despite its Get_Encoding label; 0x004EB9C0 reads status despite Get_ErrorCode; 0x004EBB04 reads errorCode despite Get_Scanedimage. Use the UTF-16LE literal and the caller/interface role, not the stale symbol label, to name the wire field. The encoding setter body at 0x004EBD98 writes encoding; no separate encoding getter was proven in this traced range.

This closes the static response XML root and wire names. It does not establish every status/errorCode value for all branches, exact XML whitespace/attribute ordering, or byte-for-byte serialization. Existing native ScanResponseMetadata and test_scan_result.cpp already represent and assert status=success, errorCode as a string, imageName and encoding=base64; they do not yet serialize the full XML document.

## GetNextPage success/error serializer — final call-flow refinement (2026-11-29)

The complete GetNextPage body (0x004F2558–0x004F2A93) confirms the actual setter roles, beyond the decoded string bytes:

1. The success serializer calls the TXMLResponseScanType interface at TScanCommand+0x34 with value "success" through slot +0xB8. This is the value of the response status field, not an XML member name.
2. It obtains the scaned-image child through slot +0xB4.
3. It reads the page payload from the image/result object at TScanCommand+0x20. State 2 converts the image object through 0x004ECE2C and 0x004735C4; states 3 and 4 initialize an empty string.
4. It passes value "base64" through the child interface slot +0xB8 (encoding attribute), then passes the payload string through child slot +0x68 (element text).
5. State 1 takes the error path and jumps past this success serializer. It copies the existing error text or the fallback "Operation failure. Unknown Error!" into global error buffers; exact ErrorCode/status serialization for that branch remains unresolved.

Therefore the proven success document shape is:
- root: response-scan
- root status attribute: success
- root errorCode attribute: string field (value depends on error path; not yet fully mapped)
- child: scaned-image
- child imageName attribute: image name set by the output path (exact producer still to correlate)
- child encoding attribute: base64
- child element text: Base64 payload

The literal request-side error key at 0x004F2BF8 is not the response errorCode member. The output schema's status/errorCode/imageName/encoding names are decoded from the response accessor bodies. Keep the XML state-byte branches 1–4 separate; only the state-2 image conversion and states-3/4 empty-payload behavior are established here.

## 2026-11-29 — Linux scan response serializer implemented

A pure serializer is now implemented in python/src/emwat_linux/protocol.py as serialize_scan_response(). It emits the recovered response-scan shape: root status and optional errorCode attributes; optional scaned-image child; imageName and encoding attributes; Base64 payload in child text. The caller supplies status/error_code/image_name/image_data, so the implementation does not invent error-code mappings or filename ownership. Empty payloads serialize as an empty child; Base64 size is preflighted before expansion.

Four protocol tests cover successful Base64 round-trip, XML attribute escaping and empty payload, error response without image child, input validation and response-size bounds. Python bridge CI on commit 38a9979b passed all 340 tests with 3 skipped. Native image core passed all five CTest suites including sanitizer/build-test; GTK activation and Debian package lifecycle passed.

This is a shape-level serializer, not byte-for-byte Delphi XML writer parity: XML declaration, whitespace and attribute ordering remain unverified. It is not yet connected to an EMWAT scanner method handler because the top-level scan method class/parameter names, imageName producer, and full errorCode mapping remain open. The existing dispatcher still correctly returns 501 for unregistered methods.

## Final request-config enum ownership correction — 2026-11-29

The earlier note that the none/jpg/yes/no comparisons in VerifyConstraints were unassigned is superseded by the accessor/caller crosswalk in docs/SCANNER-XML-ROOT-AND-PROPERTY-NAMES-2026-11-28.md:

- Config.type accepts none and jpg; this selects the default TIFF/JPEG path when none is used and the JPEG-specific path when jpg is selected.
- Config.driverDialog accepts none/yes.
- Config.imageEditor and Config.multiJpegSupport are disabled by literal no; their non-no values remain enabled.
- Config.previousImageName is a path string; the code checks whether it exists before using it.
- These map to TScanCommand offsets +0x1D/+0x1B, +0x1E/+0x1C/+0x18, +0x19, +0x1A, and +0x2C/+0x29 respectively.
- Output.forceSinglePageFiles remains a separate AnsiString attribute whose absent default is no; do not confuse it with Config.type or the Constraints child.

This closes ownership of the four lexical values none/jpg/yes/no. Exact absent/empty defaults for every Config property, accepted values beyond those observed, and downstream forceSinglePageFiles splitting behavior remain open.

## Top-level scanner method bridge — outer parameter recovered (2026-11-29)

The connector-handler trace (run 46246499897, artifact 15304675732) confirms the outer-to-inner request path:

- TEmwatMethod.Invoke reads the XML class value, resolves the Delphi class by prefixing T, and calls its PerformMethod. This is why the Linux dispatcher must use an explicit allowlist rather than unrestricted reflection.
- TFaxDocument.PerformMethod at 0x005EEB48 extracts the outer dictionary key document. Its value is the inner scan-document XML string.
- It constructs TScanCommand (0x004F21DC), calls GetNextPage (0x004F2558), obtains the response XML from TScanCommand+0x34 through interface slot +0x54, and returns that XML string to the outer bridge.
- The error/log text in this handler says "[Invoke ScanDocument].", but this is not sufficient to prove the outer XML class value. The exact class string used to resolve TFaxDocument remains to be extracted from a real request or the class-registration/constructor path. Do not register a guessed class name.
- TScanDocument.PerformMethod at 0x005EE82C is a separate handler: it consumes wordConfig, wordBody, letterImages, and signData and calls TWordViwer.LoadDocument. Do not confuse this Word-document path with TFaxDocument's scanner path.

The Python serialize_scan_response helper now produces the inner response-scan XML shape, but it is not yet connected to a dispatcher handler. Remaining integration gates are the exact outer class value, exact outer request envelope fixture, imageName producer, and errorCode mapping. The inner document parameter name "document" and inner root "scan-document" are proven.

## 2026-11-29 — Inner scan-document parser implemented

Added python/src/emwat_linux/scan_request.py with immutable request/config/output/constraints models and parse_scan_document_request(). It parses only the inner document parameter; the outer EMWAT envelope remains separate in protocol.py.

The parser preserves lexical strings (including colorDepth such as "024"), preserves unknown attributes/child tags, leaves unproven Config defaults absent, and applies only the proven absent Output.forceSinglePageFiles default "no". It rejects malformed XML, DTD/entity declarations, duplicate known nodes, invalid UTF-8, and oversized input.

Six tests cover the request hierarchy, lexical preservation, unknown extension fields, the proven forceSinglePageFiles default, absent nodes, malformed/unsafe input, duplicate nodes and size/type bounds. This is a parser/contract layer only: no scanner hardware is invoked, no errorCode values are invented, and no dispatcher handler is registered until the outer class fixture and SANE option mapping are validated.

## Response status initialization and setter ownership — 2026-11-29

The new immediate-reference artifact (workflow run 46247051412, artifact 15304028883) adds two useful facts:

- TScanCommand constructor at 0x004F21DC initializes TXMLResponseScanType.Status with the literal "error" at 0x004F22A4. GetNextPage overwrites Status with "success" only on the success serializer path. Thus "error" is the proven initial status value.
- The literal references for ErrorCode (0x004EBAF0), imageName (0x004EBCF8), and encoding (0x004EBE40) occur only inside their generated setter bodies in the immediate-reference scan. No direct immediate caller was found in the scanned BPL procedures. This does not rule out indirect VMT/interface calls or another module, so it is not proof that ErrorCode/imageName are unused.

The current GetNextPage path sets status=success, encoding=base64, and the Base64 child text. The exact producer of imageName and the setter/value path for ErrorCode remain unresolved. The fallback error message and request-side error attribute are not substitutes for the response ErrorCode value.

## TScanCommand VMT field table — final object layout (2026-11-29)

The completed VMT/field-table artifact (workflow run 46246499897, artifact 15304881124) identifies TScanCommand VMT 0x004F1F94, instance size 0x40, and the following Delphi fields:

| Offset | Exact TD32 field name | Meaning |
|---:|---|---|
| +0x20 | ResultImage | Current TResultImage object |
| +0x24 | FEditorForm | Image editor form reference |
| +0x28 | FCommandState | GetNextPage/DoRequest state byte (observed values 1–4) |
| +0x29 | FIsNextPageRequest | Boolean selecting NextPage vs NewDocument path |
| +0x2C | FPreviousReturnedFileName | Previous returned image filename |
| +0x30 | FRequestXML | Request-side scan-document XML object |
| +0x34 | FResponseXML | Response-side response-scan XML object |
| +0x38 | FHasConstraints | Constraint-presence flag |

This supersedes any earlier tentative naming of +0x29 as a generic error flag: it is FIsNextPageRequest. The state byte at +0x28 is FCommandState; its values 1–4 are still not fully semantically named. The request and response XML objects are separate fields, not one shared document object. The class's constructor initializes FResponseXML.Status to "error"; the successful GetNextPage path changes it to "success".
