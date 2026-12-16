# Engineering checkpoint — 2026-11-28 (PR #6)

## Repository snapshot

- Work branch: `work/parallel-closure-2026-11-28`
- Snapshot parent before this checkpoint: `81f9e62e4c14c34073bb8e35a3b2943948e7c06d`
- PR: [#6](https://github.com/meicamghe/EMWAT-Linux/pull/6), Draft/open/unmerged, targeting `feature/recovery-retention-policy`.
- No merge to the long-lived feature branch or `main` is authorized or performed here.

## Verified CI on the then-current PR head

Commit `81f9e62e4c14c34073bb8e35a3b2943948e7c06d` completed all three PR workflows successfully:

| Workflow | Run | Result |
|---|---:|---|
| Python bridge transport | [1349](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095455) | success |
| GTK desktop smoke test | [401](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095447) | success |
| Debian package lifecycle | [168](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46155095465) | success |

The earlier Python diagnostic failure on commit `adb12c4` is explained by the uploaded artifact: 337 tests completed in 11.037 seconds, with 2 shutdown-cleanup failures, 9 errors and 3 skips; the interpreter then hung on a leaked non-daemon fake serving thread. The follow-up changes fixed the socket-close-on-shutdown-error path, made `external_parameter_bindings` backward-compatible for manually constructed requests, and installed the optional pytest test extra. The subsequent Python run 1329 on `714b06f` passed. The current PR-head Python run 1349 also passed. Do not report the old diagnostic run as green.

## Current implementation facts

- GTK startup now composes the loopback-only BridgeSupervisor through `python/src/emwat_linux/deployment.py`; this supersedes older README/status wording that said the supervisor was not injected. Live Almas persistence is still not accepted.
- WordConfig external `paramId` binding preserves WordConfig order, repeated references, missing versus present-empty values, MIME/encoding metadata, and raw `separator` / `concater` / `concator` spellings. Payloads remain opaque and redacted from repr/log output.
- `signData` is stored at `TWordViwer+0xF4`, matched against caption key `signData` in `GetCaptionItemFont`, then passed toward `EmbedTextToImage` with caption-item metadata. This closes the consumer path, not the payload decoder or output parity.
- `THidePrintingThread.Execute` is a file-existence completion gate. Its stale-output deletion, timed polling, optional OS-version-specific ShellExecute fallback and final FileExists success predicate are distinct from Word's spool-queue disappearance and `JobFinishes.GAM` sentinel.
- GDI+ import evidence confirms LZW compression (EncoderCompression value 2) and multipage TIFF (EncoderSaveFlag value 18). Exact TGPImage interface slot mapping to Save / SaveAdd / final flush is still open.
- XMLRTL wrappers `0x0044B498`, `0x0044B488`, and `0x0044B4C0` map to HasAttribute, GetAttribute, and SetAttribute. The scanner numeric getters are mapped; ForceSinglePageFiles default and complete root/output schema remain open.

## New parallel analysis lane

A read-only workflow, `.github/workflows/emwat-parallel-closure-next.yml`, is being added to collect independent artifacts for:

1. XMLRTL helper bodies, callers and pointer references.
2. SignData caption parsing/rendering helpers and caption XML attribute strings.
3. Print worker helper bodies/callers and the file-wait / TIFF hand-off.

This workflow is static analysis only. Its output must be inspected and cross-checked before any behavior is implemented. It does not run the Windows binary.

## Remaining acceptance gates

1. A sanitized non-empty Windows `signData` + matching WordConfig + `letterImages` fixture and a byte-level output comparison.
2. Exact GDI+ Save / SaveAdd / finalization slot mapping and TIFF output-path producer/consumer.
3. Complete XMLRTL root/output schema and ForceSinglePageFiles default.
4. Host-side initialization of `OpenAsFree` and exact Word document close/connection-point ownership.
5. Live Almas → Writer → Save/close → HTTP response → Almas persistence, followed by reopening the saved document and checking a unique marker.
6. Real GAM printer and physical scanner acceptance; ADF Duplex remains unsupported/unaccepted.

## Documentation reconciliation

Older historical entries are retained as history, but current status must be read from this checkpoint and the latest handoff. In particular:
- GTK startup injection is implemented on this PR branch; live Almas acceptance is not.
- The previous Python CI stall is resolved and the latest Python/GTK/Debian checks on the PR head are green.
- No signData decoding, TIFF/GDI+ parity, real printer/scanner acceptance, or release readiness is claimed.


## Follow-up evidence — parallel closure run 1 (2026-11-28)

- Parallel workflow [run 1](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181285312) completed successfully in all three jobs: XMLRTL contract, SignData caption, and print worker. Artifacts: XMLRTL `15277856865`, SignData `15277284195`, print worker `15277302762`.
- SignData caption path now has four exact ImageGear import-thunk identities: `IG_save_file` (`0x004AFE88`), `IG_image_resolution_set` (`0x004AFF08`), `IG_IP_color_promote` (`0x004AFF10`), and `IG_image_is_valid` (`0x004AFEB8`). `EmbedTextToImage` calls them in that order, then performs an XML/interface result update. Payload decoding, exact image path/format, resolution units and output binding remain open.
- Print worker path at `THidePrintingThread.Execute` now has an exact sentinel: `JobFinishes.GAM` at `0x004A1784`. Stale-file preflight, timed poll, and final success predicate all test this same file. It is not the `.tif` output. The fallback attempts `taskkill.exe /f /t /im zvprtsrv.exe`, `net stop Spooler`, then `net start Spooler`; newer Windows uses `RunAs`. The sentinel producer/path prefix remain unresolved. See `docs/THIDEPRINTINGTHREAD-FILE-WAIT-ANALYSIS-2026-11-28.md`.
- Corrected the next analysis workflow to decode the actual caption XML string pointers (`0x004C2D68`, `0x004C2D84`, `0x004C2DA4`, `0x004C2DC8`), actual scanner XML attribute references, and all path/command strings surrounding `JobFinishes.GAM`. Its rerun [46181620053](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181620053) was in progress at the time of this checkpoint. Do not use the earlier mis-targeted caption/schema string output as evidence.
- Latest fully completed PR validation at the then-current docs/code head `c22fdce`: Python Bridge run 1349, GTK run 401, and Debian package run 168 all passed. Later documentation-only commits triggered fresh checks; see current Actions before claiming the latest branch head green.
- README and session handoff have been reconciled. PR #6 remains Draft/open/unmerged. No live Almas, Windows, printer, or scanner acceptance has been performed.


## Follow-up evidence — corrected string references and print diagnostics (2026-11-28)

- The corrected SignData caption lane in run [46181620053](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181620053) recovered the exact `GetCaptionItems` style attributes: `bold`, `italic`, `underline`, and `strikeout` at `0x004C2D68`, `0x004C2D84`, `0x004C2DA4`, and `0x004C2DC8`. Their values are read only when the attribute is present; lexical value semantics are not yet fixture-validated.
- The corrected print-worker lane recovered the exact diagnostic strings: `PrintWordDoc function called.`, `PrintWordDoc loading doc file : `, `Word.Application`, `PrintWordDoc Printing...`, `PrintWordDoc waitout for completting print job of MS.Word...`, `TIFF Creation Timed Out. Check Doc Margins `, `PrintWordDoc print job of MS.Word complet.`, and `PrintWordDoc function succeed.` This supports the Word automation → GAM sentinel wait → TIFF continuation interpretation. It does not identify the exact COM activation/print call or sentinel producer.
- The corrected XMLRTL lane resolved the `forceSinglePageFiles` attribute at `0x004EA87C` and `constraints`, `colorDepth`, `minResolution`, `maxResolution`, and `maxFileSize` at their actual XML string pointers. The getter/setter method starts for ForceSinglePageFiles are `0x004EA760` and `0x004EA7A8`; a new run now traces both bodies to determine default and serialization behavior.
- The follow-up workflow [run 46181854187](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181854187) is collecting the ForceSinglePageFiles getter/setter traces and corrected string set. Its artifacts are not yet inspected.
- Current branch head before this checkpoint append: `300ee4728a38c32a0e5f5b594434374a97597586`. On head `76d8112`, Python Bridge, GTK Desktop and Debian package workflows all passed. Later doc/workflow commits have fresh validation runs in progress; inspect the latest branch-head checks before making a final green claim.


## Important correction — ForceSinglePageFiles getter label (2026-11-28)

The helper-level run [46182085889](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182085889) resolves `0x0044B508` to `xmlrtl230.bpl!TXMLNode.RegisterChildNode` and `0x00401448` to `rtl230.bpl!TInterfacedObject.AfterConstruction`. The body labelled by TD32 as `TXMLOutputType.Get_ForceSinglePageFiles` at `0x004EA760` calls RegisterChildNode with the string `constraints`, then AfterConstruction. It is therefore not a verified Boolean getter, and its `push 0` is not evidence of a false default. Withdraw the earlier tentative false-default interpretation.

The setter at `0x004EA7A8` still body-checks `forceSinglePageFiles`, references the `no` literal, and performs a present-attribute read/convert path. The initial comparison helper `0x00401250` uses IAT slot `0x0062ED30`; the first raw trace did not identify its import. Follow-up run [46182337714](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182337714) now adds import-descriptor and exact thunk scans for that slot. Actual getter/default resolution remains open until the real property registration/VMT callsite and the compare import are established.

Latest fully completed component CI on head `c00aef1` passed Python Bridge, GTK Desktop and Debian package. Newer helper/IAT analysis and docs CI must be checked separately.


## Analysis tooling correction — IAT scan (2026-11-28)

The first IAT follow-up artifact from run [46182337714](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46182337714) did not establish the `0x0062ED30` import. Review found the scanner's opcode byte literals were over-escaped, so it could not match actual `FF 25` / `FF 15` instructions. The import/caller report was also written to a job-local file that the workflow did not copy into its artifact; the artifact contained only the status line. These are analysis-pipeline defects, not evidence about the native program.

Corrected `tools/scan_pe_import_thunks.py` to match real x86 opcode bytes, corrected `tools/trace_import_and_callers.py` to emit the report to stdout as well as its file, and changed the workflow to capture that full report and trigger on changes to all relevant analysis scripts. A fresh three-lane run is in progress. The prior IAT result is withdrawn; no ForceSinglePageFiles default or `no` semantics are inferred. Runtime code remains unchanged.


## ForceSinglePageFiles — resolved default string (2026-11-28)

Cross-callsite analysis now closes the default value for the scanner XML attribute. At 0x004EA7CF, the body at 0x004EA7A8 calls thunk 0x00401250 with the hidden output-string address in EAX and literal no in EDX, before checking whether forceSinglePageFiles exists. The same thunk is called at 0x004B790A with TWordViwer + 0xF4 as destination and a UnicodeString input as source. These two independent callsites match Delphi @UStrAsg's destination-in-EAX/source-in-EDX contract. Thus no is the absent-attribute output-string default, not a comparison operand.

When the attribute is present, the method reads it and converts the Variant/interface value to a string for the output. Its TD32 symbol says Set_ForceSinglePageFiles, but the hidden output-string parameter and control flow are getter-shaped. The TD32-labelled body at 0x004EA760 registers the constraints child and is not this getter. The exact package import symbol behind IAT slot 0x0062ED30 is still pending Delphi .idata package-table analysis; accepted non-default lexical values still need a real XML fixture. No runtime code was changed.


## New TIFF/GDI+ crosswalk (2026-11-28)

Parallel closure run 46183114860, print-worker artifact 15278686342, recovered the GDI+ import inventory and Delphi wrapper symbols:

- GDI+ IAT entries: GdipSaveAddImage 0x006307CC, GdipSaveAdd 0x006307D0, GdipSaveImageToFile 0x006307D8, GdipDisposeImage 0x006307DC, GdipCreateBitmapFromFile 0x0063074C, GdipLoadImageFromFile 0x006307EC.
- Import-thunk symbol addresses: GdipSaveImageToFile 0x00481C5C, GdipSaveAdd 0x00481C6C, GdipSaveAddImage 0x00481C74.
- TGPImage.Save overloads: 0x004908AC, 0x004908E4, 0x00490950, 0x004909B4. TGPImage.SaveAdd overloads: 0x00490A18 and 0x00490A84.
- These names/addresses are inventory evidence only. The exact call chain from TCreateTiff, encoder parameter values, page sequence and final flush remain open.

The print-worker lane has been extended to disassemble and collect callers for those wrappers and import thunks, and for TCreateTiff.SeparateImages at 0x004A0148. The new run must be inspected before drawing lifecycle conclusions.


## Exact RTL helper identity and SignData storage type (2026-11-28)

The dedicated Delphi .idata package scanner has now resolved the previously unknown helper. In run 46183230174, XMLRTL artifact 15278367576, slot 0x0062ED30 is descriptor 1, module rtl230.bpl, entry 76, import symbol @System@@LStrAsg (AnsiString assignment). This replaces the prior ABI-only @UStrAsg hypothesis.

Consequences:
- ForceSinglePageFiles method body 0x004EA7A8 passes its output-string address in EAX and literal no in EDX to @LStrAsg before checking attribute presence. Absent-attribute default is AnsiString no, not a comparison.
- TWordViwer.LoadDocument callsite 0x004B790A passes TWordViwer+0xF4 as destination to the same @LStrAsg helper, proving the SignData field is assigned as AnsiString.
- Non-empty SignData decoding, lexical validation for forceSinglePageFiles, and output parity remain open. No runtime code changed.


## SignData field consumer path confirmed (2026-11-28)

TWordViwer.GetCaptionItemFont at 0x004C19C0 explicitly compares a caption item's name against the exact signData literal at 0x004C2718 (helper 0x004012D8). When the names match, it loads TWordViwer+0xF4 as the caption text; otherwise it reads the item's own XML/interface value. The same field is assigned through rtl230.bpl @System@@LStrAsg in LoadDocument, confirming AnsiString storage. The value then flows into the caption text-processing loop and the EmbedTextToImage path.

This closes the field's role as the signData caption value, not its payload grammar or rendering parity. A follow-up lane now traces the processing helpers 0x004BFDB0 and 0x004C17CC plus RTL string helpers 0x004012D8/0x00401348. No parser/runtime changes are made until those helper bodies are understood and a paired Windows fixture is available.


## Exact SignData key comparison

Run 46183519646, SignData artifact 15278552535, resolves helper 0x004012D8 to rtl230.bpl @System@@LStrEqual. The GetCaptionItemFont branch compares the caption key to signData using AnsiString equality. This confirms the key comparison is case-sensitive RTL string equality (not a Unicode comparison or fuzzy match).

The same trace labels 0x004BFDB0 as TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString), a typed WordConfig field setter/converter, and 0x004C17CC as TCreateTiff.PrintWordDoc(UnicodeString). Neither should be treated as a SignData decoder. The helper at 0x00401348 goes through IAT slot 0x0062ECB4; its exact import symbol is pending the new package-table scan. SignData payload grammar remains unresolved.


