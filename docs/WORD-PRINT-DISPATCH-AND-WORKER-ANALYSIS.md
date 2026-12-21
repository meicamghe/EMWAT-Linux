# EMWAT Word print dispatch and worker ownership — follow-up

Date: 2026-11-25  
Input: GitHub Actions artifacts from printer-pipeline run `45345628400` and print-handler/controller run `45347505938`, both successful.  
Scope: static TD32/disassembly evidence from the repository's `analysis-input/EmwatMethods.bpl1`. No Windows runtime print was performed.

## 1. Explicit GAM print call order

The `BGPrintWithGamPrintOptions` procedure (`0x004C5FF8`) provides a concrete sequence:

1. It obtains the active document's printer-name value and calls `Emwatutils.getPrinterNumJobs` (`0x00456258`). That helper calls `OpenPrinterW`; a zero result enters the early error/exit path. The helper's name is misleading: the inspected body does not itself enumerate jobs or calculate a count.
2. It prepares fifteen OleVariant argument records on its stack.
3. At `0x004C70B6`, it invokes the document interface through vtable slot `+0x3F0`.
4. At `0x004C70CA`, it then calls the generated `TWordApplication.PrintOutOld` wrapper (`0x00441E44`), which dispatches through the application interface slot `+0x1E4`.
5. After the application-level call, the routine continues with document-interface calls and its own completion/exception handling.

The order is important: the `+0x3F0` document-interface dispatch and the application `PrintOutOld` call are two distinct COM calls in the same routine. Do not collapse them into one call or assume that one is merely the wrapper for the other.

### Known wrapper slots for comparison

- `TWordDocument.PrintOutOld` wrapper at `0x004309F8` dispatches through document slot `+0x2BC`.
- `TWordDocument.PrintOut2000` wrapper at `0x004345FC` dispatches through document slot `+0x394`.
- `TWordApplication.PrintOutOld` wrapper at `0x00441E44` dispatches through application slot `+0x1E4`.

The current artifact does not identify the exact generated wrapper/typelib member corresponding to document slot `+0x3F0`. Its fifteen arguments are confirmed as OleVariant records at the callsite, but their semantic mapping and the reason for the subsequent application-level call remain unresolved. Do not assign names to the fifteen arguments from their count alone.

## 2. Timer-driven print is a separate call path

The `OnControlerNotify` callback (`0x004BB3B0`) calls `CostumizeRecAndCC` (`0x004D281C`) before the archive extraction path. The bounded `CostumizeRecAndCC` trace contains a normal document `PrintOutOld` dispatch through slot `+0x2BC`, with exception fallback attempts. This is distinct from the explicit `BGPrintWithGamPrintOptions` sequence above.

The wrapper at `0x004309F8` confirms that document slot `+0x2BC` is the `TWordDocument.PrintOutOld` wrapper's dispatch target. The retry structure must not be represented as three unconditional print jobs.

## 3. Print-handler execution and callback storage

The `TEmwatDocPrintHandler.Execute` method at `0x004A5EA8` is a small dispatcher, not a spooler API caller:

- In its exception-handling path, it passes the value at handler offset `+0x40`, a local string/argument record, and a local argument pointer to `0x004677B8`.
- The new TD32 symbol index identifies `0x004677B8` as `TETracer.LogException`; it calls `0x00467788`, identified as `TETracer.LogDebugF`. These are logging routines, not a worker dispatcher.
- No direct spooler submission API appears in this method's decoded body.

The constructor at `0x004A5C10` stores an interface reference at object offset `+0x44`, initializes helper/state objects at offsets `+0x48` and `+0xC8` through `+0xD8`, and writes the Execute code address `0x004A5EA8` plus the instance pointer into a method-record-shaped object at offsets `+0x18` and `+0x1C`. The method-record-shaped value is consistent with Delphi callback storage, but this evidence does not establish that `Execute` invokes it through `0x004677B8`. The actual helper is an exception logger. The complete owner/worker relation remains unresolved.

The `DoOnTerminate` method (`0x004A5D78`) releases the five helper/state references, releases and clears the `+0x48` reference, finalizes and clears the `+0x40` callback field, then releases the interface at `+0x44`. This gives a concrete cleanup order and confirms that the callback field has a managed lifetime.

`TEDPController.SetPrintThread` (`0x004D2F44`) stores the two supplied pointer-sized values at controller offsets `+0x10` and `+0x14`. `TEDPController.Notify` (`0x004D2EC8`) checks and dispatches its stored notification method record. These are method-record storage/dispatch operations; the precise relationship between this controller callback and the print worker's `+0x40` field still needs a caller/ownership trace.

## 4. What this changes in the Linux design

Keep these operations separate in the native design:

