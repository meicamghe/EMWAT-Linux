# Native Word signature-image path: reverse-engineering trace (2026-12-10)

## Scope

This note records static evidence from `EmwatMethods.bpl1` for the image/signature path relevant to the Linux Almas letter that opens without its signature image. It does not claim that a particular Writer graphic object is the signature, and it does not prescribe a guessed production mapping.

## Confirmed call chain

1. `TWordViwer.GetDocFieldIndex` starts at VA `0x004C0550` (procedure range `0x004C0550–0x004C1793`). It enumerates Word fields and resolves the field-code identifiers.
2. In the twin-field branch, after `FillTwinFields` finds the opposite member, `GetDocFieldIndex` calls `AddImagesToDoc` at VA `0x004C0A5D`.
3. `TWordViwer.AddImagesToDoc` is VA `0x004C0410`. It reads the XML field MIME type, checks for the image MIME family (`image/*`), and calls `GetCaptionItemFont` at VA `0x004C048C`.
4. `TWordViwer.GetCaptionItemFont` is VA `0x004C19C0`. It has a special `signData` path that reads the viewer's `+0xF4` member, processes the supplied field/caption data, and searches the image/caption list for `signText`.
5. The same procedure has an image-buffer length gate at `0x400` (1024 characters): shorter content follows an invalid-image-format diagnostic branch; sufficiently long content calls `CreateTiff.PrintWordDoc` at VA `0x004C17CC`.
6. The procedure records the number of generated image files and validates that each expected `ImageFiles[...] ` path exists. The native log strings include `ValidateImage FAILED` and `[AddImagesToDoc]. Image file not found.`
7. `GetCaptionItemFont` also calls `FillMSWFields` at VA `0x004C2294`. `FillMSWFields` (VA `0x004C009C`) builds the viewer's internal arrays at offsets `+0xE8` and `+0xEC`; this is field/index bookkeeping, not by itself proof of a final Word picture insertion.

## Twin-field and Writer evidence

- `FillTwinFields` (VA `0x004C02EC`) scans Word fields and calls `FindFieldInActivefields` (VA `0x004BC170`) to find the opposite member.
- The Linux diagnostic JSON for the supplied letter lists 24 image fields. Index 0 is `SignsStart†SignsEnd` with external parameter `signData`; other image entries include `SignOfSenderStart†SignOfSenderEnd`, `ShamsQRcodeStart†ShamsQRcodeEnd`, `shamsBarcode`, and the numbered `SignOfSignerStartN†SignOfSignerEndN` family.
- Writer inventory lists one graphic object named `Image1`. Its identity as the signature has not been established. The image mapper has no confirmed field-to-graphic candidate, so mapping by order (for example, assigning the first payload to `Image1`) would be unsafe.
- `StrToAlign` at VA `0x004C2EFC` is a string-to-alignment helper called from the caption path; it is not the image payload decoder.

## What this proves — and what it does not

The native image route is not just a direct text-field write. It depends on twin Word fields, the image MIME type, `signData`/caption processing, a generated image-file stage, and an existence check. The current Linux open path inventories the request and Writer structures but does not yet execute this native image-generation/field-association sequence.

The supplied JSON deliberately omits image bytes, field values, and request payloads. Therefore it cannot tell whether `signData` was absent, present but too short/invalid, converted to a file that later went missing, or successfully prepared but not attached to the Writer target. The next diagnostic records only image-payload presence/length and the presence/length of the external `signData` parameter—never its contents.

For the three affected text fields, the next diagnostic also records only whether `LetterRegistrationDate`, `LetterRegistrationNo`, and `ProduceDate` have raw WordConfig text and its character count. It keeps `letterId` separate. A separate exact-name custom-property candidate list is diagnostic only; it does not apply values or infer a property-order mapping.

## Safety gate

No image-to-`Image1` mapping, date normalization, or property-index join is introduced by this trace. Production behavior remains unchanged until a real Almas fixture or equivalent runtime evidence confirms the exact destination and transformation rules.