## TIFF pipeline: WordViewer caller link confirmed

Run 46183688777, print-worker artifact 15279170983, finds TWordViwer.LoadDocument calls TCreateTiff.SeparateImages (0x004A0148) at 0x004B7A9C and 0x004B7ABD on two branches. SeparateImages creates/uses GDI+ image objects, iterates image frames and performs interface dispatch through vtable offsets +0x48, +0x5C and +0x58.

The SaveAdd wrappers at 0x00490A18 and 0x00490A84 have no direct CALL xrefs; the current evidence is compatible with interface dispatch from SeparateImages, but the vtable slot-to-wrapper mapping is still unresolved. The print-worker lane now collects raw pointer references to those wrapper addresses so the interface table can be reconstructed. Do not hardcode a SaveAdd order yet.


## SignData conversion path closed

Run 46183775668, SignData artifact 15278886882, resolves IAT slot 0x0062ECB4 to rtl230.bpl @System@@UStrFromLStr. The helper converts an AnsiString source into a UnicodeString destination.

Combined with the earlier findings, the pipeline is now:
1. TWordViwer+0xF4 is assigned as AnsiString via @LStrAsg.
2. GetCaptionItemFont compares the caption key to signData via @LStrEqual.
3. On match, @UStrFromLStr converts the stored SignData AnsiString to a UnicodeString local buffer for downstream text processing.

