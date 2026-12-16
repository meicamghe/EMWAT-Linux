# EMWAT Windows spooler selection and job matching

Date: 2026-11-24  
Input: static TD32/disassembly traces of `EmwatMethods.bpl1`.  
Scope: EMWAT's own queue-discovery and job-correlation helpers, distinct from the GAM virtual printer's OEM driver and local port monitor.

## 1. Queue discovery — `Zanprinter.GetPrinterName`

Procedure: `0x0047CAF0` (`GdiPlus` module).

- Calls `EnumPrintersA` twice at level 2: first with a zero-size buffer to obtain the required size, then with an allocated buffer.
- Iterates the returned `PRINTER_INFO_2A` records using a `0x54`-byte stride.
- Reads `pDriverName` at record offset `+0x10` and compares it with the embedded string at `0x0047CC64`.
- When a match is found, reads `pPrinterName` at offset `+0x04` and stores it in global `0x0062B310`.

**Interpretation:** the queue is selected by matching its installed driver name, then retaining the corresponding queue name. Run 42's decoded string inventory independently resolves the literal at `0x0047CC64` as `zvprt1`. The comparison is therefore against the installed printer **driver name** `zvprt1`, not a queue-name or product-brand string. The routine then copies the matching `pPrinterName` into the active queue-name global. This is static string/disassembly evidence; it does not establish which queue is selected when multiple local queues share that driver.

Direct callers identified:
- `Zanprinter.InstallZanPrinter`
- `Zanprinter.GetZanInstallDir`
- `Zanprinter.CheckPrinterPaused`
- `Zanprinter.Finalization`
- `Createtiff.SeparteImages`

## 2. Queue paused-state check — `Zanprinter.Finalization`

Procedure: `0x0047D8BC`.

- Calls `GetPrinterName`; if no matching queue is found, follows an error/exception branch.
- Opens the discovered queue with `OpenPrinterA`.
- Calls `GetPrinterA` at level 2, using the standard size-probe then data-fetch pattern.
- Closes the handle with `ClosePrinter`.
- Checks the DWORD at `PRINTER_INFO_2A+0x48` against `1`. This offset is the `Status` member of `PRINTER_INFO_2`; value 1 is `PRINTER_STATUS_PAUSED`.

**Interpretation:** EMWAT explicitly distinguishes a paused queue from a ready queue. This should be represented as a printer-state check, not as a generic "printer exists" result.

## 3. Match a queued job by document name — `Emwatutils.ExtractFileNameEX`

Procedure: `0x004562C4`.

- Receives an existing printer handle and a target document-name string.
- Calls `EnumJobsW` at level 1, requesting up to 1000 jobs.
- Uses the two-call buffer-size pattern: query required bytes, allocate, then retrieve the `JOB_INFO_1W` records.
- Iterates the returned records with a `0x40`-byte stride.
- Reads `pDocument` at offset `+0x10` and compares it with the supplied document-name string.
- Returns a Boolean indicating whether a matching document-name job was found.

This is stronger than a simple queue count: it provides a document-label-to-spool-job matching primitive. The direct-call scan did not find a direct caller in the bounded TD32 procedures, so the higher-level invocation path remains open.

## 4. Printer-job count helper

`Emwatutils.getPrinterNumJobs` at `0x00456258` is called from `TWordViewer.BGPrintWithGamPrintOptions` at `0x004C6099`. It opens a printer using `OpenPrinterW`. The exact helper/API dispatch that supplies the returned count has not yet been resolved; the method name alone is not sufficient evidence for the implementation.

## 5. Static spooler callsite inventory

| API | Observed caller | Current role |
|---|---|---|
| `EnumPrintersA` | `Zanprinter.GetPrinterName` | Discover queue by driver metadata |
| `OpenPrinterA` | `Zanprinter.Finalization` | Open discovered queue |
| `GetPrinterA` | `Zanprinter.Finalization` | Read `PRINTER_INFO_2` status |
| `ClosePrinter` | `Zanprinter.Finalization` | Release queue handle |
| `OpenPrinterW` | `Emwatutils.getPrinterNumJobs` | Open queue before print path |
| `EnumJobsW` | `Emwatutils.ExtractFileNameEX` | Find a job by document name |
| `EnumPrintersW` | `Emwatutils.euIsValidFileName` | Separate utility path; exact relation to print submission not established |

These are static callsites. They do not prove that every helper runs for every print request.

## 6. Linux implementation requirements

- Represent queue discovery, queue identity, queue state and job identity as separate data.
- Support paused-state reporting and avoid treating a paused queue as ready.
- Implement job matching using the document label as a correlation key, but do not assume document labels are globally unique.
- Keep spool-job IDs and the final GAM artifact path separate until a controlled Windows trace establishes their relationship.
- Use CUPS/IPP for native Linux queue/job operations; do not port Windows spooler DLLs or ANSI API assumptions.

## 7. Open questions

1. Decode the exact driver-name literal at `0x0047CC64`.
2. Resolve the full `getPrinterNumJobs` helper/API path and whether it is a count, availability check, or both.
3. Find the higher-level caller of `ExtractFileNameEX` (including VMT/indirect callsites).
4. Correlate the matching `JOB_INFO_1W` document name and job ID with the GAM port monitor/server output file.
5. Determine whether the three timer-triggered `Document.PrintOutOld` calls create separate queue jobs or are coordinated by the BeforePrint handler.


## Run 42 confirmation — driver identity literal (2026-11-26)

