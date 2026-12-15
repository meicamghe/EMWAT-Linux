# EMWAT Linux — Almas detects bridge; Writer launch recovery after service restart

**Date:** 2026-12-15  
**Branch:** `fix/installer-user-manager-readiness-20261213`  
**Evidence type:** user-reported live target-machine test plus diagnostic command output.

## Initial observation after reboot

After a full Ubuntu restart, the user confirmed that Almas recognizes the EMWAT service, but LibreOffice Writer did not appear to launch when the Almas workflow was attempted.

## Diagnostic evidence captured

The user then collected diagnostics:

- `emwat-linux-bridge.service` was `active (running)`.
- Three separate LibreOffice `oosplash` / `soffice.bin` process pairs were running, each with a distinct temporary profile and UNO socket port.
- Graphical-session variables were present: `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, and the session DBus address.
- The user systemd manager exported `DISPLAY`, `WAYLAND_DISPLAY`, `DBUS_SESSION_BUS_ADDRESS`, and `XAUTHORITY`.
- The filtered service journal output contained no matching error/exception lines.
- Three Recovery snapshots and several open-diagnostic JSON files existed around the test time.

This proves LibreOffice processes had been spawned, but does not by itself prove that a Writer window was visible, that UNO connected successfully, or that the intended document opened. The three concurrent instances raise a lifecycle/repeated-request question; their cause is not yet established.

## Follow-up user test: service restart restores operation

The user reported that manually restarting the EMWAT bridge service made LibreOffice open correctly.

This is a successful recovery observation and narrows the symptom:

- Service restart restored the expected LibreOffice/Writer behavior in that test.
- The earlier issue is not adequately described as “LibreOffice cannot be launched” or as a missing graphical-session environment.
- A stale or inconsistent LibreOffice/UNO process/session lifecycle is a plausible hypothesis, especially given the three concurrent instances, but is **not yet a confirmed root cause**.

## Acceptance status

- Post-reboot service readiness and Almas service discovery: user-verified.
- LibreOffice/Writer opening after a manual bridge-service restart: user-verified for this occurrence.
- Opening reliably without manual service restart, repeated requests/sessions, and correct cleanup/reuse of LibreOffice/UNO processes: **still open**.
- Keep U-01 open; do not treat the restart workaround as a permanent fix.
- Do not merge or release on this evidence alone.

## Next engineering investigation

1. Correlate each diagnostic open-request record with its request/session identifier and timestamp, without exposing letter content or credentials.
2. Determine why three LibreOffice processes with distinct profiles/ports were alive concurrently.
3. Inspect adapter lifecycle: process reuse, UNO connection timeout/retry, startup failure cleanup, stale process detection, and document-open completion.
4. Add regression coverage for repeated Almas requests and service restart/recovery, including ensuring obsolete processes do not accumulate.
5. Preserve metadata-only diagnostics; do not log document payloads, Almas credentials, cookies, authorization headers, or private letter contents.
