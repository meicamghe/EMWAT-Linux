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
