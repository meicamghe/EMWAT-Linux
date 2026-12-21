# EMWAT Linux Project Instructions

## Project identity and product scope

This repository builds a **native Linux implementation** of the EMWAT workflow. The final product must not depend on Wine or run the Windows EMWAT application.

- Target: Ubuntu 26.04 LTS, amd64, with an offline installer.
- Document editor: the user's already-installed LibreOffice Writer through UNO. Do not bundle LibreOffice in the final offline package.
- Control/management UI: GTK 4 with Python/PyGObject; do not introduce Qt/QML.
- Bridge: per-user systemd service bound only to `127.0.0.1:1984`.
- Fonts: never download or bundle fonts. If the user places `.ttf`/`.otf` files in a sibling `fonts/` directory, install those optional fonts and refresh the font cache; continue normally if the directory/files are absent.
- Windows binaries, DLLs, BPLs, strings and extracted resources are reference evidence for reverse engineering and compatibility only. They are not runtime dependencies of the Linux product.

## Independence and related resources

- EMWAT Linux is independent from Winux, ApnaWin and other repositories.
- Do not merge project repositories, histories, roadmaps or instructions.
- Keep EMWAT-specific findings, code, tests and acceptance evidence in this repository.
- Existing local resources such as `~/EMWAT-Linux`, `~/emwat-printer-capture`, `~/emwat-dlls`, `~/gam-printer-analysis` and `~/.wine-emwat` may contain valuable historical evidence. Do not recreate, replace, delete or modify them unnecessarily.
- A Wine prefix, if present, is only a legacy comparison/research resource when explicitly needed. It is not part of the final architecture and must never be treated as a required runtime or installer dependency.

## Product behavior invariants

- Preserve the actual Almas-to-Writer-to-Almas document workflow; a standalone Writer open/save test is not live integration acceptance.
- Read-only letters must open without a password, remain uneditable, and request a password only when the user explicitly attempts an edit. Only user-created editable letters may be edited. Never bypass document protection or apply open-time writes to a read-only document.
- `letterId` is the upper-left final letter number, shown after final signing/registration.
- `LetterRegistrationNo` is a separate bottom-left identifier. Never treat these fields as aliases.
- Each letter's WordConfig, `signData`, `letterImages`, image assets and Writer mappings must remain isolated. Never copy missing fields or signatures from another letter/session.
- Do not infer signature targets from image order, field order, signer-slot number or generic Writer names such as `Image1`. Enable only evidence-backed mappings.
- Preserve Save, Don't Save and close-prompt Cancel as distinct behaviors. A cancelled close attempt must not be reported as a completed discard.
- Preserve Recovery snapshots and unsaved work. Do not silently overwrite originals or automatically delete user recovery data.

## Architecture and operational constraints

- The bridge listens only on loopback; never bind port 1984 to a LAN/public interface.
- Keep POST Origin validation separate from parent-page Origin validation. Do not weaken allowlists to hide initialization failures.
- Run the bridge as the logged-in desktop user, not root; do not enable lingering as a workaround for desktop-session startup.
- Do not kill arbitrary LibreOffice processes. Manage only EMWAT-owned processes and respect active-document drain behavior.
- LibreOffice profile reuse must be coordinated safely. Never point multiple independent processes at the same profile or bypass profile locks.
- Keep the installer dependency-complete and offline-capable, but do not bundle LibreOffice or fonts.
- Printer/scanner features must be described at their real implementation level. CUPS/SANE availability, launching external desktop tools, print-to-PDF, or fake-device tests do not prove physical device compatibility.

## Development and testing

- Continue from the latest verified GitHub state; inspect the exact branch/commit before making status claims.
- Distinguish implemented code, unit/integration tests, CI on an exact commit, user-observed behavior and target-machine acceptance.
- Never claim an issue is fixed from documentation, static analysis or CI alone when live Ubuntu/Almas acceptance is required.
- Add regression tests for every code correction. Keep synthetic fixtures separate from real-user payloads.
- Use parallel workstreams for independent investigations, but coordinate changes to shared files and stacked branches.
- Do not merge or publish stacked Draft PRs until the dependency chain has been reconciled against current `main` and a clean integration build has passed.
- Keep documentation aligned with the actual code and exact tested commit. Mark historical evidence as historical; do not leave stale branch names, outdated statuses or contradictory acceptance statements.
- Keep raw Almas requests, customer letters, signatures, cookies, tokens and proprietary payloads local. Opt-in capture must remain disabled by default and owner-only.
- Never commit user-supplied raw payloads or customer documents. Do not include `EMWAT_Extracted.zip` in documentation/export bundles unless the user explicitly approves it.

## Permissions and safety

- Read, write, build and test project files and related resources.
- Do not delete branches, PRs, binaries, source data, logs, backups, user fonts or local working directories without explicit approval.
- Ask before destructive system changes, package removal, changing user data or operations outside the project scope.
- Do not publish a release or provide a new installer until the user's acceptance gate is met: at least half of the user-listed issues must be fixed and verified by actual tests.

## Reporting

- Report exact files, branches, commits, tests and CI outcomes.
- Be explicit about what was inspected, changed, built and verified; never invent completion.
- Prefer concise Persian status updates with direct copy/paste commands when a user-side test is genuinely required.
