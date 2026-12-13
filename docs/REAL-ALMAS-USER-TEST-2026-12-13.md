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
