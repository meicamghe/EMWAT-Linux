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

This test is gated by EMWAT_RUN_LIBREOFFICE_INTEGRATION=1 and passed in the LibreOffice UNO integration workflow on PR #15 head `b609626e7c201337deb26b5277a08485d6884e8b` (run [49107714001](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49107714001)). This proves repeated update/save/reopen behavior for the fixture-backed recipient, CC, date, registration number, producer, and `letterId` fields. It does not include verified sender/actioner/indexed-signer mappings or prove live-session updates or real Almas persistence.

## Safe next steps

- Run the LibreOffice integration workflow for the repeated-update test. If the second update cannot find the fields, inspect whether the first XTextRange.setString operation replaced the field objects or removed their field codes. Do not change to another setter until the UNO API behavior is proven.
- If the repeated-update test passes, obtain paired sanitized request captures for the first and later Almas calls and compare only field IDs, presence/length/encoding metadata, and target structure. This distinguishes stale request data from missing Writer mapping.
- Add sender/actioner/signer only from exact captured field IDs and verified target mappings; never infer by order, current visible text, or signer index.
- Trace the point at which the final letterId becomes available and verify whether it arrives in the initial request, a subsequent request, or a separate Almas event.
- For save-time spacing, capture exact range start/end, paragraph/run properties, and serialized output before write, after write, after save/export, and after Almas reopens. Do not trim or delete whitespace heuristically.

## Release status

No runtime field-mapping or save-event behavior is changed by this investigation checkpoint. The new test must pass before any implementation change is considered. Real Almas parity remains unverified for role refresh, final registration number assignment, and the post-save line break.


## Confirmed field-loss mechanism and corrective implementation

The first repeated-update UNO regression run failed on the second request simulation: after the first result-text update, save, and reopen, the next application reported no updated result-text fields (the expected four exact targets were absent). This is direct evidence that the old anchor replacement path did not preserve the result-text targets across the document round trip.

The corrective implementation replaces direct XTextRange.setString writes for verified DocInfo.Custom fields with updates to the user-defined document property whose name exactly matches the verified Writer field Name, followed by one Writer field refresh. If that exact property is absent, it is created only after the caller has verified the corresponding DocInfo.Custom field, exact Name, UNO implementation, and anchor snapshot. The code then re-enumerates Writer text fields and confirms that the exact names and implementations remain present. Existing property values and newly created properties are compensated if refresh fails.

The LibreOffice UNO integration workflow passed on commit ec4b7bc49b4ce76ebb0b13bc44c4455237719273 (run 49101670579), including the repeated save/reopen and changed-WordConfig scenario. Follow-up commits tightened the live UNO re-enumeration check and revised unit coverage to assert that anchors are preserved rather than rewritten. CI for the latest branch head is pending; do not treat the earlier passing run as the final branch-wide CI result.

This change covers only exact DocInfo.Custom mappings proven by the existing fixture. It does not yet map sender, actioner, or indexed signer families, and it does not prove that Almas sends an updated WordConfig during an already-open Writer session.


## Latest regression verification — 2026-12-13

The tightened implementation and unit tests at source/test commit 759ac311f3b332d6496eb25f37232c95e83e2309 passed the dedicated LibreOffice UNO integration workflow, run 49101791939. This includes the repeated second-WordConfig update after save/reopen and the second save/reopen persistence check. The Debian package workflow also passed on the same source/test head (run 49101791959). The Python bridge transport and Ubuntu 26.04 offline installer workflows were still pending at the time of this note.

The Python bridge transport workflow also passed on the same source/test head 759ac311f3b332d6496eb25f37232c95e83e2309 (run 49101791944). The Ubuntu 26.04 offline-installer workflow was still building/preparing its offline test images at the time of this update (run 49101791949); no artifact is declared ready until its network-disabled install and UNO ABI checks complete.


## Offline candidate package verification

The Ubuntu 26.04 offline-installer workflow passed on the same source/test head 759ac311f3b332d6496eb25f37232c95e83e2309 (run 49101791949). It completed the dependency-complete bundle build, prepared offline test images, installed in a clean container with networking disabled, verified supported UNO ABI metadata, and uploaded the candidate artifact:

- Artifact: emwat-linux-offline-ubuntu-26.04-amd64
- Artifact ID: 16671061626
- ZIP size: 145,678,441 bytes
- SHA-256: f7254d96590b00eb69be059fbd841e2309f18ceb077e19465626df172c83665d

All four PR workflows passed on that source/test head: Python bridge transport, LibreOffice UNO integration, Debian package lifecycle, and Ubuntu 26.04 offline installer. The artifact is a candidate for the user's next manual Almas test, not a final production release. It was built from source/test commit 759ac311f3b332d6496eb25f37232c95e83e2309; subsequent commits on the branch only updated investigation documentation and PR metadata.
