# EMWAT image pipeline cross-route reconciliation — 2026-12-31

## Purpose

This document is the cross-route index for image processing in the native Linux port. It consolidates the current static reverse-engineering evidence and the remaining runtime/fixture gaps. It does not replace the detailed procedure traces linked below.

## Executive distinction

There are at least two independent document-image families:

1. Signature caption images (signData): segmented external payloads, native caption selection and rasterization, ImageEnIO JPEG output, then Word InlineShape insertion.
2. Letter images (letterImages): separate image collection and processing path, including per-item file creation and a Word-to-TIFF conversion branch.

A third category must be treated as a document fixture class, not as a new ingress: image-only letters, where the visible letter body may consist entirely of one or more images. They must not be rejected as empty merely because ordinary body text is absent.

## Evidence map

| Boundary | Current conclusion | Main reference |
|---|---|---|
| Request ingress | wordConfig, wordBody, letterImages, signData are separate inputs to LoadDocument | WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md |
| SignData decode/staging | Native decode branches and decoded-length gate are distinct; Linux stages accepted raw segments | SIGNDATA-DECODED-SEGMENT-PATH-CONTRACT-2026-12-16.md; PR #81 |
| Caption record | TCaptionItem is 0x20 bytes; RTL=1, LTR=2; final member is UnicodeString Text | WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md |
| Caption rasterizer | ProcessWords uses VCL Bitmap/Canvas metrics and ImageEnIO JPEG output | WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md |
| Path-list join | Same local filename list is passed to ProcessWords and GetXmlFieldInfo | GETXMLFIELDINFO-REUSED-LOCAL-AND-SIGNDATA-PATH-JOIN-RECONCILIATION-2026-12-30.md |
| Word picture insertion | GetXmlFieldInfo consumes the path list and calls Range.Get_InlineShapes / InlineShapes.AddPicture | same as above; WORD-NATIVE-SIGNDATA-TO-INLINESHAPES-ADDPICTURE-2026-12-27.md |
| Writer association | Exact Word InlineShape occurrence → Writer graphic anchor mapping remains unproven | SIGNATURE-IMAGE-LINUX-GAP-AND-NEXT-STEPS-2026-12-29.md |
| LetterImages TIFF | Separate SeparteImages/THidePrintingThread Word-to-TIFF path | LETTERIMAGES-TIFF-AND-INDIVIDUAL-IMAGE-PIPELINE-TRACE-2026-12-30.md |
| Per-item letter image | CreateImageFile writes a string buffer to a .jpg-suffixed file; true payload format is unresolved | same as above |
| ImageGear LZW | IGLZW32S has GIF and TIFF-LZW exports; runtime use for the failing SignData fixture is unproven | IMAGEGEAR-LZW-GIF-REVERSE-ENGINEERING.md |

## SignData route

    signData binding
      → native configured decoding / split / decoded-length gate
      → accepted raw payload temp files
      → GetCaptionItemFont / signText selection
      → ProcessWords
           → TImageEnIO + TBitmap
           → Canvas font, TextWidth/TextHeight, wrapping and placement
           → SetDpi
           → SaveToFileJpeg
      → same local TStringList of output paths
      → GetXmlFieldInfo
           → Word Range
           → Range.Get_InlineShapes
           → InlineShapes.AddPicture
      → Writer graphic occurrence/anchor association (still gated)

The filename-list object identity is closed. The semantic crosswalk is not: source segment ordinal, accepted segment ordinal, signText item index, nested caption-child index, compact caption index, Word InlineShape occurrence, and Writer anchor offset are different selector domains. No signer identity may be inferred from matching indices or traversal order.

## LetterImages route

    letterImages binding
      → separate collection processing (SeparteImages)
      → per-item CreateImageFile / PrintWordDoc string-buffer writer
      → .jpg-suffixed intermediate (actual byte format unresolved)

    Separate conversion branch:
      Word document → THidePrintingThread.Execute → TIFF output

The static trace does not establish TIFF page count, item presentation order, the final display consumer, or arrow/page-navigation semantics. A loop in the producer is not proof of UI order.

## IGLZW32S boundary

The PE32 extension exports GIF detect/header/page-count/read/thumbnail-read/write operations and a TIFF LZW procedure. Its capabilities are known from static DLL analysis. The presence of load/unload and invalid-format diagnostic strings in the application does not prove that the DLL receives the SignData JPEG or that it causes the Linux signature failure. The invalid-format message's buffer provenance and exact callsite remain to be traced.

## Required fixture matrix

| Fixture | Must establish |
|---|---|
| One signature, caption | decode → raster dimensions/DPI → correct Word/Writer target |
| One signature, no caption | raw image path and no-caption behavior |
| Two signers | independent payload/caption/target association |
| Multiple SignData segments | source vs accepted ordinals and rejection behavior |
| RTL/LTR/mixed script | native font selection, shaping, wrapping, baseline and alignment |
| Text + one letter image | body and independent image both preserved |
| Text + multiple letter images | every item preserved and order observed at consumer |
| Image-only letter | opens/renders despite absent ordinary body text |
| Multi-page TIFF candidate | actual page count, order, and page selection |
| Multiple documents in one session | no cross-document path, image, or anchor leakage |

## Instrumentation and privacy

Record only structural metadata: opaque document token, ingress family, item/segment counts, accepted/rejected counts, detected format, dimensions, DPI, Word InlineShape count, Writer graphic count, anchor type/offset, page count, and outcome. Do not collect document body text, image bytes, passwords, credentials, or service endpoints in routine diagnostics. Do not place private service addresses in this document.

## Status and guardrails

- Static route separation: established.
- SignData filename-list producer/consumer join: established.
- Native SignData rasterizer parity on Linux: not established.
- Exact segment/signer/Word occurrence/Writer anchor join: not established.
- LetterImages per-item output format and final consumer: not established.
- TIFF multipage/page navigation: not established.
- Image-only and multiple-image letter behavior: required fixture coverage, not yet validated.
- IGLZW32S runtime participation in the failing SignData case: not established.

Keep Writer mutation fail-closed until the same-document mapping and raster output are validated. No production package, installer, merge, or release is part of this documentation update.


## 2026-12-31 capture audit: image-only and multi-image fixtures

The available Windows Word session report for session `20261219-090959-412` is a metadata-only capture of one document identity. It reports `InlineShapeCount=0` and `ShapeCount=0` in the captured snapshot, and explicitly excludes document body and image bytes. It therefore does not validate an image-only letter, a multi-image letter, or even the image content of that captured document.

The separate WordConfig inventory contains many configured image fields (sender, QR/barcode, and signer slots), but the same diagnostic inventory includes empty/missing payload states for the inspected request. Configured image-field definitions are not evidence that those fields carried images in the live document.

Required capture upgrade:
- enumerate each Word document identity independently during the same Almas-open session;
- record per-document InlineShapes, floating Shapes, section/header/footer graphics, and page count;
- capture image format, byte length, dimensions, and cryptographic digest without retaining image bytes or document text;
- distinguish one full-page image, multiple full-page images, mixed text+images, and signature-only images;
- correlate each document snapshot with the request's separate `letterImages` and `signData` presence/length metadata;
- record the before/after state around Word refresh/print events so that a zero-count initial snapshot is not mistaken for the final rendered state.

Until this capture exists, image-only and multi-image coverage remains a required test plan, not a passed validation.


## 2026-12-31 rasterizer trace refresh: GEAR preflight vs caption raster

A review of the full rasterizer addendum found later evidence that must be kept separate from the unresolved IGLZW32S question:

### Confirmed source-image resolution preflight

- `GetCaptionItemFont` calls `TWordViwer.EmbedTextToImage` at `0x004C2186`, passing the resolved image path.
- `EmbedTextToImage` (`0x004C436C–0x004C4653`) calls `GEAR32PD.DLL!IG_load_file`, `IG_image_resolution_get`, `IG_image_resolution_set`, and `IG_image_delete`.
- The GEAR getter returns X/Y rational resolution components and a unit selector. The code normalizes all four rational components, writes unit selector 3, and deletes the loaded handle.
- This is a source-image resolution metadata preflight. It does not draw caption text, encode the final JPEG, or identify the final Word/Writer target. It is not evidence that IGLZW32S participates in SignData decoding.

### Confirmed caption drawing primitive

- `ProcessWords` creates a VCL `TBitmap`, attaches it to `TImageEnIO`, selects fonts through `TCanvas.SetFont`, and measures text through `TCustomCanvas.TextWidth/TextHeight`.
- The Canvas VMT `+0x90` implementation is now traced through `UStrToPWChar` to `gdi32!ExtTextOutW`. This is the confirmed native Unicode text-drawing primitive.
- The line-height accumulator is `System.Math.Max(existingLineHeight, measuredTextHeight)`, not a sum of fragment heights.
- The bitmap state/dimension call at candidate VMT `+0x6C` reaches VCL230 `0x50978410`, but the exact procedure/caller frame and semantic meaning of the two integer arguments remain unresolved. Do not label it a proven width/height setter.
- The dynamic ImageEnIO method selector `SI=0xFFEC` remains unresolved. The import evidence for `TImageEnMIO.LoadFromFileAuto` at `0x004B014C` is a separate method and must not be substituted for this dispatch.

### Consequence for Linux parity

A Linux implementation must reproduce source-image resolution as a four-component rational tuple, separately from caption rasterization. The drawing contract includes font selection, measured widths/heights, line geometry, bitmap state handling, Unicode GDI drawing semantics, and final ImageEnIO JPEG encoding. The available LibreOffice Draw test is a feasibility fixture only (synthetic image, fixed 760×260 page, 96 DPI, fallback DejaVu Sans); it is not pixel parity or an Almas fixture.

### Corrected claim boundary

The PR summary phrase “the generated path is loaded by ImageGear” must not be read as proof that the temporary SignData file is decoded by IGLZW32S. The directly recovered GEAR calls belong to `EmbedTextToImage` resolution normalization. The ImageEnIO dynamic load dispatch and the exact file-loader semantics remain a separate trace target. IGLZW32S runtime participation in the failing SignData case remains unproven.

## Updated remaining blockers

1. Resolve `SI=0xFFEC` using the concrete `PKIECtrl23.bpl` dynamic-method metadata or equivalent runtime evidence.
2. Reconcile `ResizeBitmapCanvas` entry `0x004C4D58` with the adjacent `ClearClipboard` procedure at `0x004C4D64`, then recover the bitmap `+0x6C` caller arguments.
3. Capture a real Windows SignData fixture with source bytes, source dimensions/DPI, caption metadata, generated JPEG dimensions/DPI, and image digests (without storing document body or image bytes).
4. Compare Linux output pixel-for-pixel and by dimensions/DPI against that fixture.
5. Close the exact per-occurrence Word InlineShape to Writer graphic-anchor join before enabling mutation.

No production code, package, installer, merge, or release is part of this documentation update.


## 2026-12-31 exact TD32 procedure-boundary correction: ResizeBitmapCanvas

The exact TD32 procedure artifact (ImageEnIO/VCL run `52689698478`, artifact `18215044566`, source head `725ba521812a7f368e3f17532e9d79c520eaabb4`) closes the earlier address ambiguity:

- `ResizeBitmapCanvas` is the complete procedure `0x004C49EC–0x004C4D63` (888 bytes).
- `0x004C4D58` is not a function entry. It lies in the trailing non-code/data bytes after the executable return at `0x004C4CDD`. The raw VMT-pointer scan attribution at `0x004C4D58` is withdrawn.
- `TWordViwer.ClearClipboard` is a separate procedure `0x004C4D64–0x004C4DB9`; `ProcessWords` calls it at `0x004C533D`.
- Therefore `ProcessWords → 0x004C533D` is not a call to `ResizeBitmapCanvas`. The bitmap VMT slot `+0x6C` inside `ClearClipboard` is a separate operation and cannot be used to infer the resize helper's callframe or argument semantics.
- The VCL230 stream-backed candidate chain through bitmap slot `+0x5C`, `0x50976F28`, and `TStream.SetPosition/GetPosition` remains independently observed, but it is not yet joined to the `ClearClipboard` slot `+0x6C` dispatch.

This supersedes earlier provisional descriptions in older trace notes that called `0x004C4D64` ResizeBitmapCanvas or treated `0x004C4D58` as a separate method entry. The authoritative detailed correction is in `VCL230-BITMAP-RESIZE-INTERNAL-CALLCHAIN-2026-12-30.md` and `VCL230-TBITMAP-SLOT6C-RESIZE-CALLFRAME-TRACE-2026-12-30.md`.

## Exact-head validation boundary

The procedure-boundary trace run `52689698478` completed successfully and uploaded artifact `18215044566`; its job steps include the exact procedure trace, VCL/RTL package crosswalk, and artifact upload. It ran against source head `725ba521812a7f368e3f17532e9d79c520eaabb4`, not the current documentation-only PR head `4b73434f421cedc2427658441abdbecb0fc1bdb1`. No CI result is claimed for the latter from that run.

PR #81 is currently open, Draft, unmerged, and mergeable according to the latest PR metadata query. The two latest documentation commits have no workflow runs returned. Package-producing workflows remain intentionally skipped. No package, installer, or Release was created.


## 2026-12-31 Linux fixture and fail-closed policy audit

A direct read of the current branch tests and implementation separates existing synthetic coverage from missing real-letter coverage:

- `test_payload_capture_report.py::test_two_distinct_letters_compare_structure_without_emitting_payload_values` builds two synthetic requests: one with exactly one fake JPEG-signature payload and one without a SignData payload. It validates privacy-safe metadata reporting and per-letter comparison. It is not a real Windows multi-document capture and does not cover multiple images in one letter.
- `test_image_mapping.py` contains explicit ambiguity tests for multiple graphics inside a signer text frame and multiple graphics inside one twin-field range. Those tests correctly require ambiguity rather than selecting by enumeration order.
- `word_assets.py::build_staged_writer_graphic_updates` explicitly rejects more than one staged SignData segment for a config field with `signature_multi_segment_writer_crosswalk_unproven`. It also requires a distinct `rasterized_path`; raw decoded SignData bytes are not accepted as the final Writer graphic.
- The code comments state that native Word consumes a TStringList in descending order and inserts an InlineShape plus a separator per item, but Writer occurrence order is not proven to match accepted path ordinals. The production adapter deliberately does not call this update builder until the crosswalk is established.

Coverage classification:
1. Synthetic one-segment SignData privacy/reporting: covered.
2. Two distinct synthetic letters with different payload presence: covered.
3. Multiple candidate Writer graphics / ambiguous anchor ranges: covered as fail-closed mapping tests.
4. Multiple SignData segments within one field: intentionally rejected; positive multi-segment association is not implemented.
5. Entirely image-based letter, multiple independent letterImages, and actual Windows Word document with multiple embedded images: no qualifying real fixture has been identified in the reviewed test set.
6. Real Windows-to-Linux pixel comparison and save/reopen persistence of the resulting signature: not established.