## Confirmed native pipeline from the focused helper trace

The latest trace adds the following concrete behavior:

1. `GetDocFieldIndex` uses the regular expression
   `^sign.*end[0-2]?[0-9]?$` while enumerating Word fields. Matching end-marker
   fields are skipped by the ordinary business-field path. The configuration
   carries explicit start/end pairs separated by `†`; Linux diagnostics now
   expose the two names separately.
2. `AddImagesToDoc` filters for image MIME types and calls
   `GetCaptionItemFont`. For the special `paramId=signData`, that method uses
   the external parameter rather than the ordinary field value.
3. The caption item supplies a `separator`; native code repeatedly locates
   it with Delphi `System.Pos` and removes each consumed segment with
   `System.UStrDelete`. This is equivalent to splitting the parameter by the
   exact separator.
4. `SetFieldValue` compares the `encryption` value case-insensitively.
   `urlencoded` uses the native percent decoder, including conversion of
   literal `+` to a space. `base64` uses the Base64 decoder. The Linux helper
   now implements these two verified modes and preserves each decoded segment
   as bytes without serializing those bytes into diagnostics.
5. The native image path rejects decoded segments shorter than 1024 bytes.
   The corrected path trace establishes that each decoded segment is a
   path/name string consumed by `IG_load_file(path)`, not raw image bytes to
   be written as a temporary JPG. `ProcessWords` then performs the
   DPI-aware caption rasterization and saves the generated captioned image
   as JPEG. The path producer, source-file staging location and lifetime
   remain unresolved.
6. `FillTextField` dispatches to `FillImageField` for an empty descriptor
   and when the descriptor type compares equal to `text/plain`; a non-empty,
   non-`text/plain` descriptor skips that call. `FillImageField` has separate
   custom-document-property and Word Field/Result paths, and can write a
   supplied image path through the `TDocumentCProperty` mapping or
   `Field.Result.Text`. This is not the `AddImagesToDoc`/`GetCaptionItemFont`
   open-time image pipeline and is not proof of direct inline-picture
   insertion. The focused trace did **not** establish an
   `InlineShapes.AddPicture` or `Document.Range` insertion call. The
   `TWordDocument.Range` wrappers inspected in this trace had no direct
   callers. Therefore the Linux implementation must not treat this helper as
   the missing signature-picture insertion routine.
7. `GetDocFieldName` calls `FillPrintOptionForm` and
   `FillPrintDocFields`, then enumerates keys in the native
   `TDocumentCProperty` dictionary. Presence of the exact key `RtlDate`
   enables the special date/number transform flag. This runtime key set is
   not proven equivalent to WordConfig IDs or LibreOffice's custom-property
   list; the Linux date transform remains gated until that key-set mapping is
   established.

### Remaining proof before wiring image insertion

- Match each start/end marker pair to the actual Writer text-field/graphic
  anchor in the same opened document.
- Confirm whether the existing `Image1` is the signature target or an
  unrelated embedded graphic; use its anchor type, dimensions, visibility,
  and anchor text-length metadata.
- Confirm the exact custom-property/field-result target used for each start
  marker before applying decoded JPG paths.
- Keep the 1024-byte check and decoder status visible in metadata-only
  diagnostics; never include decoded bytes, raw URL, or document text.

## Linux decoder parity correction — 2026-12-10

The external-parameter Base64 decoder previously stripped leading/trailing
whitespace from each segment before decoding. The native SetFieldValue / Base64
helper uses a strict lookup path and the field decoder already records that
whitespace is not normalized. The external-parameter path now passes the
segment unchanged to strict Base64 decoding; a regression test rejects a
whitespace-prefixed segment.

This aligns decoding behavior only. It does not yet execute the native
temporary-JPG / ImageEn / field-result pipeline or identify the Writer target.

## Complete native open-time branch trace — 2026-12-10

