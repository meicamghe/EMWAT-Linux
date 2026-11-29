# EmwatMethods.bpl string inventory — 2026-11-29

## Source and interpretation boundary

Source: user-provided `EmwatMethods-Strings.txt` (5,769,506 bytes), extracted strings from `EmwatMethods.bpl`. The line references below are line numbers in that uploaded text file, not offsets in the original PE image.

This is a string/symbol inventory, not a runtime trace. A method name, XML tag, property, error literal, or log message proves that the text is present in the extracted binary; it does **not** by itself prove that a browser request reaches the code, that a response is serialized in a particular order, or that a corresponding Linux handler is complete. Runtime dispatch and call-site/body evidence remain authoritative.

## 1. Connector handler names present in the BPL

The connector symbol block at lines 88996–89020 includes these Delphi classes and `PerformMethod` entries:

- `TEditWordDocument`
- `TScanDocument`
- `TFaxDocument`
- `TGetEmwatVersion`
- `TSetEmwatVersion`
- `TImageEdition`
- `TEditExcelWorkBook`
- `TCompareWordDocument`
- `TShowEmwatSetting`
- `TShowLastEditedDocs`
- `TShowSendLog`
- `TUpgradeEmwat`

The source also contains `TEditWordDocument` and `TScanDocument` RTTI fragments around lines 74748–74770. This list is a candidate method inventory; the exact class-to-request contract must be taken from the runtime dispatch crosswalk in `docs/CONNECTOR-HANDLER-ENTRYPOINT-INVENTORY.md`, not inferred from symbol order.

## 2. Word/document workflow symbols

The Word viewer symbol inventory around lines 95391–95419 includes:

- Document setup and loading: `LoadDocument`, `PrepareDocument`, `ProtectDocument`, `QuitWord`
- Word field handling: `AddXmlWordConfigFieldsToDic`, `CollectFieldsSets`, `FillMSWFields`, `FillField`, `FillImageField`, `GetXmlFieldInfo`, `GetFieldValue`, `SetFieldValue`, `FindFieldInActivefields`
- Image/signature insertion: `AddImagesToDoc`, `GetCaptionItems`, `GetCaptionItemFont`, `GetImageResolution`, `EmbedTextToImage`
- Save/close and timers: `SilentSaveEmwatDoc`, `OnTmrAutoSave`, `WordAppDocumentBeforeClose`, `WordAppDocumentBeforeSave`
- Print preparation: `PreparePrintDocument`, `FillPrintDocFields`, `StoreFieldValuesForPrint`, `PrintWithGamPrintOptions`, `BGPrintWithGamPrintOptions`

Log strings around lines 165650–165680 mention twin-field lookup, `SignsArea`, image-file creation, `GetImagesFromXML`, `AddImageToDoc`, `signText`, and image validation. These strings reinforce that Word processing includes field, image, and signature paths; they do not establish the exact input schema or complete mapping.

## 3. XML response and payload vocabulary

The uploaded strings include these response identifiers and fields:

| Subsystem | Exact strings present | Source lines |
|---|---|---:|
| Word | `response-word`, `return-types`, `status`, `errorCode`, `mimetype` | 165332–165334 |
| Scanner | `response-scan`, `scaned-image`, `status`, `errorCode`, `imageName`, `encoding` | 165955–165957 |
| Excel | `Response-Excel`, `return-types`, `status`, `errorCode`, `mimetype`, `AllowCopy`, `AllowSave` | 166120–166126 |
| Global | `GlobalResponseXML`, `TXMLGlobalResponseType`, `Status`, `ErrorCode` accessors | 43442–43458; 93610–93616 |
| Image edition | `Imageeditionresposexml`, `TXMLResponseImageEditionType`, `TXMLEditedimageType`, `Editedimage`, `Status`, `ErrorCode` | 116669–116675; 150243–150269 |

The exact spelling `scaned-image` and `Imageeditionresposexml` is preserved from the binary. These are identifiers, not corrections to a presumed external schema. The presence of `response-word` does not replace the captured PCAP contract already documented elsewhere.

### Image-edition config

The config RTTI block (lines 116669–116675) exposes getters/setters for:

- `Movalbe` (Delphi method name `Get_Movalbe` / `Set_Movalbe`)
- `Addable`
- `Removable`
- `IsLightPenActive`
- `Output`
- `Printable`

The misspelling `Movalbe` is present in the extracted binary and must not be silently normalized when implementing a wire-compatible XML name. The response RTTI also includes an `Editedimage` element and an `Encoding` setter (around lines 150243–150269). Exact root/child nesting and actual serialized attribute casing still require schema/body or runtime confirmation.

## 4. Error vocabulary recovered from strings