This distinction prevents the synthetic two-letter test from being misreported as image-only or multi-image acceptance. Keep all multi-segment and multi-graphic cases fail-closed until a same-document capture proves each occurrence's identity and target.


## 2026-12-31 artifact-level refinement: Bitmap slot +0x6C call contract

The downloaded exact trace artifact for ImageEnIO/VCL run `52689698478` (artifact `18215044566`, source head `725ba521812a7f368e3f17532e9d79c520eaabb4`) permits a narrower statement about the call previously left wholly unresolved:

- `ProcessWords` obtains two values from the attached VCL bitmap through virtual slots `+0x30` and `+0x24`, retaining them at locals `[EBP-0x30]` and `[EBP-0x2C]`. The trace's VCL TBitmap candidate maps those slots to getters that read internal state fields `[bitmap+0x28]+0x1C` and absolute `[bitmap+0x28]+0x20`, respectively.
- Before the call to `ClearClipboard` at `0x004C533D`, ProcessWords computes a third local `[EBP-0x24]` from `[EBP-0x2C]` and accumulated caption TextHeight values. It then passes `EAX=bitmap`, `EDX=[EBP-0x24]`, `ECX=[EBP-0x30]`, and stack argument `0x00FFFFFF`.
- Inside `ClearClipboard`, the stack argument is passed to the bitmap canvas brush-color setter; the two register arguments are forwarded to bitmap VMT slot `+0x6C` at `0x004C4D9E`.
- The raw target `VCL230!0x50978410` receives `EAX=bitmap`, `EDX` and `ECX` as two integer-like values. It compares them against the bitmap state fields at offsets `+0x1C` and `+0x20`; when they differ, it copies/updates the 0x54-byte state descriptor and calls the internal bitmap-state routine `0x50976320`.
- This makes a two-axis bitmap dimension/state update the strongest interpretation of slot `+0x6C`; the ProcessWords call also shows one input is computed using caption text-height accumulation. However, the exact source-level method name, axis ordering, and whether the helper performs a resize versus a related canvas/state reconfiguration remain unproven. Do not rename it `SetSize` or claim width/height ordering yet.

This evidence is distinct from the earlier false attribution of `0x004C4D58` to a method entry. `ResizeBitmapCanvas` remains the TD32 procedure `0x004C49EC–0x004C4D63`; `ClearClipboard` remains `0x004C4D64–0x004C4DB9`.

## 2026-12-31 ImageEnIO selector evidence availability audit

The same artifact contains a candidate `TImageEnIO` VMT-like record in the EmwatMethods image, but explicitly marks it unverified and does not include a verified dynamic-method table. Its TD32 ImageEnIO symbol artifact is empty (zero bytes). The reviewed Library contains the extracted `EmwatMethods-Strings.txt` symbol/string inventory, not the external `PKIECtrl23.bpl` binary itself. Consequently, the `SI=0xFFEC` / signed selector `-20` call at `0x004C4EFE` remains unresolved; do not map it to `LoadFromFileAuto` or another method by name resemblance. The next decisive input is the matching PKIECtrl23 package image (or a runtime trace that resolves its dynamic-method table for the exact TImageEnIO class instance).

## 2026-12-31 diagnostic literal transcription correction

The reviewed Library string extraction contains the literal `Image files have have invalid format, Length of buffer is : %d` (duplicated `have`). Earlier documentation quoted the normalized phrase without the duplicate. This is a transcription correction only: it does not identify the logging callsite, the owner of the message, or the buffer whose length is formatted. The IGLZW32S boundary note should continue to treat the diagnostic's origin and length argument as unresolved.


### Follow-through of the VCL bitmap state rebuild helper

A reread of the same artifact's `0x50976320` and `0x5097734C` bodies sharpens the meaning of the slot `+0x6C` target without assigning an unsupported method name:

- `0x50976320` forwards the staged bitmap descriptor into `0x50975888`, which examines the bitmap record and branches on pixel-format/bit-depth metadata (including 1-, 8-, 16-, and 32-bit cases in the bounded body).
- It then calls `0x5097734C` with the rebuilt descriptor, flags, and pixel-format-related state.
- `0x5097734C` allocates a replacement state object, copies the 0x54-byte descriptor, sets its width/height-like fields and a flag, obtains a buffer/state handle, and installs the new object at `[bitmap+0x28]`, replacing the previous bitmap state.

Therefore slot `+0x6C` is not merely a metadata comparison: it reaches a bitmap backing-state rebuild/replacement path. This strongly supports a dimension/canvas reconfiguration interpretation, while the exact method identifier, axis order, pixel-buffer ownership details, and whether the operation is equivalent to a public VCL `SetSize` API remain unproven. No Linux implementation change is justified from this alone.


## 2026-12-31 analysis-workflow entry-point correction

The ImageEnIO helper workflow previously launched TD32 tracing at `0x004C4D58` and named the output as though this were a procedure entry. The exact TD32 boundary already established above shows that address is interior/trailing data, while `ResizeBitmapCanvas` begins at `0x004C49EC` and `ClearClipboard` begins at `0x004C4D64`.

The analysis-only workflow `.github/workflows/emwat-signature-imagegear-helper-trace.yml` was corrected in commit `e3f653b0576599ad9edef22e8927eb018145c35e`:
- removed `0x004C4D58` from the concurrent procedure-target list;
- explicitly traces TD32 procedure entry `0x004C49EC` for `ResizeBitmapCanvas`;
- retains `0x004C4D64` for `ClearClipboard`;
- documents why `0x004C4D58` is not a procedure entry.

The workflow file was fetched again and the corrected target list and TD32 commands were verified. No new run had been returned for this workflow at the time of this check, so no CI success is claimed for commit `e3f653b`. This change affects analysis automation only; it does not modify Linux runtime behavior.


## 2026-12-31 PR-head ImageEnIO package crosswalk rerun

The corrected helper-crosswalk workflow completed successfully on PR head `7872b78df4d34ee82a999a43c33b466d125c6159` (run `52907863369`, artifact `18306946042`). The archived installer yielded the original `PKIECtrl23.bpl` (4,952,064 bytes), `vcl230.bpl` (3,991,936 bytes), and `rtl230.bpl` (9,396,608 bytes).

The static IAT-reference scan found one reference each in `EmwatMethods.bpl1` for:
- `TImageEnIO` constructor;
- `TImageEnIO.SetAttachedBitmap`;
- `TImageEnIO.SaveToFileJpeg`;
- `TIOParamsVals.SetDpi`;
- `TImageEnMIO.GetParams` and `TImageEnMIO.SaveToFile`.

This strengthens the package-import crosswalk for the known Bitmap → ImageEnIO → JPEG branch. It does **not** identify which dynamic method is invoked by the `SI=-20` dispatch at `0x004C4EFE`. The package's TD32 debug signature was not found, its ImageEnIO symbol report remains empty, and the candidate `TImageEnIO` VMT recovered by class-name scanning is explicitly unverified. Do not map `-20` to a method name or treat the candidate's apparent post-slot bytes as a validated dynamic-method table.

The corrected workflow itself completed successfully and uploaded the artifact; this validates the analysis job and the static crosswalk outputs, not the unresolved dynamic dispatch, signature payload decoding, or Writer insertion. No production code was changed.

## Exact PR-head trace rerun status — 2026-12-31 (`fe441325c0a7333aeab86600c6993d89f532ac36`)

The following analysis workflows completed successfully on the current PR head and uploaded fresh artifacts:

- ImageEnIO/VCL helper crosswalk: run `52909201524`, artifact `18306693358` (631,370 bytes).
- Native XML field and Word inline-shape trace: run `52909201197`, artifact `18307718692` (1,550,249 bytes), plus XML VMT heads artifact `18307621454`.
- StrToAlign and Word Range-bound trace: run `52909201263`, artifact `18307461527` (806,974 bytes).
- Word field print-refresh trace: run `52909201240`, artifact `18307861098` (136,551 bytes).
- FieldId DOM crosswalk: run `52909201199`, artifact `18305729901` (120,863 bytes).
- WordXP COM helper: run `52909201193`, artifact `18307148895` (327,022 bytes).
- WordXP document dispatch: run `52909201196`, artifact `18307276443` (58,594 bytes).
- TWordViewer VMT slot trace: run `52909201486`, artifact `18307865161` (16,253 bytes).

All listed jobs completed successfully and uploaded their artifacts. At this review point, the artifact payloads have not been independently re-read for new semantic conclusions; therefore this entry records workflow completion and artifact identity only. It does not resolve the `SI=-20` dynamic dispatch, the bitmap/canvas VMT slots, the TStringList-to-AddPicture filename identity, or the final Writer anchor mapping. Keep all prior unresolved labels and fail-closed constraints intact until each artifact is examined.

## Fresh validation after docs head `02e94387f12fde15c6880a6c91ca2d18930889de` — 2026-12-31

Fresh PR checks on this head confirm **147** focused signature/image contract tests pass (run `52914132298`), the bridge suite reports **576 passed / 20 skipped** plus **18 diagnostics tests passed** (run `52914132339`), and the dedicated UNO job reports **56 passed** with its integration dependencies installed (run `52914132399`). The 20 bridge skips include Writer/LibreOffice integration tests and are not evidence of image insertion success; use the dedicated UNO result for the tests actually executed there.

The WordXP document-dispatch trace (run `52914132356`) and TWordViewer VMT inspection (run `52914132292`) also completed successfully. At this checkpoint the remaining native traces were still in progress; do not attribute results or artifact conclusions to them until their run status and outputs are checked. This is a validation update only and does not change the unresolved SignData/ImageEnIO dispatch or Writer anchor mapping.

## PR-head `1af45c3d30347c2c69bcd603d24989622b222ee3` fresh CI checkpoint — 2026-12-31

Fresh checks on this exact head report 147 focused signature/image tests passed (run `52914313963`); bridge 576 passed / 20 skipped plus 18 diagnostics passed (run `52914313920`); and 56 dedicated UNO integration tests passed (run `52914313923`). The 20 bridge skips include optional GTK and LibreOffice integration tests; they are not counted as successful execution.

Analysis workflow completions and artifact identities:
- WordXP document dispatch: run `52914313941`, artifact `18309032040`, 58,594 bytes.
- TWordViewer VMT inspection: run `52914314020`, artifact `18307649318`, 16,253 bytes.
- FieldId DOM crosswalk: run `52914313965`, artifact `18308886566`, 120,863 bytes.
- Explicit FieldId contract: run `52914313990`, artifact `18308129936`, 242,376 bytes.

These are workflow/artifact completion records, not semantic artifact reviews. ImageEnIO helper, StrToAlign/Range, Word field-refresh, WordXP COM, and XML field traces remained in progress at this checkpoint. No conclusion is added about the unresolved `SI=-20` dynamic dispatch, SignData decoding, or Writer graphic association.


## Exact PR-head validation refresh — `530ed842a2e123aff59200a2faae9b5f36f8db8a` (2026-12-31)

The current PR #81 head was re-queried directly. The following exact-head checks completed:

- Signature image and Writer mapping contract: **147 passed** (run `52914591944`).
- Python bridge transport: **576 passed, 20 skipped** (run `52914591903`); the separate local-diagnostics suite reports **18 passed**. The 20 skips include GTK runtime and LibreOffice integration tests because those dependencies are not installed in this job; they are not successful integration executions.
- FieldId DOM crosswalk: completed successfully (run `52914591924`, artifact `18309680647`, 120,863 bytes).
- WordXP document dispatch: completed successfully (run `52914592038`, artifact `18309390789`, 58,594 bytes).
- WordXP COM helper trace: completed successfully (run `52914591917`); artifact details were not yet collected at this checkpoint.

Still running at the checkpoint: dedicated LibreOffice UNO integration (`52914591912`), explicit FieldId contract (`52914591916`), StrToAlign/Word Range (`52914591918`), ImageEnIO/VCL crosswalk (`52914591937`), and XML field trace (`52914591951`). Their outcomes must be refreshed before claiming completion.

The Debian package and Ubuntu 26.04 offline-installer workflows are both **skipped** on this head (`52914591982`, `52914591913`). No package, installer, merge, or Release was produced. This checkpoint records CI status only; no binary artifact semantics are inferred and all native SignData segment/Word/Writer anchor and image-only/multi-image gaps remain open.


### Completion update for the same source head — 2026-12-31

After the initial checkpoint above, these runs completed successfully:

- Dedicated LibreOffice UNO integration: **56 passed** (run `52914591912`). The log explicitly reports `Ran 56 tests` and `OK`; this is the real UNO-enabled job, separate from the 20 optional skips in the bridge suite.
- Explicit FieldId contract trace: run `52914591916`, artifact `18308642786` (242,376 bytes).
- WordXP COM helper trace: run `52914591917`, artifact `18308218430` (327,022 bytes).

At the latest poll, ImageEnIO/VCL (`52914591937`), StrToAlign/Range (`52914591918`), and XML field (`52914591951`) traces were still running. Their payloads have not been reviewed here, so no new native semantic conclusion is added. The exact-head code/test results remain tied to `530ed842`; the later documentation commits are not claimed as tested until their own CI is returned.


### Native image and text-range trace completion — 2026-12-31

The two previously running analysis jobs completed successfully on source/test head `530ed842a2e123aff59200a2faae9b5f36f8db8a` and uploaded:

- ImageEnIO/VCL helper crosswalk: run `52914591937`, artifact `18308249539`, 631,370 bytes; SHA-256 `2f7f0f827bb7740955bfe5f2bc3e8fa85d53e05a3ec34c0cbd567859eff37c45`.
- StrToAlign/Word Range-bound trace: run `52914591918`, artifact `18309366582`, 806,974 bytes; SHA-256 `ce4736c21f8c3c0a8dd453273fb78d02d75812c40bf5e8ab6278bd195622e15d`.

These records confirm successful trace execution and artifact upload only. Artifact payloads have not been semantically re-read in this checkpoint, so no new method-slot, VMT, rasterizer, text-layout, or segment-to-anchor claim is made. The XML field trace (`52914591951`) was still active at the last poll.


## PR-head exact validation refresh — 2026-12-31 (HEAD `55c6c4d173f8492dc4282706998fa1b44a5beb2f`)

Fresh pull-request workflow results were queried for this exact documentation head:

- Signature image contract: **147 passed** (run `52915528385`).
- Dedicated LibreOffice UNO integration: **56 passed** (run `52915528355`; log reports `Ran 56 tests` and `OK`).
- Python bridge: **576 passed, 20 skipped** (run `52915528393`); separate diagnostics: **18 passed**. Skips are not counted as passes.
- TWordViewer VMT inspection completed successfully (run `52915528399`).
- WordXP dispatch, FieldId DOM crosswalk, WordXP COM helper, Word field print-refresh, and explicit FieldId contract workflows completed successfully (runs `52915528376`, `52915528389`, `52915528392`, `52915528368`, and `52915528349`). These workflow completions do not constitute semantic review of attached trace artifacts.

Three bounded native analysis traces remain active at this checkpoint:

