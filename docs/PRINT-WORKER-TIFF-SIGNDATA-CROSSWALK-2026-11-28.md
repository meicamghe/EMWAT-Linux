# Print worker, TIFF and SignData crosswalk — 2026-11-28

## Evidence and confidence

- Binary: `analysis-input/EmwatMethods.bpl1`, SHA-256 `6ff7d262f46ab009e3eecf20fca40cd41ec8ad937adf7bbfe2f6eddd56aaea2d`.
- VMT/property/worker traces: workflow run `46153864129`, artifact `15267235867`.
- CFG, VMT and helper traces: workflow run `46154581970`, artifact `15267456134`.
- Static analysis only. No live Windows/Almas print acceptance run is implied.

## Print pipeline — proven links

1. `TWordViwer.BeforeSave` callback `0x004CD54C` calls `PrintWithGamPrintOptions` (`0x004C5E04`) when the document-window condition matches `GamElectronic EMWAT`.
2. `PrintWithGamPrintOptions` creates/uses `TPrintOptions` and calls a Word document interface method at vtable slot `+0x6C`. The exact COM method name for that slot is not yet independently mapped.
3. `TWordViwer.LoadDocument` calls `TCreateTiff.SeparateImages` (`0x004A0148`) at `0x004B7A9C` and `0x004B7ABD`. These are two separate call sites; which request field each processes still needs argument-level confirmation.
4. `TCreateTiff.SeparateImages` checks the GAM printer state before conversion. If paused, it displays:
   - Persian: `پرينتر (مجازي) گام در حالت توقف قرار دارد. لطفا صف وظايف آن را خالي نموده و پرينتر را فعال نماييد.`
   - English: `Gam Printer is in "Paused" state! please check.`
   - It also has an error path: `Error occured during Convert Word Document to Tiff.`
5. The conversion path configures TIFF compression `LZW (2)`, encoder save flag `MultiFrame (18)`, and a frame/page value `0x17`. The code iterates frames and invokes the GDI+/image wrapper's save/add/flush-like virtual methods. The exact vtable slot-to-GDI+ API names remain partially unresolved.
6. `TCreateTiff.SeparateImages` creates/starts a `THidePrintingThread` helper during the conversion path.
7. `THidePrintingThread.Execute` is VMT slot target `0x004A1AA0`. It repeatedly calls `FindWindowW(NULL, L"Printing")`, hides a matching window with `ShowWindow(hwnd, SW_HIDE)`, and sleeps for 15 ms between attempts. It runs at most 500 iterations (about 7.5 seconds) when its byte flag at `Self+0x0E` is nonzero, or 10,000 iterations (about 150 seconds) when zero. This thread hides the Word printing progress window; it is not the TIFF-output completion waiter.
8. The main `TEmwatDocPrintHandler.Execute` VMT slot target is `0x004A609C`. Its control-flow trace reaches 1,480 instructions and 264 direct calls; the full procedure is 11,708 bytes, so some bytes remain unreachable/inline data in this CFG pass.

## Print-thread control and job tracking

### TEmwatDocPrintHandler

- VMT class pointer: `0x004A22F0`; Execute virtual slot `+0x08` points to `0x004A609C`.
- Constructor: `0x004A5C10`; destructor: `0x004A5D78`; `ForgotMe`: `0x004A8F78`.
- Relevant fields from class metadata:
  - `FAbort +0x34`
  - `fWordApp +0x48`
  - `fWordDoc +0x4C`
  - `fJob +0x50`
  - `fDocFileName +0x68`
  - `fPrintingOption +0x6C`
  - `fDocProtectionType +0x70`
  - `fovProtectionPass +0x74`
  - `fovCurPageNo +0x78`
- `ForgotMe` sets `FAbort`, then invokes the thread termination/wait path. `TWordViwer.TEDPController.Notify` calls this method, establishing a controller-to-worker cancellation path.
- The TD32 label at `0x004A609C` is `TrimLF`, but the VMT slot and body field accesses identify it as the worker Execute method. Treat that TD32 name as stale.

