# Almas role refresh and final registration investigation — 2026-12-13

## User-observed behavior

The user reports that Almas lets them change the letter producer, recipient, signer, actioner, and sender through selectable options. When a letter is first opened in EMWAT Linux, the selected role information appears in the letter. After save, subsequent changes to those roles no longer update the letter text; it remains fixed at the earlier values.

A letter that already has a registration number displays it. A letter that should receive a new number at final registration does not show the newly assigned number.

The user also reports that saving inserts an unexpected line break/spacing immediately after the letter number and date, resembling an Enter key press.

No paired Almas request/DOCX capture, exact field-code inventory, or pre/post-save screenshots were provided with this report. These observations must not be presented as a proven root cause.

## Current implementation boundary

- One EditWordDocument request carries one parsed WordDocumentConfig.
- LibreOfficeAdapter.open_document applies that request's field values during open.
- The current OnSaveDone/OnSaveAsDone listener snapshots the confirmed saved document. It does not receive updated Almas role selections or a newly assigned registration number, and it does not rerun WordConfig application with a new configuration.
- The existing Writer application fixture proves selected mappings only: Receivers, ccReceivers, LetterRegistrationDate, and LetterRegistrationNo use verified result-text anchor updates; ProduceDate, LetterProducerName, and letterId use the exact custom-property path in that fixture.
- The fixture does not yet prove the Writer target mapping for sender, actioner, or indexed signer fields.

This creates two distinct hypotheses to test, not to conflate:

1. **Second-request refresh:** Almas sends a later EditWordDocument request with updated values. The saved document must preserve the target fields so the next request can update them.
2. **Live-session refresh:** Almas changes selections while the Writer session is still open and expects those changes to appear before save. The current bridge contract has no demonstrated event carrying such updates. Implementing this requires a captured request/event contract, not polling or guessing.

The missing final number may be a later letterId value that is not present in the initial request. letterId is the displayed letter number (top-left after final signature); it must remain distinct from the separate bottom-left letter identifier and from LetterRegistrationNo.

## New regression test

python/tests/test_libreoffice_integration.py now extends the real UNO fixture to:

1. Apply an initial set of recipient, CC, producer, date, registration number, and letterId values.
2. Save and reopen the resulting legacy DOC document.
3. Apply a second WordConfig with changed values, simulating a later Almas request.
4. Assert that result-text targets are still discoverable and both result-text and custom-property paths update the new values.
5. Save/reopen a second time and assert the changed values persist.

This test is gated by EMWAT_RUN_LIBREOFFICE_INTEGRATION=1 and requires the dedicated LibreOffice CI environment. It has not yet been reported as passing. It does not include verified sender/actioner/indexed-signer mappings or prove live-session updates.

## Safe next steps

- Run the LibreOffice integration workflow for the repeated-update test. If the second update cannot find the fields, inspect whether the first XTextRange.setString operation replaced the field objects or removed their field codes. Do not change to another setter until the UNO API behavior is proven.
- If the repeated-update test passes, obtain paired sanitized request captures for the first and later Almas calls and compare only field IDs, presence/length/encoding metadata, and target structure. This distinguishes stale request data from missing Writer mapping.
- Add sender/actioner/signer only from exact captured field IDs and verified target mappings; never infer by order, current visible text, or signer index.
- Trace the point at which the final letterId becomes available and verify whether it arrives in the initial request, a subsequent request, or a separate Almas event.
- For save-time spacing, capture exact range start/end, paragraph/run properties, and serialized output before write, after write, after save/export, and after Almas reopens. Do not trim or delete whitespace heuristically.

## Release status

No runtime field-mapping or save-event behavior is changed by this investigation checkpoint. The new test must pass before any implementation change is considered. Real Almas parity remains unverified for role refresh, final registration number assignment, and the post-save line break.