- print-option preparation and recipient/CC field preparation;
- document-level PrintOut request with its own argument contract;
- application-level PrintOutOld request;
- timer-driven PrintOutOld preparation/retry path;
- worker/callback lifecycle and completion notification;
- spool queue job discovery/correlation;
- GAM output artifact publication and EMWAT retrieval.

Do not equate worker completion with GAM artifact availability. The current static evidence still does not prove which job produces the TIFF, how its final path is chosen, or how EMWAT consumes it.

## 5. Next targeted investigations

1. Resolve document vtable slot `+0x3F0` against the exact Word type-library wrapper metadata; recover all fifteen argument names/types and their values at `0x004C70B6`.
2. Trace helper `0x004677B8` and the constructor's thread creation/start path to identify the exact callback owner and worker object.
3. Trace all indirect/VMT callers of `TEDPController.SetPrintThread` and `SetOnNotify`; correlate controller offsets `+0x10/+0x14` with the notification record read by `Notify`. The direct-caller scan for `SetPrintThread` returned no direct CALL xrefs, so indirect dispatch remains open.
4. Find the higher-level indirect caller of `ExtractFileNameEX` and correlate its document label with the queue/job ID and the GAM output artifact.
5. Only after a controlled Windows print capture, determine whether the explicit and timer-driven paths create separate jobs, share a job, or are intercepted/coalesced.

## Evidence and limits

- Printer-pipeline artifact: run `45345628400`, artifact `14897534290`.
- Print-handler/controller artifact: run `45347505938`, artifact `14898272788`.
- The workflows completed successfully as static-analysis jobs. Their success is not a runtime print test.
- No source binary, Wine prefix, printer configuration, or system configuration was modified by this analysis.


## 6. Exact identification of document vtable slot `+0x3F0` (2026-11-25)

The follow-up wrapper trace resolves the member and overload:

- TD32 identifies `0x004361B0` as `TWordDocument.PrintOut` with seventeen `OleVariant` parameters.
- Its body prepares the Variant arguments, obtains the document interface, and calls `[vtable + 0x3F0]` at `0x00436234`.
- The wrapper ends with `ret 0x3c`, consistent with fifteen stack-passed arguments plus two register-passed arguments in the Delphi register calling convention; total = seventeen.
- The adjacent overloads provide a useful cross-check: `0x00436030` is the 15-Variant overload (`ret 0x34`), and `0x004360F0` is the 16-Variant overload (`ret 0x38`). All three dispatch through the same `+0x3F0` slot.
- The caller setup in `BGPrintWithGamPrintOptions` at `0x004C6F90–0x004C70B6` prepares and pushes eighteen distinct local Variant-record addresses, then pushes the document interface pointer separately. The eighteen locals comprise fifteen records initialized in this block through `0x00403550` and three earlier Variant records at `[ebp-0x58]`, `[ebp-0x88]`, and `[ebp-0x78]` that were prepared earlier in the procedure. This does **not** match the 17-Variant wrapper's 15 stack + 2 register parameter shape on a simple count. The exact dispatch ABI/hidden-argument interpretation is unresolved; the prior statement that the caller matched the 17-Variant wrapper is withdrawn.

**Conclusion:** the call at `0x004C70B6` is `TWordDocument.PrintOut` using the 17-argument Variant overload. The subsequent call at `0x004C70CA` remains a separate `TWordApplication.PrintOutOld` invocation through its own wrapper/interface slot.

The semantic names and concrete values/types of the seventeen arguments have **not** yet been proven from the caller's local Variant records or the exact WordXP type-library metadata. A previously considered 15-parameter standard Word signature is not a safe mapping for this 17-argument overload and is withdrawn here. Do not assign argument names based only on a generic Word documentation signature.

## 7. Correction from the expanded TD32 symbol/caller pass (2026-11-25)

The expanded trace resolved a prior ambiguity: `0x004677B8` is `TETracer.LogException`, and `0x00467788` is `TETracer.LogDebugF`. `TEmwatDocPrintHandler.Execute` calls `LogException` in its exception path. Therefore, the earlier interpretation of `0x004677B8` as a callback dispatcher is withdrawn. The constructor's method-record-shaped storage at `+0x18/+0x1C` and controller notification record still warrant investigation, but they must not be attributed to that logging helper. The new direct-caller scan found no direct CALL xrefs to `TEDPController.SetPrintThread`; this does not rule out VMT/indirect calls.

## 8. Caller-arity discrepancy discovered in the expanded trace (2026-11-25)