### TPrintJobs / TPrintJob

- `TPrintJobs.GetJob` at `0x004AA148` searches for an existing job keyed by the supplied thread handle and creates a `TPrintJob` if none exists.
- `TPrintJob.Create` at `0x004AA340` stores the key in `finsPid +0x0C`; `TPrintJob.gettid` at `0x004AA33C` returns that field.
- The key is obtained via `GetCurrentThread` thunk `0x0040271C`, which returns the Windows current-thread pseudo-handle. Therefore, despite the field name `finsPid`, this observed path is keyed by a thread pseudo-handle, not a process ID.
- `TPrintJobs.Remove` is at `0x004AA310`; it manages the shared job-list lifetime.
- The TD32 labels for several of these routines disagree with the VMT/extended method metadata and body semantics; use the validated method crosswalk, not the stale labels.

## SignData and caption-image path

- The WordConfig field with `paramId="signData"` is declared in the captured fixture with `mimetype="image/png"` and `encryption="base64"`; `separator`, `concater`, and `concator` remain independent metadata and are preserved by the resolver.
- `TWordViwer.SignData` is stored at `+0xF4`.
- `GetCaptionItemFont` begins at `0x004C19C0`. It checks the `SignData` field and compares a caption-item key against the native string `signData` at `0x004C2718`. On the matching branch, it copies `Self+0xF4` into the local caption value.
- The caption processing path calls `EmbedTextToImage` at `0x004C436C`. That method receives a UnicodeString and a dynamic array of `TCaptionItem`, performs dimension/unit conversion, and calls image/rendering helpers.
- `GetCaptionItems` at `0x004C2B20` parses a caption-item structure and maps multiple attributes into XML nodes. Its decorated signature identifies a dynamic array of `TCaptionItem`.
- This proves that SignData is not merely stored: it is substituted into the caption-item processing path and passed toward image embedding. It does **not** yet prove the precise base64 decoding, separator handling, image input/output format, or final GDI+ object semantics. Keep the external payload opaque until helper-level and byte-level comparisons are complete.

## VMT and property cross-checks

- `THidePrintingThread` class pointer `0x004A00E8`; Execute slot `+0x08` → `0x004A1AA0`.
- `TEmwatDocPrintHandler` class pointer `0x004A22F0`; Execute slot `+0x08` → `0x004A609C`.
- `TWordViwer` class pointer `0x004B10A4`; VMT Destroy slot `-0x04` → `0x004D1148`. The class method table maps Create to `0x004D0D24` and Destroy to `0x004D1148`; TD32 labels around `0x004D08B4`–`0x004D1148` are stale/misaligned and should not override VMT plus body evidence.
- The `TWordViwer` class has no published or extended properties in the parsed property tables. `OpenAsFree` is a private field, not a published property; no direct write to `+0x5F` was found in the BPL. Its host-side initialization remains unresolved.
- `TWordApplication` property metadata confirms `OnDocumentBeforeClose`, `OnDocumentBeforePrint`, `OnDocumentBeforeSave`, and `OnNewDocument` event properties.
- `TWordDocument` has an `OnClose` event field at `+0x70`; the `Saved` property wrapper methods are `0x0042BD94` (getter) and `0x0042BDF8` (setter). Its callback registration/use remains unmapped.

## Remaining work

1. Decode the remaining image helper methods `0x004AFE88`, `0x004AFF08`, `0x004AFF10`, `0x004AFEB8`, and the caption XML attribute strings around `0x004C2D28`–`0x004C2DDC`.
2. Trace the printer-status string references and the main worker's helpers (`0x004A5F68`, `0x004A90D4`, `0x004A9464`, `0x004AA85C`, `0x004A9884`, `0x004A9CB8`, `0x004A9A08`).
3. Map the GDI+/image wrapper vtable slots to exact Save, SaveAdd, Flush operations.
4. Map `TWordDocument.OnClose` and the Word automation connection point/IID/Advise path.
5. Locate the host-side writer of `OpenAsFree`.
6. Run live Windows/Almas acceptance and byte-level TIFF/PNG output comparison before claiming parity.