- ImageEnIO helper crosswalk: run `52915528477`, job `163822998590`.
- XML field contract: run `52915528565`, job `163823000257`.
- StrToAlign / Word Range-bound trace: run `52915528395`, job `163822998717`.

The Debian package and Ubuntu 26.04 offline-installer workflows are skipped on this head (runs `52915528553` and `52915528410`). No package, installer, merge, or Release was produced. This is an exact-head CI/status record only: the active trace outputs have not been reviewed, and no new claim is made about ImageEnIO dynamic dispatch, native rasterizer semantics, XML field insertion, or SignData-to-Writer anchor association.


## Follow-up CI on documentation head 93d7b5c7 — 2026-12-31

After the rasterizer-contract documentation update, CI was queried for exact PR head 93d7b5c7b166fce5e6690b9fbc2a1f556b9b74d8:

- Focused signature/image contract: **147 passed** (run 52915931898).
- Python bridge: **576 passed, 20 skipped**, plus **18 diagnostics passed** (run 52915931893). The 20 skipped tests are not counted as successful executions.
- WordXP document-dispatch trace completed successfully (run 52915931895).
- TWordViewer VMT slot trace completed successfully (run 52915931926).
- Dedicated LibreOffice UNO integration was still running its dependency installation at the checkpoint (run 52915931866).
- ImageEnIO (52915931959), StrToAlign/Word Range (52915931979), XML field (52915932002), Word field refresh (52915931909), FieldId DOM crosswalk (52915931915), explicit FieldId (52915931976), and WordXP COM helper (52915931931) traces remained active at the checkpoint.

Debian package and Ubuntu 26.04 offline-installer workflows were skipped (runs 52915931872 and 52915931938). No package, installer, merge, or Release was produced. This update records exact-head workflow status only; successful trace execution is not treated as semantic artifact review, and no new native image/rasterizer/anchor conclusion is asserted.


### StrToAlign / Range helper-trace workflow completion — source head 55c6c4d (2026-12-31)

The previously active StrToAlign / Word Range-bound trace completed successfully (run 52915528395; job 163822998717). It uploaded artifact 18308939569 (806,974 bytes; SHA-256 d4884e212e0b29025c9100becf9ead9da72643b5ae8bb7343f968835781411a4). Job logs show the workflow generated bounded helper/caller and type-information reports, including WrapRecord producer, WrapText dynamic-array type information, character-class helper caller references, and WordXP Range/TextFrame slot crosswalk. The logs report zero direct StrToAlign pointer references and zero TCaptionItem static/debug type-table references, while finding seven StrToAlign dynamic-array typeinfo references and ten TCaptionItem record typeinfo references. These are log-level inventory counts only; the artifact payload has not been semantically reviewed. Do not infer exact record field layout, character-class semantics, or native-to-Writer range/anchor identity from these counts. This completion does not change production behavior.


## Expanded exact-head CI results — source head 93d7b5c (2026-12-31)

Additional jobs on exact source/documentation head 93d7b5c7b166fce5e6690b9fbc2a1f556b9b74d8 completed after the earlier checkpoint:

- Dedicated LibreOffice UNO integration: **56 passed** (run 52915931866; log reports `Ran 56 tests` and `OK`).
- Word field print-refresh trace: successful (run 52915931909), artifact 18310121365, 136,551 bytes, SHA-256 77263d8be01e847a2f85f934ec072d383f6df2562e5ef9bc54105c85c58a2fc6.
- Explicit FieldId contract trace: successful (run 52915931976), artifact 18309806316, 242,376 bytes, SHA-256 e11bfe3566a882a9aef4a28e797596a083c2e8cdd9f83e089bb2fcd27f3c614c.
- TWordViewer VMT slot trace: successful (run 52915931926), artifact 18308839985, 16,253 bytes, SHA-256 afbf7ad96bc4146ef1d62fb54063dc702b6db5601031407b4ea50b1d94972e06.
- WordXP document dispatch trace: successful (run 52915931895), artifact 18309387310, 58,594 bytes, SHA-256 27404a281bcb3157e5af3796d57378b4dc99ec7697f3576f5562337bc5216dd6.

At this poll, ImageEnIO (52915931959), StrToAlign/Word Range (52915931979), XML field (52915932002), FieldId DOM crosswalk (52915931915), and WordXP COM helper (52915931931) were still active. Their completion/artifact semantics must be checked separately. The artifacts above are workflow products only and have not been semantically reviewed. The passing UNO tests exercise synthetic/contract fixtures and do not prove Almas-native SignData raster parity or real document image-only/multi-image behavior.

The current exact-head test outcomes now include 147 focused signature/image tests, 576 bridge tests with 20 skips, 18 diagnostics tests, and 56 dedicated UNO tests. Package/installer workflows remain skipped by design. No runtime renderer or automatic graphic mutation was enabled.


### Additional trace artifact completions — source head 93d7b5c (2026-12-31)

Two more bounded analysis jobs completed and uploaded reports:

- WordXP COM helper trace: run 52915931931, artifact 18309427602, 327,022 bytes, SHA-256 580985530578552a5365dde1fd1f8eb462f24cc082d7a4268bdf460f94b54878. Workflow logs report 293 indirect COM slot callsites, 500 candidate VMTs, 168 interface entries, and 128 RTTI hits. These are inventory counts, not semantic attribution of every slot or proof of a specific SignData-to-Range call path.
- FieldId DOM crosswalk: run 52915931915, artifact 18310000571, 120,863 bytes, SHA-256 7921bd837f2e6ee0a2e41642008f899696f72efa14af90f664601bf392ba47f2. Logs show getter/setter procedure reports for WordResponseXML and GScanPreview and zero direct callsites for the scanned getter/setter entries. The broad caller counts for generic helper addresses do not prove a specific FieldId read/write use. The existing getter `type` versus setter `fieldId` discrepancy therefore remains a static contract observation, not a proven cause of signature loss.

These artifacts are recorded by workflow identity and log metadata only; their payloads have not been semantically reviewed. The ImageEnIO, StrToAlign, and XML field traces remain the priority unresolved paths. No production behavior is changed.


## Exact PR-head refresh — documentation checkpoint 3397e130 (2026-12-31)

Exact PR HEAD at this poll: `3397e13078b8c95c1c8baa3077d9ded97814b9f3` (PR #81 remains open, Draft, unmerged).

Completed CI on this exact head:
- Signature image contract: **147 passed** (run `52917524417`).
- Python bridge: **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52917524550`). The 20 skips are optional GTK/LibreOffice cases in the dependency-light Python lane.
- Dedicated LibreOffice UNO: **56 passed** (run `52917524422`; log reports `Ran 56 tests`).
- WordXP document dispatch: completed successfully (run `52917524651`).
- Word field print-refresh trace: completed successfully (run `52917524423`), artifact `18310306658`, 136,551 bytes, SHA-256 `43f950c73ba721da392633e2fd75002a18ab6813d462ba54f332d4fd9bab12cf`.
- TWordViewer VMT slot trace: completed successfully (run `52917524419`), artifact `18311030226`, 16,253 bytes, SHA-256 `5b8836016fca573f39215285460a058b951393297183bee124d3e8ce18e5fa89`.
- FieldId DOM crosswalk: completed successfully (run `52917524441`), artifact `18309897031`, 120,863 bytes.
- Debian package and Ubuntu 26.04 offline installer workflows were skipped by design (runs `52917524425` and `52917524421`).

Still active at this poll:
- ImageEnIO helper crosswalk `52917524413`, 7/20 steps.
- XML field contract `52917524420`, 6/36 steps.
- WordXP COM helper trace `52917524450`, 4/9 steps.
- StrToAlign / Word Range trace `52917524402`, 4/11 steps.
- Explicit FieldId contract trace `52917524580`, 4/8 steps.

The trace artifacts above indicate workflow completion and upload only; no binary artifact payload was semantically reviewed here. In particular, no new conclusion is made about ImageEnIO dynamic dispatch, XML field-to-inline-picture association, Range argument semantics, or exact SignData segment-to-Writer graphic identity. The passing test lanes exercise existing synthetic/UNO contracts and do not establish native rasterizer pixel parity or image-only/multi-image letter behavior. Automatic Writer signature mutation remains disabled and fail-closed.


## Source-level join audit — exact branch code at PR head `2089dc2d72f886bdcf490d0fd63c13a7700902f4` (2026-12-31)

A targeted read-only review of `word_external_parameters.py`, `image_mapping.py`, `libreoffice_adapter.py`, and their focused tests confirms the following concrete contract:

1. `DecodedExternalParameterSegment.segment_index` is the raw delimiter-split ordinal, before the native minimum-size filter.
2. `StagedExternalParameterSegment.segment_index` is re-numbered as the accepted-path ordinal per WordConfig field; `source_segment_index` retains the original split ordinal. The regression test `test_staged_segment_indices_follow_native_accepted_path_list` proves that a short first segment is omitted, while the second source segment becomes accepted index 0 and retains source index 1.
3. `field_index` is the zero-based WordConfig XML field position. The source explicitly says it is neither the Word Fields collection ordinal nor a Writer UNO index. None of these three ordinals is a proven Writer graphic occurrence identifier.
4. `inspect_word_image_mapping` creates read-only structural candidates using exact/case-folded names, twin-field offsets, marker anchors, and text-frame relationships. Candidate match kinds remain evidence classes, not proof that a staged accepted SignData path is the corresponding picture.
5. `LibreOfficeAdapter._apply_staged_signature_graphics` currently never applies a staged segment. If staging and both inventories exist, it still returns `skipped_no_exact_mapping` / `signature_segment_occurrence_mapping_unverified`. This is an explicit safety gate, not an accidental failure branch.

The existing tests also separately prove that `letterImages` is rejected by the SignData decoder/stager, preserving the independent image route. This audit makes no claim about the actual bytes being valid JPEG merely because a staged filename ends in `.jpg`.

### Next evidence required before enabling any application

A valid same-document fixture must carry a privacy-safe ordinal ledger across all native and Linux stages: raw split ordinal, accepted path ordinal, native temp-path order, ProcessWords output order, Word InlineShape occurrence/range, and Writer graphic anchor identity. The ledger must be captured without storing document text or image bytes. It must include at least one filtered-short-segment case and a multi-segment signature, then verify save/reopen persistence. Until that crosswalk is demonstrated, keep all staged segments unapplied.

## Additional exact-head trace completion — source head 54840975 (2026-12-31)

Two parallel native-analysis workflows completed successfully against PR #81 source head `54840975e7cb6f87c38ea9be98b40f986491908a`:

- ImageEnIO/VCL and independent `letterImages` trace: run `52918108899`, artifact `18311125693`, 631,370 bytes, ZIP SHA-256 `c710dbd1856e955f7ef20bed0a74b1ca1f23b63571bc113dab0093b374eddcf2`. The job completed all 21 steps. The workflow generated bounded reports for the separate `letterImages` helpers, ImageEnIO/VCL VMT slots, and graphics helper targets. This records successful trace execution and artifact upload only; the artifact payload has not been semantically reviewed, so no new method identity, image format, page order, or runtime decoder conclusion is asserted here.
- StrToAlign / Word Range trace: run `52918108917`, artifact `18310843849`, 806,974 bytes, ZIP SHA-256 `68bcaf3e9d56e17e18c4fd04547440d3b5d8368c20cae5f2f63f1bdcdfc0fe47`. The job completed all 12 steps. Its logs confirm that the WrapRecord producer at `0x004C468C` matched one TD32 procedure with one direct caller. The character-class helper target `0x00403220` matched no TD32 procedure, although three direct callsites were found; this does not identify its implementation or Persian/bidi semantics. The scan reported zero pointer-reference matches for the StrToAlign procedure target and one match for the ProcessWords text-extent helper target; these are scan counts, not proof of a specific helper contract. The uploaded artifact has not been semantically reviewed.

The XML field trace run `52918108962` remains active at this checkpoint. Its intermediate XML VMT-head artifact `18311036728` (29,607 bytes) is uploaded, but the main Word field-to-InlineShape trace and remaining XML/COM stages are not complete. No conclusion is inferred from the intermediate artifact alone.

These results do not change the implementation boundary: native SignData-to-Writer occurrence association, production-equivalent caption rasterization, and real image-only/multi-image `letterImages` fixtures remain unproven. Keep automatic Writer signature mutation fail-closed.

## Exact PR-head trace completion and CI checkpoint — `b47e1198dfb7427f73908b568fb03b38931e3af5` (2026-12-31)

PR #81 remained open, Draft, unmerged, and mergeable at this checkpoint. The following workflow results are tied to the exact source head `b47e1198dfb7427f73908b568fb03b38931e3af5`; trace completion means the workflow generated and uploaded its bounded reports. Artifact payloads were not semantically reviewed in this checkpoint.

### Focused test and integration lanes

- Signature/image contract: **147 passed** (run `52919060672`; log: `147 passed in 0.97s`).
- Python bridge: **576 passed, 20 skipped**, plus **18 diagnostics passed** (run `52919060751`; log: `Ran 576 tests`, `OK (skipped=20)`, and `18 passed`). The 20 skips are not counted as successful executions.
- Dedicated LibreOffice UNO: **56 passed** (run `52919060735`; log: `Ran 56 tests`, `OK`). This includes synthetic/contract tests for RTL Draw raster feasibility, named DocProperty/InlineShape insertion, and two-signer independent anchor mapping. It does not establish parity against an actual Almas/Windows signature fixture.
- Debian package and Ubuntu 26.04 offline installer: **skipped by design** (runs `52919060692` and `52919060674`).

### Native trace jobs completed on this head

- XML field / Word picture-insertion trace: run `52919060660`, artifact `18312021715`, 1,550,249 bytes, ZIP SHA-256 `d560c16e715ca1fb637fbdc89c1556c64d387fa41d003f9f19bf75c4556e2cfc`. Workflow logs show bounded reports were generated for `GetXmlFieldInfo`, `GetCaptionItemFont`, `PrintWordDoc`, `SetFieldValue`, Word Range `AddPicture` argument targets, and encoding/helper targets. Several candidate addresses had no matching TD32 procedure while their raw callsite scans reported counts; those scan counts are not semantic identification. The artifact itself has not been reviewed.
- ImageEnIO / VCL and separate `letterImages` trace: run `52919060673`, artifact `18310683411`, 631,370 bytes, ZIP SHA-256 `7153963c4ae99cad483644ee14d931cae985bf9f7d7309aa908b1d5f2c2ced69`. Logs confirm reports for `PerformMethod`, `CreateImageFile`, `SeparteImages`, `THidePrintingThread.Execute`, `EmbedTextToImage`, ImageEnIO method references, and candidate VCL graphics slots were generated. The independent `letterImages` procedure reports and ImageEnIO/VCL crosswalk remain evidence to inspect; successful generation alone does not resolve actual payload format, page order, dynamic selector `SI=0xFFEC`, or runtime decoder participation.
- StrToAlign / Word Range-bound trace: run `52919060684`, artifact `18310592476`, 806,974 bytes, ZIP SHA-256 `815a7cd2e8fab60171b3206d9579ad215ff2c1b0490f52fadc5fc5532157cc62`. Logs confirm one TD32 procedure and one direct caller for WrapRecord producer `0x004C468C`; no TD32 procedure match for character-class helper `0x00403220`, despite three direct callsites. The workflow also generated TCaptionItem/StrToAlign dynamic-array typeinfo and WordXP Range/TextFrame slot reports. These are bounded inventory observations, not proof of character classification, Persian/bidi behavior, record field semantics, or Word-to-Writer occurrence identity.
- Word field print-refresh trace: run `52919060682`, artifact `18311485257`, 136,551 bytes, ZIP SHA-256 `efe7a47ad1e80ce8fe5b5d8014e9934eefd9b168aa62aff3107c3b51ec3b51d0`. The log reports one TD32 procedure match for `GetXmlFieldInfo` (`0x004BCA88`), `FillTextField` (`0x004BC980`), `FillImageField` (`0x004BC30C`), and `FillPrintDocFields` (`0x004CB638`); the scanned callsite counts are respectively 3, 9, 2, and 2. This identifies concrete trace targets and callsite inventory for a future semantic review; it does not by itself establish when image refresh occurs or which image occurrence is inserted.
- TWordViewer VMT trace: run `52919060681`, artifact `18310288277`, 16,253 bytes, SHA-256 `ec82da3f75ddc388ea2f70316195475dbfa8156205f1df692c283d41a24d85c8`. Logs show one TD32 match for selected TWordViewer procedures, while candidate parent/slot targets had zero procedure matches. This does not establish a new virtual method identity.
- FieldId DOM crosswalk: run `52919060662`, artifact `18311056175`, 120,863 bytes, SHA-256 `c1d9385e466375ab2b7375eca9621305f85cd553c010f007d3f55367336891b5`. The WordResponseXML getter/setter and GScanPreview getter/setter each matched a TD32 procedure; their direct-caller scans returned zero. Generic helper callsite counts do not prove a particular FieldId consumer.
- Explicit FieldId contract: run `52919060669`, artifact `18310478829`, 242,376 bytes, SHA-256 `606c9af79fdee5412d2fb63c269952613c63bbba8cb5632a746b0100930b3d85`. Its generic DOM thunk reports and caller counts are inventory only; no new runtime read-after-write contract is asserted.
- WordXP COM helper trace: run `52919060696`, artifact `18310277774`, 327,022 bytes, SHA-256 `008907b4c3a0245075990dcb516cb3945e77a660baf3a850df1c6e0901105de5`. Logs report 293 indirect COM slot callsites and 27 additional document-slot callsites in bounded scans. Counts do not attribute every slot to a particular method.
- WordXP document dispatch: run `52919060790`, artifact `18311275579`, 58,594 bytes, SHA-256 `f83cffb0d2334875401c1cabf67ee41f002dc03efeeb87a2553b82451a5ffe4d`. The workflow generated document-slot and target/caller reports; the broad count of 451 direct callsites for `0x0042ABA0` is not a semantic identification of all callers.
- Python bridge transport: run `52919060751`, artifact `18310018175`, 14,378 bytes. This is a diagnostics artifact; no payload content is inferred from its size or name.

### Remaining boundary

The latest successful traces narrow the next source-review targets, especially the `FillImageField` / `FillPrintDocFields` / `GetXmlFieldInfo` interaction and the Word Range `AddPicture` call frame. However, no semantic artifact review or real same-document Windows capture has yet proven the complete join:

`SignData source segment → accepted temp path → ProcessWords raster output → Word InlineShape occurrence/range → Writer graphic anchor`.

Likewise, no real image-only or multi-`letterImages` fixture, native-vs-Linux pixel comparison, or save/reopen persistence test has been established. Preserve the existing fail-closed Writer behavior. Do not enable automatic image mutation, and do not create a package, installer, merge, or Release as part of this checkpoint.


## Exact PR-head CI refresh — `8f0c1537495a4fbb907d7d9733e09fde6a1e33f6` (2026-12-31)

PR #81 was rechecked at this exact head: open, Draft, unmerged, and mergeable.

### Completed validation on this head

- Signature/image contract: **147 passed** (run `52923163998`; job log: `147 passed in 0.66s`).
- Python bridge: **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52923164016`; logs: `Ran 576 tests`, `OK (skipped=20)`, and `18 passed in 0.13s`). The dependency-light lane skips optional GTK and LibreOffice-dependent cases; skipped tests are not counted as executed successes.
- Dedicated LibreOffice UNO: **56 passed** (run `52923164141`; log: `Ran 56 tests in 13.652s`). This exercises the real UNO test lane, including the existing synthetic RTL Draw raster feasibility, document/field, and bridge integration cases. It still does not provide a real Almas/Windows signature document or prove pixel parity and segment-to-Writer anchor identity.
- WordXP document dispatch, Word field print-refresh, TWordViewer VMT, FieldId DOM crosswalk, WordXP COM helper, and explicit FieldId contract trace workflows completed successfully on this head. Their artifacts are trace outputs; artifact payloads have not been semantically reviewed in this checkpoint.
- Debian package and Ubuntu 26.04 offline installer workflows were skipped by design (runs `52923164028` and `52923164029`).

