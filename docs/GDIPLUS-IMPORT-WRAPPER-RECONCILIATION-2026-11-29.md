# GDI+ export names, TGPImage interface ownership and TIFF dispatch — 2026-11-29

## Executive correction

The prior `GDIPLUS-IMPORT-WRAPPER-RECONCILIATION-2026-11-29.md` version incorrectly treated TD32 procedure names as reliable at the wrapper addresses. The PE export address table (EAT) gives the correct exported names, and the wrapper bodies agree with the PE-resolved GDI+ imports. The earlier claims of wrapper/API ABI contradictions are withdrawn.

This report uses:
- the PE export directory and EAT;
- raw `.text` adjustor thunks;
- the Delphi `TGPImage` VMT and its interface table;
- the `TCreateTiff.SeparateImages` callsites;
- PE IAT-resolved GDI+ API names.

It remains static analysis, not a live Almas execution trace.

## 1. 0x0064AF00 is the PE Export Address Table

The PE export directory reports:
- `NumberOfFunctions = 10198`, `NumberOfNames = 10198`;
- `AddressOfFunctions RVA = 0x00247028`;
- EAT VA range `[0x00647028, 0x00650F80)`;
- `0x0064AF00` lies inside the EAT at DWORD index 4022.

Therefore the earlier label “candidate GDI+ interface/method table at 0x0064AF00” was wrong. It is an EAT region in `.edata`; references into it must not be used as VMT ownership evidence.

## 2. Correct exported wrapper names and native API destinations

The export table maps these exact addresses to their actual Delphi export names:

| Wrapper VA | PE export name | Native thunk | IAT-resolved API |
|---|---|---|---|
| `0x004908AC` | `TGPImage.RotateFlip` | `0x00481D14` | `GdipImageRotateFlip` |
| `0x004908E4` | `TGPImage.Save(UnicodeString, IGPImageCodecInfo, IGPEncoderParameters)` | `0x00481C64` | `GdipSaveImageToFile` |
| `0x00490950` | `TGPImage.Save(IStream, IGPImageFormat, IGPEncoderParameters)` | `0x00481C6C` | `GdipSaveImageToStream` |
| `0x004909B4` | `TGPImage.Save(IStream, IGPImageCodecInfo, IGPEncoderParameters)` | `0x00481C6C` | `GdipSaveImageToStream` |
| `0x00490A18` | `TGPImage.Save(UnicodeString, IGPImageFormat, IGPEncoderParameters)` | `0x00481C64` | `GdipSaveImageToFile` |
| `0x00490A84` | `TGPImage.SaveAdd(IGPImage, IGPEncoderParameters)` | `0x00481C7C` | `GdipSaveAddImage` |
| `0x00490AE8` | `TGPImage.SaveAdd(IGPEncoderParameters)` | `0x00481C74` | `GdipSaveAdd` |
| `0x00490B28` | `TGPImage.SelectActiveFrame(GUID, UINT)` | `0x00481D0C` | `GdipImageSelectActiveFrame` |

This mapping is internally consistent: the export names, argument/register shapes in each wrapper body, thunk bytes, and imported GDI+ APIs agree. The TD32 symbol labels observed in earlier procedure reports are displaced/misaligned across this wrapper range and must not be used to assign method names by address.

The authoritative import thunk mapping remains:
- `0x00481C5C -> GdipDisposeImage`
- `0x00481C64 -> GdipSaveImageToFile`
- `0x00481C6C -> GdipSaveImageToStream`
- `0x00481C74 -> GdipSaveAdd`
- `0x00481C7C -> GdipSaveAddImage`

## 3. TGPImage class VMT and interface table ownership

The TGPImage class VMT is at `0x00484780`:
- VMT self-pointer field at `0x00484728` contains `0x00484780`;
- class-name field at `0x00484748` points to shortstring `TGPImage` at `0x004847AE`;
- instance size is `0x1C`;
- parent VMT pointer is `0x0047DD2C`;
- the VMT interface-table pointer field at `0x0048472C` contains `0x00484704`.

The interface table at `0x00484704` begins with one entry. Its first entry contains:
- GUID bytes at `0x00484708–0x00484717`;
- interface VTable pointer `0x00484678` at `0x00484718`;
- interface subobject offset `0x14` at `0x0048471C`;
- the following field at `0x00484720` is zero.

