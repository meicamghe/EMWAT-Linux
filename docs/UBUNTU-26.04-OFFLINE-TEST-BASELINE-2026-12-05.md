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


## Follow-up correction and release record — 2026-12-05

This section is the authoritative handoff for the parent-page initialization regression. Read it before changing deployment configuration, rebuilding the offline archive, or asking the user to repeat diagnostics.

### Root cause and correction

The bridge's bare-root compatibility probe and its parent-page `init` authorization are separate protocol paths. A successful `GET /` response does **not** prove that the browser's `init` request is authorized.

The earlier observed failure was `403 init_origin_not_allowed`. The deployment factory had the legacy root-probe behavior but its parent-page allowlist was incomplete. The correction adds the previously captured Almas parent origin to `ALMAS_PARENT_ORIGINS` in `python/src/emwat_linux/deployment.py`.

**Documentation privacy rule:** the external parent origin is intentionally not repeated in this document. The canonical exact value is in the deployment source and its regression test. Do not add the Almas site address/origin to public documentation, logs, screenshots, sample configs, or release notes.

### Security boundary — do not merge these allowlists

- `allowed_parent_origins` controls which parent page may perform the `init` handshake. Its deployment value is `ALMAS_PARENT_ORIGINS`.
- `allowed_origins` controls the browser POST-origin policy. It must remain exactly the loopback origin `http://127.0.0.1:1984`.
- Never solve an `init_origin_not_allowed` error by adding the parent origin to `allowed_origins`, using a wildcard, allowing every origin, or disabling origin validation.
- Keep the bridge bound to `127.0.0.1:1984`; do not expose it on a LAN interface.

### Protocol contract to preserve

| Request | Expected result | Meaning |
|---|---|---|
| `GET /` | HTTP 200, empty body | Legacy service-presence probe |
| `GET /?heartbeat` | HTTP 200, body `TickTack` | Legacy heartbeat probe |
| `init` from the configured parent origin | Authorized by `allowed_parent_origins` | Parent-page handshake |
| `init` from an unlisted origin | HTTP 403, `init_origin_not_allowed` | Fail-closed parent authorization |
| Browser POST | Checked against `allowed_origins` only | Must not inherit parent-page authorization |

A successful systemd status, open port, root probe, or heartbeat is only evidence for that individual layer. It does not establish that the Almas parent-page handshake succeeded.

### Regression-test coverage and honest limits

At commit `f37241e0de0035ff8a69e74e7504e341c65abd2f`, `python/tests/test_deployment.py` asserts that:
- the deployment factory passes `ALMAS_PARENT_ORIGINS` as `allowed_parent_origins`;
- the parent allowlist contains the loopback origin and the previously captured parent origin;
- `allowed_origins` remains the loopback-only set.

The Python bridge transport CI job passed. The deployment test is a composition/configuration regression test; it is **not** an end-to-end HTTP test of an actual `init` request from both allowed and denied origins. Do not describe that route-level behavior as independently integration-tested until such a test exists and passes. The target desktop/Almas handshake also still requires user acceptance testing.

### Verified offline artifact for the corrected code

The following artifact was produced by the Ubuntu 26.04 offline-installer workflow for the same corrected code commit above:

- Branch: `release/offline-test-baseline-20261205`
- Code commit: `f37241e0de0035ff8a69e74e7504e341c65abd2f`
- PR: #12 (draft/open at the time of this record; do not assume merged)
- Python bridge transport run: `47513407803` — success
- GTK desktop smoke test run: `47513407800` — success
- Linux application Debian package run: `47513407785` — success
- Ubuntu 26.04 offline installer run: `47513407804` — success
- Artifact name: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `15930151715`
- Artifact size: `147739113` bytes
- SHA-256: `40bbb0e6d4c92315d60a6241201e2c607fc065907bdf6e6782ea4a9ad9b8791d`
- Artifact expiry reported by GitHub: 2027-01-04T11:15:38Z

The archive was downloaded from that exact artifact and its internal Debian package was inspected to confirm that the parent-origin correction is present. The SHA-256 above is GitHub's artifact digest. Do not reuse the older artifact from commit `f3d7d7b` (artifact ID `15929245556`): it predates the parent-origin correction.

### Mandatory release handoff checklist

Before every future offline bundle is handed to the user:

1. Identify and record the exact branch and full source commit SHA. Never infer that a successful run on a parent/base branch validates a later PR commit.
2. Fetch the workflow runs for that exact commit and inspect the four release-critical workflows: Python bridge transport, GTK desktop smoke test, Linux application Debian package, and Ubuntu 26.04 offline installer. Require completed/success for all four.
3. Fetch the artifact attached to the installer run. Confirm its `head_sha` matches the intended source commit; record artifact ID, byte size, expiry and SHA-256.
4. Download and inspect the artifact itself. Verify the archive layout, installer entry point, Debian package, service unit, dependency bundle, and the corrected deployment source/package contents. Do not treat the mere existence of an artifact as proof of its contents.
5. Check the two origin policies independently: parent-page authorization uses `ALMAS_PARENT_ORIGINS`; browser POST authorization remains loopback-only. Reject wildcard or permissive fallback changes.
6. Confirm LibreOffice is not bundled. Do not silently add fonts with unverified redistribution rights.
7. State clearly what CI proves and what still requires a real Ubuntu desktop, actual Almas session, real documents, and physical printer/scanner tests.
8. Never hand out an artifact from an earlier SHA as if it contains a later fix. If a new code commit is made, repeat this checklist for that new commit and its own artifact.

### User-machine diagnostic interpretation

If the user reports that Almas says the EMWAT service is not running while systemd is active and `GET /` returns HTTP 200 with an empty body, do not immediately reinstall or change service lifecycle settings. Check the heartbeat body, then inspect the `init` request's Origin and response. A parent-origin rejection can produce the same generic Almas message even while the local bridge is alive. Ask for fresh diagnostics only after checking the latest packaged code and its exact artifact provenance.


## Exact-commit validation and archive inspection — 2026-12-05 (follow-up)

This record supersedes the earlier artifact reference above for the current PR head.

- Branch: `release/offline-test-baseline-20261205`
- Exact source commit: `0c501321387c0a4f5023bfcdbbe74be98dc7868e`
- PR: #12, open and draft at inspection time
- Python bridge transport run `47520093161`: completed/success
- Linux application Debian package run `47520093131`: completed/success
- Ubuntu 26.04 offline installer run `47520093212`: completed/success
- GTK desktop smoke test run `47520093195`: completed/success
- Installer job `build-and-install-offline`: completed/success, including validation of scripts/systemd unit, bundle build, clean-container installation with networking disabled, and artifact upload
- Artifact: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `15932836369`
- Artifact size: `147742118` bytes
- SHA-256: `1de5fe1863ea18b859859e2dbefb8d337d9b9b260f5c5dfb53e18e3a2ef397ac`
- Expiry: `2027-01-04T12:34:26Z`

The artifact's workflow metadata reports the same branch and exact source SHA above. The downloaded ZIP hash matches GitHub's artifact digest. The ZIP contains one tar.gz payload. All entries in the inner `SHA256SUMS` manifest verified successfully.

The inner archive contains the offline installer, the per-user bridge service unit, session-start helper, example environment file, and 229 Debian packages. The EMWAT package metadata declares the Python UNO, GTK, CUPS, SANE, scanner UI and IPP-over-USB dependencies. The archive inspection found no LibreOffice/soffice/Writer payload, consistent with the target design of using the preinstalled LibreOffice. It also found no bundled proprietary Persian font binaries.

This inspection verifies archive integrity and expected package layout. It does not prove installation on a real Ubuntu desktop, Almas initialization, field population in real templates, or physical printer/scanner operation. Keep those as explicit user-acceptance tests.


## Latest installer artifact after UNO ABI preflight — 2026-12-05

- Exact source commit: `31b000b6c8383e7203682783fa9b28831cafc183`
- CI runs: Python bridge transport `47520930504`, GTK desktop smoke `47520930482`, Debian package `47520930507`, Ubuntu offline installer `47520930486` — all completed successfully.
- Offline installer job completed all steps, including dependency bundle build, preparation of the test image with preinstalled LibreOffice Writer, and installation in a clean container with networking disabled.
- Artifact ID: `15932569836`
- Artifact size: `147742642` bytes
- SHA-256: `6dd42e82bff12c7341aca3c95025ac04bf0d7b7c3aed2c11729776f0c106f57c`
- Artifact expiry: `2027-01-04T12:42:40Z`
- GitHub artifact: https://github.com/meicamghe/EMWAT-Linux/actions/runs/47520930486/artifacts/15932569836

The downloaded artifact ZIP was independently hashed and matched the GitHub digest. The inner tar archive was extracted and every entry in `SHA256SUMS` passed. It contains 229 Debian packages and the installer/service/session files. It contains no LibreOffice or soffice package/payload.

The bundled `python3-uno` package declares an exact LibreOffice core dependency of `4:26.2.7.3-0ubuntu0.26.04.1` (or the matching `libreoffice-core-nogui` version). The installer now checks the installed core version before attempting installation and exits with an explicit compatibility message if it differs. Thus, this artifact is intended for Ubuntu 26.04 systems whose preinstalled LibreOffice core matches that package version; a different LibreOffice point release is not silently assumed compatible.

The workflow validates the matching-version installation path. It does not yet test the mismatch branch of the preflight against a real dpkg database, and it does not prove Almas initialization, field population in real templates, or physical printer/scanner operation. The bundle also does not currently include proprietary/Persian font binaries; do not claim the requested 40-font set is included.
