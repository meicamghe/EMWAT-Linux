# Parallel reverse-engineering follow-up — 2026-11-29

## Validation snapshot

- Branch: `work/parallel-closure-2026-11-28`
- Analyzed head: `80547b881bfd6364109d06f5b361f8c602d0b71c`
- Reverse-engineering run #85: [46228412666](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46228412666) — all three jobs succeeded.
- Deep follow-up run #56: [46227610621](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46227610621) — all four jobs succeeded.
- GDI+ ownership/codec run #11: [46227178460](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46227178460) — all five jobs succeeded.
- The PR-triggered Debian package, GTK smoke, native image core, and Python bridge checks for the analyzed head also succeeded (run IDs 46228416704, 46228416675, 46228416668, 46228416655).
- Artifacts reviewed: Word/print dispatch, image/scanner UI, scanner result ownership, ImageEn acquisition helpers, GDI+ TIFF encoder/worker, and connector handler traces.

All findings below are static PE/TD32 evidence. Passing CI validates the analysis jobs and existing Linux regression suite; it is not a live Almas, Word, scanner, or physical-printer acceptance test.

## Lane A — Word COM event wiring and save/close behavior

### Event callback records — corrected COM field crosswalk

The bounded code range `0x004B8C80–0x004B8D20` writes method pointers and the associated `TWordViwer` instance into the Word event object. The actual COM event-field offsets and behavior crosswalk supersedes stale TD32 procedure labels:

| Event field / offset | Handler VA | Actual event meaning |
|---|---:|---|
| `FOnDocumentBeforeClose +0x80/+0x84` | `0x004CD154` | close/save-decision callback |
| `FOnDocumentBeforePrint +0x88/+0x8C` | conditional | `LoadOptions` (`0x004D00AC`) or `WordAppDocumentBeforePrintBGPrint` (`0x004CE030`) |
| `FOnDocumentBeforeSave +0x90/+0x94` | `0x004CD54C` | custom save callback |
| `FOnNewDocument +0x98/+0x9C` | `0x004CD9C0` | new-document callback |

The branch selecting the `+0x88` callback tests `TWordViwer+0x3C` (the background-printing flag). The TD32 labels for the three other procedures are shifted/stale: `0x004CD154` is labelled BeforeSave but is assigned to BeforeClose; `0x004CD54C` is labelled NewDocument but is assigned to BeforeSave; `0x004CD9C0` is labelled WindowActivate but is assigned to NewDocument. Use event-field layout and callback body, not symbol names.

### BeforeClose callback — 0x004CD154

It first checks that the event document matches the active document at `TWordViwer+0x48`. If `ReadyToClose` at `+0x5E` is zero, it writes `0xFFFF` to the by-reference COM Cancel argument and exits: this is a busy/close gate, not the BeforeSave behavior. When the gate is open, it pauses the autosave timer, queries Word's Document.Saved property through slot `+0xD8`, and, when unsaved and `OpenAsFree` is set, displays the custom Persian Yes/No/Cancel prompt. Cancel sets the event Cancel flag; Yes selects SaveChanges=-1; No selects SaveChanges=0. The callback then calls Word `_Document.Close` through slot `+0x29C` with three Variant arguments, releases the document interface and clears the window state. `OpenAsFree` source/value remains unresolved. The formal event DISPID is not mapped, but the field assignment and callback body establish its BeforeClose role.

### BeforeSave callback — 0x004CD54C

The actual BeforeSave callback is `0x004CD54C`, not `0x004CD154`. It checks `IsSaveWithAutoSave`, document identity and `OpenAsFree`; its custom path sets busy/save flags, calls Word Document.Save through slot `+0x2BC`, optionally invokes the GAM print-options path for the matching document window, marks the Word document Saved through slot `+0xDC`, resets flags, and cancels Word's default BeforeSave event. The no-permission path emits the Persian access-denied message. Exact external COM type metadata and live Word/Almas event behavior remain separate acceptance gates.

### BeforeClose-named symbol is not the callback

`0x004CCBBC` (`WordAppDocumentBeforeClose` in TD32) is a print-field filtering helper. Its bounded direct caller is `FillImgFldsForPrint` at `0x004CCF8F`, itself called during `GetFieldIndexInList`; it returns a Boolean used by the print-field loop. It is not the registered close event.

## Lane B — Scanner request XML and paging contract

### Request loading

`TScanCommand.LoadRequestXML` (`0x004F2B18–0x004F2C4B`) gates loading on two initialized global XML/interface objects (`0x0062A7FC`, `0x0062A850`). It dispatches XML interface methods through offsets `+0xB8`, `+0xBC`, `+0x68`, and `+0x54`, and records an error result through global `0x0062B3CC` on the error path. Exact static XML names are already established by `docs/SCANNER-XML-ROOT-AND-PROPERTY-NAMES-2026-11-28.md`: root `scan-document`; child `constraints`; constraint fields `colorDepth`, `minResolution`, `maxResolution`, `maxFileSize`; error property `error`. The root string is passed by `NewScanDocument` to XML interface slot `+0x8C`. Remaining uncertainty concerns absent/empty defaults, serialization ordering and exact values—not the property spellings.

### Constraint values and object fields

`TScanCommand.VerifyConstraints` (`0x004F2C4C–0x004F323F`) compares some values against `none`, `jpg`, `yes`, and `no`; these literals are confirmed, but their individual property ownership is not. The established numeric mapping is: `colorDepth` 1/4/8/24; `minResolution` at command offset `+0x0C`; `maxResolution` at `+0x10`; `maxFileSize` at `+0x14` in KiB. `FHasConstraints` is stored at `+0x38`. Other observed destination offsets (`+0x18`, `+0x19`, `+0x1A`, `+0x1B`, `+0x1C`, `+0x1D`, `+0x1E`, `+0x29`) need consumer correlation before assigning semantic names.

Persian validation messages are confirmed:
- `تصوير بايد %s باشد.`
- `رزولوشن تصوير بايد حد اقل %d باشد.`
- `رزولوشن تصوير بايد بين %d و %d باشد.`
- `رزولوشن تصوير بايد حداكثر %d باشد.`

### Paging protocol

The scanner path contains the exact messages `SCAN: NextPage Requested.` and `SCAN: NewDocument.`, plus `success`, `base64`, `document`, `.tmp`, and `[Invoke ScanDocument].`. `GetNextPage` is `0x004F2558–0x004F2A93`; `HasError` is `0x004F2A94–0x004F2B17`. The deep follow-up artifact traces the response-image ownership through `TSetOfSinglePageImages` and `TSetOfMultiPageImages`, and traces paging callers, but the complete request/response XML schema and page-advance semantics are not yet closed.

## Lane C — ImageEn and image-editor boundary correction

The latest ImageEn artifact closes the first acquisition edge and corrects the earlier candidate interpretation:

- `0x004B012C` is an import-jump thunk through IAT `0x00630D84` to `PKIECtrl23.bpl!TImageEnMIO.Acquire`.
- `TfrmImageTools.InsertPicture` (`0x0050A29C–0x0050A413`) calls that Acquire thunk at `0x0050A364`, after obtaining the active `TImageEnMView`/MIO object and setting byte `[MIO+0x38]` to 1. This is the strongest current application-to-ImageEn acquisition callsite.
- `0x004B0154` is not acquisition: it is `PKIECtrl23.bpl!TImageEnMIO.PrintImage` through IAT `0x00630D70`. Its four direct callsites are in `TfrmImageTools.DoPrintingPanel` (`0x0050A7C3`, `0x0050A8A6`, `0x0050A999`, `0x0050AA85`).
- `0x00624F4C` is an eight-byte `.itext` routine named `iewia` that only decrements global `0x0062B404` and returns; it is not the Acquire implementation.
- `TfrmImageTools.ScanPicture` at `0x0050A298` is a one-byte `ret` stub. The actionable acquisition edge is in `InsertPicture`, not this stub.

The `TfrmSimpleImageEditor` VMT candidate at `0x004F046C` has a matching self pointer, instance size `0x43C`, and parent `TCustomForm`. Treat it as a UI/editor class candidate, not proof of scanner hardware acquisition. The TWAIN/WIA lane still needs the upstream caller/command that selects a scanner, the actual `TImageEnMIO` source configuration, and ADF/duplex property mapping.