## Tool artifacts

- Seed merge: [workflow run 46153451750](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46153451750), artifact `rea-combined-seeds.tsv` (8,411 unique function addresses).
- CFG/VMT/worker analysis: [workflow run 46154581970](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46154581970), artifact `emwat-undelphi-rtti-and-rea-seeds`.
- REA/Ghidra itself has not yet been run; the generated seed file is prepared for import.


## Run 1 follow-up — SignData ImageGear calls and exact print sentinel (2026-11-28)

Additional read-only evidence was collected by workflow [46181285312](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181285312). Artifacts: SignData caption `15277284195`; print worker `15277302762`.

### SignData caption image helpers

The caption renderer `EmbedTextToImage` (`0x004C436C–0x004C4653`) directly calls four ImageGear import thunks:

- `0x004AFE88` → `IG_save_file`
- `0x004AFF08` → `IG_image_resolution_set`
- `0x004AFF10` → `IG_IP_color_promote`
- `0x004AFEB8` → `IG_image_is_valid`

The direct caller crosswalk confirms these are import thunks and places all four calls in the caption-rendering path. The observed order is save-file, set resolution (with two unit-conversion branches), colour promotion, then image-validity check, followed by an XML/interface result update. Exact file path/format, resolution units, colour target, and XML output attribute remain open. See `docs/WORDCONFIG-SIGNDATA-RESOLUTION-2026-11-28.md` for the complete address-level account.

### Print completion sentinel

The filename literal at `0x004A1784` is `JobFinishes.GAM`. `THidePrintingThread.Execute` uses this same literal for stale-file preflight, timed polling, and final success predicate. It is a completion sentinel, not the TIFF `.tif` image output. On timeout the worker attempts a staged recovery sequence: terminate `zvprtsrv.exe`, stop the Windows Spooler, then start it again; the newer-OS branch uses the `RunAs` ShellExecute verb. The final success byte is still set only when the sentinel appears.

This narrows the cross-system translation target: Linux should wait on a scoped per-job CUPS/IPP completion result, not mimic a global Windows spooler restart or treat a TIFF file as the print-completion sentinel. The actual Windows sentinel producer and its path prefix remain unresolved.


## GDI+ TIFF Save/SaveAdd symbol and import inventory (2026-11-28)

The print-worker artifact from parallel run 46183114860 (artifact 15278686342) now provides a concrete symbol/import inventory for the TIFF encoder path:

- GDI+ import slots: GdipSaveAddImage at 0x006307CC; GdipSaveAdd at 0x006307D0; GdipSaveImageToFile at 0x006307D8; GdipDisposeImage at 0x006307DC; GdipCreateBitmapFromFile at 0x0063074C; GdipLoadImageFromFile at 0x006307EC.
- GDI+ import-thunk symbols: GdipSaveImageToFile at 0x00481C5C; GdipSaveAdd at 0x00481C6C; GdipSaveAddImage at 0x00481C74.
- Delphi wrapper symbols: TGPImage.Save overloads at 0x004908AC, 0x004908E4, 0x00490950, and 0x004909B4; TGPImage.SaveAdd overloads at 0x00490A18 and 0x00490A84.
- The inventory establishes the available API and wrapper entry points, but not yet which overload is called by TCreateTiff, the exact encoder parameter values per call, or the finalization/flush order.

The next parallel closure workflow expands the print lane to trace these wrapper bodies, their direct callers, the import-thunk targets, and TCreateTiff.SeparateImages at 0x004A0148. Do not implement a TIFF lifecycle from symbol names alone.


## SeparateImages call-chain link from WordViewer.LoadDocument (2026-11-28)

The batched caller artifact from run 46183688777, print-worker artifact 15279170983, establishes a direct upstream link: TWordViwer.LoadDocument calls TCreateTiff.SeparateImages at 0x004A0148 from two branches, at callsites 0x004B7A9C and 0x004B7ABD. One branch passes a null image pointer; the other passes a local image pointer, while both pass the output/path context and an out parameter.