This resolves the string-type boundary but not the payload grammar or output parity. No runtime decoder has been implemented.


## TIFF wrapper/API mismatch found

Print-worker artifact 15279151269 from run 46183775668 shows that TD32 method labels in the GDI+ wrapper region cannot be trusted without body/API confirmation:

- 0x004908E4 → GdipSaveImageToStream.
- 0x00490950 and 0x004909B4 → GdipSaveAdd.
- 0x00490A18, although labelled TGPImage.SaveAdd, → GdipSaveImageToStream.
- 0x00490A84, also labelled TGPImage.SaveAdd, → GdipGetImageGraphicsContext.
- 0x00490AFE, in the TD32 SelectActiveFrame range, → GdipSaveAddImage.
- 0x004908AC, labelled TGPImage.Save, → GdipGetImagePalette.

The TCreateTiff.SeparateImages routine dispatches through interface offsets +0x48, +0x5C and +0x58. Absolute pointer scans did not locate static references to most wrapper addresses, so the interface table encoding/registration remains unresolved. Do not infer SaveAdd order or final flush from TD32 labels; correlate the actual slot mapping first.


## SignData parsing helper inventory

Run 46184135903, SignData artifact 15278678165, maps the Unicode helpers used in the consumer path: UStrLen (0x00401260), UStrCopy (0x00401388), UStrDelete (0x00401390), UStrCatN (0x00401378), SysUtils.CompareText (0x00403248), and SysUtils.Trim (0x00403268). It also maps UStrFromWStr (0x00401350) and WStrFromUStr (0x00401358).

