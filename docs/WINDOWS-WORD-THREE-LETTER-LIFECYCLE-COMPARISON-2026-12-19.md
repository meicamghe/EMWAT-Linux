# Windows Word capture comparison — three letter lifecycle states (2026-12-19)

## Purpose and evidence boundary

This note records the user's clarification and the structural findings from three metadata-only Windows Word capture reports. It does not contain letter bodies, signature bytes, personal names, registration values, or document identifiers.

The reports describe Word-side document state after Almas/EMWAT opened the documents. They do not capture the actual Almas-to-EMWAT request payload or the EMWAT-to-Almas response. They are evidence of the resulting Word document structure only.

## Corrected lifecycle classification

The third sample was authored by the user and had **not yet reached final signing** when captured. It must be treated as an unsigned draft, not as a finalized letter that happens to lack signature images.

| Sample | User-confirmed state | Word protection metadata | Body fields | Inline images | Floating images | Registration metadata |
|---|---|---:|---:|---:|---:|---|
| A | Read-only letter; no signature image | ReadOnly=False, ProtectionType=3 | 7 | 0 | 0 | Registration number and date populated |
| B | Read-only, signed letter; signature images present | ReadOnly=False, ProtectionType=3 | 12 | 2 | 0 | Registration number and date populated |
| C | User-authored draft; final signing not yet completed | ReadOnly=False, ProtectionType=1 | 11 | 0 | 0 | Registration number and date blank |

ReadOnly=False is the Word object's property and must not be interpreted as proof that the Almas letter is editable. ProtectionType is recorded as raw Word metadata; it is not, by itself, a complete description of Almas permissions or lifecycle state.

## User-confirmed finalization and signature-mode rule

The user has now clarified the actual Almas workflow rule: **when a letter is finalized, if its signature mode is configured as an image signature, the signature image is inserted and the letter becomes read-only.** This is stronger evidence than the earlier three-sample correlation and changes how the states must be interpreted.

Consequences:
- Finalization and signature mode are separate conditions. Image presence is expected only when the letter reaches finalization **and** the applicable signature mode is image-based.
- A finalized read-only letter without an image is not necessarily a failure: its signature mode may not be image-based (or it may have a different signer/signature configuration).
- An unsigned draft has no final-signature image yet, even if its template already contains `SignOf...` fields.
- The read-only transition is part of the finalization behavior described by the user; do not infer it from Word's `ReadOnly` property alone. Preserve the observed Almas behavior and separately inspect Word protection metadata.
- Implementation must not insert images based solely on `SignOf...` field presence. It must use the actual finalization/signature-mode data from the same document/request once that boundary is instrumented.

Accordingly, sample A (finalized/read-only, no image) and sample B (finalized/read-only, two images) should be treated as two finalized outcomes with potentially different signature modes/configurations. Sample C remains an unfinalized user-authored draft.

## Findings supported by the captures

1. **The presence of the four SignOf... body fields is not sufficient to predict signature images.** Samples B and C both contain the four sign-related fields, while only B contains inline images. Sample A has neither those four fields nor inline images.
2. **Signature images are consistent with the finalized signed sample, not with the unsigned draft.** This is a lifecycle correlation across these three samples, not proof of the exact insertion trigger or data path.
3. **Registration metadata is distinct from the persistent letter identifier.** Sample C has a letter identifier in the footer while its registration number and date are blank. A missing registration number/date must not be treated as a missing letter identity.
4. **The three states must remain separate in implementation and testing:**
   - draft / not finally signed;
   - finalized read-only letter without signature images;
   - finalized signed read-only letter with signature images.
5. The capture script's repeated empty-looking Property[] / CustomProperty[] entries in Samples B and C are malformed report output, not reliable evidence that the underlying properties are empty. These lines must not be used to infer missing Word properties.
6. Changes in Word's Saved flag during capture are not, on their own, proof that the user edited the letter.

## Engineering implications

- Keep signature-image handling independent from generic SignOf... field discovery. Do not synthesize or insert an image merely because sign fields exist.
- Do not infer signer-to-image mapping from image order, field index, signer slot, or data from another document.
- Do not populate blank registration fields in a draft from another letter or from cached cross-document state.
- Preserve the letter identifier independently of registration number/date.
- Keep protection detection separate from lifecycle classification. A draft's ProtectionType=1 does not mean it is finalized, and ProtectionType=3 plus ReadOnly=False does not establish that Almas permits editing.
- The exact trigger and source for signature image insertion remain unresolved. The native request/response boundary and same-document source-to-Word graphic crosswalk are still required before implementing a mapping.

## Remaining evidence needed

1. If practical, capture the same draft immediately before and after its actual final-signing action, recording the selected signature mode and the read-only transition, to verify the precise field and image changes.
2. For the signed sample, correlate the same document's native input/temporary image source, image metadata, Word field/anchor, and final Word graphic. Keep raw documents and signature bytes local; share metadata-only evidence.
3. Instrument the actual EMWAT request handler and response serialization to record Almas-to-EMWAT ingress and EMWAT-to-Almas egress. Word COM snapshots alone cannot provide these.
4. Keep each open document in an independent capture session and finalize its report when that document closes, so multiple simultaneously open letters cannot be mixed.

## Status

- **Confirmed by user:** Sample C is user-authored and was not finally signed at capture time. On finalization, an image is inserted when the selected signature mode is image-based, and the letter becomes read-only.
- **Observed in reports:** the structural counts and metadata summarized above.
- **Supported interpretation:** the three samples represent different letter lifecycle states.
- **Not yet proven:** the exact native signature-mode/request fields, image source and signer-to-image mapping, and actual Almas/EMWAT request-response contents.
