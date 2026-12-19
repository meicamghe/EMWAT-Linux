# EMWAT Library evidence reconciliation — 2026-12-19

## Purpose

Reconcile the currently available personal Library evidence with the integration
candidate before making any new production mapping changes. This is a
documentation-only checkpoint. It does not claim that signature images are
now inserted or that any release gate has passed.

## Sources reviewed

The Library search found and reviewed relevant portions of:

- `EmwatMethods-Strings.txt`
- `WORD-FIELD-ORCHESTRATION-TRACE-2026-12-08.md`
- `EMWAT-WORD-FIELD-ORCHESTRATION-SECOND-PASS-2026-12-08.md`
- `open-20261201T140549-21efc58fc77f.json`
- `open-20261210T114934-f10c07954644.json`
- Windows diagnostic reports dated 2026-12-16.

The two Windows diagnostic reports are environment/process inventories. They
explicitly did not collect document text, field values, custom-property values,
image bytes or signatures. Their legacy `.doc` package inspection did not
produce a structural DOCX inspection. They are not same-document field/image
fixtures.

## Confirmed native evidence

### Text and property destinations

The native string table contains separate messages for values stored in
`CustomDocumentProperties` and values stored in `Field.Result.Text`. The
field-orchestration trace confirms that these are distinct destination paths.
Name matching is case-insensitive, and the missing-index sentinel `0xFF`
must remain distinct from index zero.

The JSON inspection artifacts expose many custom-property candidates,
including `LetterRegistrationNo`, `LetterRegistrationDate`, `Receivers`,
`ccReceivers`, and `letterId`. The 2026-12-01 artifact reports 198 custom
properties and also reports that property/config counts do not match and
property-order equivalence is unverified. Therefore its indices are evidence
for inventory only, not a safe positional mapping.

Keep `letterId` separate from `LetterRegistrationNo`. Do not infer the
destination of a date or number from array position or display position.

### Image and signature paths

The native string table independently confirms the existence of:

- `FillImageField`
- `GetImagesFromXML`
- `CreateImageFile`
- `AddImagesToDoc`
- `AddImageToDoc`
- `MakeImageList`
- `signText`

The native trace establishes that `TScanDocument.PerformMethod` receives
`wordConfig`, `wordBody`, `letterImages`, and `signData` as four separate
inputs. The `letterImages` path and `signData` path must not be conflated.

The more recent native trace establishes that decoded `signData` segments are
path/string candidates consumed by ImageGear `IG_load_file(path)`; they are
not proven image-file byte buffers. The Windows path encoding, producer,
staging directory and lifetime remain unknown.

The `letterImages` path uses a separate image-list/TIFF/print-worker route.
Its exact item grammar and the generated TIFF attachment relationship remain
unproven. Do not Base64-decode `letterImages` using the `signData` rules.

Native code also contains a no-sign-data branch that calls the image-field
clearing routine. This is not permission to clear Linux Writer graphics when
an external parameter is absent: the Linux adapter still needs the exact
native destination and request-state semantics before doing so.

## Existing Linux implementation checkpoint

The integration candidate already contains the independently implementable
payload-integrity slice merged through PR #73 and its CI evidence in PR #74:

- supported image MIME types are checked against actual byte signatures;
- the complete batch is validated before UNO graphic access or mutation;
- invalid or mismatched payloads fail closed;
- external `signData` references are rejected by the inline-image update
  builder instead of being treated as image bytes;
- Writer graphic updates retain transactional rollback.

This is a payload-safety gate, not signature-image parity. The diagnostic
candidate matcher remains read-only. No automatic field-index-to-graphic-name
mapping is authorized by the current evidence.

## What the Library does not currently prove

The search did not locate a complete, same-document set containing all of:

1. Sanitized source Word document bytes for a specific letter.
2. The exact `wordConfig` and matching `wordBody` for those bytes.
3. The exact outer `signData` and `letterImages` values used for that
   document (stored securely; diagnostics should expose metadata only).
4. The known-good final document saved by Windows EMWAT for that same letter.
5. The corresponding Writer catalog from opening the same source document,
   including text fields, custom properties, graphic names, anchor metadata,
   dimensions and relevant nearby marker information.

The existing two-signer capture establishes that two signer records can be
present. It does not by itself prove which decoded path or image belongs to
which Writer graphic anchor. Do not infer signer identity from segment order,
field order, image enumeration order, payload size or visual position.

## Next implementation sequence

1. Preserve the current fail-closed payload validator and read-only candidate
   inventory. Do not enable guessed mappings.
2. Extend the fixture/crosswalk test harness so a mapping row must identify
   the same-document source field index and ID, parameter ID, segment index,
   native decoded path identity, native target Word field, imported Writer
   anchor/graphic identity, and expected Windows result.
3. Require a one-to-one mapping. Reject missing, duplicate, ambiguous or
   cross-document evidence. Empty data must not delete an existing graphic.
4. Add fixtures for zero, one and two signers, including a signer with text but
   no image. Verify that one signer's image can never populate another
   signer's anchor.
5. Only after the crosswalk is proven, add a narrowly scoped Writer application
   adapter and UNO tests for geometry preservation, rollback, protected
   documents and byte-preserving read-only sessions.

## Independent workstreams

The primary-profile architecture, protected-document handling and Recovery
retention/session safety remain separate workstreams. Their changes must not be
mixed into the image mapping change. Existing PRs and their exact-head CI
results must be checked before any integration action. Do not merge the
central integration PR or publish an installer based only on hosted CI.

## Decision

The Library provides substantial native reverse-engineering evidence and
confirms the separation of text/property, `signData`, and `letterImages`
paths. It does not provide the same-document crosswalk required to authorize
automatic signature insertion. The safe progress now is to build and enforce
that crosswalk contract, not to guess a target graphic or modify production
documents.
