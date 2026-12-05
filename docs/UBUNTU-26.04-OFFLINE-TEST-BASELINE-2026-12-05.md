# EMWAT Ubuntu 26.04 offline test baseline — 2026-12-05

## Purpose

This note records exactly what the current engineering baseline contains and what has (and has not) been verified. It is an acceptance record, not a production-readiness declaration.

## Source baseline

- Repository: `meicamghe/EMWAT-Linux`
- Baseline branch: `release/offline-test-baseline-20261205`
- Starting point: service-installation branch at commit `93019de0636ae5c4be8186013f466314720e4f1d`
- Includes the legacy bare-root HTTP probe compatibility change from PR #10:
  - `GET /` returns HTTP 200 with an empty body.
  - `GET /?heartbeat` remains HTTP 200 with `TickTack`.
  - A regression test covers the bare-root probe.
- The service is a per-user systemd unit, runs as the logged-in desktop user, and binds only to loopback. It is not a root daemon and does not enable lingering.

## Included package scope

Target: Ubuntu 26.04 LTS, amd64.

- EMWAT Linux application and Python bridge.
- Per-user systemd service unit, session-start helper, install/uninstall helpers and environment template.
- Python UNO integration for the LibreOffice Writer already installed on the target.
- GTK desktop dependencies.
- CUPS / printer administration dependencies.
- SANE / scanner utilities, including the scanner UI launcher.
- Offline APT repository and checksum validation.

LibreOffice Writer itself is deliberately excluded. Physical printer/scanner driver support remains model-specific and must be checked with the actual hardware.

## CI evidence available at baseline creation

The service/offline branch commit `93019de0636ae5c4be8186013f466314720e4f1d` has successful GitHub Actions runs:

- Python bridge transport: success.
- GTK desktop smoke test: success.
- Linux application Debian package: success.
- Ubuntu 26.04 offline installer: success.

The successful offline-installer run produced artifact `emwat-linux-offline-ubuntu-26.04-amd64` (workflow run `47492857398`, artifact `15921551494`). It is a CI artifact from the service branch before the additional root-probe change on this baseline branch. A new workflow run on this exact branch/commit is required before distributing a refreshed archive.

CI validation covers package assembly, offline dependency installation in a clean container, import checks and a loopback service smoke test. It does not validate a real graphical login session, the target user's DBus activation, the actual Almas workflow, real document fields, or physical printer/scanner hardware.

## Registration date and letter number — known blocker

The current LibreOffice adapter explicitly documents that parsed `request.config` is retained but not applied to the opened document. Its `open_document` method still states that EMWAT field IDs, twin-field rules, image anchors and print-time substitutions require verified native mappings.

The native reverse-engineering work has established useful structural facts:

- Custom document properties are enumerated and aligned by index with `wordConfig.fields`.
- A dagger delimiter (U+2020) distinguishes certain twin-field descriptors.
- Native field population can target either a custom document property or a Word field result, depending on the traced path.

However, this does not yet prove the exact mapping for `LetterRegistrationDate` and `LetterRegistrationNo` in the user's real templates, nor does it provide a verified UNO implementation for both destination types. The current runtime therefore must not claim these two values are fixed. They may remain blank.

No speculative date/number injection has been added to this baseline: writing to an assumed custom property or field result could corrupt other EMWAT templates. The next safe step is to use a real failing DOC/DOCX plus its corresponding captured `wordConfig` metadata to verify the exact source field, destination and value before wiring a fix.

## Font policy and redistribution boundary

The requested target fonts are B Nazanin, B Titr and Times New Roman only.

They are not bundled in this baseline:
- Microsoft's published font FAQ says Windows fonts generally may not be redistributed; Times New Roman is listed by Microsoft as supplied exclusively with Microsoft products/services. See https://learn.microsoft.com/en-us/typography/fonts/font-faq and https://learn.microsoft.com/en-us/typography/font-list/times-new-roman.
- Public listings for B Nazanin do not provide a verifiable redistribution license; some explicitly classify the license as undocumented/personal-use. B Titr's redistribution terms have not been verified either.

Do not download font binaries from arbitrary mirrors and redistribute them in the installer. Add the three fonts only after the user supplies files they are entitled to install, or after obtaining explicit redistribution permission from the respective rights holders. The offline builder no longer explicitly requests the unrelated optional packages `fonts-ir`, `fonts-vazirmatn` and `fonts-irannastaliq`; the next clean offline build must confirm that no other transitive font packages are pulled in unnecessarily. Essential printing/PostScript font dependencies must remain when required by CUPS/Ghostscript.

## User acceptance still required

On a clean Ubuntu 26.04 desktop:

1. Install the offline archive with no network connection.
2. Confirm `systemctl --user is-enabled emwat-linux-bridge.service` and `systemctl --user is-active emwat-linux-bridge.service`.
3. Confirm the local root probe and heartbeat responses.
4. Open and save a real EMWAT document; verify changes return to the originating application.
5. Verify the registration date and letter number fields in multiple real templates. This is currently expected to fail until the mapping fix is implemented.
6. Connect the actual printer and scanner and verify discovery, driver availability, print and scan operations.

Do not label the archive production-ready until the real desktop and document acceptance checks pass.
