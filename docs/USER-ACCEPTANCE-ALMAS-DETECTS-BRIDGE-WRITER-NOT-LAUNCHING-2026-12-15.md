# EMWAT Linux — Almas detects bridge but LibreOffice does not launch

**Date:** 2026-12-15  
**Branch:** `fix/installer-user-manager-readiness-20261213`  
**Evidence type:** user-reported live target-machine test.

## Observation

After a full Ubuntu restart, the user confirmed that Almas recognizes the EMWAT service, but LibreOffice Writer does not launch when the Almas workflow is attempted.

## What this establishes

- The bridge service is enabled and starts after login without a manual restart.
- The user previously reported `/healthz` HTTP 200 with `{"status":"ok"}` and `/?heartbeat` HTTP 200 with `TickTack`.
- Almas can recognize the EMWAT service. This is positive evidence for discovery/initial connectivity.

## What remains unproven / failure boundary

- A real Almas open-letter request has not yet been shown to complete.
- The request may fail before reaching the Writer adapter, while creating/launching the LibreOffice process, during UNO connection, or while opening/importing the document. The current observation alone does not distinguish these cases.
- Do not classify U-01 as fully closed: end-to-end Almas-to-Writer operation is still failing.
- Do not claim a LibreOffice GUI/session-environment defect until logs identify the failure stage.

## Next diagnostic capture

Immediately after reproducing once, collect:
- current boot's bridge service journal;
- recent EMWAT state/log files, if present;
- whether a LibreOffice/soffice process exists;
- current graphical-session variables and the user systemd manager's exported display variables.

Avoid collecting document contents, Almas credentials, cookies, authorization headers, or private letter payloads. Keep diagnostics metadata/error-only.

## Acceptance

U-01 is **partially user-verified**: post-reboot service readiness and Almas service discovery pass; real request-to-Writer launch fails. Keep open until a real Almas letter opens in Writer and the rest of the workflow is verified.