### Native trace jobs still active at this checkpoint

- ImageEnIO / VCL and separate `letterImages` trace: run `52923164015`, 9/20 steps complete; currently tracing the independent `letterImages` file-generation pipeline. No artifact was available at the latest poll.
- StrToAlign / Word Range-bound trace: run `52923164087`, 6/11 steps complete; currently tracing record, Variant, and OleVariant helpers. No artifact was available at the latest poll.
- XML field / Word picture-insertion trace: run `52923164037`, 13/36 steps complete; currently tracing `IXMLFieldType` and `IXMLAttributeType` accessors. An intermediate `emwat-xml-vmt-heads` artifact (`18313095816`, 29,607 bytes) was uploaded, but only its metadata was checked; it is not evidence of completed XML/Word picture semantics.

The completed validation above does not change the implementation boundary. The real same-document ledger remains missing across raw SignData split ordinal → accepted path ordinal → native temp-path order → ProcessWords raster output → Word InlineShape/range → Writer graphic anchor. No image bytes or document body content were captured or inspected here. Production Writer graphic mutation remains fail-closed; no package, installer, merge, or Release was created.


## Follow-up trace and exact-head validation — `641e50c35d16a25c075cb0e13b5ab97becac4715` (2026-12-31)

The follow-up workflows triggered by the documentation checkpoint have now completed the ImageEnIO and StrToAlign jobs. PR #81 remains open, Draft, unmerged, and mergeable at the time of this review.

### Completed validation on this exact head

- Signature/image contract: **147 passed** (run `52923682872`; log: `147 passed in 0.77s`).
- Python bridge: **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52923682935`; logs: `Ran 576 tests`, `OK (skipped=20)`, and `18 passed in 0.08s`).
- Dedicated LibreOffice UNO: **56 passed** (run `52923682898`; log: `Ran 56 tests in 12.749s`).
- Debian package and Ubuntu 26.04 offline installer workflows were skipped by design (runs `52923682987` and `52923682875`).

### Completed native trace jobs and bounded observations

- ImageEnIO/VCL plus separate `letterImages`: run `52923682870`, artifact `18311984184`, 631,370 bytes, ZIP SHA-256 `dfbd925733aa4b0d5add509849e3a6d5fbc555a1c565beabe0f10b41e7b44419`. Logs show one TD32 procedure match each for the selected `PerformMethod`, `GetDocFieldName`, Word document event handlers, `CreateImageFile` helper, `EmbedTextToImage` helpers, and selected `letterImages` procedures. The bounded caller scan reports two direct callsites for `SeparteImages` at `0x004A0148`, one for `THidePrintingThread.Execute` at `0x004A0E88`, and one for `CreateImageFile` at `0x004A0BA8`. The selected native decoder wrapper/reference targets `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, and `0x00455314` had zero pointer-reference matches in those scans, while selected ImageEnIO method references each had one. This is bounded static inventory only: it does not identify the actual decoder called for a given payload, prove that the .jpg-suffixed bytes are JPEG, establish multipage order, or prove ImageEnIO involvement in SignData decode.
- StrToAlign / Word Range: run `52923682961`, artifact `18311913483`, 806,974 bytes, ZIP SHA-256 `a4cbbecc979e4f56c9c4e7bf771891a52494036677d23f65fa6b9663551660d1`. The WrapRecord producer at `0x004C468C` again matched one TD32 procedure and one direct caller. The character-class helper at `0x00403220` matched zero TD32 procedures despite three direct callsites. The StrToAlign pointer scan returned zero; its dynamic-array typeinfo pointer scan returned seven. TCaptionItem record typeinfo pointer scan returned ten; FieldsList and ImgFieldsList dynamic-array typeinfo scans returned four each. These are type/reference inventories, not decoded record-field semantics, Persian/bidi behavior, or a proven relationship between text fragments and signature images.
- XML field / Word picture insertion: run `52923682941` remains active at 31/36 steps, currently resolving SetFieldValue encoding conversion helpers. Intermediate artifact `18313475011` (`emwat-xml-vmt-heads`, 29,607 bytes) is metadata-only evidence that the intermediate report was uploaded; it is not completion of the XML/Range/AddPicture trace.

### Source-level cross-check of the Linux ordinal and candidate mapping rules

A fresh read of `image_mapping.py`, `word_external_parameters.py`, and the associated tests confirms:
- `occurrence_index` is assigned by enumerating Writer twin-field candidate pairs in the inventory; it is not sourced from native SignData split order or Word InlineShape occurrence.
- The `twin_end_anchor_offset` / `twin_range_anchor` match kinds describe Writer-side structural position candidates only. The range rule requires every candidate pair to have exactly one graphic in its range; multiple graphics or missing/unresolved occurrences remain ambiguous.
- The staged `segment_index` remains the accepted-path ordinal after the native minimum-size filter; `source_segment_index` preserves the original split ordinal. Neither is a Word field ordinal or Writer occurrence identifier.
- The code comments explicitly state that the staged original bytes are input to the native staging/ImageGear/ProcessWords path, not the final inserted picture. The `.jpg` temporary suffix is not proof of encoded JPEG content.

These facts reinforce rather than close the missing cross-system join. The completed trace artifacts were not downloaded or semantically inspected; no payload bytes or document body content were examined. Automatic Writer graphic mutation remains disabled and fail-closed. No package, installer, merge, or Release was created.


## Parallel workflow and implementation-boundary audit — `d36b294d6a817ea574925f5e871b049d3e038991` (2026-12-31)

PR #81 was rechecked at this head and remains open, Draft, unmerged, and mergeable.

### Exact-head completed validation

- Signature/image contract: **147 passed** (run `52925250536`; `147 passed in 0.89s`).
- Dedicated LibreOffice UNO: **56 passed** (run `52925250531`; `Ran 56 tests in 18.236s`).
- Python bridge: **576 tests, 20 skipped**, plus **18 diagnostics passed** (run `52925250565`; `Ran 576 tests`, `OK (skipped=20)`, `18 passed in 0.10s`). The dependency-light lane explicitly skips LibreOffice integration when its dependencies are absent; the separate UNO lane above is the executed integration validation.
- Debian package and Ubuntu 26.04 offline installer remain skipped by design (runs `52925250657` and `52925250577`).

### Newly completed trace inventory

- FieldId DOM crosswalk: run `52925250620`, artifact `18313660737`, 120,863 bytes, ZIP SHA-256 `18a059a6b26ac3f9bdbe3e0d24729125f40f92ea0ba5f8aaf15afef2e237d4ba`. The selected WordResponseXML and GScanPreview getter/setter procedure targets each matched one TD32 procedure, while each selected direct-caller scan returned zero. Helper caller scans returned counts (including 123 for `0x0044B488` and 1,396 for `0x00403480`); these are generic helper references and do not prove that a selected FieldId accessor is called by the relevant runtime flow.
- Explicit FieldId contract: run `52925250546`, artifact `18313910292`, 242,376 bytes, ZIP SHA-256 `74352b1c4ea637c7ec106e330de3ec5de3f1359f10c7ab6af3e63ead4b1f1acd`. Selected DOM accessor targets matched TD32 procedures, but direct caller scans for the selected accessor targets were zero. Generic DOM thunk caller counts (123 for `0x0044B488`, 42 for `0x0044B4D8`) do not identify a FieldId read-after-write path. No runtime DOM mutation/readback fixture was added by this trace.
- WordXP document dispatch: run `52925250557`, artifact `18311814735`, 58,594 bytes, ZIP SHA-256 `fd83bf6b4e97d021e405a5e8b28a7ff4736fbbbcebc257f0bc509a2acc78614d`. Selected wrapper targets matched one TD32 procedure each; the `0x0042ABA0` caller scan reported 451 direct callsites. This broad count is not semantic attribution of each caller to a document property or picture operation.
- TWordViewer VMT: run `52925250560`, artifact `18313377933`, 16,253 bytes, ZIP SHA-256 `c7f054a802bb521b41b5822cfa400fc26d956b4af34727d206f3ae8bc9476b0b`. Selected TWordViewer constructor/destructor and `0x004D08B4` targets matched one TD32 procedure each; candidate parent/slot-38 targets and selected root-fields setter helper did not match TD32. The trace does not establish a VMT slot-to-signature-image relationship.
- Python bridge diagnostics: run `52925250565`, artifact `18313117303`, 14,378 bytes, ZIP SHA-256 `7b2f3847b43b554040e5b76cb5a08096f53d1421ade45328628b96348aabbe32`. Diagnostic artifact only.
- The UNO workflow completed without artifact output; its log records 56 tests run and no failed tests.

### Implementation-boundary correction and confirmation

The LibreOffice adapter does invoke its private `_apply_staged_signature_graphics(handle)` during document-open inventory. That method is a fail-closed status gate: it initializes an empty target list and returns `skipped_no_exact_mapping` / `signature_segment_occurrence_mapping_unverified` when staged segments exist but the cross-document join is unproven. It does **not** invoke `build_staged_writer_graphic_updates` or mutate existing Writer graphics. The latter helper remains a separate candidate builder requiring a distinct `rasterized_path`, exact Writer twin-end anchor evidence, and at most one staged segment per config field. Its docstring explicitly says production does not call it until native-to-Writer crosswalk is established.

The image-mapping tests for repeated twin ranges, end-of-field anchor matching, and partial/ambiguous ranges are explicitly synthetic catalog fixtures. They verify Writer-side structural candidate logic only; they do not establish Word InlineShape identity or native SignData path order.

GitHub Actions logs also emitted Node.js 20 deprecation and Node runtime library deprecation warnings; all completed jobs listed above concluded successfully. These warnings are maintenance debt, not test failures. Artifact payloads remain uninspected; only job logs and artifact metadata/digests were used. No package, installer, merge, or Release was created.


## WordXP COM and field-refresh trace completion — exact head `1d35a6d2a5b8f086a3d490032147fd5964116f6b` follow-up (2026-12-31)

