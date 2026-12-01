# THidePrintingThread file-wait analysis — 2026-11-28

## Primary result

`THidePrintingThread.Execute` (`0x004A0E88–0x004A1A9F`) does not merely sleep for a fixed interval or wait only for the printer queue to empty. Its core completion gate polls file existence.

Evidence: Run-50 artifact `15253702066`, procedure `0x004A0E88`.

## File-existence predicate

At `0x004A1029`, `0x004A11E1`, and `0x004A121B`, the worker calls helper `0x004032C0` with a UnicodeString filename in EAX and `DL=1`. This matches Delphi `System.SysUtils.FileExists(const FileName: string; FollowLink: Boolean = True)` exactly. The official signature documents the second Boolean as `FollowLink`; see [System.SysUtils.FileExists](https://docwiki.embarcadero.com/Libraries/Alexandria/en/System.SysUtils.FileExists).

Observed flow:

1. **Stale-output preflight:** the path assembled at `0x004A0FFF–0x004A101C` is tested with `FileExists(..., True)`. If it already exists, the worker converts the string to a native filename pointer and calls the delete helper at `0x004026B4` before starting the wait. The exact delete API identity remains to be checked.
2. **Timed poll:** a second constructed path is tested at `0x004A11E1`. If absent, the worker sleeps 10 ms (`Sleep(10)` at `0x004A11B7`) and repeats while the computed time threshold has not elapsed.
3. **Completion gate:** a further constructed path is tested at `0x004A121B`. If it exists, control branches to `0x004A1370`, sets the worker's success byte, and proceeds to the successful return path.
4. **Failure/retry path:** if the expected file is still absent, the worker performs additional printer/status/configuration checks, with 3,000 ms and 50 ms delays in the retry path, before returning failure or retrying according to the branch state.

## What this proves — and what it does not

- The worker's Boolean is tied to appearance of one or more generated filesystem artifacts, not merely to queue disappearance.
- The initial preflight removes an existing/stale file before waiting, preventing an old artifact from satisfying the next conversion attempt.
- The 10 ms polling cadence and a computed deadline are explicit in the machine code.
- The exact path strings referenced from `0x004A1784` and the related string/data addresses are not yet decoded. Therefore the file's extension, producer process, and exact hand-off to `TCreateTiff.SeparteImages` are not yet named.
- The fallback launch path is now cross-mapped: `0x00402818` is `GetVersionExW`, the 276-byte structure at `0x004A1236` is `OSVERSIONINFOW`-sized (the decorated helper symbol says `OSVERSIONINFOEXW`, which conflicts with the caller's size), and `0x00404494` is `shell32!ShellExecuteW` (IAT `0x0062F9CC`). The exact launch target/argument strings remain undecoded.

## Next proof gates

1. Recover the literal path fragments at `0x004A1784` and the two subsequent path-construction sites.
2. Resolve `0x004026B4` (stale-output delete helper) and recover the launch/argument string literals referenced by the ShellExecuteW fallback.
3. Identify which exact-hash GAM component creates the awaited file and correlate its close/flush with `LcmEndDocPort` / `Render_SendPage`.
4. Keep file existence, spool queue disappearance, printer sentinel `JobFinishes.GAM`, and Agent heartbeat as four separate signals until a direct producer-consumer chain proves otherwise.

## OS-version-specific launch fallback — cross-artifact resolution

The previously unresolved `0x00404494` call is not a printer-status API. The printer helper artifact maps it to a six-argument thunk that jumps through IAT `0x0062F9CC` to `shell32.dll!ShellExecuteW`. The same artifact maps `0x00402818` to `GetVersionExW`.

At `0x004A1236`, the worker initializes the first DWORD of a 276-byte structure (`0x114`) and passes it to the `GetVersionEx` thunk. The byte size matches `OSVERSIONINFOW` (276 bytes), not the extended `OSVERSIONINFOEXW` layout (284 bytes); the TD32 decorated helper name carries an `OSVERSIONINFOEXW` suffix, so the symbol/type label and actual caller allocation disagree. Treat the runtime buffer as the basic `OSVERSIONINFOW` layout unless raw type metadata proves otherwise. The subsequent comparison at `0x004A1258` reads the `dwMajorVersion` field at structure offset `+0x04` and branches on whether it is greater than 5. The two OS-version branches use different operation-string pointers (`0x004A18B0` versus `0x004A18FC`) for their `ShellExecuteW` calls. Each branch contains up to three staged ShellExecuteW operations. The second stage is reached only if the first return is greater than 32; the third is reached only if the second return is greater than 32. The observed delays between later stages are 3,000 ms and 50 ms. Every returned HINSTANCE is compared with 32, matching the documented ShellExecute success threshold.

This narrows the fallback behavior but does not identify the executable/file/parameters because the strings at `0x004A1864`, `0x004A1894`, `0x004A18B0`, `0x004A18BC`, `0x004A18D8`, `0x004A18E0`, and `0x004A18FC` have not been recovered from raw data. Crucially, successful `ShellExecuteW` return alone does not set the worker's success byte. The success byte is set at `0x004A1370` only after the final `FileExists` check at `0x004A121B` succeeds.

**Correct completion contract:** stale-output deletion → timed file polling → optional OS-version-specific ShellExecuteW fallback → final file-existence predicate → worker success byte. Keep this separate from Word's `EnumJobsW` queue-disappearance loop and the `JobFinishes.GAM` sentinel.


## Caller-side success gate

The direct caller scan contains exactly one direct callsite for THidePrintingThread.Execute: TCreateTiff.SeparteImages at 0x004A02B8. The caller immediately executes test AL,AL and branches to its failure path at 0x004A02C1 when the worker returns false; only a true return reaches the continuation at 0x004A02D7. The false branch routes the message string at 0x004A09C0 through the existing application error/logging helper; its literal is still part of the raw-string extraction target. This confirms that the worker's Boolean result is a hard precondition for the GDI+ TIFF continuation, not a detached background status signal.

The combined print-to-TIFF acceptance chain has two separate gates: the earlier spooler path waits for the print queue job to disappear; THidePrintingThread then waits for the generated output file and returns true only after the final FileExists predicate. Queue disappearance alone is not sufficient to accept the TIFF output.


## Exact SeparteImages diagnostic strings recovered from inline constants

The Run-50 `inline-constants.md` artifact contains the UTF-16LE literals referenced by the caller:

| VA | Exact text | Use established by caller flow |
|---|---|---|
| `0x004A08F4` | `Gam Printer is in "Paused" state! please check.` | Printer-paused error shown before TIFF conversion proceeds |
| `0x004A0960` | `Error on setting gam printer parameters.` | Configuration failure path |
| `0x004A09C0` | `Error occured during Convert Word Document to Tiff.` | Failure when `THidePrintingThread.Execute` returns false |

The misspelling `occured` is present in the original binary string and is quoted exactly. These are diagnostic strings only; they do not identify the hidden output path or the producer process. The Run-50 artifact also contains a Persian printer-paused message at `0x004A07F4`, but the extracted byte window ends before the full string boundary, so its complete text is intentionally not reconstructed here.


## Run 43 — separate WordViewer UI-pumped wait loop

The full skipdata trace of `TWordViwer.LoadDocument` (`0x004B7724–0x004B8A83`) exposes a second wait mechanism, distinct from the hidden printer Worker:

- Loop setup at `0x004B7C07` initializes a counter to zero.
- Each iteration calls `0x00404F04` through the global object at `0x00630138`; this is an application-level message-pump helper (strongly consistent with `TApplication.ProcessMessages`, but the exact imported/VMT identity is not yet proven).
- The loop obtains a value from object `ESI` through `0x004010A8` and compares it with global `0x0062F850` at `0x004B7D57–0x004B7D64`.
- If the values still match and the counter is below `0x64`, it sleeps `5 ms` via `0x004028D0` at `0x004B7D78`, increments the counter, and repeats. The counter reaches `0x65` (101 iterations maximum).
- On state change or timeout it exits the poll, logs through the status string at `0x004B8768`, and continues through the caller's completion/error handling.

This is a bounded, UI-pumped state wait of approximately 500 ms, not a file-existence poll. It is separate from (1) spooler job disappearance and (2) `THidePrintingThread`'s output-file existence gate. The exact meaning of the ESI state and sentinel `0x0062F850` remains unresolved; do not rename it as a print-worker completion flag without mapping the object constructor and VMT slot.


## Run 48 — identify the WordViewer poll comparison target

The Run-67 import map resolves global address `0x0062F850` as the imported class reference `@System@Classes@EFOpenError@`. Therefore the comparison at `0x004B7D57–0x004B7D64` is not against an arbitrary state sentinel: it compares the result of `0x004010A8(ESI)` with the EFOpenError class reference. The loop repeats while they compare equal (and the counter remains below 100), after calling the application message-pump helper and sleeping 5 ms.

This is more consistent with polling an object/operation state related to an open-file error than a generic printer-worker completion flag. The exact contract of `0x004010A8` and the construction/ownership of ESI remain unresolved, so do not label this as a specific exception recovery or file-open completion condition yet.


## Run 49 — identify 0x004010A8 as TObject.ClassType

Cross-correlation with the Run-67 GearImgProc traces resolves helper `0x004010A8` as a class-type/VMT accessor (high confidence):

- In `TGearImgProc.SaveCPinMultiPageFile` at `0x004EF40C`, the code calls `0x004010A8` on the object at `[EBX+0x28]` and compares the returned pointer with ESI, which is the expected class/VMT pointer passed into the routine.
- In the GearImgProc constructor, it calls `0x004010A8` on two object instances and compares their returned class pointers before choosing the image-processing path.
- This matches Delphi `TObject.ClassType` behavior.

Therefore the WordViewer loop at `0x004B7D57` compares `ESI.ClassType` with the imported `EFOpenError` class pointer at `0x0062F850`. It repeats while the object's class is EFOpenError, pumping application messages and sleeping 5 ms, for up to 101 iterations. This is a bounded wait for an object currently in an EFOpenError class state to change; it is not the printer-worker completion signal. The remaining unknown is which object ESI references and which operation changes its class/state.


## Run 1 — exact awaited sentinel and spooler-recovery fallback (2026-11-28)

Evidence: parallel closure workflow [46181285312](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181285312), print-worker artifact `emwat-closure-next-print-worker` (artifact ID `15277302762`), procedure `0x004A0E88–0x004A1A9F`.

The earlier unresolved filename at `0x004A1784` is now decoded as **`JobFinishes.GAM`**. This is not the `.tif` output extension. The worker constructs a path using this filename and passes that path to `FileExists(..., True)` at all three observed sites:

- `0x004A1029`: stale-output preflight; if present, the path is passed to the delete helper at `0x004026B4`.
- `0x004A11E1`: timed poll, with `Sleep(10)` between absent-file checks until the calculated deadline.
- `0x004A121B`: final completion predicate; if present, the worker sets its success byte at `0x004A1370`.

This corrects the earlier uncertainty: the file-existence gate in `THidePrintingThread.Execute` specifically waits for the `JobFinishes.GAM` sentinel. It must not be described as a direct wait for the TIFF file itself. The sentinel's producer, exact directory/path prefix, and atomic-write/flush behavior are still unresolved.

### OS-version-specific recovery commands

After the final sentinel check fails, the worker queries `GetVersionExW` using a 276-byte `OSVERSIONINFOW`-sized structure. It then invokes `ShellExecuteW` in three staged operations, checking each returned HINSTANCE against the success threshold 32:

- For the legacy branch (major version <= 5): `taskkill.exe /f /t /im zvprtsrv.exe`, then `net stop Spooler`, wait 3 seconds, then `net start Spooler`, wait 50 ms.
- For the newer branch (major version > 5): the same staged operations are issued with the `RunAs` verb instead of `Open`.

The calls are visible at `0x004A1261–0x004A12D8` and `0x004A12DF–0x004A134A`; string literals are decoded at `0x004A1864`, `0x004A1894`, `0x004A18B0`, `0x004A18BC`, `0x004A18D8`, `0x004A18E0`, and `0x004A18FC`. ShellExecute success alone does not mark the worker successful: only the final `FileExists(JobFinishes.GAM)` branch sets the success byte.

### Corrected signal relationship

- Word spool-queue disappearance is a separate earlier print-stage gate.
- `JobFinishes.GAM` is the exact file sentinel consumed by `THidePrintingThread.Execute`.
- The `.tif` output extension is separately used by the later TIFF/image pipeline.
- Agent heartbeat remains a separate service-liveness signal.

Do not conflate these four concepts. The direct sentinel consumer is now established; the exact producer and its relationship to the GAM spooler/monitor process still need a caller/driver-side trace. The fallback's explicit termination of `zvprtsrv.exe` and Spooler restart is strong evidence of a recovery path, not proof that either component is the sentinel producer.

**Linux consequence:** implement neither Windows process killing nor global spooler restart as a Linux behavior. First identify the sentinel producer/consumer contract and translate it to a scoped, per-job CUPS/IPP completion signal with bounded cleanup.


## Run 2 — Word automation and timeout diagnostics (2026-11-28)

The corrected worker string extraction from parallel closure run [46181620053](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46181620053), artifact `15277544221`, adds these exact inline strings from `THidePrintingThread.Execute`:

- `PrintWordDoc function called.` (`0x004A15EC`)
- `PrintWordDoc loading doc file : ` (`0x004A1634`)
- `Word.Application` (`0x004A1684`)
- `PrintWordDoc Printing...` (`0x004A1744`)
- `JobFinishes.GAM` (`0x004A1784`)
- `PrintWordDoc waitout for completting print job of MS.Word...` (`0x004A17C0`)
- `TIFF Creation Timed Out. Check Doc Margins ` (`0x004A1938`)
- `PrintWordDoc print job of MS.Word complet.` (`0x004A199C`)
- `PrintWordDoc function succeed.` (`0x004A1A60`)

This strengthens the interpretation that this helper automates the Word printing session and then waits for the GAM completion sentinel before returning to the TIFF conversion path. The literal `Word.Application` is present in this procedure; the exact COM activation, print invocation and sentinel producer remain to be traced. The timeout message specifically points users to document margins, but does not prove which margin setting or page geometry caused a timeout.

The prior Run-1 fallback remains unchanged: it attempts to kill `zvprtsrv.exe` and restart the Windows Spooler, then still requires the final `JobFinishes.GAM` existence predicate to succeed. Linux must not reproduce a global Windows spooler restart; translate only the proven per-job completion semantics.



## Run 31 — exact wait formula and TIFF-vs-sentinel distinction (2026-11-29)

The new worker artifact confirms helper identities: 0x004032C0 → rtl230.bpl FileExists; 0x00403398 → rtl230.bpl Time; 0x004028D0 → kernel32 Sleep; 0x00404494 → shell32 ShellExecuteW; 0x00402818 → GetVersionExW.

The deadline calculation is exact: current Time plus (30 + 2 × page_count) / 86400 days, i.e. 30 seconds plus 2 seconds per page. The worker checks FileExists(JobFinishes.GAM) and sleeps 10 ms between polls. After timeout it tries to terminate zvprtsrv.exe and restart Spooler; this is Windows-only recovery and must not be copied into Linux.

The four literal references to JobFinishes.GAM are all reads in THidePrintingThread.Execute; the producer is not present as a literal writer in this BPL. The .tif extension at 0x004A071C is separately referenced by SeparateImages, so the sentinel is not the TIFF output file. The timeout text “TIFF Creation Timed Out. Check Doc Margins” belongs to the Word print-worker wait path, not the GDI+ SaveAdd/Flush dispatch.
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