This matches `SeparateImages`: each `TGPImage` constructor returns the object pointer in EAX; the caller adds `0x14` and stores that interface-subobject pointer in `[EBP-0x0C]` or `[EBP-0x10]`. The interface pointer's first DWORD is therefore the vtable pointer `0x00484678`. The adjustor thunks in this vtable subtract `0x14` from EAX before jumping to TGPImage methods, matching the interface offset in the VMT entry.

This resolves the object-to-interface-table ownership that was previously open. The tables at `0x00484B70` and `0x00485B08` are other interface-related structures for the same class; they are not the table used by the five `SeparateImages` callsites.

## 4. Resolved SeparateImages slots

The verified interface vtable base is `0x00484678`. The five callsite offsets now resolve as follows:

| SeparateImages callsite | VTable slot | Slot cell | Adjustor thunk | Wrapper | Native operation |
|---|---:|---:|---|---|---|
| `0x004A0470` | `+0x48` | `0x004846C0` | `0x004845C1` | `0x00490A18` | initial `Save(filename, image format, encoder parameters)` → `GdipSaveImageToFile` |
| `0x004A04BA` | `+0x70` | `0x004846E8` | `0x00484611` | `0x0049021C` | `TGPImage.GetFrameCount(GUID)` → `0x00481D04` → `GdipImageGetFrameCount`; result is retained as loop count |
| `0x004A04F9` | `+0x74` | `0x004846EC` | `0x00484619` | `0x00490B28` | `TGPImage.SelectActiveFrame(GUID, UINT)` → `0x00481D0C` → `GdipImageSelectActiveFrame` |
| `0x004A0507` | `+0x5C` | `0x004846D4` | `0x004845E9` | `0x00490A84` | `SaveAdd(image, encoder parameters)` → `GdipSaveAddImage` |
| `0x004A0568` | `+0x58` | `0x004846D0` | `0x004845E1` | `0x00490AE8` | final `SaveAdd(encoder parameters)` → `GdipSaveAdd` |

All five callsites now resolve through the same verified vtable. Each adjustor thunk subtracts `0x14` and jumps to the corresponding TGPImage wrapper. The +0x70 thunk reaches `GetFrameCount` at `0x0049021C`, whose body calls `0x00481D04` → IAT `0x00630788` → `GdipImageGetFrameCount`. The +0x74 thunk reaches `SelectActiveFrame` at `0x00490B28`, whose body calls `0x00481D0C` → IAT `0x00630784` → `GdipImageSelectActiveFrame`.

## 5. TIFF lifecycle control flow

The call ordering in `TCreateTiff.SeparateImages` is now supported by the verified interface table and wrapper/API mapping:

1. Construct the primary `TGPImage` wrapper for the output/first image.
2. Call interface slot `+0x48`: initial Save to the TIFF output path.
3. Call slot `+0x70`: obtain the frame count for the supplied frame-dimension GUID.
4. For each frame, call slot `+0x74` with GUID and frame index, then slot `+0x5C` with the next image and encoder parameters.
5. After the frame loop, set the final encoder parameter value (20 in the current static trace) and call slot `+0x58`: `GdipSaveAdd` finalization/Flush operation.

Thus the complete static sequence is established down to the native GDI+ imports: initial Save → GetFrameCount → SelectActiveFrame → per-frame SaveAddImage → final SaveAdd(Flush).

## 6. Constructor helper identity

The constructor at `0x0048FF60` is exported as `TGPImage.Create`. Its code and PE imports establish:
- the constructor receives a UnicodeString filename/path;
- `0x00401320` resolves to `rtl230.bpl!@System@@UStrToPWChar`;
- `0x00481C3C` resolves to `GdipLoadImageFromFile`;
- `0x00481C4C` resolves to `GdipLoadImageFromFileICM`;
- the constructor flag selects between these two APIs; both SeparateImages construction sites push zero for this flag, so these images use the non-ICM `GdipLoadImageFromFile` path;
- the native image handle is stored at object offset `+0x0C`;
- `0x00401428` resolves to `rtl230.bpl!@System@@IntfCopy`, and `0x00401420` resolves to `rtl230.bpl!@System@@IntfClear`;
- after construction, SeparateImages adds the interface offset `+0x14` and stores that interface pointer using IntfCopy.

The TGPImage interface table entry and the constructor pointer adjustment therefore agree exactly; this is the object/interface ownership proof.

