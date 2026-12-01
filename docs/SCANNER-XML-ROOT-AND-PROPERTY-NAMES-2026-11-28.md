# Scanner XML root and constraint property names — 2026-11-28

## Evidence

- Workflow: `EMWAT scanner XML root and property string closure`
- Run: `46120998177`
- Artifact: `15253432241`
- Procedures: `NewScanDocument` (`0x004E9D5C`), `LoadRequestXML` (`0x004F2B18`), `VerifyConstraints` (`0x004F2C4C`), and `TXMLConstraintsType` property accessors.

## XML names recovered

The inline UTF-16 strings and their use sites establish:

- Document root: `scan-document` (string at `0x004E9DE4`, passed by `NewScanDocument` to XML interface slot `+0x8C`).
- Constraints child/object name: `constraints` (string at `0x004EA9C7`).
- Constraint properties:
  - `colorDepth`
  - `minResolution`
  - `maxResolution`
  - `maxFileSize`
- Error property: `error` (string at `0x004F2BF8`).
- Error prefix: `<ScanDoc HasError>. ErrorXML: ` (string at `0x004F2C0C`).

The property names appear in both getter/setter-related code paths. The XML property `maxFileSize` is the value already confirmed as KiB (1024-byte units); resolution values are normalized by the GearType path described in `docs/SCANNER-RESOLUTION-AND-FILESIZE-UNITS-2026-11-28.md`.

## Important distinction

`scan-document` is the document root passed into the XML creation interface. The string `constraints` is the constraints object/property name used by the constraint type. Do not infer unobserved attributes, namespace URIs, XML declaration/version, or default values from these strings alone.

## Remaining XML contract work

1. Confirm the XML interface slot `+0x8C` operation name and whether it creates a root element or binds a document node.
2. Trace `LoadRequestXML` field-by-field to establish required/optional fields and defaults.
3. Determine whether `colorDepth` accepts only the four selector values already observed (1, 4, 8, 24) or has string aliases.
4. Confirm serialization order and exact handling of absent/empty constraints.

## ForceSinglePageFiles final body crosswalk (2026-11-29)

- XML output attribute: `forceSinglePageFiles`.
- Getter-shaped routine: `0x004EA7A8` (TD32 says Set, but its EDX parameter is an output AnsiString address).
- Default: AnsiString `no`, assigned by `@System@@LStrAsg` via IAT `0x0062ED30` before checking the attribute.
- If the attribute is absent, the output stays `no`; if present, it is read and converted to a string.
- `0x004EA760` is the `constraints` child-node registration/AfterConstruction path, not the ForceSinglePageFiles getter.
- Do not Boolean-coerce; accepted non-default lexical values remain to be established.

## 2026-11-29 — Output property and response contract

The output model's `forceSinglePageFiles` getter-shaped routine at 0x004EA7A8 defaults to AnsiString `no` via rtl230 @LStrAsg, then reads/converts the attribute if present. The setter-shaped routine at 0x004EA8A8 writes the attribute through XMLRTL SetAttribute. 0x004EA760 registers the separate `constraints` child. Next-page output suffixes are .tif/.jpg/.bmp. Response remains response-scan v1.0 with status, errorCode and scanedimage/imageName/encoding.

## 2026-11-29 — Config value ownership closed

Under the scan-document config model: `type` accepts `none/jpg` (default TIFF/JPEG selection); `driverDialog` accepts `none/yes`; `imageEditor` and `multiJpegSupport` are disabled only by literal `no`; `previousImageName` is a path checked for existence. These map to TScanCommand offsets +0x1D/+0x1B, +0x1E/+0x1C/+0x18, +0x19, +0x1A, and +0x2C/+0x29 respectively. The separate output attribute `forceSinglePageFiles` defaults to AnsiString `no`; downstream file-splitting semantics remain open.

## Final response-schema and accessor correction — 2026-11-29

The `TXMLOutputType` accessors are shifted in TD32: `0x004EA760` resolves the `constraints` child; `0x004EA7A8` reads `forceSinglePageFiles` and defaults the returned AnsiString to `no` when absent; `0x004EA8A8` writes the `forceSinglePageFiles` attribute.

The response is a separate XML document: XML version 1.0, root `response-scan`, attributes `status` and string-valued `errorCode`, and child `scaned-image`. The child has `imageName` and `encoding` attributes; the Base64 image is the element text. The successful page path writes `status=success` and `encoding=base64`. Do not spell the child as `scanedimage`; the literal is `scaned-image`.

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

## Top-level scanner method bridge — outer parameter recovered (2026-11-29)

The connector-handler trace (run 46246499897, artifact 15304675732) confirms the outer-to-inner request path:

- TEmwatMethod.Invoke reads the XML class value, resolves the Delphi class by prefixing T, and calls its PerformMethod. This is why the Linux dispatcher must use an explicit allowlist rather than unrestricted reflection.
- TFaxDocument.PerformMethod at 0x005EEB48 extracts the outer dictionary key document. Its value is the inner scan-document XML string.
- It constructs TScanCommand (0x004F21DC), calls GetNextPage (0x004F2558), obtains the response XML from TScanCommand+0x34 through interface slot +0x54, and returns that XML string to the outer bridge.
- The error/log text in this handler says "[Invoke ScanDocument].", but this is not sufficient to prove the outer XML class value. The exact class string used to resolve TFaxDocument remains to be extracted from a real request or the class-registration/constructor path. Do not register a guessed class name.
- TScanDocument.PerformMethod at 0x005EE82C is a separate handler: it consumes wordConfig, wordBody, letterImages, and signData and calls TWordViwer.LoadDocument. Do not confuse this Word-document path with TFaxDocument's scanner path.

The Python serialize_scan_response helper now produces the inner response-scan XML shape, but it is not yet connected to a dispatcher handler. Remaining integration gates are the exact outer class value, exact outer request envelope fixture, imageName producer, and errorCode mapping. The inner document parameter name "document" and inner root "scan-document" are proven.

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