Inside SeparateImages, the code creates/uses GDI+ image objects, obtains frame counts, iterates image frames, and performs interface/VMT dispatch through offsets including +0x48, +0x5C, and +0x58. Direct-call scans show no direct caller references to TGPImage.SaveAdd wrappers 0x00490A18/0x00490A84, which is consistent with interface dispatch but does not prove which slot maps to which overload.

Next: correlate the Save/SaveAdd wrapper addresses with TGPImage interface-table pointers and the +0x48/+0x5C/+0x58 callsites. Do not assume these slots are SaveAdd until the interface table is mapped.


## GDI+ wrapper bodies override stale TD32 labels (2026-11-28)

The completed print-worker artifact 15279151269 from run 46183775668 exposes a critical symbol/body mismatch. Use the imported GDI+ API reached by each body, not the TD32 method label, as the semantic evidence:

- 0x004908E4 calls 0x00481C64, which is GdipSaveImageToStream.
- 0x00490950 and 0x004909B4 call 0x00481C6C, which is GdipSaveAdd.
- 0x00490A18 (TD32-labelled TGPImage.SaveAdd) calls 0x00481C64 / GdipSaveImageToStream, so this body is not a GdipSaveAdd implementation.
- 0x00490A84 (also TD32-labelled TGPImage.SaveAdd) calls 0x00481C7C / GdipGetImageGraphicsContext, so this body is not a GdipSaveAdd implementation either.
- 0x00490AFE, inside the TD32-labelled SelectActiveFrame range, calls 0x00481C74 / GdipSaveAddImage.
- 0x004908AC (TD32-labelled TGPImage.Save) calls 0x00481D14 / GdipGetImagePalette.

This confirms that the TD32 symbol labels around these methods are unreliable or stale, much like the XMLRTL method-label mismatch. The API-level call mapping is stronger than the labels, but it does not yet map the TCreateTiff interface slots to wrapper addresses.

TCreateTiff.SeparateImages at 0x004A0148 calls through interface offsets +0x48, +0x5C, and +0x58. The raw absolute-pointer scan found no static pointer references to most of the Save/SaveAdd-labelled wrappers (only a debug-section reference to 0x004908AC), so the interface table may use another encoding or dispatch structure. A new run traces the surrounding method bodies and interface references; do not claim final SaveAdd/final-flush order until the slot map is proven.


## Corrected GDI+ thunk map and wrapper-body semantics (2026-11-28)

Evidence: print-worker artifact `emwat-closure-next-print-worker` from run [46184004625](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46184004625), artifact ID `15279221533`. The artifact includes the actual thunk bodies at `0x00481C64–0x00481C84`; this corrects the earlier one-slot-shifted API mapping in the section above.

| Thunk VA | IAT slot | Actual GDI+ API |
|---|---|---|
| `0x00481C64` | `0x006307D8` | `GdipSaveImageToFile` |
| `0x00481C6C` | `0x006307D4` | `GdipSaveImageToStream` |
| `0x00481C74` | `0x006307D0` | `GdipSaveAdd` |
| `0x00481C7C` | `0x006307CC` | `GdipSaveAddImage` |
| `0x00481C84` | `0x006307C8` | `GdipGetImageGraphicsContext` |

The wrapper-body crosswalk is therefore:

- `TGPImage.Save` body `0x004908E4` calls `0x00481C64` → `GdipSaveImageToFile`.
- `TGPImage.Save` body `0x00490950` and overload body `0x004909B4` call `0x00481C6C` → `GdipSaveImageToStream`.
- TD32-labelled `TGPImage.SaveAdd` body `0x00490A18` calls `0x00481C64` → `GdipSaveImageToFile`; its symbol label does not describe the API it invokes.
- TD32-labelled `TGPImage.SaveAdd` body `0x00490A84` calls `0x00481C7C` → `GdipSaveAddImage`.
- `TGPImage.SelectActiveFrame` body `0x00490AE8` calls `0x00481C74` → `GdipSaveAdd`; the TD32 method label is also misleading for this body.
- `0x004908AC` calls `0x00481D14`; this follow-up artifact does not resolve that thunk, so the previous tentative `GdipGetImagePalette` label is not retained as confirmed evidence.