Two additional native trace jobs have completed after the prior checkpoint:

- WordXP COM helper trace: run `52925250541`, artifact `18313701395`, 327,022 bytes, ZIP SHA-256 `23901a63527277109ecb8e3d39ec113bb650213a19f464d00c956874765fa14c`. The bounded scan reports 293 indirect COM slot callsites and 27 additional document-slot callsites. Selected helper targets commonly matched one TD32 procedure, but their direct-caller scans were often zero; the 293/27 totals do not attribute each indirect dispatch to a specific Word method or image operation.
- Word field print-refresh trace: run `52925250547`, artifact `18311699951`, 136,551 bytes, ZIP SHA-256 `b8abbd01f934db73bf6c2cf74f5cab9cf89a6e103dc6f0023f8ff0acdc926a9c`. Selected targets `FillTextField` (`0x004BC980`), `FillImageField` (`0x004BC30C`), `GetXmlFieldInfo` (`0x004BCA88`), and `FillPrintDocFields` (`0x004CB638`) each matched one TD32 procedure. Their bounded direct caller scans reported 9, 2, 3, and 2 callsites respectively. `FillTwinFields` (`0x004C02EC`) matched one procedure and one direct caller; `CollectFieldsSets` (`0x004CB5E4`) matched one procedure and five direct callers. The selected `GetCaptionItemFont` and `AddImagesToDoc` targets each matched one procedure and one direct caller. These counts establish traceable code locations and bounded call relationships only; they do not establish the precise event timing, which InlineShape is inserted for a particular SignData segment, or the Writer-side anchor join.
- The workflow's generic Word Fields collection/result/dispatch slot inventories report 151, 271, and 15 callsites respectively. These are broad COM slot inventories, not method-level attribution.

The XML field trace, ImageEnIO helper crosswalk, and StrToAlign/Range trace remain separate in-progress jobs at the latest poll. The completed COM/refresh artifacts were not downloaded or semantically inspected; only logs, metadata, and SHA-256 values were recorded. No new runtime mapping proof was obtained.


## StrToAlign / Word Range trace completion — run `52925250607` (2026-12-31)

The exact-head StrToAlign/Range workflow has now completed successfully (12/12 steps). Artifact metadata: `emwat-signature-strtoalign-range-trace`, ID `18313332372`, size 806,974 bytes, ZIP SHA-256 `122db99725942a3471b576f8780f86fe38f6ffed5b67a926a85c01e350de82cf`.

The job log records these bounded findings:

- `WrapRecord` producer `0x004C468C`: one TD32 procedure match and one direct caller.
- Character-class helper `0x00403220`: zero TD32 procedure matches despite three direct caller sites.
- `StrToAlign` pointer-reference scan: zero matches.
- Dynamic-array typeinfo pointer scans: seven `StrToAlign`, ten `TCaptionItem`, four `FieldsList`, and four `ImgFieldsList` references.
- WordXP Range/TextFrame slot inventory: 85 total callsites.
- Additional WrapText dynamic-array typeinfo pointer scans at `0x004B0B00`, `0x004B0C10`, and `0x004B0C48`: 7, 4, and 5 matches respectively.
- Broad RTL helper caller counts are not semantic proof of text-to-image mapping; e.g. the `0x00401420` and `0x00401478` scans report 5,533 and 3,389 callsites. They are deliberately treated as broad helper-reference inventories.

This completion adds no evidence for Persian/Bidi mapping, native caption-child identity, SignData segment-to-Word InlineShape order, or Writer graphic-anchor identity. Artifact bytes remain uninspected; only logs and metadata were reviewed.

## 2026-12-31 exact PR-head validation and separate letterImages trace

On PR source head `67c5da34aab926033f826424d4a2259b6fdea95f`, GitHub Actions run set `52925872388`–`52925872438` reports:

- Signature/image contract: run `52925872399`, **147 passed in 0.81s**.
- Python bridge transport: run `52925872391`, **576 tests**, **20 skipped**, then **18 diagnostics passed**.
- LibreOffice UNO integration: run `52925872431`, **56 tests**, no failures.
- WordXP dispatch, WordXP COM helper, Word field print-refresh, TWordViewer VMT, FieldId DOM, explicit FieldId, and StrToAlign/Range trace jobs completed successfully.
- XML field trace `52925872390` and ImageEnIO/letterImages trace `52925872398` were still running at the latest poll; their in-progress status is not reported as a pass.
- Debian package and Ubuntu 26.04 offline installer workflows are skipped by design.

### Separate letterImages / TIFF-side trace completion

The earlier ImageEnIO crosswalk run `52925250586` completed successfully on source head `d36b294d6a817ea574925f5e871b049d3e038991`. Artifact metadata: `emwat-signData-imageenio-helper-crosswalk`, ID `18314035740`, size 631,370 bytes, ZIP SHA-256 `2c18f5c543e3585c45d5f347e91f50869e3af2f396257e8d07e3e908cb52e3a9`. Only workflow logs and artifact metadata were reviewed; the artifact payload was not downloaded or inspected.

The completed log confirms that the trace separately followed:
- `TWordViwer.LoadDocument → Createtiff.SeparteImages` at two branch-selected callsites (`0x004B7A9C`, `0x004B7ABD`), and the helper's returned string collection enumeration.
- `CreateImageFile` (`0x004A0BA8`) and its `PrintWordDoc` helper (`0x004A0A68`), each with one direct caller in the bounded scan.
- `THidePrintingThread.Execute` (`0x004A0E88`) as a separate conversion route.
- Native decoder candidates `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, and `0x00455314`; their pointer-reference scans returned zero matches in the scanned image. This does not establish their full runtime callers or payload format.
- ImageEnIO package references for constructor, `SetAttachedBitmap`, and `SaveToFileJpeg`, plus VCL/RTL package-local graphics and stream crosswalks. The workflow still reports no verified TD32 class symbols for the selected ImageEnIO/VCL graphics classes.

This trace strengthens the conclusion that `letterImages` document extraction/conversion is a distinct call-graph route from the SignData caption/JPEG rasterization and Word InlineShapes insertion path. It does **not** prove that `SeparteImages` output is used as a signer image, that its output is TIFF, or that it is the JPEG filename list supplied to `GetXmlFieldInfo`. Preserve the two ingress keys and their decoders as separate.

The ImageEnIO workflow emitted Node.js 20 and Node runtime deprecation warnings; its job conclusion was success. These are CI maintenance warnings, not image-pipeline findings.

## Exact PR-head validation refresh — source head `302e46a76a1cf6fa0a2962e6b405b2698b8d02a8` (2026-12-31)

The documentation commit itself triggered a fresh validation/trace wave on the exact PR head. The following completed jobs are confirmed from job logs:

- Signature/image contract: run `52926648764`, **147 passed in 1.00s**.
- Python bridge: run `52926648581`, **576 tests**, **20 skipped**, and **18 diagnostics passed**.
- LibreOffice UNO integration: run `52926648575`, **56 tests**, no failures.
- WordXP COM helper: run `52926648530`, success; artifact `18313697383`, 327,022 bytes.
- Word field print-refresh: run `52926648518`, success; artifact `18313128708`, 136,551 bytes.
- WordXP document dispatch: run `52926648523`, success; artifact `18314520213`, 58,594 bytes.
- FieldId DOM crosswalk: run `52926648527`, success; artifact `18314106285`, 120,863 bytes.
- TWordViewer VMT: run `52926648544`, success; artifact `18314460207`, 16,253 bytes.
- StrToAlign/Word Range: run `52926648576`, success; artifact `18313817492`, 806,974 bytes.
- Explicit FieldId contract: run `52926648838`, success; artifact `18313807826`, 242,376 bytes.
- Python bridge diagnostics artifact: `18313927238`, 14,378 bytes.

Artifact sizes and names above are metadata only; none of these binary payloads were downloaded or inspected. The XML field trace (`52926648521`, job `163859258338`) and ImageEnIO/letterImages trace (`52926648651`, job `163859258447`) were still in progress at the latest poll (13/36 and 9/20 steps respectively). Their outcomes are deliberately not represented as completed or passed. Debian package and Ubuntu 26.04 offline installer remain skipped by design.

### Source-boundary review after this validation wave

A fresh source review reconfirmed the current implementation boundaries:

- `DecodedExternalParameterSegment.segment_index` preserves the raw split ordinal before the minimum-size filter; `StagedExternalParameterSegment.segment_index` is a compact accepted-path ordinal per config field; `source_segment_index` preserves the raw ordinal. The byte-length `0x400` check remains a proxy rather than exact UTF-16 native parity.
- The adapter still stages SignData and deliberately returns `skipped_no_exact_mapping` / `signature_segment_occurrence_mapping_unverified`; it does not mutate Writer graphics automatically.
- Writer structural candidates based on twin-range/end-anchor positions remain evidence classes only. They do not establish a same-document native SignData segment → JPEG output → Word InlineShape occurrence → Writer graphic identity.
- The already-established native same-list call chain (accepted path list → `ProcessWords`/JPEG save and the same list → `GetXmlFieldInfo`/Word `AddPicture`) is not the missing proof. The missing join is the per-entry identity across compaction, reverse/branch-specific insertion loops, and the corresponding Writer graphic in a controlled same-document fixture.

No production image mapping change is justified by this validation wave. Preserve fail-closed behavior. Node.js 20 and Node runtime deprecation warnings remain CI maintenance debt, not test failures.

## Parallel validation and source-boundary review — exact PR head `5da875ab526d53b6744c190e25e6f29c35a9940a`

The latest PR-head workflow set (`52927315160`–`52927315345`) was checked directly against the PR head above.

### Completed validations

- Focused signature/image contract: run `52927315184`, **147 passed in 0.73s**.
- Python bridge transport: run `52927315164`, **576 tests**, **20 skipped**, and **18 diagnostics passed**.
- Dedicated LibreOffice UNO integration: run `52927315345`, **56 tests**, success.
- WordXP COM helper trace: run `52927315188`, success; artifact `18314176761`, 327,022 bytes.
- Explicit FieldId contract: run `52927315176`, success; artifact `18314535873`, 242,376 bytes.
- FieldId DOM crosswalk: run `52927315203`, success; artifact `18314450954`, 120,863 bytes.
- TWordViewer VMT trace: run `52927315216`, success; artifact `18314051683`, 16,253 bytes.
- Word field print-refresh trace: run `52927315210`, success; artifact `18314072698`, 136,551 bytes.
- WordXP document dispatch trace: run `52927315160`, success; artifact `18313922239`, 58,594 bytes.
- Debian package and Ubuntu 26.04 offline installer workflows were skipped by design.

The trace artifacts above are metadata only; no binary artifact payload was downloaded or inspected. The XML field trace (`52927315224`) was at 13/36 steps, ImageEnIO (`52927315172`) at 7/20, and StrToAlign/Range (`52927315200`) at 6/11 at the latest poll. Their final outcomes are not claimed.

### Read-only mapping candidate review

The current source adds richer twin-field occurrence diagnostics and structural candidate classes (`twin_end_anchor_offset`, `twin_range_anchor`, and TextFrame co-residence). A source-level review confirmed that `LibreOfficeAdapter._apply_staged_signature_graphics` still unconditionally reports `skipped_no_exact_mapping` / `signature_segment_occurrence_mapping_unverified` whenever staged segments and inventories exist. The candidate classes are not consumed to mutate Writer graphics. This is the correct fail-closed boundary until a same-document native occurrence-to-Writer-anchor ledger exists.

The Writer inspector computes body-story anchor offsets by selecting from the start of `document.getText()` to the anchor start, and obtains field result length from the field anchor's text. Non-body stories that cannot be compared against the body return unresolved offsets; they must not be forced into a body offset order. The pure `image_mapping.py` unit tests use synthetic catalog fixtures. Separately, the UNO integration suite includes imported synthetic OOXML/Word fixtures with cached INCLUDEPICTURE graphics: it verifies a graphic at a named DocProperty result end, replaces the cached graphic while preserving anchor/geometry, exports and reopens the document, and checks the replacement media/anchor again. A two-signer synthetic fixture independently maps two technical twin-field ranges to two cached Writer graphic anchors. These are meaningful Writer import/replacement/persistence validations, but they are not a real Almas document fixture and do not join native accepted SignData path ordinals to the corresponding Word InlineShape occurrence and then to those Writer anchors.

### Decoder evidence reconciliation — do not change decoder on this evidence alone

A documentation consistency issue was found and is explicitly left open:

- The older `WORDCONFIG-SIGNDATA-RESOLUTION-2026-11-28.md` records body-level Base64 decoding evidence for the generic `SetFieldValue` conversion chain (`0x004735D0 → 0x004738CC → 0x00473608/0x00473700`) and separately records that outer `signData` is split and passed through per-caption-item `SetFieldValue` metadata.
- The `WORD-SIGNTEXT-IMAGEENIO-AND-LETTERIMAGES-PATH-SEPARATION-2026-12-28.md` trace also identifies Base64 decoding at `0x004735D0` for the distinct `signText` child-text path. That evidence must not be conflated with the SignData payload path.
- The newer 2026-12-31 exact-head notes correctly distinguish the `SetFieldValue` callsite from the separate `Base64Decode` wrapper at `0x004735C4`, but the absence of a direct call to that wrapper does not by itself refute the older helper-body evidence that the `0x004735D0` chain decodes. The exact binary/input provenance and call-frame direction need one reconciled, same-binary check before treating either wording as final.

Accordingly, the current Linux decoder is not changed in this pass. Keep the native transformation classified as **per-field Base64/URL conversion with a helper-body evidence reconciliation outstanding**, not as a newly disproven Base64 decoder. Preserve the distinct `signData` and `letterImages` routes, and keep the source-payload → ImageEnIO JPEG → Word InlineShape → Writer graphic association fail-closed.

Node.js 20 / punycode / legacy URL parser deprecation messages are CI maintenance warnings; the completed test and trace jobs above concluded successfully.

### Completed StrToAlign/Range trace on the same source head

The previously running StrToAlign job completed successfully on source head `5da875ab526d53b6744c190e25e6f29c35a9940a`: run `52927315200`, job `163861433051`, artifact `18313553217` (`emwat-signature-strtoalign-range-trace`, 806,974 bytes). Logs confirm:

- WordXP Range/TextFrame slot inventory: 85 callsites.
- `WrapRecord` producer `0x004C468C`: one TD32 procedure match and one direct caller.
- Character-class helper `0x00403220`: zero TD32 procedure matches, despite three direct callers. Its semantics remain unresolved; do not assign Persian/Arabic character classes or bidi behavior from its call count.
- Dynamic-array typeinfo pointer references: `StrToAlign` 7, `TCaptionItem` 10, `FieldsList` 4, and `ImgFieldsList` 4.
- `0x004D2EB4` text-extent helper has six direct callers; the scan found one pointer reference. The `0x004C49EC` helper scan found zero pointer references. These counts are bounded scan results, not semantic proof of a VCL method.
- Broad helper caller totals (for example `0x00401420` 5,533 and `0x00401478` 3,389) remain generic RTL usage counts and do not establish SignData ownership.

This re-confirms the native renderer's text-measurement/wrapping structure while leaving the character-class semantics, exact bidi shaping, Persian font metrics, and pixel/DPI parity open. The artifact payload was not downloaded or inspected; only the completed job log and artifact metadata were reviewed.

### ImageEnIO / separate letterImages trace completion — exact code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a`

