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