The focused trace now decodes the complete `GetDocFieldIndex` procedure
(`0x004C0550`, 4,676 bytes), `FillTwinFields` (`0x004C02EC`),
`AddImagesToDoc` (`0x004C0410`, 320 bytes), and
`GetCaptionItemFont` (`0x004C19C0`, 4,448 bytes).

Observed control flow:

1. `GetDocFieldIndex` enumerates Word fields and inspects their field-code
   text. It uses the `^sign.*end[0-2]?[0-9]?$` pattern while classifying
   signature end markers.
2. In the image branch it calls `FillTwinFields` to locate a corresponding
   field later in the Word Fields collection. A positive match is required
   before it calls `AddImagesToDoc`.
3. `AddImagesToDoc` checks the XML field MIME value against `image/*`; only
   then does it call `GetCaptionItemFont`.
4. `GetCaptionItemFont` recognizes the `signData` field name and reads the
   viewer's `+0xF4` sign-data value for that case. It splits the data into
   segments, sends each segment through the native field-value decoder, and
   rejects decoded segments shorter than `0x400` (1,024) bytes.
5. Each accepted decoded segment is a path/name string passed to
   `IG_load_file(path)`; it is not raw image-file bytes and must not be
   written directly to a temporary `.jpg`. The generated captioned output is
   a separate stage: `ProcessWords` resizes the bitmap canvas, sets output
   DPI, and saves JPEG through `TImageEnIO.SaveToFileJpeg`. The source path
   producer and file lifetime remain unresolved.

The native trace also contains explicit messages for invalid image-buffer
length, created-image count, missing image files, and successful image-add
completion. The separate `FillTextField` -> `FillImageField` path is not the
same direct call path as `GetDocFieldIndex` -> `AddImagesToDoc`; do not merge
the two when reproducing open-time behavior.

The exact final Word insertion/anchor operation is still not established by
the direct-call trace. No direct `InlineShapes.AddPicture` string/call was
identified, and the Linux `Image1` graphic object is not yet proven to be the
native `signData` output. Therefore no positional or first-image mapping has
been added to production code.

## Linux diagnostic refinement — 2026-12-10

The metadata-only Writer image inventory now reports whether both members of
each `Start†End` image-field pair are present as actual `DocInfo.Custom`
fields. It also recognizes exact anchor markers for sender fields and
indexed signer fields (for example, `signer_start_0`) and can report a
read-only candidate from a graphic object's anchor marker. A generic
`signer_start` marker is not assigned to an indexed signer field, and a
single graphic cannot be assigned to multiple fields. These are diagnostic
candidates only; the adapter still does not apply image updates automatically.

## Request-parameter handoff — 2026-12-10

The full `TScanDocument.PerformMethod` trace (`0x005EE82C`) establishes four
separate request keys: `wordConfig`, `wordBody`, `letterImages`, and
`signData`. At this layer, `wordConfig` and `wordBody` are Base64-decoded;
`letterImages` and `signData` are passed as raw strings to
`TWordViwer.LoadDocument` (`0x004B7724`).

`LoadDocument` stores the `signData` argument at `TWordViwer +0xF4`
(instruction `0x004B7902`); `GetCaptionItemFont` later reads that same field.
This confirms the complete `signData` handoff rather than inferring it from
field names alone.

`letterImages` is a distinct path. `LoadDocument` passes it to helper
`0x004A0148`, which parses it as JSON and iterates an image array, returning a
list that is passed to a document-wrapper method through VMT slot `+0x68`.
The exact per-item schema and final placement behavior are not yet resolved.
A separate `CreateImageFile` helper (`0x004A0C08`) calls the Base64 decoder
and writes image bytes to a file, but the direct call scan found no direct
callers; its exact linkage to the `letterImages` list remains unproven.

The Linux request parser already preserves `letterImages` in
`extra_parameters`, but the open path does not render it. The diagnostic now
records only whether `letterImages` was supplied and its character count;
its raw value and image bytes remain excluded. Neither image source is
currently applied to Writer until the document anchor mapping is verified.