## Lane D — GAM printer configuration and TIFF producer

### Printer configuration

The `Zanprinter` traces establish the following code boundaries:
- `GetPrinterName` at `0x0047CAF0` enumerates printer records and compares their names against `zvprt1`.
- `GetZanInstallDir` at `0x0047CC94` checks the installed driver path, using the uninstall registry location `Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\zvprt50` and `UninstallString`; its fallback path checks for `GAMPrinterSetup.exe` and can invoke `Open`/ `RunAs`.
- `SetPrinterForTiffout` at `0x0047D238` reads the `policy` and `allusersfolder` settings and constructs a `zvprt50\\` destination path.
- `CheckPrinterPaused` at `0x0047D448` writes printer configuration through the profile-API helper. The helper crosswalk identifies `GetPrivateProfileIntW`, `GetPrivateProfileStringW`, `WritePrivateProfileStringW`, `RegOpenKeyExW`, and `RegQueryValueExW`.

The configuration literals are now grouped by file:
- `save.ini`: section/key literals `save`, `folder`, `basefilename`, `popupdialog`, and `filexistact`.
- `image.ini`: section `image`; keys `fileformat`, `imagecolor`, `compression`, `pagetype`, and `rowsperstrip`; corresponding literals include `tiff`, `256`, `lzw`, `0`, and `Each page as a single strip`.
- `general.ini`: section `general`; keys `hidestsdialog` and `sentinel`; values include `1` and `JobFinishes.GAM`.

These strings and profile-write callsites provide a much stronger Linux printer-adapter contract, but the helper argument order and effective INI file paths should be confirmed before implementing a config writer.

### TIFF and job completion remain distinct

The GDI+ static sequence is already closed in the preceding TIFF audit: initial MultiFrame Save, frame count, frame selection, SaveAddImage per additional page, and final SaveAdd(Flush), with LZW compression. The print worker's `JobFinishes.GAM` is a separate printer-job completion sentinel. New trace work has expanded the producer search into GAM printer/VCL callers and Winspool status helpers; do not treat the sentinel as the TIFF itself, and do not port global Windows Spooler restart behavior to Linux.

## Next concrete work

1. Resolve `0x00630D70` to its exact imported DLL/API and trace the `DoPrintingPanel` loops to identify the object being iterated.
2. Finish scanner XML schema mapping: correlate `VerifyConstraints` object offsets with constructor fields, XML interface property names, and result consumers.
3. Trace the GAM TIFF producer through `Zanprinter` profile writes and the `JobFinishes.GAM` producer/consumer chain; determine whether the sentinel is created by the driver, monitor, or spooler callback.
4. Decode the active Word event connection-point setup and the full BeforeClose/BeforeSave Cancel data flow; preserve live Save/Discard/Cancel behavior as the acceptance oracle.
5. Only after those contracts are stable, implement scoped Linux equivalents (CUPS/IPP job completion, TIFF file lifecycle, scanner result paging). No Windows-only process killing or global spooler restart.

## Guardrails

- No runtime behavior was changed in this analysis batch.
- No claim of live Almas, physical printer, scanner, or Windows Word validation is made.
- PR #6 remains Draft/open/unmerged unless explicitly directed otherwise.


### ImageEn acquisition correction — exact import and caller

The `emwat-deep-imageen-acquisition` artifact from Run #56 resolves the Acquire import: `0x004B012C → IAT 0x00630D84 → PKIECtrl23.bpl!TImageEnMIO.Acquire`. The direct caller at `0x0050A364` is inside `TfrmImageTools.InsertPicture`, immediately after the MIO object's `+0x38` byte is set. Conversely, `0x004B0154 → IAT 0x00630D70 → TImageEnMIO.PrintImage`; it belongs to the printing-panel lane. This closes the method-name ambiguity but not scanner selection, source configuration, or ADF/duplex behavior.

## Parallel closure update 2 — 2026-11-29

This update incorporates the scanner/ImageEn, printer-profile, and Word autosave artifacts. These are static findings from the EmwatMethods BPL analysis; they do not establish physical-device behavior.

### Scanner XML — request, output, and response models separated

The request/config object exposes the following string properties through the generated XML accessors:

- `type`
- `driverDialog`
- `imageEditor`
- `multiJpegSupport`
- `previousImageName`

The output object is separate and exposes `forceSinglePageFiles` plus a `constraints` child. The constraints child exposes integer properties `colorDepth`, `minResolution`, `maxResolution`, and `maxFileSize`.

A useful correction to the TD32 names: the getter at `0x004EA760` accesses the XML key `constraints`, while the getter at `0x004EA8A8` accesses `forceSinglePageFiles`. Their TD32 getter labels appear swapped. The setter at `0x004EA7A8` writes the key `forceSinglePageFiles`; it explicitly compares the supplied value with the literal `no` before inserting the value into the dictionary. This proves the key and a special `no` branch, but does not yet prove the default when the property is absent or empty.

The string comparisons in `TScanCommand.VerifyConstraints` now align with the generated getter order: `type` is tested against `none` and `jpg`; `driverDialog` against `none` and `yes`; `imageEditor` against `yes`; `multiJpegSupport` against `no`; and `previousImageName` against `no`. This is a static accessor/vtable crosswalk, not a captured runtime XML sample. The numeric constraints and Persian validation messages remain as previously recorded.

The response object is distinct again: its constructor creates a version-`1.0` `response-scan` root. Its generated properties are `status`, `errorCode`, and `scanedimage`; the nested scanned-image object exposes `imageName` and `encoding`. Do not collapse this response schema into the request's `scan-document` root.

Still open: missing/empty defaults, exact serialized XML ordering, complete `forceSinglePageFiles` semantics, response status/error values, and the remaining consumer mapping for the constraint object fields.

### Word — source of the close/save mode flag narrowed

The byte at `TWordViwer+0x5F` is the mode flag consulted by the corrected BeforeClose and BeforeSave handlers (previously described as the `OpenAsFree` flag based on its behavior). Its writer is now located in `TWordViwer.OnTmrAutoSave` at `0x004B9682`.

That timer reads the XML document-config object at `TWordViwer+0x40`, calls its status getter (vtable slot `+0xAC`) and view-mode getter (slot `+0xB0`), compares those returned strings against two embedded constants, and writes the resulting Boolean to `+0x5F`. The exact constant strings and their semantic values still need decoding; therefore the derivation is located, but the full truth table is not yet claimed.

The adjacent `+0x5E` ReadyToClose gate is also actively managed by the same timer: it is cleared during the timer's transition and set again on later paths. The existing event analysis remains: BeforeClose checks `+0x5E`, and when the gate is closed writes Cancel=-1; when open it checks Word's Saved state and, if `+0x5F` is set, offers Save/Discard/Cancel. BeforeSave also consults `+0x5F` before its custom Save path.

Next Word work: decode the two embedded status/view-mode constants, establish where the XML config object is populated, and preserve the existing real Save/Discard/Cancel acceptance test as the behavioral oracle.

### GAM printer — correct the INI key/value crosswalk

`Zanprinter.CheckPrinterPaused` at `0x0047D448` uses the `WritePrivateProfileStringW` thunk (`0x00402910`) to write the driver's `general.ini`. The exact entries are:

- `[general] hidestsdialog=1`
- `[general] sentinel=1`
- `[general] sentinelfile=JobFinishes.GAM`

This corrects the earlier shorthand that associated `JobFinishes.GAM` with the `sentinel` key. The filename is the value of `sentinelfile`; the separate `sentinel` switch is `1`.

The print path calls `CheckPrinterPaused` from `TCreateTiff.SeparteImages` before invoking `THidePrintingThread.Execute`. This establishes that EMWAT configures the GAM printer's sentinel name; it does not show EMWAT itself creating that file. The producer remains outside the proven BPL call path and is most likely in the installed GAM printer/monitor component, but that attribution is not yet proven. Do not implement a Linux sentinel producer until its create/delete timing and job association are captured.

### Scanner acquisition — GEAR and ImageEn are independent paths

The production scanner command path reaches `TGearImgProc.SelectScanner` (`0x004EFA96`), which calls `GEAR32PD.DLL!IG_scan_pages` (IAT `0x00630CE4`). `TGearImgProc.SetCurrentPage` (`0x004EFF83`) calls `GEAR32PD.DLL!IG_scan_source_select` (IAT `0x00630CE8`). `TScanDocument.PerformMethod` enters the Word viewer/load path; this GEAR route is distinct from the editor's ImageEn acquisition call.