- The generated wrapper TWordDocument.PrintOut at 0x004361B0 remains independently proven to accept 17 OleVariant parameters: it receives two through Delphi register arguments (EDX/ECX) and fifteen from stack slots [ebp+8] through [ebp+0x40], then dispatches through slot +0x3F0.
- The BGPrintWithGamPrintOptions callsite, however, emits eighteen local Variant-record addresses in this order: -0x2cc, -0x2dc, -0x2ec, -0x2fc, -0x30c, -0x31c, -0x32c, -0x33c, -0x34c, -0x88, -0x58, -0x35c, -0x36c, -0x37c, -0x38c, -0x78, -0x39c, -0x3ac (frame offsets relative to EBP). It then separately pushes the document interface pointer at 0x004C70B3 before the indirect slot call.
- The first fifteen listed records are initialized immediately before their addresses are pushed using helper 0x00403550. The three pre-existing records are prepared earlier: -0x58 via 0x004034E8 from an application/document property path, -0x88 via Variant initialization and copy helper 0x00403520, and -0x78 via 0x004034E8 with an integer-like value. Their exact VARTYPEs and semantic values still require helper and source-property tracing.
- Do not report the 17-parameter wrapper as the proven signature of this specific caller until the eighteen-address discrepancy is resolved. The next workflow pass traces the Variant helpers and interface-construction helper 0x0042ABA0; the COM call convention and any hidden/result argument must be established from that evidence, not guessed.


## 9. Delphi RTL helper identities for the 18 caller records (2026-11-25)

The next artifact pass resolved the helper thunks through the `rtl230.bpl` IAT. This establishes the record initialization classes, but not the final COM method ABI:

- `0x00403550` → `rtl230.bpl!@System@Variants@EmptyParam$qqrv`. The fifteen records at offsets `-0x2cc, -0x2dc, -0x2ec, -0x2fc, -0x30c, -0x31c, -0x32c, -0x33c, -0x34c, -0x35c, -0x36c, -0x37c, -0x38c, -0x39c, -0x3ac` are initialized as COM optional/missing Variant values (`EmptyParam`), not generic untyped zeroed records.
- `0x004034E8` → `rtl230.bpl!@System@Variants@@OleVarFromInt`. The record at `-0x58` is populated from an integer-like value returned through the application/document property at object offset `+0x408`. The record at `-0x78` is populated with integer 0 or 4, selected by the preceding branches.
- `0x00403520` → `rtl230.bpl!@System@Variants@@OleVarFromUStr`. The record at `-0x88` starts as `EmptyParam`; conditional branches can replace it with a UnicodeString Variant. One branch obtains a string through the document/application object at `+0x3e8`; another obtains a value via a document interface call and converts a temporary Variant to UnicodeString through `0x004034D0` (`VarToUStr`) before assigning it.
- `0x00403480` → `rtl230.bpl!@System@Variants@@VarClr`, used to clear the temporary Variant in the conditional string path.
- `0x004034D0` → `rtl230.bpl!@System@Variants@@VarToUStr`.
- `0x00401478` → `rtl230.bpl!@System@@CheckAutoResult`, confirming this helper is Delphi's automation-result check rather than a print-specific callback.

### What this resolves and what it does not

- The eighteen pushed record pointers have a real structure: fifteen `EmptyParam` placeholders, one integer Variant from a property path, one integer Variant set to 0 or 4, and one optional UnicodeString Variant (or `EmptyParam`).
- The semantic Word PrintOut parameter names/order are still not proven. In particular, do not map the three populated values to generic Word object-model parameter names based only on current values.
- The eighteen-record callsite still cannot be equated with the independently identified 17-parameter `TWordDocument.PrintOut` wrapper at `0x004361B0`. The exact interface slot target/signature, register-vs-stack convention, and any overload/proxy layer remain unresolved. The wrapper/callsite mismatch warning remains active.
- Artifact source: run `45561529517`, artifact `emwat-parallel-word-print` (RTL helper disassembly plus procedure/caller traces).


## 10. Reclassification of helper `0x0042ABA0` (run 38, 2026-11-26)

The run-38 direct-caller scan found 451 callers of `0x0042ABA0`, predominantly `TWordDocument.Get_*` property accessors. Examples include `Get_Application`, `Get_Creator`, `Get_Parent`, `Get_Path`, `Get_Bookmarks`, `Get_Tables`, and many other document properties.

Its 32-byte body:

- receives the `TWordDocument` object in `EAX`, output interface pointer in `EDX`;
- checks object field `+0x78`;
- if the field is null, calls the document object's VMT slot `+0x50`;
- passes the resulting interface reference to helper `0x00401428` with the caller's output pointer.

This is consistent with a shared lazy interface-property getter/reference-assignment helper, **not** a print worker callback dispatcher. The TD32 label `TWordDocument.$bctr` is therefore misleading for the observed use and should not be used to infer constructor or worker semantics. The exact helper contract at `0x00401428` still needs tracing.

