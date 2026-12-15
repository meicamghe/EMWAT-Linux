# LibreOffice lifecycle diagnostics — 2026-12-15

## Purpose

The bridge's HTTP `/healthz` endpoint confirms only that the HTTP server responds. It does not show whether a particular LibreOffice process started, whether UNO connected, or whether Writer loaded the requested document.

When `EMWAT_DIAGNOSTICS=1` (the installed default unless the user explicitly disables it), the adapter now writes a separate value-free lifecycle trace for each office request.

## Location

`~/.local/share/emwat-linux/diagnostics/office-lifecycle-<session-id>.jsonl`

The directory is owner-only (`0700`) and each trace is owner-only (`0600`). Traces are bounded to 256 KiB per session and retained using the existing diagnostics retention limit.

Process-related events also include `process_pid` and `process_group_id`.
Production LibreOffice launches use a dedicated session, so both identify the
private process group. This allows a local trace to be correlated with
`ps`, `/proc`, and the service cgroup without recording command lines,
environment variables, profile paths, or UNO ports.

## Event sequence

A successful open normally records:

1. `request_accepted`
2. `process_started`
3. `uno_connected`
4. `document_loaded`
5. `initial_snapshot_saved`
6. `document_closed`
7. `export_completed`
8. `cleanup_started`
9. `cleanup_completed`

Failure paths can record `open_failed`, `process_exited`, or `close_timeout`, followed by cleanup events when cleanup runs. A failed process-group teardown records `cleanup_failed`; a successful teardown records `cleanup_completed`. When cleanup fails, the adapter preserves the temporary profile rather than deleting it while a live office process may still be using it.

The last recorded event helps distinguish:
- service/HTTP is alive but office process never started;
- office process started but UNO never connected;
- UNO connected but Writer did not load the document;
- document loaded but baseline save failed;
- Writer closed but final export or cleanup did not complete.

## Privacy

The event writer accepts only a fixed event vocabulary. It does not accept or write:
- document content or file names;
- Almas request bodies or URLs;
- signature/image data;
- passwords;
- UNO exception text;
- process command lines, environment values, profile paths, or listener ports.

Diagnostics are best-effort: a failure to write a trace never prevents opening, saving, or closing a letter.

## Related issues

- Issue #24: post-login service/Writer readiness.
- Issue #23: primary LibreOffice profile and persistent process lifecycle.

These traces improve observability; they do not themselves prove the root cause of a failure or replace real Ubuntu 26.04 reboot and Almas acceptance tests.