The separate editor path is `TfrmImageTools.InsertPicture` at `0x0050A364`: it checks `TIEWia.GetRoot` and then calls `TImageEnMIO.Acquire` through `0x004B012C` / IAT `0x00630D84`. `0x004B0154` is `TImageEnMIO.PrintImage`, not Acquire. TWAIN initialization/finalization imports are present, but no direct app-level TWAIN acquisition callsite has been established.

Consequences for Linux parity:
- Do not treat ImageEn/WIA acquisition as proof of the production GEAR scan contract.
- Do not equate the current SANE ADF-simplex path with GEAR behavior.
- The actual meaning of the GEAR source-selection arguments, feeder/ADF mode, duplex flags, and page completion sequence remain open.

### CI and implementation boundary

The four PR workflows for commit `b6310071d311b795f8b002d5e718038749092f51` completed successfully: native image core, GTK desktop smoke, Python bridge transport, and Debian package lifecycle. These validate the current build/package/test paths only. No runtime code was changed in this analysis update; no physical scanner, printer, Almas, or Windows Word acceptance is claimed.

## Evidence correction — 2026-11-29 (supersedes over-broad mappings in Parallel closure update 2)

### ForceSinglePageFiles

The prior update correctly separated the output property from the `constraints` child, but its getter-address and enum crosswalk needs correction:

- `0x004EA760` is not a ForceSinglePageFiles getter. Its body calls XMLRTL `TXMLNode.RegisterChildNode` for the literal `constraints`, then `TInterfacedObject.AfterConstruction`. The TD32 `Get_ForceSinglePageFiles` label is stale.
- `0x004EA7A8` is getter-shaped despite the TD32 `Set_ForceSinglePageFiles` label. It initializes the output AnsiString to the literal `no` through `rtl230.bpl!@System@@LStrAsg`, checks whether the `forceSinglePageFiles` attribute exists, and if present reads/converts that attribute into the output string. Thus the absent-attribute default is the string `no`, not Boolean false. Preserve the lexical string; do not coerce it to a Boolean without a matching XML fixture.
- The `none`, `jpg`, `yes`, and `no` comparisons in `VerifyConstraints` traverse nested XML interfaces. The previous attempt to assign them directly to a flat ordered list of `TXMLConfigType` properties was premature and is withdrawn. Their exact owning nested properties remain unresolved.

The output model still has a `constraints` child with `colorDepth`, `minResolution`, `maxResolution`, and `maxFileSize`. The separate `response-scan` v1.0 schema remains as recorded above.

### Word mode flag writer

The prior detailed print crosswalk said no write to `TWordViwer+0x5F` had been found. That statement is superseded: `TWordViwer.OnTmrAutoSave` writes the byte at `0x004B9682`. It reads the document-config object at `Self+0x40`, calls the status and view-mode getters (slots `+0xAC` and `+0xB0`), compares their strings against embedded constants, and writes the derived Boolean to `Self+0x5F`. This is the flag consumed by the corrected BeforeClose/BeforeSave handlers. The exact literals and truth table remain open; the host-side writer is no longer an open question.

### GAM sentinel lifecycle

The print-worker wait analysis independently confirms that `THidePrintingThread.Execute` consumes the exact `JobFinishes.GAM` file sentinel: it removes a stale file, polls `FileExists` every 10 ms, and uses a deadline of 30 seconds plus 2 seconds per page. If the final existence check succeeds, it sets the worker success byte; `TCreateTiff.SeparteImages` requires that true result before continuing the TIFF path. The sentinel is not the `.tif` output.

The `CheckPrinterPaused` profile write configures `general.ini` as `[general] hidestsdialog=1`, `sentinel=1`, and `sentinelfile=JobFinishes.GAM`. The producer of the sentinel remains outside the proven BPL writer path. Keep the Windows timeout recovery (taskkill `zvprtsrv.exe`, stop/start Spooler) as observed Windows behavior only; do not port it to Linux.

No runtime implementation changed. Physical scanner/printer and live Almas acceptance remain outstanding.

## Final correction and external API cross-check — 2026-11-29

### ForceSinglePageFiles: exact default and method-label correction

The earlier parallel update's mapping of `0x004EA760` as a getter and its direct assignment of the `none/jpg/yes/no` branches to flat config properties were premature. The XMLRTL helper report provides the decisive cross-callsite evidence:

- `0x004EA760` registers the `constraints` child node via `xmlrtl230.bpl!TXMLNode.RegisterChildNode`, then calls `TInterfacedObject.AfterConstruction`. It is not the ForceSinglePageFiles getter; the TD32 label is stale.
- `0x004EA7A8` is getter-shaped despite its TD32 `Set_ForceSinglePageFiles` label. It initializes its AnsiString output to `no` through `rtl230.bpl!@System@@LStrAsg`; if the XML attribute `forceSinglePageFiles` exists, it reads and converts that attribute into the output. If absent, the output remains the literal string `no`.
- Therefore the absent-attribute default is AnsiString `no`, not Boolean false. Preserve this lexical string and do not coerce arbitrary values to Boolean without a real XML fixture and a confirmed caller contract.
- The `none`, `jpg`, `yes`, and `no` branches in `VerifyConstraints` call through nested XML interfaces. The prior direct mapping to a flat ordered list of `TXMLConfigType` properties is withdrawn; exact owning nested properties remain unresolved.

The request root `scan-document`, its `constraints` values, the output-level `forceSinglePageFiles` attribute, and the separate `response-scan` v1.0 structure must remain distinct.

### Word flag writer

The earlier claim that no write to `TWordViwer+0x5F` had been found is superseded. `TWordViwer.OnTmrAutoSave` writes it at `0x004B9682`. The timer reads the document-config object at `Self+0x40`, calls the status and view-mode getters through vtable slots `+0xAC` and `+0xB0`, compares their strings with two embedded constants, and writes the derived Boolean to `Self+0x5F`. The corrected BeforeClose/BeforeSave handlers consume this flag. Exact constants and the truth table remain unresolved, but the writer is inside the BPL and is no longer an open host-side initialization question.

### GAM sentinel consumer and configuration

`THidePrintingThread.Execute` consumes the exact `JobFinishes.GAM` sentinel. It removes stale output before starting, polls `FileExists` every 10 ms, and computes a deadline of 30 seconds plus 2 seconds per page. The final FileExists predicate sets the worker success byte; `TCreateTiff.SeparteImages` requires that true result before continuing TIFF conversion. This sentinel is not the TIFF `.tif` output.

`Zanprinter.CheckPrinterPaused` configures `general.ini` with:
- `[general] hidestsdialog=1`
- `[general] sentinel=1`
- `[general] sentinelfile=JobFinishes.GAM`

The sentinel producer remains unproven and is not present as a literal writer in this BPL. Do not infer that `zvprtsrv.exe` or the Windows Spooler is the producer merely because the timeout recovery path targets them. Keep queue disappearance, the GAM sentinel, TIFF output existence, and Agent heartbeat as separate signals.

### GEAR/ImageGear API documentation — research lead only