**Print ABI impact:** this result does not resolve the 18-Variant caller versus 17-Variant `TWordDocument.PrintOut` wrapper discrepancy. The argument-count/dispatch warning in sections 6–9 remains active. Next targeted step is to trace `0x00401428` and re-audit the COM interface construction/argument transfer at `0x004C70B6`; do not collapse the 18 local Variant records into a 17-argument call without proof.

Evidence: run `45773058079`, Word artifact `15095336625`, files `procedure-0042ABA0.md` and `callers-0042ABA0.md`.


## 11. Run 40 — helper 0x00401428 remains an external RTL target (2026-11-26)

The Word artifact from run `45779391301` traced helper `0x00401428` and its caller set:

- The helper is a thunk into external runtime address `0x002312F2`, which is not mapped to a file-backed section in the analyzed `EmwatMethods.bpl1` image.
- The caller inventory contains 395 direct callers, predominantly Word document property accessors and interface-valued property assignments.
- This caller distribution is consistent with a shared Delphi interface-reference helper, but the exact external RTL export identity is not proven from this artifact.
- Do not reclassify this helper as a print callback or worker dispatcher. The 18-Variant caller versus 17-Variant wrapper discrepancy remains unresolved.

The same run's printer subtrace confirms the local `zvprt1` driver-name enumeration and the VCL `TPrinter` import surface; details are recorded in `GAM-PRINTER-CONFIGURATION-RECOVERY.md`.

Next targeted work: resolve the runtime helper against the exact `rtl230.bpl` export map if available, trace `TCreateTiff.SeparteImages`, and enumerate direct/indirect callers of VCL `TPrinter.BeginDoc/GetCanvas/NewPage/EndDoc` and Winspool `OpenPrinter/GetPrinter/EnumJobsW`. Until then, keep COM argument mapping and print-job ownership open.

Evidence: Run 40 Word artifact `15097418557`, workflow run `45779391301`.


## 2026-11-28 repeated PrintOut ABI re-check

The `BGPrintWithGamPrintOptions` procedure contains four calls through document interface slot `+0x3F0` (`0x004C70B6`, `0x004C78A4`, `0x004C7F50`, `0x004C87FA`). Each argument setup pushes 18 local Variant-record pointers: 15 initialized via `@System@Variants@EmptyParam` plus three prepared records. The generated `TWordDocument.PrintOut` wrappers found in TD32 stop at 17 Variants (15/16/17 overloads); the 18-vs-17 discrepancy is therefore repeated, not a single bad callsite. Do not drop a Variant or infer Word parameter names until the exact WordXP type-library ABI is established. See `docs/WORD-PRINTOUT-18-VARIANT-ABI-RECHECK-2026-11-28.md`.

The same routine obtains a printer handle, repeatedly checks each generated document name with `ExtractFileNameEX` / `EnumJobsW`, waits while the matching `JOB_INFO_1W.pDocument` remains in the queue, and advances when it disappears. This is the code's queue-disappearance heuristic, not independent proof of successful printing.



## Run 31 — TIFF codec and worker completion closure (2026-11-29)

The GDI+ TIFF path is now fully resolved at the static level. TGPImageFormat.GetTiff (0x0048ED8C) returns the TIFF codec cache interface at 0x0062B338; InitializeCodecs (0x0048EDA8) populates the BMP/JPEG/GIF/TIFF/PNG cache from the native codec FormatId GUIDs. The TIFF ImageFormat GUID is B96B3CB1-0728-11D3-9D7B-0000F81EF32E.

Encoder GUID/value map:
- EncoderSaveFlag GUID 292266FC-AC40-47BF-8CFC-A85B89A655DE: 18=MultiFrame, 23=FrameDimensionPage, 20=Flush.
- EncoderCompression GUID E09D739D-CCD4-44EE-8EBA-3FBF8BE4FC58: value 2=LZW.
- FrameDimensionPage GUID 7462DC86-6180-4C7E-8E3F-EE7333A7A483.

The complete SeparateImages dispatch is Save(filename/TIFF codec) → GetFrameCount → SelectActiveFrame → SaveAddImage per additional page → SaveAdd(Flush). This closes the static GDI+ interface/VMT/API and encoder semantics. Runtime TIFF output, Windows/Linux parity, and live Almas acceptance remain open.

The Word print worker's JobFinishes.GAM sentinel is a separate stage: FileExists polling every 10 ms, deadline 30 seconds + 2 seconds per page, then Windows-only taskkill/Spooler recovery. The sentinel producer is not in this BPL. The .tif output suffix is separate; do not conflate it with JobFinishes.GAM. Linux should use a scoped per-job CUPS/IPP completion signal rather than global spooler recovery.

Evidence: workflow run 46227178460; full crosswalk in docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md.