ImageEnIO workflow run `52927315172`, job `163861432127`, completed successfully (21/21 steps). Artifact metadata: `emwat-signData-imageenio-helper-crosswalk`, ID `18314951131`, 631,370 bytes. The payload was not downloaded or inspected.

The completed job log confirms that the bounded trace emitted:
- `TWordViwer`/Word dispatch and separate `letterImages` procedure windows for `0x004A0148`, `0x004A017E`, `0x004A0E88`, `0x004A0BA8`, and `0x004A0C08`.
- `CreateImageFile` helper `0x004A0A68` with one TD32 procedure match and one direct caller.
- `ProcessWords` image-loader helper `0x00401140` with 42 direct callsites; this aggregate count is not semantic attribution.
- Decoder target windows for `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, and `0x00455314`; the accompanying PE pointer-reference scans reported zero matches for each scanned target. A zero pointer-reference result is bounded to that scan and is not proof of no runtime call.
- Candidate inventory windows for TStringList, ImageEnIO, VCL230 graphics, RTL230 graphics, and selected TCanvas/TBitmap slot targets. These are candidate VMT/internal target traces only; do not assign method identities from output filenames or artifact metadata.

This completion closes the workflow execution, not the letterImages format/attachment contract. Preserve the earlier evidence boundary: `SeparteImages` is a separate collection/item path, `PrintWordDoc` is a raw stream-buffer writer, the `.jpg` suffix does not prove JPEG bytes, and the TIFF worker does not yet establish multipage ordering or the final Writer attachment. No new evidence here joins letterImages items to SignData or a signer-specific Writer graphic.

At the latest poll, the XML field trace run `52927315224` had advanced to 27/36 steps and was tracing WordConfig/WordRequest XML field and collection methods. Its only available artifact was the intermediate VMT snapshot `18314855109` (29,607 bytes); no final XML result is claimed.

### Re-run of StrToAlign/Range trace after documentation-only PR-head updates

The StrToAlign/Range workflow was triggered again on the current PR documentation HEAD; its source/test tree is unchanged from code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a`. Run `52928316740`, job `163864707119`, completed successfully (12/12 steps). Artifact metadata: `emwat-signature-strtoalign-range-trace`, ID `18314926806`, 806,974 bytes; payload not downloaded or inspected.

The completed log reconfirms:
- `GetImageResolution` helper has one TD32 procedure match and six direct callers.
- `0x004C49EC` has one direct callsite in the bounded scan; `0x004D2EB4` has six; the selected text-extent helper `0x0040454C` has eight; `0x0040455C` two; `0x00404564` five; `0x00404574` two; and `0x00404654` 64. These counts do not assign semantic ownership.
- `StrToAlign` direct pointer refs remain zero; dynarray typeinfo refs remain 7 for `StrToAlign`, 10 for `TCaptionItem`, 4 for `FieldsList`, and 4 for `ImgFieldsList`.
- WordXP Range/TextFrame inventory remains 85 callsites.
- `WrapRecord` producer `0x004C468C` has one TD32 match and one direct caller.
- Character-class helper `0x00403220` still has zero TD32 matches and three direct callers; semantics remain unresolved.

No new evidence establishes bidi/RTL character classes, caption-child identity, native image segment ordering, or Writer anchor join. Do not infer these from helper call counts.

### Parallel PR revalidation wave — 2026-12-31

PR #81 remains open, Draft, unmerged, and mergeable. Comparing the current PR HEAD `6ff2b74603e42e24cd82b2df92db2993152549bf` against code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a` shows 11 commits, all touching only four documentation files (`CURRENT-STATUS`, this reconciliation, `PROJECT-STATUS`, and `SESSION-HANDOFF`). The implementation/test tree is unchanged; the new PR-triggered workflows below therefore revalidate that same code/test tree, not a new implementation.

Newly completed static trace jobs:
- WordXP COM helper trace run `52930008252`, job `163870227096`, 10/10 steps. Artifact `18315422491`, `emwat-wordxp-com-helper-trace`, 327,022 bytes (metadata only; payload not inspected). The log reports a 293-callsite indirect-slot inventory, a module-wide slot 0x80–0x2CC inventory of 27 callsites, 500 candidate VMTs, 168 interface entries, and 128 RTTI hits. Selected targets include `0x0042B55C` (one TD32 procedure match, zero direct callsites), `0x0042CA50` (one match, zero direct callsites), `0x0042ABA0` (one match, 451 direct callsites), `0x0043E210` (one match, 334 direct callsites), and `0x00445B70` (one match, four direct callsites). Broad caller counts and candidate VMT inventories do not prove the signature-image caller or method semantics.
- TWordViewer VMT trace run `52930008287`, job `163870226759`, 9/9 steps. Artifact `18315346820`, `emwat-twordviewer-vmt-slot-trace`, 16,253 bytes (metadata only). The concrete TWordViewer VMT and constructor/destructor plus `0x004D08B4` procedures each have one TD32 match; selected parent-VMT and rebased slot-`+0x38` target candidates have zero TD32 procedure matches. The root-fields setter helper also has zero procedure matches and zero direct callers in the bounded scan. This does not identify slot `+0x38` as a field setter or image insertion method.
- WordXP document dispatch trace run `52930008176`, job `163870226869`, 10/10 steps. Artifact `18314313659`, `emwat-wordxp-dispatch-trace`, 58,594 bytes (metadata only). The bounded log includes 89 GetXml/Document-property slot callsites, 26 module-wide document slots, selected procedure matches at `0x0042BE50`, `0x0043EBCC`, `0x0042AC68`, and `0x0042ABA0`; the latter has 451 direct callsites. `0x0042B55C`, `0x0042CA50`, `0x00431454`, and `0x004314D0` each have a procedure match but zero direct callsites in the scan. These results narrow dispatch candidates but do not resolve the XML field consumer or InlineShapes mapping.

At the first post-dispatch poll, parallel PR-triggered jobs were still running: XML field trace run `52930008274` 6/36; ImageEnIO run `52930008206` 7/20; StrToAlign/Range run `52930008208` 6/11; Word field refresh run `52930008260` 4/11; explicit FieldId trace run `52930008326` 4/8; Python bridge run `52930008262` 6/11; LibreOffice UNO run `52930008184` 2/6. No conclusions are claimed for these in-progress runs. The signature/image contract test and FieldId DOM crosswalk had already concluded successfully in this PR wave; Debian package and Ubuntu offline installer were skipped by workflow design.

All binary artifacts remain uninspected; findings above are limited to workflow logs and artifact metadata. Node.js 20, `punycode`, and legacy URL-parser deprecations are maintenance warnings, not test failures.

### Word field refresh / image-field consumer trace — 2026-12-31 PR wave

The Word field print-refresh trace completed successfully on the unchanged code/test tree: run `52930008260`, job `163870227039`, 12/12 steps. Artifact metadata: `emwat-word-field-refresh-trace`, ID `18315796372`, 136,551 bytes (payload not inspected).

The bounded log reports:
- `FillTwinFields` at `0x004C02EC`: one TD32 procedure match and one direct caller.
- `GetXmlFieldInfo` at `0x004BCA88`: one procedure match and three direct callers.
- `FillImageField` at `0x004BC30C`: one procedure match and two direct callers.
- `FillTextField` at `0x004BC980`: one procedure match and nine direct callers.
- `GetDocFieldIndex` at `0x004C0550`: one procedure match and one direct caller.
- `FillMSWFields` at `0x004C009C`: four direct callers in the bounded scan; `AddImagesToDoc` at `0x004C0410`: one; `GetCaptionItemFont` at `0x004C19C0`: one; `FillImgFldsForPrint` at `0x004CCDC8`: one.
- `CollectFieldsSets` at `0x004CB5E4`: five direct callers; `FillPrintDocFields` at `0x004CB638`: two direct callers.
- Collection/result/dispatch slot inventories: Word Fields collection 151 callsites, Word field-result 271, document dispatch 15.
- The selected pointer-reference scans for several methods returned zero (including `GetXmlFieldInfo`, `FillImageField`, `FillTwinFields`, and `GetCaptionItemFont`). This does not negate the direct-call results; it only means the bounded pointer scan did not find address references.

This gives a more focused native field/image consumer call graph, but still does not prove the semantic join between the staged SignData accepted-path ordinal, the Word InlineShape occurrence/range, and a specific Writer graphic anchor. Do not infer image ownership from callsite counts or activate production graphic mutation from this trace alone.

In the same PR wave, the signature/image contract test passed (run `52930008240`, 147 passed); Python bridge passed 576 tests with 20 dependency-light skips and 18 diagnostics (run `52930008262`); LibreOffice UNO passed 56 tests (run `52930008184`); explicit FieldId contract trace completed 9/9 (run `52930008326`). The XML field trace `52930008274` was still running at 9/36, ImageEnIO `52930008206` at 8/20, and StrToAlign `52930008208` at 6/11 at the latest poll.

### Second PR-wave completion: ImageEnIO and StrToAlign/Range — 2026-12-31

Both jobs that were active in the previous checkpoint have now completed successfully on the unchanged code/test tree.