The error block around lines 164972–164996 contains:

| Code | Exact message |
|---|---|
| `Err_0` | Identifier present; no adjacent message string was recovered. |
| `Err_20000` | `Exception:` |
| `Err_20001` | `Request XML is invalid.` |
| `Err_20002` | `Request Doc is Empty.` |
| `Err_20003` | `Error on connect to MS-Word. Exception:` |
| `Err_20004` | `Can not open document.` |
| `Err_20005` | `Error on insert sign to word document. Exception:` |
| `Err_20006` | `Field "%s" of Twin fields not found in Doc.` |
| `Err_20007` | `Temp path not Found.` |
| `Err_20008` | `Scan failed on %s. The error code(s)= %s` |
| `Err_20010` | `Loading image failed. The image may be corrupted or invalid.` |
| `Err_20016` | `Error on connect to MS-Excel. Exception:` |
| `Err_20017` | `Can not open WorkBook.` |
| `Err_20018` | `User local folder not Found.` |
| `Err_Ignore` | `The operation was canceled by user.` |

No message for `Err_20009` or `Err_20011`–`Err_20015` was identified in this block. Do not invent meanings for missing codes. The separate scan error string `<ScanDoc HasError>. ErrorXML:` occurs around lines 165987–165990.

## 5. Scanner, image, TIFF and printing evidence

### Scanner

Strings around lines 165987–165990 include:

- `Gam Scanner`
- `SCAN: NextPage Requested.`
- `SCAN: NewDocument.`
- `Operation failure. Unknown Error!`
- `<ScanDoc HasError>. ErrorXML:`

The scan response vocabulary above includes `response-scan` / `scaned-image` / `imageName` / `encoding`. This does not establish a complete scanner XML contract, ADF/duplex semantics, or the Linux SANE mapping.

### Images and TIFF

- `CreateImageFile`, `GetImagesFromXML`, `AddImagesToDoc` appear in Word/image log strings around lines 165409–165410 and 165676–165680.
- `Save_Tiff_MultyPages`, `LoadImageToGearHandle`, `GetImagePageNumber`, and `GearErrorHandling` appear around line 164934.
- `CreateTiff.TiffOut`, `Tiffout function called.`, and `Tiffout function succeed.` appear around lines 165400–165405.
- `igLzw32s.Dll loaded.` and image buffer/format error strings occur around lines 165655–165680.

These are consistent with the existing TIFF/ImageGear analysis; they do not supersede the call-site and VMT evidence in the dedicated reports.

### Printing

The strings around lines 165735–165769 describe separate print phases:

1. main receivers (`PrntRecJob`);
2. CC receivers (`PrntCCJob`);
3. archive (`PrntArchiveJob`);
4. selected jobs (`PrntSelectedJob`).

They also include `current print count`, per-job start/end, Word print wait/timeout messages, `print-app.quit executed`, `Printer handle closed`, and `print doc[%d] file delete executed`.

The separate strings `JobFinishes.GAM`, `PrintWordDoc waitout for completting print job of MS.Word...`, and Windows Spooler/taskkill commands occur around lines 165375–165415. Keep the print-queue completion signal, sentinel-file observation, output-file existence, and TIFF completion as distinct gates; this inventory does not establish that they share one producer.

## 6. Implementation cross-check and next work

The current work branch already contains a conservative outer XML parser, an explicit allowlisted dispatcher, a Word response serializer, a dedicated scan-request parser, and extensive Writer/image/scanner/print analysis. This inventory does not justify registering additional handlers by name alone.

Next evidence-backed tasks:

1. Reconcile each connector class above with the runtime VMT dispatch crosswalk and the request parameter keys actually read by its handler.
2. For each response family, recover XML root, child order, required/optional fields, status/error semantics, encoding, and file ownership from serializer bodies or sanitized request/response fixtures.
3. Compare the image-edition config/response RTTI with the corresponding XML helper bodies before implementing it; preserve the exact `Movalbe` spelling if confirmed as the serialized name.
4. Extend the error map only where code bodies or captured responses identify which error is emitted for which failure.
5. Keep scan, TIFF, and print implementation gates separate; no physical device or live Almas acceptance is claimed by this static inventory.

## Source references

- User-provided upload: `EmwatMethods-Strings.txt` (5,769,506 bytes; extracted text from `EmwatMethods.bpl`).
- Connector dispatch crosswalk: `docs/CONNECTOR-HANDLER-ENTRYPOINT-INVENTORY.md`.
- Scanner request/response implementation notes: `docs/PARALLEL-CLOSURE-UPDATE-2026-11-29-2.md`.
- Almas acceptance gate: `docs/ALMAS-LIVE-END-TO-END-ACCEPTANCE.md`.
