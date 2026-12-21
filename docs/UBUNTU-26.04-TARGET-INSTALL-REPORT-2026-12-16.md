# Ubuntu 26.04 target installation report — 2026-12-13

## Scope and evidence

This report records the user's post-install diagnostic output from
`emwat-linux-install-check.txt`. The report timestamp is
`2026-12-13T17:55:11+03:30`; it was supplied to the project on 2026-12-16.
It describes one installed Ubuntu desktop VM, not a clean-room reproduction
or a live Almas end-to-end acceptance run.

No raw Almas request, customer letter, signature bytes, cookies, or service
secrets were included in the diagnostic report.

## Environment

- OS: Ubuntu 26.04.1 LTS (Resolute), x86_64.
- EMWAT package: `emwat-linux 0.1.0`.
- LibreOffice: 26.2.5.2; Writer and `python3-uno` are installed.
- Python: 3.14.4.
- GTK 4 / PyGObject: available.
- CUPS 2.4.16, SANE utilities and Simple Scan are installed.

## Verified by this report

| Area | Observation | Interpretation |
|---|---|---|
| Runtime doctor | Required Python, LibreOffice and UNO checks pass; GTK, service and primary-profile probe also report available. | Dependency preflight passed. It is not proof of an Almas request or a persistent shared-profile session. |
| User service | `emwat-linux-bridge.service` is enabled and active; systemd reports it running. | Service startup is verified for this boot/session. |
| Listener | `127.0.0.1:1984` is listening. | Local TCP listener exists. |
| LibreOffice profile probe | Standard profile exists and doctor reports it initialized/unlocked with no current owner detected at probe time. | Safe profile discovery only. It does not prove EMWAT uses the primary profile for visible document sessions or that preferences persist across repeated Almas opens. |
| Fonts | Font files exist under `/usr/local/share/fonts/truetype/emwat`; Times New Roman family resolves. | Font files were copied into the system font directory. |
| Printing | CUPS is active and its scheduler responds. | Printing subsystem is running; no printer destination/default printer is configured. |
| Scanning | SANE reports no scanner. | No scanner was detected at test time; physical device acceptance remains pending. |
| Desktop entry | `org.emwat.Linux.desktop` exists and points to `/usr/bin/emwat-linux`. | Launcher file is installed; this report does not prove interactive window usability. |

## Findings requiring follow-up

### 1. HTTP endpoint probes were not executed

The diagnostic shell could not run either `/healthz` or `/?heartbeat`
because `curl` is not installed. This is a missing diagnostic utility, not
evidence that the bridge endpoints failed. Re-test using Python's standard
library HTTP client or install curl only if operationally desired. Do not
classify the endpoints as passed until an actual response is captured.

### 2. Font family aliases do not match the requested names

The report shows these Fontconfig results:

- `fc-match "Nazanin"` → Noto Sans (fallback).
- `fc-match "Titr"` → Noto Serif (fallback).
- `fc-match "Times New Roman"` → Times New Roman.

The installed files are indexed under family names such as `B Nazanin`
and `B Titr`, not necessarily the bare aliases `Nazanin` and `Titr`.
Therefore the files are present, but exact family-name resolution for the
requested aliases is not verified. Inspect font metadata and actual Writer
font selection before changing aliases or adding Fontconfig rules. Do not
delete or replace user-supplied fonts based on this report alone.

The directory listing contains additional font families beyond Nazanin,
Titr and Times New Roman. Treat this as an inventory finding; do not remove
files without the user's explicit approval and a source/provenance check.

### 3. No physical printer/scanner acceptance

CUPS has no configured destination and SANE found no scanner. Verify these
features later with the intended physical devices. A running CUPS scheduler
or PDF export alone is not physical-device acceptance.

### 4. LibreOffice profile architecture remains an open release gate

The doctor check is a read-only ownership/discovery probe. It does not launch
LibreOffice, prove a visible Writer session uses the user's primary profile,
or establish coexistence with a manually opened desktop LibreOffice process.
The repeated first-run/interface-preference behavior and persistent profile
reuse acceptance in Issue #23 remain open.

### 5. Almas and document workflow not exercised by this report

No live Almas request, first-request-after-reboot test, Writer document open,
save/reopen, return persistence, protected-letter view/edit attempt, Recovery
restore, signature rendering, or cross-letter isolation test is present.
Issues #24, #31 and #37 therefore remain open. The diagnostic report must not
be used to close these issues.

## Next target-system checks

1. Re-run both HTTP probes with a working HTTP client and preserve status/body.
2. Run `emwat-linux-doctor` before and after a normal desktop LibreOffice
   session; do not infer profile reuse from the probe alone.
3. Open LibreOffice normally, configure the interface once, then test repeated
   EMWAT opens and a bridge restart. Verify the same profile/preferences are
   actually used and no profile lock/corruption occurs.
4. Perform a full reboot/login and verify the first real Almas request opens
   the intended Writer document without a manual bridge restart.
5. Test the two real letters independently and locally. Keep `letterId`
   (upper-left final letter number) distinct from
   `LetterRegistrationNo` (bottom-left identifier). Never copy absent fields
   or images between different letters.
6. Verify read-only letters open without a password and remain uneditable;
   only an explicit edit attempt may invoke protection. Verify user-created
   editable letters separately.
7. Test Recovery restore and the intended physical printer/scanner hardware.

## Acceptance classification

- **Observed on target VM:** Ubuntu version, installed package/dependencies,
  active/enabled user service, listening loopback port, doctor preflight,
  profile directory/probe state, font file inventory, CUPS scheduler, desktop
  entry, and absence of detected physical printer/scanner.
- **Not tested by this report:** HTTP response codes, live Almas flow, actual
  primary-profile session reuse, cold-boot first request, document field/image
  fidelity, protected/editable letter behavior, Recovery restore, and
  physical printer/scanner operation.
- **Release decision:** this report adds target-install evidence but does not
  satisfy the remaining release gates. Keep PR #47 Draft and do not publish
  this candidate as a production release.


## User reboot confirmation addendum — 2026-12-16

After this diagnostic report was supplied, the user performed a subsequent
reboot and reported that the EMWAT service started and ran without error,
without requiring a manual restart of `emwat-linux-bridge.service`.
This is a user-observed confirmation of service auto-start after reboot and
supersedes the earlier service-startup concern for that later test.

The report does not establish that the first Almas request opened Writer or
that a full Almas document roundtrip succeeded. Issue #24 is therefore
partially verified, not closed. No other release gate is changed.


## User reboot + first Almas request confirmation — 2026-12-16

After rebooting Ubuntu, the user reports that the EMWAT service started
without manual intervention. They then opened Almas and selected a letter;
LibreOffice Writer opened the letter without an error and without a manual
service restart. This is target-system, user-observed confirmation of the
first Almas-to-Writer request after reboot for this session.

Issue #24 acceptance items 1–3 are confirmed for this session. Repeated
subsequent requests, orphan-process/profile checks, and the same test after a
second full reboot remain outstanding, so Issue #24 is not closed. This does
not establish save/reopen roundtrip, profile reuse, or any other release gate.
