# Immediate Recovery baseline and confirmed-save capture — 2026-12-13

## Previous gap

The adapter created a Recovery session and wrote an initial post-field-fill Word copy to its private working directory, but did not publish that copy into the Recovery store. The first store snapshot was created only when the periodic worker ran. A short session or an early LibreOffice failure could therefore leave no recoverable catalog entry.

## Candidate correction

- Immediately after the initial post-WordConfig document is exported and validated, save those bytes into the owner-only Recovery store.
- After each confirmed Writer save event, update the Recovery snapshot from the newly confirmed saved Word copy.
- Preserve the existing periodic snapshot worker for dirty in-session edits between saves.
- If the separate Recovery store update fails after a confirmed Writer save, retain the successful saved-document state and record the Recovery error; do not misreport the Word save as failed.
- If the initial baseline cannot be published, opening fails safely and the incomplete Recovery session is cleaned up.

## Tests

- Unit coverage verifies a confirmed save refreshes the Recovery store and that a failed export preserves the previous Recovery snapshot.
- The real LibreOffice UNO integration test checks that a baseline exists immediately after open, before waiting for the periodic interval, and that a confirmed save refreshes the stored bytes.
- Successful final export still removes the Recovery session; failed or interrupted workflows must retain snapshots when one exists.

## Acceptance boundary

These tests validate store lifecycle and Writer integration in CI. They do not prove the installed GTK Recovery picker, crash recovery on the user's Ubuntu VM, or real Almas save/return behavior. Target acceptance must open a real letter, edit it, force an interrupted/failed final save, verify it appears in the installed Recovery window, restore to a new path without overwriting the original, and confirm the snapshot remains until successful final save or explicit user discard.

The candidate is Draft and stacked on the GTK/systemd management branch. No final package is approved.


## CI update — 2026-12-13

PR #18 latest head `86ca87b91ad858d00c8d2c895c91e5a8c228bb` has the Ubuntu 26.04 offline-installer workflow passing. Debian package is in progress, Python bridge transport is queued, and the LibreOffice UNO integration workflow is pending. Do not treat the Recovery baseline/save capture as CI-accepted until all relevant tests complete; target VM recovery/restore acceptance remains open.