## 7. Implementation and acceptance boundary

No Linux runtime code was changed. Static analysis now gives a concrete TIFF dispatch model, but it does not prove:
- that the Windows worker produces the same bytes on a real Almas request;
- TIFF frame count/order and final file closure under runtime execution;
- Almas acceptance/persistence of the produced TIFF;
- Windows/Linux byte parity;
- real printer/scanner behavior.

The next work is runtime acceptance: generate a controlled multi-frame fixture, compare metadata/frame order and output bytes against the Windows reference, and trace the external producer of JobFinishes.GAM in the GAM printer package before the live Almas round trip.



## 8. Encoder GUIDs, TIFF codec cache, and exact save flags

The parallel encoder artifact resolves the GUID indirections (the values at 0x0062A804/84C/810 are pointers, not inline GUIDs):

| Pointer slot | GUID address | GUID | Meaning |
|---|---:|---|---|
| 0x0062A804 | 0x00628228 | 292266FC-AC40-47BF-8CFC-A85B89A655DE | GDI+ EncoderSaveFlag |
| 0x0062A84C | 0x00628198 | E09D739D-CCD4-44EE-8EBA-3FBF8BE4FC58 | GDI+ EncoderCompression |
| 0x0062A810 | 0x00628168 | 7462DC86-6180-4C7E-8E3F-EE7333A7A483 | FrameDimensionPage |

The TGPImageCodecInfo enumeration compares native codec FormatId values with image-format GUIDs and fills BSS cache slots:

| Image format GUID VA | Format | Cache global |
|---|---|---:|
| 0x006280B8 | BMP | 0x0062B32C |
| 0x006280E8 | JPEG | 0x0062B330 |
| 0x00628108 | GIF | 0x0062B334 |
| 0x00628118 | TIFF | 0x0062B338 |
| 0x006280F8 | PNG | 0x0062B33C |

The PE EAT corrects another TD32 label shift: 0x0048EDA8 is TGPImageFormat.InitializeCodecs; 0x0048ED8C is TGPImageFormat.GetTiff, and it copies the TIFF cache interface at 0x0062B338. Nearby exports are GetCodecId=0x0048ED18, GetGif=0x0048ED28, GetGuid=0x0048ED44, GetJpeg=0x0048ED54, GetPng=0x0048ED70, GetTiff=0x0048ED8C. The previous TD32 labels in this range are shifted and must not be used as the export-name source.

The encoder parameter values in SeparateImages now have exact GUID semantics:
- EncoderCompression = 2 → LZW.
- EncoderSaveFlag = 18 → MultiFrame on the initial Save.
- EncoderSaveFlag = 23 → FrameDimensionPage for each additional page.
- EncoderSaveFlag = 20 → Flush in the final SaveAdd.

This closes the static GDI+ multipage TIFF sequence, including the TIFF codec identity. It does not yet establish byte-for-byte parity or live Almas acceptance.

## 9. Word print worker sentinel is a separate completion stage

THidePrintingThread.Execute (0x004A0E88) uses RTL FileExists (0x004032C0) to poll for JobFinishes.GAM (0x004A1784). The string has four literal references, all in this worker's wait loop; the BPL contains no matching producer reference. The producer is therefore outside this module and is likely in the GAM virtual-printer/monitor process, but that external ownership is not yet proven.

The worker computes a deadline from the page count: Time + (30 + 2 × page_count) / 86400 days, i.e. 30 seconds plus 2 seconds per page. It polls with Sleep(10) (10 ms). If the sentinel remains absent, it checks OS version and invokes ShellExecuteW to run taskkill.exe /f /t /im zvprtsrv.exe, then net stop Spooler and net start Spooler (the newer branch uses the RunAs verb). The timeout message “TIFF Creation Timed Out. Check Doc Margins” is emitted on this worker path.

The .tif extension literal at 0x004A071C is separately referenced by SeparateImages; it is not the JobFinishes.GAM sentinel. The worker's timeout is therefore a printer-job completion wait, not the final GDI+ SaveAdd/Flush call. Do not port Windows process killing or global Spooler restart to Linux; implement a scoped per-job CUPS/IPP completion signal and bounded cleanup after the producer contract is established.

Evidence: five-lane workflow run 46227178460, artifacts emwat-gdiplus-tiff-encoder-guid-codec-map and emwat-worker-output-sentinel-lifecycle.