The EMWAT binary calls legacy exports `IG_scan_pages` and `IG_scan_source_select` from its GEAR scanner path. Public Accusoft ImageGear documentation for the newer TWAIN API family says `IG_TWAIN_scan_pages` handles one or more ADF pages, while `IG_TWAIN_acquire` is generally used for a single flatbed image ([Accusoft Scan and Acquire Pages](https://help.accusoft.com/ImageGear/v19.2/Windows/DLL/ScanAcquirePages.html)). Its source-selection guide describes `IG_TWAIN_source_open` and source enumeration ([Accusoft Open the Source](https://help.accusoft.com/ImageGear/v19.3/Windows/DLL/OpeningSource.html)). Newer ISIS documentation separately describes feeder/flatbed and duplex scan-type values ([IG_ISIS_TAG_SCANTYPE](https://help.accusoft.com/ImageGear/v20.3/Windows/DLL/IGDLL-23-176.html)).

These are useful API-family research leads only. They do not prove that this legacy binary's `IG_scan_pages` or `IG_scan_source_select` are aliases for the newer TWAIN/ISIS functions. No ADF/duplex behavior is inferred from these docs. The GEAR callsite and ImageEn/WIA editor acquisition remain separate paths.

No runtime implementation changed. Live Almas, Word, physical printer, and physical scanner acceptance remain outstanding.

## GDI+ TIFF dispatch — closure cross-reference (2026-11-29)

The static GDI+ VMT/API sequence is now closed, superseding earlier open-slot notes in this report: `+0x48 Save → +0x70 GetFrameCount → +0x74 SelectActiveFrame → +0x5C SaveAddImage per additional page → +0x58 SaveAdd(Flush)`. EncoderSaveFlag values are 18=MultiFrame, 23=FrameDimensionPage, 20=Flush; EncoderCompression value 2=LZW. Full slot and constructor provenance is in `docs/PRINT-WORKER-GDIPLUS-VMT-2026-11-29.md` and `docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md`. Runtime TIFF byte parity and live Almas acceptance remain open.

## Word flag formula narrowed — 2026-11-29

The `OnTmrAutoSave` branch at `0x004B95DE–0x004B9682` gives the Boolean formula for `TWordViwer+0x5F` even though the two string literals are not yet decoded:

`OpenAsFree = (Status == K_status) OR (ViewMode == K_viewMode) OR (ViewMode is empty)`.

The status value is read from the document-config object's vtable slot `+0xAC`; view mode is read from slot `+0xB0`. The constants are at `0x004BAB28` and `0x004BAB40`. The workflow `.github/workflows/emwat-word-close-bridge-next.yml` now emits raw bytes and decoded text for both addresses in addition to its existing close-bridge traces. No run has been triggered for that workflow change yet, so the literal values remain unresolved.

## OpenAsFree exact string constants recovered — 2026-11-29

The Word close-bridge artifact from workflow run `46232068102` (artifact `15297804603`) contains the actual bytes at the two compared addresses:

- `0x004BAB28` → UTF-16LE `edit`
- `0x004BAB40` → UTF-16LE `free`

The `OnTmrAutoSave` disassembly at `0x004B95EA–0x004B9682` now gives the exact predicate:

`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode == "")`.

Control-flow check: if Status equals `edit`, the flag is set true; otherwise ViewMode is compared with `free`; if that is not equal, the getter result is checked for an empty string. Only when Status is not `edit`, ViewMode is not `free`, and ViewMode is non-empty is the flag cleared. The resulting byte is written to `TWordViwer+0x5F` at `0x004B9682`.

This completes the static predicate and both literal values. It still does not tell us which status/view-mode values Almas supplies for each real document type; that requires a captured config/runtime sample. The BeforeClose and BeforeSave callbacks consume this flag as documented above.

## GEAR VMT and scanner XML correction — 2026-11-29

### Word close flag — now fully statically resolved

Workflow run `46232068102` / artifact `15297804603` decodes `0x004BAB28 = "edit"` and `0x004BAB40 = "free"` (UTF-16LE). `OnTmrAutoSave` writes `TWordViwer+0x5F` at `0x004B9682` using the exact predicate:

`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode == "")`.

The flag is false only when all three alternatives are false. Live Almas values for each document type remain a runtime-capture question.

### Scanner XML — withdraw the prior ForceSinglePageFiles default claim

A fresh procedure trace of the two adjacent accessors requires a correction to earlier reports:

- `0x004EA760` is labelled by TD32 as `TXMLOutputType.Get_ForceSinglePageFiles`, but its body passes the literal at `0x004EA790` (`constraints`) to helper `0x0044B508`, then calls `0x00401448`. Therefore its TD32 property label does not match the key it actually requests; treat the symbol label as stale until the helper/VMT mapping is complete.
- `0x004EA7A8` is labelled `Set_ForceSinglePageFiles`; its body uses the literal at `0x004EA87C` (`forceSinglePageFiles`), checks `HasAttribute` through `0x0044B498`, obtains `AttributeNodes` through `0x0044B488`, finds the named attribute and writes its NodeValue. This is setter-shaped and does not establish an absent-attribute getter default.
- The literal `no` at `0x004EA86C` is passed through helper `0x00401250` before the setter's attribute check. Until that helper is decoded, this does not prove that a missing attribute resolves to `no` or Boolean false.
- Accordingly, the earlier claim that absent `forceSinglePageFiles` defaults to AnsiString `no` is withdrawn. The correct status is: key and setter path confirmed; getter ownership and absent/empty default unresolved.

The `constraints` child name is present at `0x004EA790` and also at the separate constraints-child accessor `0x004EA9E0`. Do not infer that `forceSinglePageFiles` and `constraints` share a getter or output representation.

### Production GEAR scanner — VMT and field layout recovered

Workflow run `46233087522` / artifact `15298827964` inspected `TGearImgProc` VMT `0x004EE074`:

- Self-pointer matches; instance size `0x60`; class name `TGearImgProc`.
- First virtual slots: `+0x00 → HasError (0x004EF1C4)`, `+0x04 → CheckOutputParameter (0x004EEB60)`, `+0x08 → SelectScanner (0x004EF9CC)`.
- The class field table names `+0x24 FResultImage`, `+0x28 FOpened`, `+0x2C FPageCount`, `+0x30 FCurrentPage`, `+0x34 FImageFileName`, and `+0x4C FErrorCode`. `FOpened` is used as an interface-like pointer in SelectScanner, but its exact RTTI/interface type is still unresolved.
- `SelectScanner` calls `IG_scan_pages` at `0x004EFA96`; its return is stored in `FErrorCode` (+0x4C). Before the call it queries `FOpened` through interface slots `+0x0C` and `+0x04`, obtains the editor modal-result mapping from `GetEditorModalResult` (`0x004EF048)), and pushes the caller Boolean and other values. These are recorded as raw call arguments; no argument is labelled ADF, duplex, color or source mode without the matching legacy prototype.
- `GetEditorModalResult` maps its byte input as follows: 0→0, 1→0x80028, 2→0x15, 3→2; this is the actual value passed in the IG_scan_pages call frame.
- The TD32-labelled `SetCurrentPage` at `0x004EFF6C` does not read its explicit integer argument. It calls `IG_scan_source_select` at `0x004EFF83` with the result of VMT slot `+0x00` (HasError). A second direct `IG_scan_source_select` caller is `TfrmGScanPreview.ShowCropRectangle` at `0x0061E3DF`, passing the result of helper `0x004049CC`. Thus the source-select export has two distinct callers; do not describe it as a proven page-index setter.
- The separate `TfrmGScanPreview.SelectScanner` path calls `IG_scan_pages` twice, with stack constants `(1, 0x28)` or `(1, 2)` plus output path and helper-produced value. It sets JPEG quality to `0x41` and validates the returned image handle. These integer values remain opaque pending the exact deployed GEAR32PD prototype.

The older statement that the `TGearImgProc+0x28` field was already identified as a scanner/provider interface is narrowed: the RTTI field name is `FOpened`; its actual interface type and the semantic meaning of its two virtual calls remain open.

### Legacy ImageGear API boundary

Public Accusoft documentation for newer ImageGear versions explains that newer TWAIN `IG_TWAIN_scan_pages` is ADF/multipage-oriented and newer ISIS `IG_ISIS_TAG_SCANTYPE` has explicit flatbed/feeder/front-only/duplex modes. These docs are research context only: they do not prove that the legacy `IG_scan_pages` export in this binary has the same prototype, mode values, or duplex semantics. No ADF or duplex behavior is inferred from `0x28`, `2`, or the editor modal-result values.

### CI status

The targeted Word close bridge, scanner XML string decode, scanner XML interface contract, GEAR resolution mapping, GEAR resolution consumer, and printer queue correlation workflows have all completed successfully for their respective analysis commits. The newest scanner XML helper/VMT expansion is still running at the time of this update. No runtime implementation changed.

## Final VMT/field-table validation correction — 2026-11-29

The first TGearImgProc VMT inspection confirmed the class self-pointer, instance size, class name, and first three virtual slots. However, the earlier attempt to pair every field-table name with an exact offset was not validated by a parser and conflicts with direct method-body cross-checks. Withdraw those exact field-name/offset pairs.

What is safe to retain from the binary:
- VMT candidate `0x004EE074`: self-pointer matches; instance size `0x60`; class name `TGearImgProc`.
- Leading virtual slots: `+0` points to TD32-labelled `HasError` (`0x004EF1C4`); `+4` to `CheckOutputParameter` (`0x004EEB60`); `+8` to `SelectScanner` (`0x004EF9CC`).
- `HasError` reads object field offset `+0x24` and invokes interface-like slot `+0x0C`; do not assign a field name until the RTTI field table is parsed correctly.
- `SelectScanner` reads object field `+0x28`, invokes interface-like slots `+0x0C` and `+0x04`, calls `IG_scan_pages` at `0x004EFA96`, and stores the export return at object offset `+0x4C`. Exact field names/types remain unresolved.
- The long TD32-labelled `SetEditorForm` body at `0x004EFF94` treats its EDX argument as an integer: it compares it with object offsets `+0x34` and `+0x30`, then stores it at `+0x34`. Behaviorally, `+0x30` is the upper page bound/count and `+0x34` the current page index in this method; the TD32 symbol name does not match that behavior.
- The short TD32-labelled `SetCurrentPage` body at `0x004EFF6C` does not read its integer argument. It calls `IG_scan_source_select` with the result of virtual slot `+0`. Treat its TD32 method name as suspect until the VMT and caller semantics are fully reconciled.

The raw field-table bytes contain candidate names (including `FImageHandle`, `FEditorForm`, `FResultImage`, `FOpened`, `FPageCount`, `FCurrentPage`, `FErrorCode`), but `inspect_delphi_vmt_address.py` only emitted the raw table and did not parse its entry layout. The previous report's exact offset/name mapping is withdrawn. A correct Delphi field-table parser plus code cross-check is required before naming these fields.

### Scanner XML helper/VMT trace

The scanner XML helper expansion confirms `0x00401448` is a thunk to `rtl230.bpl!@System@TInterfacedObject@AfterConstruction$qqrv`. `0x00401250` is a package jump thunk through global `0x0062ED30`, whose static pointer target is outside the file-backed PE; its RTL operation remains unidentified. Therefore the `no` literal at `0x004EA86C` still cannot be assigned default semantics.

The `TXMLOutputType` and `TXMLConfigType` VMT candidates have no decoded published-field table. The `resolve_delphi_vmt_slots.py` output beyond the actual VMT boundary is heuristic and must not be interpreted as real virtual slots. The TD32 name for `0x004EA760` conflicts with its actual `constraints` key; the getter/setter/default crosswalk remains open as stated above.

## Superseding ForceSinglePageFiles result — earlier 2026-11-29 withdrawal was incorrect

The previous section withdrawing the absent-attribute default was based on a new helper trace that stopped at the relocated package-import pointer. It missed the already-completed Delphi BPL package-import scan from workflow run `46184004625`, artifact `15279400408`. That artifact resolves the import conclusively:

- IAT `0x0062ED30` belongs to `rtl230.bpl` and resolves to `@System@@LStrAsg` (Delphi AnsiString assignment).
- In `0x004EA7A8`, `ESI` is the output AnsiString address; the call at `0x004EA7CF` sets `EAX=ESI`, `EDX=0x004EA86C` (literal `no`), and calls `0x00401250` → `@LStrAsg`.
- The routine then checks for the `forceSinglePageFiles` attribute. If absent, it leaves the output AnsiString as `no`. If present, it reads the attribute and assigns the converted result to the output string through the XML/interface path.
- Thus `0x004EA7A8` is getter-shaped despite the TD32 `Set_ForceSinglePageFiles` label. Conversely, `0x004EA760` registers the `constraints` child via `TXMLNode.RegisterChildNode` and calls `AfterConstruction`, despite the TD32 `Get_ForceSinglePageFiles` label.

**Final conclusion:** absent `forceSinglePageFiles` attribute defaults to the AnsiString `no`. Preserve it as a string; do not coerce it to Boolean. The attribute spelling, absent default, and getter body are confirmed. Accepted non-default lexical values and the exact Variant/interface-to-string conversion semantics remain open. This supersedes the 2026-11-29 “default unresolved” correction above.

## Consolidated parallel closure — 2026-11-29

### XMLRTL and ForceSinglePageFiles

Resolved XMLRTL helpers: `44B488=GetAttributeNodes`, `44B498=HasAttribute`, `44B4C0=SetAttribute`, `44B4D8=GetChildNodes`, `44B508=RegisterChildNode`.

Final ForceSinglePageFiles pair (supersedes earlier same-day corrections):
- `0x004EA7A8` is getter-shaped despite TD32 `Set_ForceSinglePageFiles`. EDX is an output AnsiString address; `rtl230.bpl!@System@@LStrAsg` (IAT `0x0062ED30`) initializes it to `no`. It then checks `HasAttribute("forceSinglePageFiles")`; if present it reads/converts the attribute, otherwise output remains AnsiString `no`.
- `0x004EA8A8` is setter-shaped despite TD32 `Get_Constraints`; it calls `TXMLNode.SetAttribute` with key `forceSinglePageFiles`.
- `0x004EA760` registers child `constraints` and calls AfterConstruction.
Preserve `no` as a string. Accepted non-default lexical values remain open.

### Scanner constraints/output

`TScanCommand.Finalization` maps `colorDepth`: 1=`سياه/سفيد` (black/white), 4=`طيف سياه و سفيد` (grayscale), 8=`طيف سياه و سفيد يا 256 رنگ` (grayscale/256 colors), 24=`رنگي 24 بيت` (24-bit color). Numeric fields: `minResolution +0x0C`, `maxResolution +0x10`, `maxFileSize +0x14` KiB; file size is compared in bytes against `maxFileSize*1024`. Next-page extension table contains `.tif`, `.jpg`, `.bmp`. `TFaxDocument.PerformMethod` uses `euGetASFileName` to generate a non-colliding name, calls `TScanCommand.GetNextPage`, and returns the image name through response-scan. Nested `none/jpg/yes/no` property ownership remains unresolved.

### ImageEn vs GEAR

Editor path: `TIEWia.GetRoot (4B0104) → TImageEnMIO.SelectAcquireSource (4B0124) → TImageEnMIO.Acquire (4B012C)`; `InsertPicture` sets MIO +0x38=1 before Acquire. Global set byte `0x0050A410=0x01`; current ImageEn docs describe TWAIN/WIA/DCIM API choices, but exact legacy enum bit remains conditional pending PKIECtrl23 RTTI. Other imports: PrintImage `4B0154`, GetImageCount `4B0174`, GetMultiSelectedImagesCount `4B0184`, GetMultiSelectedImages `4B0194`, MultiSelectSortList `4B01B4`, SetJpegQuality `4B01EC`, MoveImage `4B020C`. ScanPicture is a one-byte ret stub. Keep this editor route separate from production GEAR.

GEAR VMT `0x004EE074`: self-pointer/size/class confirmed; first slots +0 HasError, +4 CheckOutputParameter, +8 SelectScanner. Exact field-name/offset mapping is withdrawn pending a real field-table parser. Direct code: HasError reads +0x24 and calls interface slot +0x0C; SelectScanner reads +0x28, calls slots +0x0C/+0x04, calls `IG_scan_pages`, stores result at +0x4C. The long TD32-labelled SetEditorForm body bounds an integer with +0x30 and writes +0x34; the short SetCurrentPage body ignores its integer argument and calls `IG_scan_source_select`. No ADF/Duplex semantics assigned.

### Printer and TIFF

Winspool imports are inspection-only: EnumPrintersA/W, OpenPrinterA/W, GetPrinterA, EnumJobsW, ClosePrinter. No StartDocPrinter, WritePrinter, or SetPrinter import in this BPL. Sentinel consumer `JobFinishes.GAM`: stale-file removal, 10 ms polling, deadline 30 s + 2 s/page; producer remains external/unproven.

Linux TIFF now sets `TIFFTAG_ROWSPERSTRIP=page.height` to match Windows `rowsperstrip=Each page as a single strip`. Regression uses a 64×256 page and asserts full-height strip per directory, LZW, and two pages. Native core, Sanitizer, GTK smoke, Python bridge, Debian lifecycle passed on code commit `2f713ee`.

## SANE color-depth parity gap — 2026-11-29

The current `native/src/sane_scanner.cpp` accepts only `params.depth == 8` and interleaved `SANE_FRAME_GRAY` or `SANE_FRAME_RGB`, plus planar 8-bit RGB. This maps to `PixelFormat::Gray8` (8 bits/pixel) or `PixelFormat::RGB8` (24 bits/pixel). It rejects 1-bit and 4-bit SANE frames. It also has no indexed/palettized 8-bit output representation; the EMWAT 8-bit label permits grayscale or 256 colors, while current Linux only models Gray8.

Therefore only the 8-bit grayscale and 24-bit RGB cases are currently representable. There is no automatic mapping from EMWAT `colorDepth` to SANE `mode` yet. Do not silently expand 1/4-bit input to Gray8 and claim source-depth parity. Correct implementation requires retaining source depth metadata and extending TIFF output/pixel formats or explicitly rejecting unsupported requested depths.

## Scanner config property ownership — closed 2026-11-29

The five `TXMLConfigType` properties are now mapped to the exact `TScanCommand.VerifyConstraints` interface calls and state fields; the earlier statement that nested `none/jpg/yes/no` ownership was unresolved is superseded:

| XML property | Values / default behavior | Internal state |
|---|---|---|
| `type` | `none` selects default TIFF path; `jpg` selects JPEG path; absent/other falls back to index 1 | `+0x1D=1/2`; companion `+0x1B) marks explicit `none` |
| `driverDialog` | `none` default; `yes` selects enabled dialog mode | `+0x1E=1/2`; companion `+0x1C); `yes` sets `+0x18` |
| `imageEditor` | literal `no` disables; any other value including empty enables | `+0x19` |
| `multiJpegSupport` | literal `no` disables; any other value including empty enables | `+0x1A` |
| `previousImageName` | path string; file existence is tested | path `+0x2C`, exists flag `+0x29` |

The generated config interface getter slots are `+0xAC=Get_Type`, `+0xB0=Get_DriverDialog`, `+0xB4=Get_ImageEditor`, `+0xB8=Get_MultiJpegSupport`, `+0xBC=Get_PreviousImageName`. This mapping is from the actual VerifyConstraints vtable call order and value comparisons, not from property names alone.

The separate output model still exposes `forceSinglePageFiles` with absent AnsiString default `no`; its setter/getter bodies are mapped, but its complete downstream single-vs-multipage effect is not yet proven. Keep that question separate from the `type`/driverDialog config fields.

## Result-image factory and GAM installer boundary — 2026-11-29

### Result-image factory

The skipdata trace closes the complete body of `TResultImage` factory at `0x004EC8B4`. The runtime call from `TScanCommand.GetNextPage` passes the `type` index (`+0x1D)), the `driverDialog` mode (`+0x1E)), and the output path/list. Dispatch:
- type index 1 (default TIFF): mode 1 calls `TResultImage.DeleteAllImages` on the single-page image collection; mode 2 calls `TSetOfMultiPageImages.DeleteImageFile`.
- type indices 2/3/4 create `TSetOfMultiPageImages` through constructor `0x004ED298`.
- `TSetOfSinglePageImages` constructor `0x004ED168` is called by unit `Ipresultimageunit.Finalization` at `0x004ED61C`, not directly by the GetNextPage runtime path.

This is the factory's observed dispatch, not proof that the output attribute `forceSinglePageFiles` controls these branches. That attribute's getter/setter/default are known, but its downstream effect on file splitting is still unresolved. Do not equate it with `driverDialog`.

### GAM install probe

`Zanprinter.InstallZanPrinter` at `0x0047CC6C` is a status probe despite its name: it calls `GetPrinterName`; if the target printer exists it copies the global configured path and returns 0, otherwise returns 2. It does not itself install the driver.

`Zanprinter.GetZanInstallDir` at `0x0047CC94` is called from `TCreateTiff.SeparteImages` when `GetPrinterName` fails. It checks the installed-printer/registry state, waits in 100 ms increments up to 300 iterations (30 seconds) for the printer to appear, and on success calls `SetPrinterForTiffout`. Its fallback path builds installer/registry command arguments and calls a Windows launch helper at `0x0040275C`; exact command strings and verb remain pending the targeted string-dump artifact. Do not label this as ShellExecute/RunAs until those arguments are decoded.

## Parallel closure update 3 — 2026-11-29

### Scanner XML final accessor and response crosswalk

TD32 labels are shifted. Actual `TXMLOutputType` bodies:
- `0x004EA760`: Get `constraints` child via XMLRTL `RegisterChildNode`.
- `0x004EA7A8`: Get `forceSinglePageFiles`; initializes AnsiString to `no`, then reads the attribute if present. Absent default is string `no`, not Boolean false.
- `0x004EA8A8`: Set `forceSinglePageFiles` via XMLRTL `TXMLNode.SetAttribute`.
- Literal keys: `constraints` at `0x004EA9C7`; `forceSinglePageFiles` at `0x004EA920`.

The separate response XML document is version 1.0, root `response-scan`, root attributes `status` and string-valued `errorCode`, and child `scaned-image` (exact spelling). The child attributes are `imageName` and `encoding`; Base64 payload is the child text value, not a data attribute. Successful GetNextPage sets `status=success`, `encoding=base64`, and obtains imageName from `TResultImage.GetResponseFileName`. Response getter bodies: `0x004EB8BC` → child `scaned-image`; `0x004EB9C0` → `status`; `0x004EBB04` → `errorCode`. Child accessors: imageName `0x004EBB90/0x004EBC50`; encoding `0x004EBD0C/0x004EBD98`. Error-code vocabulary remains unknown.

The similarly named `TGearImgProc.GetForceSinglePage/SetForceSinglePage` is a separate result-image interface pointer, not a Boolean field. TScanCommand constructs an object through class reference `0x004F0414` and helper `0x00404D5C`, then attaches it to TGearImgProc. The class identity is pending VMT analysis. Do not equate this property with XML `forceSinglePageFiles` without proof.

### GEAR scanner IAT and UI path

Actual IAT map (PE imports supersede stale TD32 thunk labels):
- `0x004AFF00 → 0x00630CF8 → IG_image_dimensions_get`
- `0x004AFF08 → 0x00630CF4 → IG_image_resolution_get`
- `0x004AFF10 → 0x00630CF0 → IG_image_resolution_set`
- `0x004AFF18 → 0x00630CD8 → IG_IP_color_promote`
- `0x004AFF20 → 0x00630CEC → IG_save_JPEG_quality_set`
- `0x004AFF28 → 0x00630CE8 → IG_scan_source_select`
- `0x004AFF30 → 0x00630CE4 → IG_scan_pages`
- `0x004AFF38 → 0x00630CE0 → IG_IP_crop`

GScanPreview calls: SelectScanner sets JPEG quality to 65 and calls IG_scan_pages twice; ShowCropRectangle calls IG_scan_source_select; PaintBoxMouseDown calls IG_IP_crop; LoadImageToGearHandle calls IG_image_dimensions_get; Scan iterates pages and writes page files using Win32 file I/O. Production TGearImgProc.SelectScanner/SetCurrentPage call IG_scan_pages/IG_scan_source_select. Multi-page iteration is evidenced; duplex and ADF flag semantics remain unproven. ImageEn/WIA editor acquisition is a separate path.

### Word events and OpenAsFree

The registered callbacks match Word ApplicationEvents2 DISPIDs: 6 DocumentBeforeClose, 7 DocumentBeforePrint, 8 DocumentBeforeSave, 9 NewDocument. BPL field mapping: +0x80/+0x84 → 0x004CD154; +0x88/+0x8C → 0x004D00AC or 0x004CE030; +0x90/+0x94 → 0x004CD54C; +0x98/+0x9C → 0x004CD9C0. ApplicationEvents2 IID: `000209FE-0000-0000-C000-000000000046`. External type-library cross-check, not raw IID extraction from the BPL registration routine.

`TWordViwer+0x5F` is written by OnTmrAutoSave at `0x004B9682`:
`OpenAsFree = (Status == K_status) OR (ViewMode == K_viewMode) OR (ViewMode is empty)`.
The compared literals are at `0x004BAB28` and `0x004BAB40`; their decoded values remain pending.

### GAM printer worker — full static sequence

THidePrintingThread creates hidden Word.Application, sets DisplayAlerts=0 and Visible=0, assigns ActivePrinter to the selected GAM queue, opens the document through Documents.Open and invokes ActiveDocument.PrintOut. It checks Word BackgroundPrintingStatus, then deletes a stale JobFinishes.GAM sentinel and polls FileExists every 10 ms. Deadline: 30 seconds + 2 seconds per page.

Timeout recovery: `taskkill.exe /f /t /im zvprtsrv.exe`, `net stop Spooler`, sleep 3000 ms, `net start Spooler`, sleep 50 ms. Older Windows uses ShellExecute verb Open; newer Windows uses RunAs. Cleanup sets Word documents' Saved property true, closes them, then quits Word.Application. Helper map includes FileExists 0x004032C0, DeleteFileW 0x004026B4, Sleep 0x004028D0, GetVersionExW 0x00402818, ShellExecuteW 0x00404494, Sysutils.Time 0x00403398, VarCmpGT 0x00403578, TApplication.ProcessMessages 0x00404F04, and Variants.DispInvoke 0x00403488. Worker consumes but does not create the sentinel; producer remains external/unproven.

GetZanInstallDir launches GAMPrinterSetup.exe via ShellExecuteW 0x00404494, no command-line arguments, hidden show mode, Open/RunAs by OS major version, and polls the zvprt1 queue up to 300 × 100 ms. Helper 0x0040275C is GetPrivateProfileStringW, reading ZVPsrc\save.ini / [save] basefilename; it is not ShellExecuteW. CheckPrinterPaused writes general.ini: hidestsdialog=1, sentinel=1, sentinelfile=JobFinishes.GAM.

### WordConfig / SignData and print content controls

WordConfig image-field metadata includes mimetype, encryption, separator, concator, paramId, and isNew. FillImageField uses MIME type image/* and base64/urlencoded encoding branches; decoded content is stored in CustomDocumentProperties or Field.Result.Text, then the field is locked. The GEAR image path overlays captions. Caption literals: Tahoma; bold/italic/underline/strikeout; horizontal left/center/right; vertical top/middle/bottom.

The separate TEmwatDocPrintHandler uses content controls Receivers, ReceiverDeps, ccReceivers, ccReceiverDeps; selected-recipient text is prefixed with Persian `رونوشت: `. This is distinct from WordConfig XML image metadata.

Remaining evidence gates: TCaptionItem interface slot/property ownership, LoadDocument caller and stack string source, signature temp-file producer/lifetime, literal OpenAsFree strings, GEAR result-image class identity, and GAM sentinel producer. No runtime code changed.

## WordConfig/SignData request contract and OpenAsFree literals — 2026-11-29

The full `TScanDocument.PerformMethod` caller now confirms the internal request keys and argument order:

- `wordConfig`: required non-null receiver object. It is used as `Self` for the `LoadDocument` call.
- `wordBody`: document-body string, passed in EDX. If missing/empty, the method normalizes it to an empty string rather than raising the wordConfig-null error.
- `letterImages`: optional interface/object, passed in ECX.
- `signData`: optional string, passed as the final stack argument.

The call is effectively `wordConfig.LoadDocument(wordBody, letterImages, signData)`. If `wordConfig` is absent/null, the BPL raises the exact message `Requset XML is not valid (wordConfig parameter is null)` (the misspelling is in the binary). The method brackets the call with CoInitialize/CoUninitialize and sets its completion byte after success.

Inside `TWordViwer.LoadDocument`, the viewer creates a separate per-document context object using class reference `0x004B104C). It stores the `letterImages` interface at context offset `+0x40` and copies the `signData` string from stack argument `[EBP+0x10]` to context offset `+0xF4`. This is not `TWordViwer+0xF4`; the context object's class identity is pending VMT inspection. The context is then passed through the WordConfig field-dictionary population path. The Linux JSON adapter's Base64 `wordConfig` XML is a higher-level representation; do not equate that serialized field with the internal COM receiver object.

