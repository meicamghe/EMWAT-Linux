# Live Almas test report — 2026-12-13

## User-observed result after installing the current candidate bundle

The user reported the following manual test outcomes:

- Test 1: OK.
- Test 2: OK.
- Test 3: OK.
- Test 4: OK; the recipient field now displays correctly.
- Editing a user-created letter and registering/saving its changes now stores the edited information correctly. The user explicitly contrasted this with the previous test, where edits did not persist correctly.
- The user also reports that one or two other previously observed issues are now resolved, but has not yet identified them individually. Do not mark unspecified issues as individually verified.

These are valuable live-environment observations, but they are user-reported manual acceptance, not automated CI evidence. The exact document IDs, field values, and Almas request/response payloads were not captured in this report.

## Newly observed post-save layout regression

After changing a document and registering/saving it, the user observed:

1. The letter number and date no longer remain in their expected positions; they appear to have moved/wrapped onto a line below.
2. The letter number and date previously displayed correctly, but after this save path their visual direction/order appears right-to-left.
3. Signature images still do not display.

Treat the first two as one related but not yet diagnosed layout regression. Potential areas to inspect include the affected Writer text-field anchor, its paragraph properties (ParaAdjust, WritingMode, ParaLastLineAdjust, ParaExpandSingleWord), character-level bidi controls, and the exact pre-save/post-save field strings and document round-trip. Do not apply a blanket right-align, left-align, RTL/LTR, or date-string reversal without evidence. Preserve the native distinction between the letter number (letterId) and separate registration fields.

## Required regression procedure

Use a sanitized reproducible letter and capture both the pre-edit and post-save states:

- screenshot or rendered-page comparison showing the date and letter number positions;
- exact field IDs and sanitized field values before and after save;
- paragraph and character direction metadata for both anchors;
- whether the regression occurs immediately after the bridge writes fields, after Writer save/export, or only after Almas reopens the returned document;
- close/reopen result, so transient display and persisted layout are distinguished.

Add a UNO integration regression fixture for the confirmed layout behavior before changing paragraph formatting code. The fixture must include Persian/RTL content, date and letter number in their expected header positions, an edit/save/reopen cycle, and assertions that the values remain on the intended line and in the intended order.

## Signature status

Signature rendering remains unresolved. Do not bind Image1 or any other image field to a signer by guess. The existing diagnostics do not provide a verified non-empty signData/letterImages payload and exact signer-to-image target mapping. Continue with payload grammar, staging/lifetime, target-frame mapping, and save/reopen investigation separately from the text-layout regression.

## Release interpretation

- Recipient display: user-reported fixed in the current candidate.
- User-created letter edit/register/save: user-reported working in the current candidate.
- Date/letter-number post-save layout and direction: newly reported regression; open.
- Signature image rendering: still open.
- This candidate is not a final release until these regressions and the other existing release gates pass.

## Code-path hypothesis found during follow-up audit

The current implementation contains an explicit component-reversal transform for exactly these field IDs: LetterRegistrationDate, LetterRegistrationNo, and ProduceDate. When its native-compatibility gate is enabled, slash- or hyphen-separated components are reversed (for example, 1405/09/30 becomes 30/09/1405). The gate is currently approximated from Writer custom-property names by looking for RtlDate; it is not a byte-for-byte reconstruction of the native Windows runtime dictionary. This makes the transform/gate a concrete candidate to inspect for the newly reported date/number order change, but does not prove it was enabled in the user's tested document. Inspect the new open diagnostics for gate state/source and exact sanitized input/output values before changing the transform. Do not remove the Windows-compatibility behavior globally or assume a visual bidi issue is the same as component reversal.

The line-wrap/line-break symptom is separate until evidence shows otherwise. The range writer uses XTextRange.setString on verified anchors; inspect whether this changes run-level formatting, paragraph boundaries, or adjacent text in the actual imported letter. The current metadata-only inspector records paragraph adjustment and writing mode but not character-level bidi controls or a rendered before/after comparison.


## Confirmed value-order regression and conservative code correction

The user confirmed that the numeric components themselves are reversed (for example, 1405/09/30 becomes 30/09/1405), not merely displayed in a different visual direction. The code audit found the exact transform that performs this reversal. Its production gate was inferred from the presence of RtlDate in LibreOffice Writer's imported custom-property list, which is not proven equivalent to the native Windows runtime dictionary. The conservative correction is to stop enabling this transform from that unverified proxy and leave the source value unchanged until the exact native gate is observable. The standalone transform helper and its unit coverage remain available for future evidence-backed compatibility work. This change does not address the separate line-wrap/layout symptom or signature rendering.
