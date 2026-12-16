# Two-Signer Letter: Live Word Capture Evidence (2026-12-16)

## Purpose

Record a user-provided live Microsoft Word capture from a letter opened through Almas/EMWAT, together with the user's explicit clarification that **both inline images in this document are signatures of the letter's two signers**.

This is a fixture observation for the Word-field and signature-image workstream. It is not a claim that Linux signature insertion is implemented or that the native payload-to-field mapping is fully reverse-engineered.

## Capture provenance and document state

The user supplied the output of the PowerShell live Word capture script:

- Capture timestamp: `2026-12-16 15:33:54`
- Document filename: `efg266141358292.doc`
- Word format value: `0` (legacy `.doc` format in this capture)
- `ReadOnly = False`
- `ProtectionType = 3` (`wdAllowOnlyReading`)

The document was open in Word after being launched from Almas/EMWAT. No source document or signature image payload is included in this repository.

## Observed Word fields

The document body contained 12 `DOCPROPERTY` fields:

| Field | Captured result / state |
|---|---|
| `Receivers` | Recipient text present; field locked |
| `LetterSubject` | `آمار` |
| `LetterSenderUnit` | `اداره كل فلان` |
| `LetterSenderName` | `اصغر فرهادی` |
| `SenderSignerBehalfName` | empty |
| `LetterSignerPer0` | `علي نصیریان` |
| `BehalfNameOfSigner0` | empty |
| `SignOfSenderStart` | whitespace result |
| `SignOfSenderEnd` | empty; field locked |
| `SignOfSignerStart0` | whitespace result |
| `SignOfSignerEnd0` | empty; field locked |
| `ccReceivers` | empty; field locked |

All listed fields were reported by Word as field type `85` (`wdFieldDocProperty`). The capture's `Locked` flags varied by field; this is field-level locking and must not be conflated with document protection.

## Header and footer properties

Section 1, primary header:

- `LetterRegistrationNo` = `976219/1405`
- `LetterRegistrationDate` = `08/09/1405`
- `HasAppendix` = `ندارد`
- `Priority` = `عادي`
- `Classification` = `عادي`

Section 1, primary footer:

- `letterId` = `17357352`

This capture again demonstrates that `LetterRegistrationNo` and `letterId` are distinct Word properties in distinct document regions. Do not merge or alias them in the Linux implementation.

## Inline image evidence and user clarification

Word reported exactly two inline images in the document:

| Image | Word type | Width | Height |
|---|---:|---:|---:|
| InlineShape #1 | 3 | 70.8 | 53.4 |
| InlineShape #2 | 3 | 82.2 | 48 |

The user explicitly clarified: **both images are signatures of the two signers of this letter**.

Interpretation:

- The two inline images must be treated as two signer signatures for this fixture.
- They are not to be classified as one sender signature plus one signer signature.
- This user-provided semantic identification is authoritative for the fixture's interpretation.
- The capture does not establish which exact image belongs to which named signer, nor the native segment/field/anchor relationship for either image.
- The capture does not establish that the two inline images correspond one-to-one with `SignOfSignerStart0/SignOfSignerEnd0` and a presumed `Signer1` pair. No second numbered signer field pair was present in the captured body-field list.

No floating shapes were reported. The primary header/footer ranges contained the properties listed above; no fields or inline shapes were reported in the other header/footer variants.

## Protection interpretation

The capture reports `ProtectionType = 3`, which is Word's `wdAllowOnlyReading` protection mode, while `ReadOnly = False`. Preserve these as two separate observations. Do not infer that the document is unprotected from `ReadOnly = False`, and do not infer that the file handle is opened read-only solely from `ProtectionType = 3`.

This is consistent with the project requirement to distinguish document editing protection from the read-only flag on the opened document.

## Implementation and test implications

1. Add a two-signer fixture expectation: this document contains two inline signature images, both belonging to signers.
2. Keep the sender-signature field family separate from signer-signature field families. The presence of `SignOfSenderStart/End` in the template does not reclassify either of these two images as a sender signature.
3. Do not assume signer numbering or synthesize a second pair from the two-image count. Determine the actual signer field IDs and image-to-field mapping from further native evidence or a richer live capture.
4. Preserve field-aware selection. Never map image #1/#2 to Word fields by enumeration order, `Image1` naming, or guessed array indices.
5. Keep `LetterRegistrationNo` and `letterId` as separate properties.
6. Keep document protection state and `ReadOnly` state separate.
7. Do not claim that the current Linux Writer path inserts these signature images. Existing `signData` and `letterImages` processing boundaries remain separate; `letterImages` grammar and exact image-to-Writer destination mapping remain unresolved.

## Evidence classification

### Directly observed in the supplied capture

- One live `.doc` document opened in Word through the Almas/EMWAT workflow.
- Twelve body `DOCPROPERTY` fields with the names/results/states listed above.
- Five primary-header fields and one primary-footer field.
- Two inline images, both Word type 3, with the captured dimensions.
- `ReadOnly = False` and `ProtectionType = 3`.

### Explicit user clarification

- Both inline images are signatures of the two signers of this letter.

### Not yet proven

- Which image belongs to which signer.
- The second signer's exact WordConfig/DOCPROPERTY field identifier.
- The mapping from native `signData` segments or `letterImages` entries to either inline image.
- The exact Writer graphic anchor and insertion operation required for parity.
- Whether the capture's blank Built-in/Custom Document Properties section reflects genuinely empty collections; the previous PowerShell COM enumeration emitted blank names/values and should be treated as an extraction-method limitation until corrected.

## Privacy

The original document, signature payloads, and full letter text are intentionally not stored here. The captured sample contains personal and business text; only the minimum field evidence needed for engineering analysis is recorded.