The four internal keys decode exactly to `wordConfig`, `wordBody`, `letterImages`, and `signData`. The error string is `Requset XML is not valid (wordConfig parameter is null)`; thread lifecycle strings are `CoInitializing thread` and `CoUnInitializing thread. ok.`.

The OpenAsFree literals are now decoded: `K_status = "edit"` and `K_viewMode = "free"`. Exact predicate:
`OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty)`.
This supersedes the earlier “literal values pending” note.

## Word literal correction and GEAR source-selection callsites — 2026-11-29

The latest Word artifact resolves a prior address-selection mistake: `OnTmrAutoSave` compares the Status value at `0x004BA350`, and ViewMode at `0x004BA368` and `0x004BA388`. The previously dumped `0x004BAB28`=`edit` and `0x004BAB40`=`free` strings are not these operands. The workflow now dumps the three actual addresses; literal values await that run.

The GEAR import/callsite artifact closes two exact call edges:
- `0x004AFF30 → IAT 0x00630CE4 → GEAR32PD.DLL!IG_scan_pages`; direct caller `TGearImgProc.SelectScanner` at `0x004EFA96`, where the returned EAX is stored at `TGearImgProc+0x4C`. The same thunk is called twice from `TfrmGScanPreview.SelectScanner` at `0x0061E036` and `0x0061E059`.
- `0x004AFF28 → IAT 0x00630CE8 → GEAR32PD.DLL!IG_scan_source_select`; direct caller `TGearImgProc.SetCurrentPage` at `0x004EFF83`, where a zero return is treated as failure, and `TfrmGScanPreview.ShowCropRectangle` at `0x0061E3DF`.