**ImageEnIO / letterImages** — run `52930008206`, job `163870226615`, 21/21 steps. Artifact `18315188640`, `emwat-signData-imageenio-helper-crosswalk`, 631,370 bytes (metadata only; payload not inspected). New bounded log evidence:
- Package-import pointer-reference scans report one match each for selected ImageEnIO methods `TImageEnIO.SetAttachedBitmap`, `TImageEnIO.SaveToFileJpeg`, `TIOParamsVals.SetDpi`, and the constructor; `TImageEnMIO.LoadFromFileAuto`, `GetParams`, and `SaveToFile` each also have one match in their selected scans.
- Decoder target windows were emitted for `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, and `0x00455314`; their bounded PE pointer-reference scans each report zero matches. This does not rule out indirect/runtime dispatch or callers outside the scan.
- The `letterImages` trace emitted separate procedure/caller windows: `0x004A0148` one procedure match/two direct callers; `0x004A017E` one/zero; `0x004A0E88` one/one; `0x004A0BA8` one/one; `0x004A0C08` one/zero. `CreateImageFile` `0x004A0A68` remains one procedure match/one caller.
- `EmbedTextToImage` candidates `0x004AFE88`, `0x004AFEB8`, `0x004AFF08`, and `0x004AFF10` have respectively 1, 7, 2, and 1 direct callers in the bounded scan. The log also emitted JSON-key and log-string address windows but does not disclose their contents; no schema/serialization claim is made.
- The `ScanRequestXML` Word COM slot scan reported 299 callsites. This is a module-wide slot inventory, not a per-image or per-signer join.

**StrToAlign / Word Range** — run `52930008208`, job `163870226752`, 12/12 steps. Artifact `18315736223`, `emwat-signature-strtoalign-range-trace`, 806,974 bytes (metadata only). It reconfirms 85 WordXP Range/TextFrame callsites; `WrapRecord` `0x004C468C` one TD32 match/one direct caller; `0x00403220` zero TD32 matches/three callers; and dynarray typeinfo refs 7/10/4/4 for `StrToAlign`, `TCaptionItem`, `FieldsList`, and `ImgFieldsList`. Additional helper call counts include `0x00403498` 46, `0x004034E8` 80, `0x00403230` 44, `0x00403248` 59, `0x004013D0` 88, `0x00401348` 110, `0x00401240` 208, and `0x00401350` 41. These are broad helper call counts only; they do not assign RTL character semantics, signer ownership, or Writer anchor identity.

The ImageEnIO package references strengthen the existence of the native ImageEnIO/DPI/JPEG path, but do not establish its full rendering contract. The decoder zero-ref scans and JSON-key address windows do not resolve `letterImages` encoding or payload layout. Binary artifact payloads were not opened.

### Clarification from the native ProcessWords trace: character masks and length units

A cross-document consistency check against `WORD-PROCESSWORDS-SIGNDATA-TO-JPEG-SAME-PATH-TRACE-2026-12-28.md` refines two statements in earlier checkpoints:

- `0x00403220` has no TD32 procedure-symbol match, but its import is resolved to `rtl230.bpl!@System@Sysutils@CharInSet`. The two 32-byte `TSysCharSet` masks at `0x004C49AC` and `0x004C49CC` are documented as ASCII letters and ASCII letters-plus-digits-plus-space, respectively. Thus the mask contents are known; what remains unverified is the complete downstream grouping/wrapping effect on Persian/Arabic text, Unicode shaping, and actual caption pixels. Do not describe the character set itself as wholly unknown.
- The native `0x400` qualification is measured in the native UnicodeString/UTF-16 length domain, whereas Python's current `meets_native_minimum_size` uses decoded byte length. It is an explicitly documented proxy, not exact native parity. A future exact implementation must reproduce the native UTF-16 code-unit length and the exact point in the decode/conversion chain at which the gate runs; do not silently switch the threshold or claim equivalence from byte counts.
- `SetFieldValue` (`0x004BFDB0`) is an XML-model string preparation/decoder called by caption/font and field-value paths; it is not the Word COM field writer. Its `urlencoded` and `base64` branches take separate helper chains. The mere branch label `base64` is not proof that the selected native SignData image payload is passed through a particular Base64 decoder. Keep the decoder contract qualification open until the exact same-binary call/data flow is reconciled.

This clarification supersedes any shorthand in earlier progress notes that called the character masks wholly unresolved or described the Python 1024-byte threshold as exact native behavior.

### WrapText byte-classifier consequence — exact behavior clarification

The separate `SIGNDATA-WRAPTEXT-ANSI-CHARSET-CLASSIFIER-2026-12-29.md` supplies a more specific result than the generic helper-count trace:

- At `WrapText` callsites `0x004C4803` and `0x004C48A9`, `0x00403220` is an RTL import of `System.Sysutils.CharInSet(Byte, TSysCharSet)`.
- The caller loads a 16-bit UTF-16 code unit with `movzx eax, word ptr [...]`, but the imported helper accepts a byte. The effective classifier therefore observes the low byte, not the full Unicode code point.
- Set A is ASCII A–Z/a–z; set B is ASCII space, digits, and A–Z/a–z. For example, U+0630 has low byte 0x30 and is classified as an ASCII digit by set B; U+0641 has low byte 0x41 and is classified as an ASCII letter by set A; U+06A9 has low byte 0xA9 and belongs to neither set.

This establishes a native byte-width mismatch and predictable low-byte classifications at those two callsites. It still does not prove the complete line-break result for every caption, bidi shaping, glyph order, or final pixels. A Linux renderer should not blindly copy the truncation behavior: first build a differential corpus and compare native fragment records and output JPEG dimensions/pixels. The native defect may need compatibility reproduction or an intentional corrected behavior, but neither choice is authorized by static evidence alone.

### Critical decoder parity boundary from the completed SetFieldValue trace

The prior exact-head decoder crosswalk contains a more specific completed native trace than the abbreviated notes above. Reconciliation against `PR81-EXACT-HEAD-DECODER-AND-RASTER-CROSSWALK-2026-12-29.md` establishes the following implementation risk:

**URL-form branch (`urlencoded`)**
1. Incoming UnicodeString → AnsiString via `0x004012F8 = LStrFromUStr`.
2. `0x00455314` performs byte-oriented percent/form decoding: `%HH` to a byte, `+` to ASCII space, other bytes copied.
3. AnsiString → UnicodeString via `0x00401348 = UStrFromLStr`.
4. UnicodeString `Trim` via `0x00403268`.
5. UnicodeString → AnsiString again via `LStrFromUStr`; then `0x00401488 = UTF8Decode(AnsiString)` to WideString; then `0x00401350 = UStrFromWStr` to the final UnicodeString.

The active ANSI code page for the AnsiString conversions and malformed UTF-8 behavior remain unresolved. The Python implementation currently uses `unquote_to_bytes(raw_segment.replace("+", " "))` and does not reproduce this full conversion/Trim/UTF8Decode sequence. It is therefore not proven byte- or character-equivalent for non-ASCII inputs.

**Base64 selector branch (`base64`)**
- The native branch at `0x004BFF0C` converts via `WStrFromUStr`, calls `0x00455108 = Emwatutils.StringToWideString(AnsiString)`, then `0x004735D0 = Base64.CalcEncodedSize`, and converts back via `UStrFromLStr`.
- This branch does not show a call to the separately identified Base64Decode wrapper `0x004735C4`. That wrapper is proven on the separate `letterImages` / print-field routes, not on the SignData caption branch.
- Python currently calls `base64.b64decode(..., validate=True)` when the selector is `base64`. That behavior is not yet justified as native SignData parity.

**Length gate**
- The SignData caller measures the final UnicodeString returned by `SetFieldValue` with `0x00401260 = UStrLen` and compares it to `0x400` before `PrintWordDoc`.
- The native gate therefore counts UTF-16/Delphi UnicodeString code units after the full transformation, not Python decoded bytes. Python's `len(payload) >= 1024` remains a proxy only.

Implementation decision: do not change the current decoder or threshold until the active ANSI code page, full URL conversion semantics, Base64-marked SignData branch, and UnicodeString-to-AnsiString file-write representation are closed with boundary fixtures (ASCII, Persian/non-ASCII, percent escapes, plus signs, malformed UTF-8, and Base64-marked values). Keep this as a correctness blocker rather than silently treating the current Python behavior as native-compatible.

### XML trace collection completion — 2026-12-31

The previously active XML trace run `52930008274` has completed successfully (37/37 steps). The job log confirms generation of bounded reports for:
- TWordViewer XML interface-field receiver/implementation windows;
- `GetXmlFieldInfo`, `GetCaptionItemFont`, `PrintWordDoc`, and `SetFieldValue` procedure windows;
- Word `Range` / `InlineShapes.AddPicture` argument and callsite inventory;
- SetFieldValue conversion-helper targets, including `UTF8Decode`, `Trim`, AnsiString/UnicodeString conversion helpers, and the separate Base64-related helpers;
- a raw constant-layout report for `0x004BFEE8`, `0x004BFF0C`, and the ProcessWords character-class masks.

The main artifact is `emwat-signature-xml-trace`, artifact ID `18315387806`, 1,550,249 bytes; intermediate VMT snapshot `18314273764`, 29,607 bytes. Only workflow logs and artifact metadata were reviewed. Artifact payloads—including procedure reports and raw string/constant bytes—were deliberately not downloaded or inspected. Consequently, this run proves the bounded collection completed, not that its generated raw-byte interpretations or all COM/encoding semantics have been independently validated. Do not treat the job's 37/37 success as proof of the unresolved SignData→InlineShape→Writer-anchor join or of decoder parity.


## 2026-12-31 follow-up — active XML trace and decoder test-gap audit

### Exact-head CI refresh

- PR #81 remains open/Draft/unmerged at head `f97e2ad0015bea7cdf089d293c14ea79f1cbf06a` at the time of this checkpoint.
- XML trace run `52936071410`, job `163890436956`, advanced to **27/36 steps**. Step 27, “Trace WordConfig and WordRequest XML field/collection methods”, is active; remaining work includes Word-side image-field dispatch/COM slots, TWordViwer XML field assignment, Range/AddPicture argument preparation, SetFieldValue conversion helpers, and raw XML/tokenizer constant layouts. Job log retrieval currently returns BlobNotFound, so this checkpoint uses job-step metadata only. Do not claim a trace result or artifact until upload/final completion is observed.
- Signature contract tests: 147 passed (run `52936071356`). Dedicated LibreOffice UNO lane: 56 tests passed (run `52936071255`). Python bridge: 576 tests, 20 skipped because optional GTK/LibreOffice integration dependencies are absent in that lane; diagnostics: 18 passed (run `52936071354`). ImageEnIO helper crosswalk: successful (run `52936071324`). Package and offline-installer jobs were skipped.

### Source/test audit — decoder parity remains an explicit coverage gap

Read-only inspection of `word_external_parameters.py` and `test_word_external_parameters.py` confirms the current implementation:

- Base64 mode uses Python `base64.b64decode(..., validate=True)`.
- URL mode uses `unquote_to_bytes(raw_segment.replace("+", " "))`, returning opaque bytes.
- The URL test covers only the ASCII example `A%2BB+C%20D → A+B C D`; the Base64 test covers ASCII payload bytes and 1024/1023-byte thresholds.
- There are no tests in this focused module for Persian/non-ASCII conversion, active ANSI code-page behavior, malformed UTF-8, malformed percent sequences, UnicodeString UTF-16 code-unit threshold boundaries, or the exact native UnicodeString→AnsiString→UTF8Decode conversion chain.

This is a test-coverage observation, not proof that Python's behavior is wrong for every payload. Native helper-body evidence at `0x004735D0` and the distinct `0x004735C4` wrapper still needs same-binary/input-provenance reconciliation. Do not change decoder or threshold based on this audit alone. Add differential fixtures only after the native byte/character conversion is independently resolved.

### Writer/signature safety boundary

The source still keeps raw staged SignData bytes distinct from a rasterized output path; the staged raw file is not accepted as a Writer graphic. The helper requires a distinct `rasterized_path`, and production mapping remains fail-closed pending a same-document ledger across raw split ordinal, accepted path, raster output, Word InlineShape/range, and Writer graphic anchor. `letterImages` remains a separate route. No raw document body or image bytes were inspected.

No runtime source or tests were changed. No package, installer, merge, rebase, or Release was created.


### Parallel trace follow-up — WordXP dispatch and TWordViewer VMT (2026-12-31)

- WordXP document dispatch run `52937681906`, job `163895797401`, completed **10/10**. Logs report 89 bounded GetXml/document-property slot callsites, 26 module-wide document-slot callsites, and 451 direct callsites for selected target `0x0042ABA0`. Selected `0x0042B55C`, `0x0042CA50`, `0x00431454`, and `0x004314D0` each returned zero direct callers in the bounded scan. These are callsite inventories, not semantic proof of the field consumer or image insertion mapping.
- TWordViewer VMT inspection run `52937681893`, job `163895797129`, completed **9/9**. Candidate slot +0x38 targets `0x0F7C0000` and rebased `0x00632DBA` had zero TD32 procedure matches; root-fields helper `0x0044B568` had zero direct callers in the bounded scan. Do not label these as a setter or image insertion method.
- These reports were reviewed through workflow logs only; artifact payloads were not downloaded or inspected. The current XML trace run `52937681869` remains active at 5/36 steps in the latest poll; the earlier run `52936071410` had reached 29/36. No new SignData-to-Writer identity proof is established.


### FieldId trace follow-up — 2026-12-31

- Explicit FieldId contract run `52937681864`, job `163895797159`, completed 9/9; artifact `18317274848`, 242,376 bytes. WordConfig/WordRequest FieldId getter/setter procedures were resolved, while selected direct-caller scans for those accessors returned zero. Generic DOM thunk `0x0044B488` had 123 bounded callers; this is not a FieldId-specific use proof.
- FieldId DOM crosswalk run `52937681907`, job `163895796880`, completed 9/9; artifact `18317773454`, 120,863 bytes. The bounded helper/procedure inventories do not prove a FieldId runtime read/write path into SignData or Word image insertion.
- Only logs and artifact metadata were reviewed. Payloads were not downloaded. No FieldId-based mapping change is justified; retain the existing evidence boundary.


### Exact-HEAD parallel CI continuation — 2026-12-31 (run 5293798xxxx)

This checkpoint supersedes earlier statements in this document about the current XML/UNO workflow state. PR #81 was rechecked at HEAD `73780df64836027f2a303155bc20c0bd14f4f649`, still open, Draft, unmerged. The fresh workflow round for that exact head reports:

- Signature image contract tests: **147 passed** (run `52937980090`).
- Python bridge: **576 tests**, **20 optional LibreOffice-dependent skips** in the generic lane; diagnostics **18 passed** (run `52937980119`). The generic-lane skips are not a failure and are not a substitute for the dedicated UNO result.
- Successful bounded trace/crosswalk runs: ImageEnIO helper crosswalk `52937980132`; StrToAlign/Range `52937980070`; WordXP COM helpers `52937980152`; WordXP document dispatch `52937980083`; Word field refresh `52937980105`; TWordViewer VMT `52937980065`; explicit FieldId contract `52937980176`; FieldId DOM crosswalk `52937980133`.
- The XML field trace `52937980112`, job `163896793142`, remains active in “Trace generic XML DOM thunks and actual IXMLFieldType accessors”. Its later WordConfig/WordRequest, Word-side image dispatch, TWordViwer assignment, Range/AddPicture, SetFieldValue and raw XML/tokenizer steps are still pending. No XML semantic conclusion is claimed.
- Dedicated LibreOffice UNO run `52937980081`, job `163902103284`, successfully installed Writer/Draw/Python UNO and verified the UNO runtime, and is still running the adapter unit and real UNO roundtrip tests. No pass count is claimed until completion.
- Debian package and Ubuntu offline-installer workflows are skipped by design.

Workflow job logs for the active XML and UNO jobs currently return BlobNotFound, so their status is based only on GitHub job/step metadata. Artifact payloads were not downloaded or inspected; only workflow logs and metadata were reviewed. These traces remain bounded inventories and do not prove the same-document SignData segment → native raster output → Word InlineShape/range → Writer graphic anchor identity. Keep production Writer graphic mutation fail-closed, keep `letterImages` separate from SignData, and do not change decoder/threshold semantics without native parity fixtures.

No runtime source or tests changed. No merge, rebase, package, offline installer, or Release was created.


### Dedicated UNO roundtrip completed — 2026-12-31

The exact-head dedicated LibreOffice UNO workflow `52937980081`, job `163902103284`, has now completed **successfully: 56 tests passed in 20.464s**. The job installed LibreOffice Writer, Draw and Python UNO, verified `import uno`, then passed adapter unit tests and real UNO roundtrip/integration tests. Relevant passing cases include Draw UNO RTL-caption signature bitmap rasterization, explicit WordConfig text-range update on a real UNO bookmark, legacy form-protection detection after Writer export, real document flow through the loopback bridge, independent mapping of two cached INCLUDEPICTURE anchors, and blocking partial multi-segment RTL mapping. This proves the tested Writer/UNO mechanics and synthetic fixture behavior only; it does not prove a live Almas SignData-to-Word-InlineShape-to-Writer-anchor identity or pixel parity.

The XML trace `52937980112` / job `163896793142` has advanced through 26 successful steps and is currently active at “Trace WordConfig and WordRequest XML field/collection methods”. The remaining steps include Word-side image-field dispatch/COM slots, TWordViwer XML assignment, Range/AddPicture argument preparation, SetFieldValue conversion, and raw XML/tokenizer layouts. Active job log retrieval returns BlobNotFound; rely on step metadata only. No XML semantic conclusion is claimed yet.

The 56-test UNO result is distinct from the generic Python bridge lane (576 tests, 20 optional LO-dependent skips, plus 18 diagnostics tests). No artifact payload was downloaded or inspected. Production Writer graphic mutation remains fail-closed pending a same-document ordinal ledger and real fixture proof. No runtime source/test change, merge, package, installer, or Release was made.


### XML trace progress update — 2026-12-31

A later metadata poll of XML trace run `52937980112`, job `163896793142`, shows **27 successful steps out of 36**, with “Trace WordConfig and WordRequest XML field/collection methods” still active. Steps 29–33 remain pending: Word-side image-field dispatch/COM slots, TWordViwer XML field assignment, Range/AddPicture argument preparation, SetFieldValue encoding conversion, and raw XML/tokenizer layouts. Do not treat completion of the earlier 27 trace steps as proof of the end-to-end image mapping. Active log retrieval remains unavailable (BlobNotFound); this count is from job metadata.

Documentation updates triggered a new workflow round on the updated PR head `19f4da47952d926b42684fd34e3c502bdf3a079d`. The signature contract tests, Python bridge, ImageEnIO, StrToAlign/Range, WordXP COM/dispatch, Word field refresh, TWordViewer VMT, and FieldId workflows are queued at the last poll; dedicated UNO has no job record yet. The previous exact-head UNO run remains a clean 56/56 pass. Package/offline-installer jobs are skipped by design.



### Exact-HEAD CI and parallel trace refresh — 2026-12-31 (HEAD 386a51d4)

PR #81 was rechecked at HEAD `386a51d4c82f1f46af9103422e0aa34a4759b10b`. It remains open, Draft, and unmerged. Compare against code/test head `5da875ab526d53b6744c190e25e6f29c35a9940a` reports 45 commits ahead, zero behind, and only four documentation files changed in this range.

- Signature image contract tests run `52939977957`: successful.
- Dedicated LibreOffice UNO run `52939977942`, job `163904675743`: **56 tests passed in 18.531s** with Writer, Draw and Python UNO installed. This is synthetic fixture and Writer/UNO mechanics validation, not live Almas SignData-to-Word-InlineShape-to-Writer-anchor identity or pixel parity.
- Python bridge run `52939977912`: **576 tests**, 20 optional LibreOffice-dependent skips; diagnostics **18 passed**. Keep this separate from the dedicated UNO count.
- Word field refresh `52939977902`, WordXP dispatch `52939977974`, WordXP COM helper `52939977917`, ImageEnIO helper crosswalk `52939977960`, StrToAlign/Range trace `52939977978`, explicit FieldId `52939977962`, and FieldId DOM crosswalk `52939978004` completed successfully. Artifacts are recorded by GitHub metadata; no artifact payload was downloaded or inspected. These bounded inventories do not, by themselves, prove segment-to-graphic identity.
- The latest ImageEnIO artifact is `18319992149` (631,370 bytes); StrToAlign/Range artifact is `18318993791` (806,974 bytes); WordXP COM helper artifact is `18320620743` (327,022 bytes).
- XML field trace run `52939977915`, job `163903505837`, remains active at **15/36 completed steps**, currently tracing TDocumentCProperty and XML field VMT accessors. Do not infer completion or semantics from the partial count.
- Debian package and Ubuntu 26.04 offline-installer workflows `52939978003` and `52939977959` are skipped by design.

No runtime source or tests changed in this documentation-only range. No artifact payload, document body, or image bytes were inspected. Preserve fail-closed Writer graphic mutation, the separate `letterImages` route, and the same-document ordinal ledger requirement. No merge, rebase, package, installer, or Release was created.


### Exact-head CI and parallel trace refresh — 2026-12-31 (HEAD 7604a581)

PR #81 was rechecked at HEAD `7604a581e7d19d9181455362dd0ad0c12a1b5be1`; it remains open, Draft and unmerged.

- Focused signature image/Writer mapping contract suite: **147 passed** (run `52943611822`).
- Python bridge: **576 tests passed with 20 optional LibreOffice-dependent skips**; diagnostics **18 passed** (run `52943611843`). These skipped tests are not counted as a dedicated UNO result.
- WordXP COM helper, Word field print-refresh, TWordViewer VMT, WordXP document dispatch, explicit FieldId and FieldId DOM crosswalk runs completed successfully: `52943611846`, `52943611864`, `52943611794`, `52943611802`, `52943611764`, `52943611815`.
- XML field trace `52943611830` is active at XML interface helper import resolution; ImageEnIO crosswalk `52943611845` is active at ImageEnIO construction/processing helpers; StrToAlign/Range trace `52943611800` is active at ProcessWords text measurement/placement. No new semantic result is claimed from these in-progress runs.
- Dedicated UNO run `52943611829` has no job record yet; no result is claimed. Debian package and Ubuntu 26.04 offline-installer workflows `52943611823` and `52943611836` are skipped by design.
- The preceding ImageEnIO/VCL crosswalk `52941974498` completed 20/20 and uploaded artifact `18321026070`. Its bounded VCL230 candidate VMT target sweep did not identify TD32 method names or establish argument semantics, rasterizer pixel parity, or the same-document SignData-to-Writer anchor join. Logs and artifact metadata only were reviewed; payload was not downloaded or inspected.

Production Writer graphic mutation remains fail-closed; `letterImages` remains separate from SignData. The same-document privacy-safe ordinal ledger and real fixture/pixel-parity proof remain open. No runtime source/test change, merge, rebase, package, installer, or Release was made.


### Exact-head parallel trace refresh — 2026-12-31 (HEAD 6b02434b)

PR #81 remains open, Draft and unmerged at HEAD 6b02434bbe325697b0c77bf6666f332c195ed2f0 at the time of this checkpoint.

- Focused signature image/Writer mapping contract tests: **147 passed** (run 52943896132).
- Python bridge: **576 passed, 20 optional LibreOffice-dependent skips**; diagnostics **18 passed** (run 52943896159). The skipped tests are not a dedicated UNO result.
- StrToAlign/ProcessWords text measurement and placement trace completed successfully (run 52943896102, job 163916616150); all 12 reported steps completed. Artifact metadata: 18320762324 (806,974 bytes). Payload not downloaded or inspected; no additional rasterizer semantic or pixel-parity claim is made.
- ImageEnIO/VCL trace run 52943896143, job 163916615148, has 15 completed steps and is active at resolving ImageEnIO/VCL package VMTs from original BPLs. Its separate letterImages producer and the native signText/letterImages decoder crosswalk steps have completed, but no new output-format, page-order, or attachment conclusion is claimed.
- XML trace run 52943896067, job 163916615892, has 16 completed steps and is active at the native Word field-to-InlineShape update pipeline. Remaining steps include Word field update methods, InlineShapes consumers, AddPicture calls, the signData segment-to-temp-file helper, Range bounds and SetFieldValue conversion. No end-to-end mapping conclusion is claimed.
- Dedicated UNO run 52943896157 has no job record; no new UNO result is claimed. Package and Ubuntu offline-installer workflows are skipped by design.
- Active job log retrieval returns BlobNotFound; this checkpoint relies on step metadata. No artifact payload, document body, or image bytes were inspected.

The letterImages route remains separate from signData. Production Writer graphic mutation remains fail-closed pending the same-document raw-split → accepted-path → native raster output → Word InlineShape/range → Writer graphic-anchor identity ledger and real Almas fixture/pixel-parity proof. No runtime source/test changes, merge, rebase, package, installer, or Release were made.

### ImageEnIO/VCL package-local trace completion — 2026-12-31

ImageEnIO/VCL run 52943896143, job 163916615148, completed successfully (21/21 reported steps; artifact 18322005765, 631,370 bytes, SHA-256 45ffb2dfb8f2a0ccf8299c70d44070c46e9bde458a25c7e623b59a34d63d62b5). Logs and artifact metadata only were reviewed; the artifact payload was not downloaded or inspected.

The trace resolved package-local VMT slot targets in the original PKIECtrl23/VCL230 BPLs: TCanvas +0x90 → 0x509705D4, +0x8C → 0x50970810, +0x6C → 0x509703DC, +0x38 → 0x5096FC78; TBitmap +0x6C → 0x50978410 and +0x38 → 0x50977C98. It followed those targets into package-local internal bodies. However, the package scans report no TD32 debug signature, and no indirect import targets were recovered from the candidate VMT methods. Therefore these are resolved VMT target addresses, not confirmed Delphi method names or argument/pixel semantics.

The trace also completed the bounded letterImages procedure/caller inventory (including CreateImageFile helper 0x004A0A68, one matching TD32 procedure and one direct caller) and separate decoder target scans for 0x004735D0, 0x004735C4, 0x0045518C, 0x00455108 and 0x00455314. Pointer-reference scans for those decoder targets returned zero within the bounded PE scan; this does not prove absence of runtime calls or establish that letterImages and SignData share a decoder. Keep the routes separate and do not infer image format/page ordering/Writer attachment from these inventories.

Remaining: recover symbol/semantic names for the package-local VMT methods, prove actual ProcessWords runtime arguments and raster output properties, and establish the same-document SignData path → Word InlineShape → Writer anchor join. No production renderer or Writer mutation was enabled.

### ImageEnIO/VCL and letterImages trace completed — 2026-12-31

Run `52945419286`, job `163921682673`, completed successfully (21/21). Artifact metadata only: `18321214656`, 631,370 bytes, SHA-256 `988ab6bcf1ab41c037b2f935106594ce105f8423a2e03d842fc5433fcd93b40a`; payload not downloaded or inspected.

Additional bounded inventory on this run:
- ProcessWords image-loader helper target `0x00401140`: 42 direct callsites in the bounded scan.
- WordDocument Range wrapper candidate: zero direct callsites in the bounded scan; this does not prove runtime absence.
- `letterImages` helper candidates: `CreateImageFile` at `0x004A0A68` one matching procedure/one caller; candidate addresses `0x004AFE88` one caller, `0x004AFEB8` seven, `0x004AFF08` two, `0x004AFF10` one; separate letterImages candidates `0x004A0148` two callers, `0x004A017E` zero, `0x004A0E88` one, `0x004A0BA8` one, `0x004A0C08` zero. Address-level candidate inventories only; no method/file-format semantics inferred.
- Five decoder pointer scans (targets `0x004735D0`, `0x004735C4`, `0x0045518C`, `0x00455108`, `0x00455314`) again returned zero bounded PE pointer matches.
- Original package VMT slots again resolve to TCanvas `+0x90→0x509705D4`, `+0x8C→0x50970810`, `+0x6C→0x509703DC`, `+0x38→0x5096FC78`; TBitmap `+0x6C→0x50978410`, `+0x38→0x50977C98`. TD32 signatures were not recovered and indirect import targets were not recovered; method names/argument/pixel semantics remain unresolved.

This run strengthens the bounded separation of letterImages helper inventory from SignData ProcessWords/JPEG work. It still does not prove actual runtime arguments, image format, pixel output, per-entry order, or same-document Writer anchor identity. Keep the routes separate and production Writer mutation fail-closed.

## 2026-12-31 XML trace execution closure

The follow-up XML field trace run `52947323923` completed with all 34 steps successful. It generated the SetFieldValue encoding-helper reports (step 32) and raw XML/tokenizer string-constant layout dump (step 33), then uploaded artifact `18323635801` (`emwat-signature-xml-trace`, 1,550,249 bytes; SHA-256 `9583a95757a23910ba2efa94ed45f896817bfce9de35fd96880be5f847f789ea`). Workflow logs report 735 files uploaded. The artifact payload remains uninspected by design; this closes execution only, not review of the generated evidence. No new conclusion about ANSI code page, URL/Base64 decoder parity, malformed UTF-8, or final file-byte encoding is claimed. The same-document occurrence-to-anchor join and Linux rasterizer parity remain open; Writer mutation stays fail-closed.


### PR #81 exact-HEAD XML trace closure — 2026-12-31 (HEAD ff64c88e)

The XML trace run `52949992210` / job `163937000575` completed successfully (37 successful steps, no failures). It generated the Range/AddPicture preparation reports, SetFieldValue helper/caller/PE-target reports, and raw XML/tokenizer constant-layout report; 735 files were uploaded. Artifact `18324750574` is 1,550,249 bytes with SHA-256 `71c6860cc7a775fb88c71bb797e684a493c191d6727ec17743df2e5d421956ee`. Only job logs and artifact metadata were reviewed; payload was not downloaded or inspected.

Bounded helper-caller counts were recorded for follow-up: `0x004012F8=155`, `0x00401348=110`, `0x00401248=71`, `0x00403248=59`, `0x00403268=36`, `0x00401488=3`, `0x00455314=3`, `0x00455108=4`, `0x004551FC=1`, `0x004735C4=3`, `0x004735D0=14`, `0x004738CC=1`. These are static inventory counts only. They do not establish helper semantics, active ANSI code page, URL/Base64 decoder parity, malformed UTF-8 behavior, or exact file-byte representation. Raw constant-layout generation targeted `0x004BFEE8`, `0x004BFF0C`, `0x004C49A8`, `0x004C49AC`, and `0x004C49CC`; generated contents remain unreviewed.

This execution closure does not prove the same-document SignData → ProcessWords → Word InlineShape/Range → Writer anchor identity ledger or rasterizer pixel parity. Writer mutation remains fail-closed. UNO run `52949992204` has no job record yet; package and offline-installer workflows are skipped by design. No merge, rebase, package, installer, or Release.

### Exact-HEAD parallel image/field trace closure — 2027-01-01

On PR #81 HEAD `9528599044d11e6f9ea64d5a49c755f9584dcaf3`, ImageEnIO/VCL job `163943441973` completed 21/21 and uploaded artifact `18324757939` (631,370 bytes; 248 files). The generated VMT/package-import crosswalk is additional static evidence only. The log explicitly reports no indirect import targets recovered from candidate VMT methods; therefore the dynamic ProcessWords SI=-20 target, method name, argument semantics and pixel ownership remain unresolved. No SignData decoder/encoder path is established by this report.

The companion StrToAlign/Range job `163943442462` completed 12/12 and uploaded artifact `18325425309` (806,974 bytes; 129 files), including WrapRecord producer/caller and WordXP Range/TextFrame slot inventories. XML field contract job `163943442158` completed 37/37 and uploaded artifact `18326070806` (1,550,249 bytes; 735 files), including Range/AddPicture argument preparation and SetFieldValue helper/caller inventories. Artifact payloads were not downloaded or inspected; logs and metadata only.

These traces close workflow execution, not same-document image occurrence identity, native rasterizer parity, or encoding/decoder semantics. Maintain route separation (`SignData` versus `letterImages`) and keep production Writer graphic mutation fail-closed until the same-document ordinal join is proven. No package, installer, merge, rebase, or Release.


### Exact-HEAD UNO + signature pipeline validation — 2027-01-01 (PR HEAD a6b231e9)

The exact PR-head validation wave completed successfully for all applicable jobs. Focused signature mapping tests: 147 passed (`164485674499`). Real LibreOffice UNO integration: 56 passed (`164485674789`), including synthetic Draw rasterization with RTL caption, cached INCLUDEPICTURE import, insertion at a named DOCVARIABLE/DocProperty result-end anchor, two-signer independent anchor mapping, rejection of partial multi-segment mapping, and save/reopen checks. Python bridge: 576 tests run, 20 skipped; metadata diagnostics: 18 passed (`164485674583`).

These results establish Writer/UNO operations on synthetic fixtures. They do not establish that a real SignData segment maps to the corresponding native Word InlineShape and then to a Writer graphic anchor in the same document. In particular, the ordinal chain remains unproven:
`raw SignData segment → accepted temporary filename → ProcessWords output → Word InlineShape occurrence/Range → Writer graphic anchor`.

ImageEnIO/VCL trace job `164485674056` completed, but its log explicitly reports no indirect import targets recovered from candidate VMT methods. The ProcessWords dynamic call at `SI=-20` therefore remains unresolved; do not infer method identity, parameter meanings, or pixel ownership from the VMT address inventory. Keep the production path fail-closed.

The separate SetFieldValue and StrToAlign traces completed on this head, but caller inventories do not resolve active ANSI code page, malformed UTF-8 behavior, Base64 selector parity, final file-byte representation, bidi shaping, or native-versus-Linux rasterizer pixel parity. Keep `letterImages` and TIFF/LZW analysis separate from SignData/JPEG.

Only workflow logs and artifact metadata were reviewed. No artifact payloads, document body, or image bytes were inspected. Package/installer workflows were skipped by design; no merge, rebase, package, installer, or Release.


### Dynamic-method table candidate cross-check — 2027-01-01

The ImageEnIO crosswalk on PR head `de9e67f7b71ab365f3f6c5c100d29207d8e322e6` completed successfully with the dynamic-table tracer running without `|| true`. The tracer found one candidate ID `-20` entry in `TImageEnIO` VMT `0x0060C988`, table `0x0060D4DE`, count 17. Raw candidate entry bytes: `EC FF EB FF EA FF`. Parsing as signed WORD ID plus DWORD absolute target yields `-20` and `0xFFEAFFEB`; that target is unmapped in PKIECtrl23. Therefore the current six-byte interpretation does not identify the `CallDynaInst` target. VCL230 had four candidate VMTs but no `-20` match; EmwatMethods and RTL230 had no direct candidates. No indirect import targets were recovered from the candidate VMT methods.

The follow-up commit `66c942c804992e7d899d1e196c843a19bda59fae` adds bounded raw table/window bytes to the CI log so alternative table layouts can be investigated without artifact payload inspection. Its push/PR runs are still in progress. Keep the candidate interpretation unverified and do not infer receiver method semantics or pixel ownership. `letterImages` remains a separate route; production Writer graphic mutation remains fail-closed until the same-document ordinal chain is proven. No artifact payload, document body, or image bytes were inspected.
