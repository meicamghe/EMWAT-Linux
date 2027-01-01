# Two-signer Almas capture: metadata reconciliation — 2026-12-16

## Scope and privacy

This note records only structural metadata from the user's local opt-in capture report and live Word field inspection. It contains no customer document bytes, signature bytes, Base64 values, raw field values, or Almas service address. The raw capture remains local to the Ubuntu machine and must not be committed.

## Evidence supplied

### Live Word inspection (Windows, 2026-12-16)

- Document format: legacy Word `.doc`.
- The document was not opened with the file-level ReadOnly flag, while Word reported `ProtectionType=3` (the separate Word allow-only-reading protection mode).
- Two inline images were present. The user explicitly confirmed that both are signatures belonging to the two signers of this letter.
- The visible body-field inventory included `LetterSignerPer0`, `SignOfSignerStart0`, and `SignOfSignerEnd0`; it did not expose a second numbered signer pair in that listing.
- Header fields `LetterRegistrationNo` and `LetterRegistrationDate` were present.
- Footer field `letterId` was present.
- COM built-in/custom-property enumeration returned blank entries; this is an enumeration limitation and is not evidence that the underlying properties are empty.

### Ubuntu local payload capture report (2026-12-16)

- WordConfig contains 73 fields.
- External image parameter `signData` is bound from image field index 0, field ID `SignsStart†SignsEnd`, MIME family `image/*`, Base64 encryption, separator `&`, and newline concatenation metadata.
- Two decoded `signData` segments were recorded. Their byte lengths were 21,992 and 7,454; both exceed the native 1,024-byte minimum. The payload bytes are intentionally not reproduced here.
- WordConfig image field `SignOfSenderStart†SignOfSenderEnd` at index 1 has a non-empty image value.
- WordConfig image field `SignOfSignerStart0†SignOfSignerEnd0` at index 49 has a non-empty image value.
- `SignOfSignerStart1†SignOfSignerEnd1` at index 50 is empty. The later indexed signer slots are also empty in this capture.
- `extraParameters.json` is an empty object, so this request did not supply `letterImages`.
- `LetterRegistrationNo` and `LetterRegistrationDate` are present in WordConfig. `ProduceDate` and `letterId` are absent from WordConfig.
- No `finalWordBody.bin` was recorded; this capture therefore does not establish a successful final-document return/save roundtrip.

## Reconciliation: facts versus unresolved mapping

The live Word evidence says the two inline images are the two signers' signatures. The WordConfig inventory, however, has populated image values under the sender pair and signer-0 pair, while the signer-1 pair is empty. Separately, `signData` contains two valid-size segments.

These observations are not enough to prove how the native application joins the two segments, the WordConfig image fields, and the two inline Word images. In particular:

- Do not infer that the sender image field is one of the two signer images.
- Do not infer that signData segment 0 or 1 maps to signer slot 0 or 1.
- Do not use image enumeration order, WordConfig field index, or signer index as a mapping key.
- Do not treat the absence of `letterImages` as a missing-signature failure; this capture uses the distinct `signData` path.
- Do not equate `letterId` with `LetterRegistrationNo`. They are separate fields with different document positions and lifecycles.

The mismatch is now a concrete crosswalk question for the paired native fixture, not a reason to synthesize a mapping.

## Implementation implications

1. Keep `signData`, `letterImages`, and direct WordConfig image-field values as separate per-request inputs.
2. Keep the existing strict signData segment decoder and native 1,024-byte threshold; do not broaden it to letterImages.
3. Preserve the metadata-only diagnostics boundary. Never include image bytes or field text in reports.
4. Keep Writer image application disabled unless the exact native field/graphic association is proven for the same document.
5. Keep read-only/protected-letter handling separate from image decoding. Word `ProtectionType=3` is not the same signal as the file-open `ReadOnly` flag or EMWAT's `status` field.
6. Treat the absent final Word body as an incomplete roundtrip observation, not as evidence of a failed or successful Almas save.

## Next evidence gate

Use the existing reverse-engineering trace to resolve the actual two-segment `signData` to native field-pair relationship and the `FillImageField` / caption path. The required proof must be based on the same captured document's WordConfig and Writer field/anchor catalog, with both signers distinguishable by native field identity. Only then add staging/application code and fixture-backed tests.

## Acceptance still open

- Both signer signatures appear in their correct positions after open, save, reopen, and Almas return.
- A separate unsigned letter remains unsigned; no image or number leaks across sessions.
- `letterId` and `LetterRegistrationNo` retain their distinct meanings and positions.
- Protected view-only letters open without an edit-time password prompt and remain unmodified until an explicit edit attempt.
- Final Word bytes are captured and compared for a confirmed roundtrip.


## 2026-12-26 clarification — semantic identity of the two images

The user clarified that the two inline images in the original letter are the signatures of the two signers; do not interpret the labels `SignOfSender` and `SignOfSigner0` as proof that the first image is a sender signature and the second is a signer signature. Preserve the two field identities as technical identifiers only. Determine which signer each image belongs to from the same-document `fieldId` / `signText` metadata and exact Word/Writer field-anchor mapping, never from image order or the field label alone.
