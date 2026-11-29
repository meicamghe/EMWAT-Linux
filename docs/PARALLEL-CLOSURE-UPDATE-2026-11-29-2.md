# Parallel reverse-engineering closure — 2026-11-29 (checkpoint 2)

**Branch:** `work/parallel-closure-2026-11-28`  
**Checkpoint parent:** `885580662b0aa9f241a50a4765113c454e66f63d`  
**PR #6:** Draft/open/unmerged; base `feature/recovery-retention-policy`.  
**Scope:** evidence reconciliation and next implementation gates. No runtime behavior changed in this checkpoint.

## 1. GEAR scanner ABI — call-site facts now consolidated

The current checked-in `docs/GEAR-API-CALLS.md` contains the Run 75–77 call-site provenance and the corrected IAT map. The important contract is:

- `IG_scan_pages` is imported through thunk `0x004AFF30`, IAT `0x00630CE4`.
- In `TGearImgProc.SelectScanner` (`0x004EF9CC`), the four pushed arguments, in callee order, are:
  1. HWND obtained through `IIPEditor` at `[TGearImgProc+0x24]`, virtual slot `+0x0C`;
  2. path-like value returned by virtual slot `+0x0C` on the distinct object at `[TGearImgProc+0x28]`, passed through RTL helper `0x004012E0`;
  3. format code returned by selector mapper `0x004EF048`;
  4. zero-extended caller byte from `[EBP+8]`.
- Return value is stored at `[self+0x4C]` and checked through VMT slot `+0x04`.
- `IG_scan_source_select` is thunk `0x004AFF28`, IAT `0x00630CE8`. The two callsites pass HWND-like values, but their higher-level purpose differs: GScan preview obtains a native window handle; the Gear path obtains it through `IIPEditor`.
- The preview path sets JPEG quality to 65 and calls `IG_scan_pages` with distinct scalar arguments; its `Scan` method iterates pages and writes intermediate files.

**Not established:** exact C prototype/calling convention from the deployed GEAR32PD build, path encoding/meaning, selector format-code names, final byte-argument semantics, ADF behavior, duplex support, and end-of-feeder/error mapping. Public newer ImageGear/TWAIN references are not ABI proof for this legacy DLL.

**Linux consequence:** keep the scanner UI/window parent, device identity, source selection, image format, and batch/page lifecycle as separate concepts. The HWND argument must not become a SANE device identifier. Do not map the GEAR format selector to SANE modes until its constants and consumer behavior are proven. Do not claim SANE ADF simplex is equivalent to GEAR, and continue rejecting duplex rather than silently returning simplex pages.

## 2. Scanner XML and method bridge — current implementation boundary

The current branch already contains:
- `python/src/emwat_linux/scan_request.py`: conservative parser for the inner `scan-document` request, preserving lexical strings and unknown extension fields; only the absent `output/@forceSinglePageFiles` default is applied, as the literal string `no`.
- `python/src/emwat_linux/protocol.py`: `serialize_scan_response` for the recovered inner `response-scan` shape.
- Unit tests in `python/tests/test_scan_request.py` and `python/tests/test_protocol.py`.

The static method path is:
1. Outer method dispatch resolves the class name by prefixing `T`; Linux must use an explicit allowlist, not reflection.
2. The runtime `TScanDocument.PerformMethod` target at `0x005EEB48` reads outer dictionary key `document` (the TD32 label at this address is the stale `TFaxDocument.PerformMethod`).
3. Its value is the inner `scan-document` XML.
4. It constructs `TScanCommand`, calls `GetNextPage`, then returns the separate `response-scan` XML object.

**Still blocking scanner-handler registration:** a sanitized real request fixture, a proven imageName producer, complete response errorCode values, and SANE option/format mapping. The runtime connector class `ScanDocument` is established by the service class/VMT crosswalk; the stale TD32 label and the `[Invoke ScanDocument]` diagnostic must not be used as the sole basis for class identity. Keep dispatcher behavior at 501 until the remaining request/result contract is closed; do not guess missing fields.

## 3. GAM print completion — keep all completion signals distinct

The BPL configures `general.ini` with:
- `hidestsdialog=1`
- `sentinel=1`
- `sentinelfile=JobFinishes.GAM`

The BPL consumer waits for `JobFinishes.GAM`, but does not establish its producer. Separately, the hidden print worker deletes and polls an output file and only reports success after the final file-existence check. The Word spooler path also waits on queue/job state. These are distinct gates:

1. Word/Winspool job disappearance;
2. `JobFinishes.GAM` sentinel;
3. hidden worker's expected output-file existence;
4. final TIFF conversion success.

No evidence currently proves that these four signals share one producer or one job identifier. The Linux implementation should use a job-scoped CUPS/IPP lifecycle and explicit output-file validation; it must not copy Windows global Spooler restarts or process killing. Do not implement a synthetic sentinel producer.

## 4. Word close/save — resolved control flow, unresolved mode literals

The BeforeClose and BeforeSave callback assignments and control flow are documented in `docs/WORD-AUTOMATION-CLOSE-SAVE-EVENT-CROSSWALK-2026-11-28.md`. The mode byte at `TWordViwer+0x5F` is written by `OnTmrAutoSave` from status and view-mode comparisons. The two embedded constants at `0x004BAB28` and `0x004BAB40` remain undecoded in the current checked-in evidence.

Do not infer their values from symbol names. The next useful static step is to extract those two literal buffers from the checked-in BPL itself or from a narrowly scoped raw-data dump. Existing LibreOffice Save/Discard/Cancel tests remain local LO acceptance only, not Word/Almas parity.

## 5. TIFF/GDI+ — static sequence closed; runtime parity open

The GDI+ VMT/import and encoder sequence is documented as:
`MultiFrame Save → frame count → select page → SaveAddImage for additional pages → Flush`, with LZW compression and page frame dimension. This closes the static API sequence, not output byte parity. Keep TIFF parity tests and a real Almas print acceptance gate open.

## 6. Actions taken and verification

- Re-read the branch tree and verified that `analysis-input/EmwatMethods.bpl1` (11,106,148 bytes), extracted BPL strings, scanner source/tests, and focused evidence reports are checked into this branch. This removes the assumption that every analysis step depends on downloading an Actions artifact.
- Re-read the scanner parser, response serializer and their unit tests. They exist already; this checkpoint does not claim to have executed them.
- Verified PR #6 is still Draft/open/unmerged and its head matches the checkpoint parent before this documentation update.
- No Actions workflow was triggered. No runtime code or device behavior was changed or validated here.

## Next bounded work

1. Decode the GEAR selector mapper `0x004EF048` and correlate each returned value with the branch/consumer that chooses TIFF/JPEG/BMP output.
2. Identify the object at `[TGearImgProc+0x28]` and trace its path producer and lifetime.
3. Resolve the two Word mode strings from the checked-in binary using a targeted local/remote extraction path; avoid another broad Actions artifact loop.
4. Trace GAM producer outside `EmwatMethods.bpl1` using an exact-hash driver/monitor package inventory. Until the package is available, retain the producer as unresolved.
5. Add scanner dispatcher integration only after the real outer class fixture and imageName/errorCode contracts are proven.
6. Add TIFF parity and real Almas/physical-device acceptance only when test inputs and hardware are available.

