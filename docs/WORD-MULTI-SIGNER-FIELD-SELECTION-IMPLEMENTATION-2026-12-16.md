# Multi-signer Word field selection and Linux diagnostics (2026-12-16)

## Purpose

Record the native signature-field selection rule and the corresponding safe Linux diagnostic improvements made after the live Word capture of a letter containing two signer signature images.

## Evidence

The native trace in `WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md` records:

- `TWordViwer.FillImgFldsForPrint` selects sign-end Word fields with the exact regular expression `^sign.*end[0-2]?[0-9]?$`.
- The same path has a separate `SignsArea` branch and iterates configured Word fields; it is not based on image enumeration order.
- `FillImageField` receives the target Word `Field`, the document, a UnicodeString, a `TStringList` of image paths, and numeric arguments.
- The sample WordConfig fixture previously analyzed had active sender and signer-0 pairs. That older fixture does not establish that all real letters use only signer index 0.

The 2026-12-16 live Word capture reported two inline images. The user explicitly clarified that **both images are signatures of the two signers of that letter**. The capture showed `SignOfSignerStart0` and `SignOfSignerEnd0` in the visible Word body fields, but did not expose a second numbered field pair in that body-field listing.

## Changes in this PR

### Dynamic signer-pair diagnostics

`local_diagnostics.py` now discovers all explicitly numbered `SignOfSignerStartN` and `SignOfSignerEndN` field IDs present in WordConfig. It retains index 0 as an explicit absent/present baseline for older templates, and keeps the sender pair separate.

Only presence, indices, and boolean content-presence metadata are recorded. Field values are never serialized.

### Native sign-end field inventory

`image_mapping.py` now reports the WordConfig image-field indices whose parsed field members match the native sign-end selection expression. The result is a diagnostic inventory only. It does not assign an image payload or Writer graphic to a signer.

## Why this is not yet image insertion

The native selection expression tells us which Word fields are candidates for the signature image path. It does not, by itself, identify which of the two observed inline images or which `signData` segment belongs to each signer. The existing native trace also distinguishes `signData` from `letterImages`, and the latter remains a separate image-file/TIFF staging path.

Accordingly, this PR deliberately does not:

- infer signer count from inline-image count;
- map image #1 or image #2 by enumeration order;
- guess a second signer field ID when it is absent from the captured WordConfig;
- decode `letterImages` using the `signData` Base64 rules;
- insert signature images into Writer or claim visual parity.

## Tests

Regression coverage verifies:

- multiple explicitly numbered signer pairs, including sparse indices;
- incomplete start/end pairs;
- field-value privacy in diagnostic output;
- native sign-end candidate selection for sender and multiple signer indices;
- no automatic image-to-signer or Writer-graphic assignment from that inventory.

## Next implementation gate

The remaining safe route to actual insertion is to obtain a fixture-correlated WordConfig + live Writer catalog for a two-signer letter and trace the native `FillTextField`/image-path result sufficiently to identify the exact image-path-to-sign-end-field relationship. Until that is proven, insertion by order or guessed field ID would risk swapping the signers' signatures.
