# Word field and signature image integration — implementation workstream (2026-12-16)

## Scope

Complete the production path from EditWordDocument inputs and WordConfig fields to Writer text/image anchors. Do not infer image targets from signer order, image order, field-name similarity, or visual position.

## Verified baseline at integration/reconcile-main-20261215

- Current integration head: `9db95e905b3df7444b300328afe1bb96cef8aebb`.
- `parse_editword_request()` decodes `wordConfig` and `wordBody`, preserves `signData` and other outer parameters, and resolves exact `paramId` references.
- `decode_external_parameter_segments()` implements the evidenced Base64/URL-decoding rules, preserves segment order and reports the native 1,024-byte threshold.
- `inspect_word_assets()` decodes inline Base64 image fields and inventories 20 signer metadata slots. External image references are currently recorded as unresolved metadata.
- `build_writer_graphic_updates()` and `apply_writer_graphic_updates()` can update existing named Writer graphics transactionally, but require an explicit field-index-to-graphic-name map.
- `LibreOfficeAdapter._capture_word_writer_evidence()` inventories assets and Writer structure for diagnostics. `open_document()` explicitly leaves image/signData fields untouched.
- The request parser documents that `letterImages` remains opaque because its native file-list/TIFF grammar is distinct from `signData`.
- Current CI success for native image core does not prove the full EditWordDocument-to-Writer signature path.

## Safety boundary

The missing production-critical fact is the exact relationship between native image payloads and Writer graphic anchors. The current evidence does not establish a general field-index-to-Writer-name mapping. Therefore no automatic insertion/replacement is permitted yet.

In particular:
- A `SignsStart†SignsEnd` field pair must not be assumed to map to a particular signer slot without native evidence.
- `signData` segment order alone is not proof of signer identity.
- Empty image data is not a delete instruction.
- A missing signature image must not cause another signer's image to be displayed.
- Image bytes and raw external parameters must never be written to diagnostics, logs, reprs or exception text.

## Implementation slices

### I1 — payload pipeline

- Pass the exact request external-parameter bindings into the asset inventory stage.
- Decode only supported `signData` references using the existing bounded decoder.
- Preserve source field index, parameter ID, segment index, MIME type and payload size.
- Enforce per-image and aggregate decoded-byte bounds before allocating/staging.
- Keep `letterImages` explicitly unresolved until its native grammar is documented and tested.
- Ensure duplicate references cannot multiply memory use or create ambiguous payload ownership.

### I2 — native-to-Writer anchor crosswalk

- Use the existing native traces and captured Windows/Almas fixtures to identify exact target anchors.
- Distinguish the general `SignsStart/SignsEnd` pair from indexed `SignOfSignerStartN/SignOfSignerEndN` fields.
- Verify zero, one and multiple signers, missing image payloads, and signer metadata without images.
- Record only the evidence-backed mapping contract; ambiguous cases remain untouched and produce a value-free diagnostic code.

### I3 — safe Writer application

- Apply only to existing, uniquely identified Writer graphic objects or verified text/field anchors.
- Validate every target before the first mutation.
- Preserve frame/anchor geometry and rollback all prior changes if any update fails.
- Keep image updates inside the owning document session and its private work directory.
- Integrate with editable/read-only policy; read-only letters remain byte-preserving and are never mutated.

### I4 — field parity

- Complete exact text field mapping for registration date, registration number, letter ID, recipient and signer names.
- Preserve the distinct meaning and placement of letter number and letter ID.
- Apply date transformations only when the native runtime gate is proven; do not reverse date strings based solely on Windows examples.
- Verify RTL paragraph/run properties for recipient and signer names instead of inserting line breaks or changing text content.
- Refresh Writer fields only after verified updates.

## Required fixtures and tests

- Windows-good and Linux-bad samples supplied by the user, with source image presence and resulting Writer graphic inventory.
- Complete letter with two signer images.
- Letter with signer names but no image.
- Letter with one signer and no second signer.
- General `signData` field and indexed signer image fields.
- `letterImages` fixture including its real list/TIFF representation before implementing that decoder.
- Duplicate field IDs, duplicate target names, empty payload, unsupported MIME, malformed Base64, oversized image and aggregate-size overflow.
- Rollback test where the second graphic update fails.
- Read-only letter must remain unchanged byte-for-byte.

## Release gate

Do not claim signature image parity until the payload pipeline, evidence-backed anchor crosswalk, Writer application, rollback behavior and all fixtures pass on Ubuntu 26.04 with the supplied Almas letters. Do not invent a target map to make the visible symptom disappear.
