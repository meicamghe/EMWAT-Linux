# Windows live Word capture — 2026-12-16 16:25 UTC

## Capture identity

- Capture ID: `20261216T162524Z_7fa1d2c353c949e8ba276d0458eeeb4d`
- Local session ID: `K51aok4G63quU40vYevZ_jhsH3MBiJJ-`
- Captured: `2026-12-16T16:25:24.481471+00:00`
- The capture report was privacy-safe; this note intentionally omits raw Word/signature payloads and letter content.

## Captured request artifacts

| Artifact | Observation |
|---|---|
| `extraParameters.json` | Present; empty JSON object |
| `signData.txt` | Present; 39,265 bytes |
| `wordBody.bin` | Present; 880,128 bytes |
| `wordConfig.b64` | Present; 59,384 bytes |
| `finalWordBody.bin` | Absent |
| `letterImages` | Not present in the capture |

The signData payload uses external field ID `SignsStart†SignsEnd`, field index 0,
parameter ID `signData`, MIME type `image/*`, Base64 encryption, ampersand
separator, and newline concatenation. Two decoded segments were recovered:
21,992 bytes and 7,454 bytes. Both exceed the native minimum-size guard.

## WordConfig inventory

The decoded WordConfig contains 73 fields. Relevant non-empty image fields:

- `SignOfSenderStart†SignOfSenderEnd`, field index 1.
- `SignOfSignerStart0†SignOfSignerEnd0`, field index 49.

`SignOfSignerStart1†SignOfSignerEnd1`, field index 50, is empty. Signer slots
2–19 are also empty. `ShamsQRcodeStart†ShamsQRcodeEnd` and `shamsBarcode`
are empty. `LetterRegistrationNo` and `LetterRegistrationDate` are present;
`ProduceDate` is absent. `letterId` is absent from WordConfig.

## Paired Windows Word observation

The matching live Word inspection reported:

- The document was opened for editing (`ReadOnly=False`).
- Word `ProtectionType=3`, which is the read-only protection mode; this is
  distinct from the file-open ReadOnly flag.
- Two inline images were present.
- The user explicitly confirmed that both inline images are signatures of the
  two signers, not a sender signature plus one signer signature.
- Header/footer inspection found distinct letter registration metadata and a
  separate footer `letterId`.

The exact visible field values and document content are deliberately excluded.

## Conclusions — what is and is not proven

1. This transaction contains two signer signature images in the Word document
   and two decoded signData segments.
2. The WordConfig image fields show one populated sender image field and one
   populated signer-0 image field, while signer-1 is empty.
3. These counts and positions do **not** prove which signData segment maps to
   which WordConfig field or inline Word image. Do not infer the mapping from
   order, index, segment length, or count.
4. `letterId` and `LetterRegistrationNo` are separate fields with separate
   positions/lifecycles. They must not be conflated.
5. `letterImages` is a separate auxiliary image-list/TIFF path; its absence
   here does not explain the signData-to-inline-image mapping.
6. No `finalWordBody.bin` was captured, so this transaction does not establish
   the final Windows return/save transformation.

## Implementation boundary

Do not add automatic Writer signature insertion from this capture alone.
The existing Linux image inventory remains diagnostic; the exact native
field-to-image target association is still unproven.

The next acceptable evidence is a paired, sanitized Windows fixture that
captures the actual target field and image bytes at the native insertion call,
with a known-good final Word document. Prefer one controlled signer/image
variation at a time so sender, signer-0, signer-1, and signData paths can be
distinguished without positional assumptions.


## Crosswalk to the native signature-image path

The checked-in native traces further constrain how this capture must be
interpreted:

1. `TScanDocument.PerformMethod` retrieves `letterImages` and `signData`
   as separate request parameters. The capture has `signData` but no
   `letterImages`; the two paths must not be conflated.
2. `GetDocFieldIndex` classifies signature end markers and requires a
   corresponding twin field before `AddImagesToDoc` continues.
3. `AddImagesToDoc` filters image MIME fields and calls
   `GetCaptionItemFont`. For `paramId=signData`, the caption item supplies
   the field-name candidate and separator; the native routine splits segments,
   applies `SetFieldValue` decoding, and enforces the 1,024-byte minimum.
4. Accepted segments pass through the native temporary-JPG and image-list
   pipeline (`PrintWordDoc`, `MakeImageList`, `AddImageToDoc`). The precise
   final Word insertion/anchor operation remains unresolved.
5. The separate `FillTextField → FillImageField` route can write a generated
   path through a `TDocumentCProperty` mapping or `Field.Result.Text`; it is
   not proof of direct inline-picture insertion.

The present capture does not include the native caption-item field names,
the temporary image paths, or the final returned Word document. Therefore,
even with two signer images and two decoded segments, the exact association
between segment 0/1, the populated WordConfig image fields, and the two Word
inline images remains unknown. No assignment by count, order, index, or byte
length is justified.

Detailed native evidence:
- [WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md](WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md)
- [WORD-SIGNATURE-IMAGE-PIPELINE-TRACE-2026-12-10.md](WORD-SIGNATURE-IMAGE-PIPELINE-TRACE-2026-12-10.md)
- [PRINT-WORKER-TIFF-SIGNDATA-CROSSWALK-2026-11-28.md](PRINT-WORKER-TIFF-SIGNDATA-CROSSWALK-2026-11-28.md)
