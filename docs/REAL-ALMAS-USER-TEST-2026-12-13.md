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

## User-reported acceptance update — 2026-12-13 (latest clarification)

This section records the user's latest clarifications after earlier live-test notes. It supersedes conflicting interpretations above without deleting historical observations.

### Service startup and readiness — OPEN
- After installation and a full system restart, the service appears to run, but the EMWAT/Almas bridge is not operational/ready immediately.
- Manually running `systemctl --user restart emwat-linux-bridge.service` makes it work correctly.
- This is not simply an inactive-unit issue. Acceptance must verify actual bridge readiness and a successful Almas-facing request after boot/login, not just `Active (running)` or an open port.
- Investigate user-session/DBus environment import, XDG autostart ordering, systemd user-manager activation and startup races. Do not enable lingering or run the bridge as root as a shortcut.

### Management window and recovery — OPEN / NOT ACCEPTED
- The user expects the Linux EMWAT management window, but reports it is absent after installation. The user suspects an installer error; causation is not confirmed.
- A supplied installation log showed `Local: 13: Syntax error: end of file unexpected (expecting "fi")`. Reproduce the exact script/helper and correlate it with the missing launcher/window before attributing cause.
- The management window must expose service status/operations and a recovery list for recent edited letters.
- Recovery must preserve copies of recent edited letters when final save fails, list recoveries, allow explicit restore, avoid silently overwriting the original, and retain snapshots until successful final save is established or the user explicitly discards them.
- Existing recovery store/controller and picker UX documents do not prove the installed window or end-user recovery flow is present.

### Word/Writer field clarification
- `letterId` is the upper-left letter number, shown after final signing/registration according to the user's workflow.
- `LetterRegistrationNo` is a different identifier displayed at the bottom-left. Never treat it as an alias for `letterId`.
- The user now says bottom-left `LetterRegistrationNo` currently appears correct, subject to final save/reopen verification. Do not list it as a confirmed defect; retain it as a regression check.
- Other concerns remain open unless individually confirmed: date and upper-left number placement/order after save; unexpected line break/spacing after date/number; recipient wrapping/layout; refresh of producer/recipient/signer/actioner/sender selections; LibreOffice close/exit behavior; preservation of Word field anchors and formatting.
- Keep role-refresh and LibreOffice-not-closing symptoms separate. The latest role-refresh run was described as a test of role refresh; it does not resolve or explain the separate close/exit report.
- Read-only letters must open without a password, remain uneditable, and request a password only when the user attempts an edit. Do not bypass protection or make read-only letters editable.
- Signature/image behavior remains separate. Earlier diagnostics did not prove a non-empty image payload or exact signer-to-image mapping; do not infer a signature from a generic Writer image object.

### Product priority and delivery gate
1. Word/Writer correctness and real Almas round-trip are highest priority.
2. Service readiness after boot/login and the management/recovery window are release-critical.
3. Printer/scanner work is lower priority.
4. Do not provide another Linux package until at least half of the user-listed issues are fixed and verified by actual tests. CI-only, docs-only or static-analysis progress does not count.
5. Keep candidate packages and stacked PRs non-production; do not merge/publish as a substitute for manual acceptance.

### Evidence discipline
Classify every item as implemented, automated-test verified, CI verified on an exact commit, user-observed in a live Almas session, or open/unverified. A synthetic Writer test is not live Almas acceptance. `Active` is not bridge readiness. A designed picker is not an installed management window.