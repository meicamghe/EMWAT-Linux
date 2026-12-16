# Two-signer live Word capture — sanitized evidence (2026-12-16)

## Purpose

Record the live Microsoft Word observations supplied by the user and the
explicit clarification that **both inline images are signatures of the two
signers**. This is fixture evidence only; it does not prove Linux signature
insertion or the native payload-to-field mapping.

## Document state

- Capture date: 2026-12-16 (exact time and document filename omitted).
- Legacy Word `.doc` format.
- `ReadOnly = False`.
- `ProtectionType = 3` (`wdAllowOnlyReading`).

Keep the file-open read-only flag separate from Word's document protection
mode. Neither value can be used as a substitute for the other.

## Body fields

Word reported 12 body `DOCPROPERTY` fields, all type 85
(`wdFieldDocProperty`). The observed families included:

- `Receivers`: recipient text present; field locked.
- `LetterSubject`: populated (value intentionally omitted).
- `LetterSenderUnit`: populated (value intentionally omitted).
- `LetterSenderName`: populated (value intentionally omitted).
- `SenderSignerBehalfName`: empty.
- `LetterSignerPer0`: populated (value intentionally omitted).
- `BehalfNameOfSigner0`: empty.
- `SignOfSenderStart`: whitespace result.
- `SignOfSenderEnd`: empty; field locked.
- `SignOfSignerStart0`: whitespace result.
- `SignOfSignerEnd0`: empty; field locked.
- `ccReceivers`: empty; field locked.

Field-level `Locked` flags are not document-level protection. The body
capture did not expose a second indexed signer field pair; do not synthesize
one from the fact that two inline images exist.

## Header and footer properties

The primary header contained `LetterRegistrationNo`,
`LetterRegistrationDate`, `HasAppendix`, `Priority`, and
`Classification`. Values are omitted. The primary footer contained
`letterId`; its value is omitted.

`LetterRegistrationNo` and `letterId` are distinct Word properties in
different document regions. Do not alias them in the Linux implementation.

## Inline image evidence

Word reported two inline images, both type 3:

| Image | Width | Height |
|---|---:|---:|
| InlineShape #1 | 70.8 | 53.4 |
| InlineShape #2 | 82.2 | 48 |

The user explicitly clarified that **both images are signatures of the two
signers**, not a sender signature plus one signer signature.

The capture does not establish which exact image belongs to which named
signer, the second signer's exact WordConfig field identifier, or the native
segment/field/anchor relationship for either image. Do not map by image
enumeration order, field order, count, visual position, or guessed indices.

## Implementation implications

1. Keep sender-signature and signer-signature field families separate.
2. Do not infer a second numbered signer field from the two-image count.
3. Keep `LetterRegistrationNo` and `letterId` distinct.
4. Keep `ProtectionType` and `ReadOnly` distinct.
5. Keep `signData` and `letterImages` as separate input channels.
6. Do not claim Writer signature-image parity until the native-to-Writer
   anchor crosswalk is established and tested.
7. Do not log or commit raw document bodies, image bytes, signature payloads,
   personal names, letter identifiers, or full letter text.

## Evidence classification

**Directly observed:** one live legacy Word document; 12 body
`DOCPROPERTY` fields; five primary-header properties; one primary-footer
property; two inline images with the dimensions above; `ReadOnly = False`
and `ProtectionType = 3`.

**Explicit user clarification:** both inline images are the signatures of the
two signers.

**Not proven:** image-to-signer identity; second signer's exact field ID;
mapping from native `signData` segments or `letterImages` to either inline
image; exact Writer graphic anchor and insertion operation.

## Privacy

The source document, file name, names, identifiers, full text and signature
payloads are intentionally excluded. Only the minimum structural evidence
needed for implementation is retained.