The Word/Printer artifact from workflow run `45782764971` decoded VA `0x0047CC64` as the ANSI string `zvprt1`. This closes open question 1 above: queue discovery matches `PRINTER_INFO_2A.pDriverName` against `zvprt1`, then stores the corresponding `pPrinterName`. Queue selection is still first-match enumeration behavior; there is no evidence here of default-queue preference or multi-queue disambiguation.

Evidence: Run 42 Word artifact `15098978072`, `printer-string-constants.md` and `printer-api/full-procedures/procedure-0047CAF0.md`.



## Run 31 — TIFF codec and worker completion closure (2026-11-29)

The GDI+ TIFF path is now fully resolved at the static level. TGPImageFormat.GetTiff (0x0048ED8C) returns the TIFF codec cache interface at 0x0062B338; InitializeCodecs (0x0048EDA8) populates the BMP/JPEG/GIF/TIFF/PNG cache from the native codec FormatId GUIDs. The TIFF ImageFormat GUID is B96B3CB1-0728-11D3-9D7B-0000F81EF32E.

Encoder GUID/value map:
- EncoderSaveFlag GUID 292266FC-AC40-47BF-8CFC-A85B89A655DE: 18=MultiFrame, 23=FrameDimensionPage, 20=Flush.
- EncoderCompression GUID E09D739D-CCD4-44EE-8EBA-3FBF8BE4FC58: value 2=LZW.
- FrameDimensionPage GUID 7462DC86-6180-4C7E-8E3F-EE7333A7A483.

The complete SeparateImages dispatch is Save(filename/TIFF codec) → GetFrameCount → SelectActiveFrame → SaveAddImage per additional page → SaveAdd(Flush). This closes the static GDI+ interface/VMT/API and encoder semantics. Runtime TIFF output, Windows/Linux parity, and live Almas acceptance remain open.

The Word print worker's JobFinishes.GAM sentinel is a separate stage: FileExists polling every 10 ms, deadline 30 seconds + 2 seconds per page, then Windows-only taskkill/Spooler recovery. The sentinel producer is not in this BPL. The .tif output suffix is separate; do not conflate it with JobFinishes.GAM. Linux should use a scoped per-job CUPS/IPP completion signal rather than global spooler recovery.

Evidence: workflow run 46227178460; full crosswalk in docs/GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md.


## 2026-12-05 — direct caller crosswalk from parallel printer lane

The new direct-call scans refine which higher-level procedures reach the spooler helpers:

- `Zanprinter.GetPrinterName` (`0x0047CAF0`) has direct callers in `InstallZanPrinter` (`0x0047CC75`), `GetZanInstallDir` (`0x0047CCCB`), `CheckPrinterPaused` (`0x0047D46E`), `Zanprinter.Finalization` (`0x0047D8D9`), and `TCreateTiff.SeparteImages` (`0x004A0206`). The helper is therefore used both in setup/state checks and in the TIFF creation path.
- `TCreateTiff.SeparteImages` then directly calls `Zanprinter.Finalization` at `0x004A022E`. This ties the existing queue/paused-state check to the TIFF conversion entry path. It still does not prove that the resulting TIFF was emitted by the selected queue or correlate a spool job to the file.
- `Emwatutils.getPrinterNumJobs` (`0x00456258`) has two direct callers: `TWordViwer.BGPrintWithGamPrintOptions` (`0x004C6099`) and a procedure labelled `TrimLF` (`0x004A6173`). The second caller's semantic role is not resolved; do not assume it is a separate print request.
- `Emwatutils.ExtractFileNameEX` (`0x004562C4`) still has no direct immediate CALL xrefs in TD32-bounded procedures, although its body directly invokes `EnumJobsW` twice. Its actual higher-level invocation may be indirect, callback-based, or unused; the direct scan cannot decide among these possibilities.
- The thunk caller crosswalk confirms two calls each to `EnumPrintersA` in `GetPrinterName`, two calls to `GetPrinterA` in `Finalization`, one `OpenPrinterA`, one `ClosePrinter`, one `OpenPrinterW` in `getPrinterNumJobs`, and two `EnumJobsW` calls in `ExtractFileNameEX`.

This is a caller/ownership refinement from workflow run `47526101427`, artifact `15935376006`. It is static evidence only. The Windows job-name matcher remains unconnected to the proven TIFF writer/producer, and no Linux CUPS job correlation or physical printer acceptance is claimed.


### Raw pointer-reference cross-check — run 47526570832

The second printer lane also scanned exact 32-bit VA references across the PE sections for the selected Winspool thunks and helper procedures:

- `ExtractFileNameEX` (`0x004562C4`) has neither a direct immediate CALL xref nor an exact raw 32-bit pointer reference in the scanned image sections. Its internal `EnumJobsW` logic is proven, but an active BPL caller is not. It may be unused in this build or reached from code outside the scanned image; do not make it the Linux job-correlation contract without further evidence.
- `getPrinterNumJobs` (`0x00456258`) has the two direct callers already listed. Its only additional exact pointer-byte match is in the PE `.debug` section at VA `0x0087448E`, not executable code; that match is not a runtime caller.
- The six selected Winspool import thunks and the queue/TIFF helper addresses produced no additional exact raw 32-bit pointer references. Their direct callsites remain the reliable ownership evidence.

A raw-byte match is not inherently a callback registration; absence of a match does not exclude computed pointers, VMT/interface slots encoded through other structures, or external modules. Artifact: `emwat-parallel-printer-queue-tiff` from run `47526570832`, artifact `15935795967`.
