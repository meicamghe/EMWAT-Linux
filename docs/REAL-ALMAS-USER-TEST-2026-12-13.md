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


## Follow-up live test report — role selections, final registration, and save spacing

After the preceding candidate package test, the user completed the report with these additional observations:

- Almas provides selectable values for the letter producer, recipient, signer, actioner, and sender.
- When the letter is first opened in EMWAT Linux, the role information is displayed in the letter.
- After saving, the letter text no longer reflects subsequent changes to those selected roles; the displayed text remains fixed at the earlier values.
- A letter that already has a registration number displays that existing number. For a letter that should receive its number at final registration, the new number is not inserted.
- Saving also inserts an unexpected line break/spacing immediately after the letter number and date (the user described it as resembling an Enter key press).

These are user-observed behaviors. No paired request captures, matching DOCX files, field-code snapshots, or before/after screenshots were supplied in this report, so the exact cause and affected field IDs are not yet proven.

## Required distinction for role and registration updates

The current bridge parses one immutable wordConfig per EditWordDocument request. The LibreOffice session applies that request's fields during document opening. Its save listener currently captures the confirmed saved document; it does not receive a new Almas role selection or a new registration number and does not rerun the WordConfig field application with changed values.

Therefore, two scenarios must be distinguished before changing runtime behavior:

1. Almas sends a second EditWordDocument request with updated role/registration values after the previous save. The returned document must retain the field targets so the next request can update them.
2. Almas expects the already-open Writer session to receive role/registration changes while it remains open. The current request/session contract has no demonstrated update event carrying those new values; a live-update protocol must be evidenced before implementing one.

The absence of a newly assigned number may similarly mean that the final letterId value is only available in a later request. Keep letterId (the displayed letter number) distinct from the separate bottom-left letter identifier and from LetterRegistrationNo.

## Regression test added

The LibreOffice integration fixture now exercises a second wordConfig application against the saved-and-reopened document, with changed recipient/CC, producer, date, registration number, and letterId values. It checks that the result-text targets remain discoverable, that the changed values replace the earlier values, and that a second save/reopen preserves them. This is a targeted Writer regression test; it does not yet include verified sender, actioner, or indexed signer field IDs and does not establish Almas live-session event semantics.

The test is CI-gated on the dedicated LibreOffice integration environment. Until that workflow passes and a real paired Almas request/DOCX capture is available, this is a test addition and investigation checkpoint—not a claimed runtime fix.

## Save-time spacing regression

The unexpected line break after date/number is tracked separately from numeric component order and from role refresh. Capture the exact anchor range boundaries and paragraph/run properties before the write, immediately after the write, after Writer save/export, and after the next Almas reopen. Do not trim or normalize whitespace globally, delete paragraph breaks heuristically, or alter the RTL paragraph layout without a reproducible fixture.