GetCaptionItemFont converts the AnsiString SignData field to UnicodeString, checks a 0x400 length boundary, and uses UnicodeString copy/delete operations while feeding TWordViwer.SetFieldValue(TXmlWordConfigField, UnicodeString). This supports field-oriented/segmented processing, but does not yet reveal the delimiter or payload grammar. The helper at 0x004012F8 and 0x00401488 remain unresolved.


## WordConfig encoding branches established

SetFieldValue at 0x004BFDB0 checks the TXmlWordConfigField encoding value. The exact UTF-16 literals are urlencoded (0x004BFEE8) and base64 (0x004BFF0C). The URL-encoded branch calls helper 0x00455314 and then converts/trims the result; the Base64 branch converts UnicodeString to WideString, calls 0x00455108 and 0x004735D0, then converts the result back. Other encodings use the plain Trim path.

This proves per-field encoding dispatch, but not which SignData fields use which encoding. The helper bodies and GetXmlFieldInfo/GetDocFieldIndex field map are the next targets. No runtime decoder has been added.


## SignData segmentation model established

GetCaptionItemFont now provides a concrete parser outline: after AnsiString-to-UnicodeString conversion, it repeatedly obtains a delimiter through interface offset +0xB8, finds it in the current buffer via helper 0x00401398, copies the preceding segment with UStrCopy, obtains a TXmlWordConfigField descriptor through interface offset +0xB4, calls SetFieldValue for that segment, then removes the consumed prefix with UStrDelete. The final remainder is processed with the final field descriptor.

