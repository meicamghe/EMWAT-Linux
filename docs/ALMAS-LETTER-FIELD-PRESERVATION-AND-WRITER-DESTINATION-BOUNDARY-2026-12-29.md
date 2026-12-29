# Almas letter-field preservation and destination boundary — 2026-12-29

## Purpose

Record the current exact-name contract for values supplied by Almas. This is a preservation/classification contract, not a claim that every field is already applied to the LibreOffice Writer body or mapped to a visible Writer control.

## Exact field families present in the implementation catalog

| Almas data | Exact field IDs / family | Current classification |
|---|---|---|
| Subject | `LetterSubject` | `letter_content` |
| Recipient | `Receivers`, `ReceiverDeps`, `ReceiverCeremonialUnits` | `recipient_metadata` |
| Copy recipients | `ccReceivers`, `ccReceiverDeps`, `ccReceiverCeremonialUnits` | `cc_metadata` |
| Sender | `LetterSenderName`, `LetterSenderDep`, `LetterSenderAddress`, `LetterSenderUnit`, `LetterSenderUnitCode`, `LetterSenderIndexUnit` | sender metadata/contact |
| Producer | `LetterProducerName`, `LetterProducerDep`, `LetterProducerUnit`, `LetterProducerUnitCode`, producer phone fields | producer metadata/contact |
| Signer metadata | `LetterSignerDepN`, `LetterSignerPerN`, `LetterSignerUnitN`, `LetterSignerIndexUnitN`, `SignNumberOfSignerN`, `BehalfNameOfSignerN` | six indexed signer metadata families |
| External signature parameter | `SignsStart†SignsEnd` | external signature parameter; not signer identity |

The catalog recognizes 40 exact base IDs plus six indexed signer metadata families. It deliberately does not classify `SignOfSignerStartN†SignOfSignerEndN` as signer identity. Numeric suffixes on technical twin markers are not proof of signer ownership.

## Native Word destination behavior proven by the current contract tests

The compatibility function `native_fill_image_field_destination` records this exact native branch:

1. `Receivers`, `ReceiverDeps`, `ccReceivers`, and `ccReceiverDeps` always target `Field.Result.Text`.
2. Other field IDs target `CustomDocumentProperties[field_id]` only when that exact case-sensitive key exists in the native runtime dictionary.
3. Otherwise, other fields target `Field.Result.Text`.

The tests separately verify that `ReceiverCeremonialUnits` and `ccReceiverCeremonialUnits` follow exact custom-property presence, rather than the four-ID recipient/CC exception.

This describes the native Word destination branch only. It does not prove which Writer UNO object receives a value, nor does it mean the Writer destination is safe to mutate without its own verified mapping.

## Values and metadata that must remain distinct

- Preserve raw field text and every original XML attribute; the WordConfig parser keeps field values opaque and does not URL/Base64-decode them as ordinary letter text.
- Preserve `mimetype`, `encryption`, `separator`, `concater`, and `concator` independently. The signData decoder consumes the verified encryption and separator inputs; the similarly named concatenation attributes are not interchangeable.
- Preserve font name/style/size properties in their exact source representation. Caption font metadata (`FontNameRTL/LTR`, `FontStyleRTL/LTR`, `FontSizeRTL/LTR`) belongs to the signature-caption path. Its presence does not establish body-letter font application.
- Subject, recipient, actioner, copy recipients, signers, and sender must not be synthesized from neighboring fields or inferred by visual order.

## Explicitly unresolved mappings

- **Actioner:** the supplied actioner field's exact native identifier and consumer are not yet proven. Do not equate actioner with `LetterProducer*` merely because the latter contains producer metadata.
- **Writer body font:** XML style property accessors establish that style data exists, but do not yet prove the actual consumer applies those values to Writer paragraphs/runs.
- **Complete Writer destinations:** native Word branch behavior is not equivalent to a proven Writer field/control destination for every family.
- **Signer-to-image:** indexed signer metadata and technical signature twin markers remain separate. No image may be assigned to a signer from suffix, order, index, dimensions, or proximity alone.

## Safe next implementation boundary

Keep exact Almas values intact in the intermediate model and surface unresolved fields explicitly. Add or enable Writer destination logic only when a same-document fixture proves the exact source field, target Writer object/range, and required formatting behavior. Ambiguous or missing evidence must produce no mutation.

## Source files and tests

- `python/src/emwat_linux/emwat_field_catalog.py`
- `python/src/emwat_linux/native_field_target_semantics.py`
- `python/src/emwat_linux/word_config.py`
- `python/src/emwat_linux/word_external_parameters.py`
- `python/tests/test_emwat_field_catalog.py`
- `python/tests/test_native_field_target_semantics.py`

No final package, installer, release, or PR merge is part of this work.