This correction supersedes the earlier API mapping in “GDI+ wrapper bodies override stale TD32 labels” above. The interface calls inside `TCreateTiff.SeparateImages` at offsets `+0x48`, `+0x5C`, and `+0x58` are still not mapped to these wrapper bodies. Consequently, the actual per-page Save/SaveAdd/SaveAddImage order, encoder parameter values, and finalization sequence remain open. Do not implement the TIFF lifecycle yet.


## GDI+ wrapper adjustor-thunk candidates (2026-11-28)

Evidence: print-worker artifact `emwat-closure-next-print-worker` from run [46184635977](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46184635977), artifact ID `15279028136`.

The extended PE scan found three code clusters containing relative-jump stubs that target the GDI+ wrapper bodies. The stubs apply an EAX adjustment before jumping:

- Cluster `0x004845C1–0x004845EC`: `add eax, -0x14; jmp wrapper`.
- Cluster `0x00484A71–0x00484A9C`: `add eax, -0x18; jmp wrapper`.
- Cluster `0x00485A09–0x00485A34`: `add eax, -0x18; jmp wrapper`.

Across these clusters, candidate targets include `TGPImage.Save` and `SaveAdd` overload bodies at `0x004908E4`, `0x00490950`, `0x004909B4`, `0x00490A18`, `0x00490A84`, and `SelectActiveFrame` at `0x00490AE8`. These are consistent with Delphi interface-adjustor thunks and explain why a direct CALL-xref scan did not show the wrapper invocations from `SeparateImages`.

**Important boundary:** the thunk instructions prove receiver-pointer adjustment and the final jump target. They do not yet prove which thunk address is stored in which interface vtable, nor which `SeparateImages` offsets `+0x48`, `+0x5C`, and `+0x58` select. A follow-up scans for references to the thunk entry points themselves. Keep the Save/SaveAdd/finalization order unresolved until those table references and interface identities are mapped.


## Delphi GDI+ interface adjustor-thunk groups (2026-11-28)

The print-worker artifact 15279830643 adds an important distinction between the class method table and interface dispatch tables:

- The contiguous RVA method table at 0x0064AF40 contains TGPImage/TGPBitmap method bodies.
- Interface adjustor-thunk arrays are present in .text:
  - table candidate at 0x004846C0 points to thunks beginning 0x004845A9; each thunk adjusts EAX by -0x14 before jumping to a TGPImage method.
  - table candidate at 0x00484B70 points to thunks beginning 0x00484A59; these adjust EAX by -0x18.
  - table candidate at 0x00485B08 points to thunks beginning 0x004859F1; these also adjust EAX by -0x18.
- Example thunk 0x004845C1: add eax,-0x14; jmp 0x00490A18. Example 0x00484A71: add eax,-0x18; jmp 0x00490A18. These are interface this-adjustors, not GDI+ API thunks.

The class method table at 0x0064AF40 maps slots to bodies (for example +0x48→0x00490C10 Clone, +0x58→0x00490B28 SetPalette, +0x5C→0x00490AE8 whose body calls GdipSaveAddImage, +0x70→0x004908E4 whose body calls GdipSaveImageToStream). However, the owner of this table and the exact interface table used by SeparateImages are not yet proven. The next workflow run dumps the three adjustor-thunk tables and scans all indirect CALLs through relevant slot displacements. Do not treat the class-table offsets as the final interface-slot map until the callsite/interface-table association is established.


## ImageGear SignData import identity correction (2026-11-28)

The ImageGear import table resolves the `EmbedTextToImage` calls and supersedes the earlier TD32-name mapping above:

| Code thunk | IAT slot | Actual GEAR32PD.DLL import |
|---|---|---|
| `0x004AFE88` | `0x00630D34` | `IG_load_file` |
| `0x004AFEB8` | `0x00630D1C` | `IG_image_delete` |
| `0x004AFF08` | `0x00630CF4` | `IG_image_resolution_get` |
| `0x004AFF10` | `0x00630CF0` | `IG_image_resolution_set` |

The `0x004C436C` body converts the per-segment UnicodeString to AnsiString/PChar and passes it to `IG_load_file`; on success it reads and sets image resolution, then calls `IG_image_delete`. This body does not call `IG_save_file`, `IG_IP_color_promote`, or `IG_image_is_valid`. Those earlier TD32-derived labels were one-slot-shifted and must not be used for this function.

This confirms the SignData segment is used as an image filename/path at this handoff. The actual path producer, staging directory, and lifetime are not yet known. This correction concerns the ImageGear SignData path only; the separate GDI+ TIFF Save/SaveAdd interface mapping remains open.


## SeparateImages active-interface table narrowed to the -0x18 table (2026-11-28)

Evidence: print-worker artifact from run [46186126168](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46186126168), artifact ID `15280020491`.

The three indirect calls in `TCreateTiff.SeparateImages` use the same interface-vtable pointer loaded from `[ebp-0x0C]`:

- `0x004A0470`: `call [ebx+0x48]`, where EBX is the vtable pointer from `[ebp-0x0C]`.
- `0x004A0507`: `call [edi+0x5C]`, where EDI is loaded from the same `[ebp-0x0C]` object.
- `0x004A0568`: `call [ecx+0x58]`, where ECX is loaded from the same `[ebp-0x0C]` object.

Of the three discovered interface-adjustor arrays, only the table candidate at `0x00484B70` has function entries at all three offsets. Its entries are:

- vtable `+0x48` → thunk `0x004849B1`
- vtable `+0x58` → thunk `0x004849D1`
- vtable `+0x5C` → thunk `0x004849D9`

These thunks belong to the `-0x18` receiver-adjustor group, consistent with an interface subobject at offset `+0x18` in the implementing object. The other candidate tables at `0x004846C0` and `0x00485B08` do not have callable entries at all three offsets within their pointer arrays.

This narrows the active `SeparateImages` interface to the `0x00484B70` table candidate, but the exact wrapper targets and GUID/name association are not yet decoded. The next print-worker run traces `0x004849B1`, `0x004849D1`, and `0x004849D9`; do not yet label these as Save, SaveAdd, SelectActiveFrame, or finalization until those targets are resolved.

## Word close/save mode flag writer — correction (2026-11-29)