SetFieldValue decodes each segment according to that descriptor's encoding (urlencoded, base64, or plain Trim). The delimiter is dynamic metadata, not a proven fixed character. Exact delimiter, field order/index mapping and helper identity for 0x00401398 remain open. The empty SignData branch logs that FillImageField is called to clear image fields.


## URL-encoded branch resolved; Base64 remains open

The body at 0x00455314 (TD32-labelled UrlEncode) actually decodes URL escapes: it converts %HH sequences to bytes and '+' to space. This is the decoder used by SetFieldValue for the urlencoded encoding value.

Do not yet claim the base64 branch is decoded by 0x004735D0: that body only calls 0x004738CC (Base64.Finalization label), and 0x00455108 is labelled StringToWideString. Base64Decode procedures exist at 0x00473644, 0x00473828 and 0x0047387C, but they are not yet connected to the SetFieldValue callsite. Their callers and helper 0x00402908 are being traced.


## WordConfig f-array mapping recovered

GetDocFieldIndex at 0x004C0550 builds/updates an f-array of document fields. Its strings identify the regex ^sign.*end[0-2]?[0-9]?$ for a signature-related field-name family, the SignsArea field, single versus multi-value XML extraction, and twin-field metadata (field index, XML index, twin status/name). It skips business-specific, repeated, or exceptional fields and aborts if a required twin field is missing. It also has a protected-GAM invalid-password abort path.