These are proven import names and callsites, not yet a complete semantic ABI. In particular, do not infer ADF, duplex, or scanner source-selection semantics from function names alone. The legacy exports are not proven equivalent to newer `IG_TWAIN_*` APIs. The current SANE ADF simplex implementation remains separate pending a field/argument and live-device crosswalk.



## Additional closure work — scanner enum and response states (2026-11-29)

- The scanner colorDepth selector is cross-checked request-to-output: 1=black/white, 4=grayscale, 8=grayscale-or-256-color, 24=24-bit color. These are distinct wire values; do not merge 4 and 8.
- GetNextPage dispatches command state byte +0x28 across values 1–4, then builds XML through interface slots +0xB8, +0xB4, +0x68 and image-result slots. The previous generated pointer-table artifact was not a valid state table and is withdrawn.
- Response key candidates at 0x004F2A28, 0x004F2A78, 0x004F2A8C, 0x004F29A0, and 0x004F29F4 are added to the next XML extraction workflow. State labels and complete response schema remain open.
- GEAR mapping workflow now traces the two scanner-preview source-selection callsites and crop-preview callsite in addition to TGearImgProc methods.

## Final correction — OpenAsFree field writer operands (2026-11-29)

The previous section in this report that assigned the OpenAsFree/+0x5F comparison to 0x004BA350/0x004BA368/0x004BA388 is incorrect and is superseded here.