The earlier statement that no direct write to `TWordViwer+0x5F` was found and that its host-side initialization remained unresolved is superseded. `TWordViwer.OnTmrAutoSave` writes the field at `0x004B9682`. The timer reads the document-config object at `Self+0x40), calls its status and view-mode getters through vtable slots `+0xAC` and `+0xB0`, compares the returned strings with embedded constants, then stores the derived Boolean at `Self+0x5F`. The corrected BeforeClose and BeforeSave handlers consume this flag. Exact constant strings and the complete truth table remain unresolved. This is static analysis; it does not replace live Word/Almas Save/Discard/Cancel acceptance.

## Correction — OpenAsFree writer and sentinel wait contract (2026-11-29)

The previous statement that no write to `TWordViwer+0x5F` was found is superseded. `OnTmrAutoSave` writes the byte at `0x004B9682` after reading the document-config object's status and view-mode getters at `Self+0x40` (vtable slots `+0xAC` and `+0xB0`). This derived flag is consumed by BeforeClose and BeforeSave. The embedded comparison constants and truth table remain unresolved.

The sentinel contract is also fully distinguished from TIFF output: `THidePrintingThread.Execute` consumes `JobFinishes.GAM`, removes stale files, polls every 10 ms, and uses a 30-second-plus-two-seconds-per-page deadline. Its true result is a hard precondition for `TCreateTiff.SeparteImages` to continue. `CheckPrinterPaused` configures `general.ini` with `hidestsdialog=1`, `sentinel=1`, and `sentinelfile=JobFinishes.GAM`. The external sentinel producer remains unproven. Do not port Windows process killing or global Spooler restart to Linux.

## GDI+ slot/API closure — supersedes earlier open VMT notes (2026-11-29)

The TGPImage interface vtable at `0x00484678` maps `SeparateImages` slots exactly: `+0x48 Save/GdipSaveImageToFile`, `+0x70 GetFrameCount/GdipImageGetFrameCount`, `+0x74 SelectActiveFrame/GdipImageSelectActiveFrame`, `+0x5C SaveAdd(image)/GdipSaveAddImage`, and `+0x58 SaveAdd(parameters)/GdipSaveAdd`. The static sequence is Save(MultiFrame) → GetFrameCount → SelectActiveFrame → SaveAddImage for additional pages → SaveAdd(Flush). Encoder values: SaveFlag 18=MultiFrame, 23=FrameDimensionPage, 20=Flush; Compression 2=LZW. This supersedes the earlier unresolved slot-map paragraphs; see `docs/PRINT-WORKER-GDIPLUS-VMT-2026-11-29.md` for constructor and interface evidence. Runtime TIFF byte parity and Almas acceptance remain open.

## Word/GAM print-worker and content-control crosswalk — 2026-11-29

The hidden Word print worker creates Word.Application, disables alerts/visibility, sets ActivePrinter to the GAM queue, opens the document and calls PrintOut. It waits for BackgroundPrintingStatus and the JobFinishes.GAM sentinel; on timeout it kills zvprtsrv.exe and restarts the Windows Spooler. See the GAM printer recovery note for the exact 10 ms polling, 30 s + 2 s/page deadline, and Open/RunAs branches.

The separate `TEmwatDocPrintHandler` uses Word content controls named `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps`. The selected-recipient path prepends Persian `رونوشت: ` to receiver text. This is distinct from the WordConfig XML image-field metadata and from the user's interactive Save/Discard/Cancel close flow.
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

## Print-to-TIFF path separated from scanner acquisition — 2026-11-29

The completed Word/printer thread artifact (run 46246499892, artifact 15304636694) establishes the role of THidePrintingThread.Execute (0x004A0E88):

- It is a Word print worker: creates Word.Application, sets ActivePrinter, opens the requested document and invokes Word's PrintOut path. Its own log strings include "PrintWordDoc function called", "PrintWordDoc Printing..." and "PrintWordDoc print job of MS.Word complet."
- It removes/clears the prior JobFinishes.GAM sentinel before printing, then waits for the driver-side completion file. The wait loops poll every 10 ms.
- It calculates a deadline from a fixed base plus two seconds per page; the prior callsite trace establishes the 30-second base.
- On timeout it attempts taskkill /f /t /im zvprtsrv.exe, then net stop Spooler, waits 3000 ms, net start Spooler, and waits 50 ms. It reports "TIFF Creation Timed Out. Check Doc Margins".
- It returns a success/failure result to TCreateTiff.SeparteImages (direct caller at 0x004A02B8), which then controls the GDI+ multipage TIFF path.

This is the **Word/print-to-GAM/TIFF** path, not the GEAR scanner acquisition path. The separate TFaxDocument → TScanCommand → IG_scan_pages route handles scanner acquisition and returns response-scan XML. Do not use JobFinishes.GAM as a scanner-page completion signal.

The likely sentinel producer is the GAM printer monitor/driver service associated with zvprtsrv.exe, because that process is explicitly targeted by timeout recovery. This remains circumstantial: the BPL only proves the consumer and the recovery target, not the file writer. A copy of GAMPrinterSetup.exe or the installed zvprtsrv.exe/print processor is required to prove the producer. Do not port Windows taskkill or global Spooler restart to Linux; use per-job CUPS/IPP completion and output verification.