GetXmlFieldInfo at 0x004BFC18 looks up a UnicodeString field key in the field map and returns field index/metadata. This connects the SignData parser's dynamic delimiter and per-field encoding to the document field map. Actual field names, indices, twin relationships and encoding values still require a real GAM/XML fixture.


## Base64 field conversion — confirmed decoder path

This corrects the immediately preceding tentative status. Existing body-level analysis and the Wine 11 direct decoder probe in docs/WORD-FIELD-VALUE-DECODING.md establish that SetFieldValue calls 0x004735D0 → 0x004738CC; the wrapper computes decoded output length through 0x00473608 and calls the actual decoder at 0x00473700. The bodies at 0x00473608 and 0x00473700 decode Base64 despite misleading TD32 Base64Encode labels. The caller then converts the decoded AnsiString to UnicodeString through @UStrFromLStr.

The generic WordConfig base64 branch is confirmed. Still unresolved: whether the external request signData value traverses this exact field conversion for the SignsStart†SignsEnd field, and whether arbitrary PNG bytes survive the AnsiString-to-UnicodeString boundary byte-for-byte. Keep the outer SignData binding opaque until the field-map association and a paired non-empty Windows fixture/output are verified.


## GDI+ interface dispatch: adjustor thunks found

The print-worker artifact 15279830643 distinguishes the class RVA method table at 0x0064AF40 from interface adjustor-thunk arrays in .text:

- 0x004846C0 → thunk group starting 0x004845A9; thunks subtract 0x14 from EAX before jumping to TGPImage method bodies.
- 0x00484B70 → group starting 0x00484A59; thunks subtract 0x18.
- 0x00485B08 → group starting 0x004859F1; thunks subtract 0x18.

The class table entries are consistent with Clone at +0x48, SetPalette at +0x58, SaveAddImage at +0x5C, SaveImageToStream at +0x70, and GetImagePalette at +0x74. But the class-table owner and the exact interface table used by SeparateImages are still open. A new lane dumps the adjustor-thunk tables and scans indirect calls by slot offset; only then can the interface-slot mapping be considered closed.


## TCaptionItem getter distinction

0x004BCA88 is the large GetXmlFieldInfo returning IXMLFieldType; 0x004BFC18 is the separate 285-byte dictionary lookup returning TXmlWordConfigField. GetCaptionItemFont dereferences the first field of its TCaptionItem record as an interface pointer; that interface's vtable slots +0xB8/+0xB4 supply the delimiter and per-segment metadata/encoding. The TCaptionItem +0xB8 result becomes the dynamic delimiter searched by System.Pos (0x00401398); +0xB4 supplies per-field metadata/encoding for SetFieldValue. Exact property names are not yet mapped, so keep raw separator/concater/concator attributes distinct.