The exact writer is in TWordViwer.OnTmrAutoSave at 0x004B95DE–0x004B9682:
1. Read Status through the document-config getter at vtable slot +0xAC.
2. Compare it with the UTF-16LE literal "edit" at 0x004BAB28. The branch treats a match as OpenAsFree=true.
3. If Status did not match, read ViewMode through slot +0xB0 and compare it with "free" at 0x004BAB40. A match is OpenAsFree=true.
4. If neither string matched, test the returned ViewMode value; a null/empty value also selects true.
5. Otherwise the flag is false. The final byte is written to TWordViwer+0x5F at 0x004B9682.

Thus the exact predicate is:
OpenAsFree = (Status == "edit") OR (ViewMode == "free") OR (ViewMode is empty/null).

The separate strings at 0x004BA350 ("view"), 0x004BA368 ("readonly"), and 0x004BA388 ("protected") are compared earlier in the same timer for a different branch; they are not the operands that write +0x5F. The workflow now dumps both address groups to prevent this mix-up. This is a static predicate; actual Almas document status/view-mode values and Word Save/Discard/Cancel runtime behavior still need live acceptance.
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
## Winspool import ownership and separate completion signals — 2026-11-29

The printer API artifact (run 46232068102, artifact 15299150783) gives the authoritative thunk-to-IAT map:

| EMWAT thunk | IAT slot | Winspool export |
|---|---:|---|
| 0x004044B4 | 0x0062F9FC | ClosePrinter |
| 0x004044BC | 0x0062F9F8 | EnumJobsW |
| 0x004044C4 | 0x0062F9F4 | EnumPrintersW |
| 0x004044CC | 0x0062F9F0 | EnumPrintersA |
| 0x004044D4 | 0x0062F9EC | GetPrinterA |
| 0x004044DC | 0x0062F9E8 | OpenPrinterW |
| 0x004044E4 | 0x0062F9E4 | OpenPrinterA |

Cross-callsite findings:
- Emwatutils.getPrinterNumJobs at 0x00456258 calls EnumJobsW via 0x004044DC and returns the job count. It is called by TrimLF at 0x004A6173 and TWordViwer.BGPrintWithGamPrintOptions at 0x004C6099.
- Zanprinter.GetPrinterName at 0x0047CAF0 calls EnumPrintersA (level 8) and matches the installed printer name.
- Zanprinter.Finalization at 0x0047D8BC calls OpenPrinterA, probes and retrieves PRINTER_INFO_2 through GetPrinterA (level 2), closes the handle, then tests the status field at buffer offset +0x48 for value 1 (PRINTER_STATUS_PAUSED). This is a paused-state query, not a print-completion callback.
- These APIs expose queue count, printer enumeration, open/close and paused status. No direct write of JobFinishes.GAM is found in these BPL call paths.

Keep the signals separate:
1. Winspool queue job count (EnumJobsW).
2. PRINTER_INFO_2 paused status (GetPrinterA level 2).
3. JobFinishes.GAM sentinel consumed by THidePrintingThread.
4. TIFF output and page count.

The external producer of JobFinishes.GAM remains unresolved. The queue count reaching zero or the printer becoming unpaused is not proof that the sentinel has been written. On Linux, use a per-job CUPS/IPP completion event plus explicit output verification; do not emulate a global Windows Spooler restart.

## GEAR32PD complete scanner/image-I/O thunk crosswalk — 2026-11-29

The import table and thunk disassembly correct an easy naming trap in TfrmGScanPreview.SelectScanner: thunk 0x004AFF20 is **IG_save_JPEG_quality_set** (IAT 0x00630CEC), not IG_scan_get_default_DS. The caller passes constant 0x41 (decimal 65), so this path sets JPEG quality to 65 before the subsequent scanner calls.

### Exact imported thunks

| Thunk | IAT | GEAR32PD export |
|---|---:|---|
| 0x004AFE98 | 0x00630D2C | IG_load_FD |
| 0x004AFEA0 | 0x00630D28 | IG_save_FD |
| 0x004AFEB8 | 0x00630D1C | IG_image_delete |
| 0x004AFEC0 | 0x00630D18 | IG_image_is_valid |
| 0x004AFED8 | 0x00630D0C | IG_error_check |
| 0x004AFEE0 | 0x00630D08 | IG_error_clear |
| 0x004AFEE8 | 0x00630D04 | IG_error_get |
| 0x004AFF20 | 0x00630CEC | IG_save_JPEG_quality_set |
| 0x004AFF28 | 0x00630CE8 | IG_scan_source_select |
| 0x004AFF30 | 0x00630CE4 | IG_scan_pages |
| 0x004AFF38 | 0x00630CE0 | IG_IP_crop |

The export name IG_scan_get_default_DS appears in the DLL export catalog, but it is not one of the BPL's static imports in this import table. Do not infer a call to it from thunk 0x004AFF20.

### Callsite separation

- IG_scan_pages: called by TGearImgProc.SelectScanner at 0x004EFA96; the EAX return is stored in TGearImgProc+0x4C. It is also called twice by TfrmGScanPreview.SelectScanner at 0x0061E036 and 0x0061E059. Those two preview calls push different constants (0x28 versus 2) and a final flag 1; the full parameter semantics remain unresolved.
- IG_scan_source_select: called by TGearImgProc.SetCurrentPage at 0x004EFF83 and TfrmGScanPreview.ShowCropRectangle at 0x0061E3DF. The SetCurrentPage path treats a zero return as failure. The exact argument type/meaning is not proven by the symbol name.
- IG_save_JPEG_quality_set: called by TfrmGScanPreview.SelectScanner at 0x0061DF66 with 65 (0x41).
- TfrmGScanPreview.Scan (0x0061DC80) loops over image pages and uses IG_load_FD, IG_save_FD, and IG_image_delete for file-descriptor/image handling. This is downstream image processing, not the acquisition call itself.
- IG_error_check/get/clear are used in the GEAR scanner-selection and preview paths for error-state handling.
- IG_IP_crop is imported, but the inspected direct-call scan did not yet establish its direct caller.

This narrows the scanner contract but does not establish ADF/duplex behavior. In particular, the two IG_scan_pages call modes (0x28 and 2) must not be relabeled as simplex/duplex until the legacy ABI or device traces prove that mapping. Keep the GEAR scanner path separate from ImageEn/WIA and SANE.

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

## GEAR preview mode branch decoded — 2026-11-29

The focused GEAR artifact (run 46246225477, artifact 15304395077) decodes the branch condition inside TfrmGScanPreview.SelectScanner:

- The path/extension string at this+0x458 is compared with the UTF-16LE literal ".tif" at 0x0061E130.
- If the extension is ".tif", the subsequent IG_scan_pages call at 0x0061E036 pushes mode constant 0x28; otherwise the call at 0x0061E059 pushes mode constant 2.
- Both branches pass the output path, the value returned by helper 0x004049CC, and trailing flag 1 to IG_scan_pages. Interpreted in logical stack order, the observed arguments are (helper-return, path, mode, 1).
- Before the format branch, the routine calls IG_save_JPEG_quality_set with 0x41 (65), and the operation/log strings decode to "Scan-Set JPEG Quality" and "Scan-Scan Pages".
- After the call, it checks the global GEAR error state, invokes the current-page helper, and validates the image handle at this+0x428 with IG_image_is_valid.

This proves that the 0x28-versus-2 branch is selected by the output filename extension, not by an ADF/duplex setting. The values are format-path selectors in this call context; their exact GEAR enum names remain unproven. The preview DFM exposes TIFF/JPEG radio buttons and defaults TIFF checked, which is consistent with—but does not alone prove—the extension mapping.

The separate TfrmGScanPreview.Scan method loops through pages and uses IG_load_FD/IG_save_FD/IG_image_delete to build the selected output container. Its format-like argument is 0x40028 when this+0x434 equals 1, otherwise 0x80028. Keep these raw values tied to the observed TIFF/JPEG UI state until the legacy GEAR prototype confirms the exact enum labels.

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

## Print-to-TIFF path separated from scanner acquisition — 2026-11-29

The completed Word/printer thread artifact (run 46246499892, artifact 15304636694) establishes the role of THidePrintingThread.Execute (0x004A0E88):

- It is a Word print worker: creates Word.Application, sets ActivePrinter, opens the requested document and invokes Word's PrintOut path. Its own log strings include "PrintWordDoc function called", "PrintWordDoc Printing..." and "PrintWordDoc print job of MS.Word complet."
- It removes/clears the prior JobFinishes.GAM sentinel before printing, then waits for the driver-side completion file. The wait loops poll every 10 ms.
- It calculates a deadline from a fixed base plus two seconds per page; the prior callsite trace establishes the 30-second base.
- On timeout it attempts taskkill /f /t /im zvprtsrv.exe, then net stop Spooler, waits 3000 ms, net start Spooler, and waits 50 ms. It reports "TIFF Creation Timed Out. Check Doc Margins".
- It returns a success/failure result to TCreateTiff.SeparteImages (direct caller at 0x004A02B8), which then controls the GDI+ multipage TIFF path.

This is the **Word/print-to-GAM/TIFF** path, not the GEAR scanner acquisition path. The separate TFaxDocument → TScanCommand → IG_scan_pages route handles scanner acquisition and returns response-scan XML. Do not use JobFinishes.GAM as a scanner-page completion signal.

The likely sentinel producer is the GAM printer monitor/driver service associated with zvprtsrv.exe, because that process is explicitly targeted by timeout recovery. This remains circumstantial: the BPL only proves the consumer and the recovery target, not the file writer. A copy of GAMPrinterSetup.exe or the installed zvprtsrv.exe/print processor is required to prove the producer. Do not port Windows taskkill or global Spooler restart to Linux; use per-job CUPS/IPP completion and output verification.