The empty-SignData message mentions FillImageField, whose TD32 address is 0x004BC30C. Do not confuse it with GetXmlFieldInfo at 0x004BCA88.


## Empty-SignData clearing-path attribution correction

GetCaptionItemFont's empty-data branch calls GetXmlFieldInfo (0x004BCA88) and returns; it does not directly call FillImageField in the traced body. The "No sign data...FillImageField..." diagnostic is in an adjacent image-processing routine. FillImageField itself is 0x004BC30C and its caller chain is under separate trace. Avoid claiming that GetCaptionItemFont performs the clearing until that path is proven.


## FillImageField direct caller established (2026-11-28)

The WordConfig artifact 15279881376 confirms FillImageField at 0x004BC30C has two direct callsites, both inside FillTextField: 0x004BC9CB and 0x004BCA10. FillTextField therefore dispatches to image-field handling under two branches. This does not connect the separate "No sign data...FillImageField..." diagnostic to GetCaptionItemFont's empty SignData branch; that attribution remains open. The next run decodes the FillImageField field-name/type literals and traces FillTextField callers.


## TCaptionItem vtable attribution correction (2026-11-28)

Correction to the immediately preceding IXMLFieldType attribution: TD32 names GetCaptionItemFont (0x004C19C0) with a TCaptionItem parameter, and the +0xB4/+0xB8 indirect calls in that procedure dereference the TCaptionItem parameter's vtable. They are not proven IXMLFieldType getters. The dynamic delimiter is supplied by the interface pointer stored in the TCaptionItem record at +0xB8; +0xB4 supplies per-segment metadata/encoding. The exact interface type remains under crosswalk. Exact property names remain unresolved. GetXmlFieldInfo at 0x004BCA88 separately returns IXMLFieldType for the document field-map path and must not be conflated with the TCaptionItem parser interface. A new symbol search targets TCaptionItem/GetCaptionItemFont.


## TXMLFieldType property getter / adjustor-thunk map (2026-11-28)

The WordResponseXML symbol table and procedure bodies identify these getter pairs:

| Property | Getter body | Interface adjustor thunk |
|---|---:|---:|
| Mimetype | 0x00478568 | 0x00474EF0 |
| Encryption | 0x004786A4 | 0x00474EF5 |
| Separator | 0x004787F0 | 0x00474EFD |
| Concator | 0x0047893C | 0x00474F05 |
| ParamId | 0x00478A84 | 0x00474F0D |
| IsNew | 0x00478BC8 | 0x00474F15 |

The Mimetype entry at 0x00474EF0 is a direct JMP; the remaining getter stubs at 0x00474EF5/0x00474EFD/0x00474F05/0x00474F0D/0x00474F15 first add -0x50 to EAX, then jump to their getter bodies. This is a concrete interface-adjustor pattern. Semantically, Get_Encryption is the likely source for the per-field urlencoded/base64 selector, and Get_Concator is the likely SignData delimiter getter. The parser's +0xB4/+0xB8 slots are consistent with Encryption/Concator respectively, but the actual interface table entries are still being scanned; do not call the slot mapping final until those entries are matched.


## TXMLFieldType getter-label mismatch — body strings take precedence

The first body-level attribute strings contradict several TD32 getter labels:
- TD32 Get_Encryption at 0x004786A4 passes the literal at 0x0047871C, decoded as "mimetype".
- TD32 Get_Separator at 0x004787F0 passes 0x00478868, decoded as "encryption".
- TD32 Get_Concator at 0x0047893C passes 0x004789B4, decoded as "separator".

Therefore do not map interface slots from TD32 method names alone. The literal passed to the XML attribute accessor at 0x0044B4C0 is the current body-level evidence. The +0xB4/+0xB8 slot mapping is still open; +0xB4 plausibly returns the encryption selector, and +0xB8 plausibly returns the separator delimiter, but the interface table must confirm. The "concator" attribute may be read by a later getter (the 0x00478A84/0x00478BC8 bodies have not yet had their string literals decoded).
