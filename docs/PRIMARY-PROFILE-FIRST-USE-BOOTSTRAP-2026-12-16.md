# LibreOffice primary-profile first-use bootstrap — 2026-12-16

## Problem

The shared primary-profile manager previously accepted only an already
initialized LibreOffice profile. On a clean Ubuntu account, the profile may
not exist yet, so the first Almas document request failed closed even though
there was no competing desktop LibreOffice process.

## Policy

- Probe /proc for an existing same-user LibreOffice process before deciding
  that an absent profile is safe to initialize. This avoids racing a desktop
  process that is creating the default profile.
- Only the exact not_found state is eligible for bootstrap.
- Bootstrap runs LibreOffice once in headless --terminate_after_init mode
  against the exact primary-profile URI, with no UNO listener. The persistent
  shared process starts only after the read-only probe reports the initialized
  profile as available.
- Existing not_initialized, locked, unsafe, process-detected, and
  inspection-unavailable profiles remain non-destructive conflicts.
- No existing profile directory, registry, lock, user settings, or desktop
  process is deleted, reset, overwritten, or attached to.

## Validation

- Unit coverage verifies a missing profile is initialized before the manager
  starts its persistent process.
- Unit coverage verifies a partially initialized profile is not repaired or
  reset.
- A real UNO integration test starts from an absent profile, opens a DOCX,
  checks the generated registry, closes the document, and verifies the owned
  shared process exits on adapter shutdown.
- The process probe checks for a possible desktop owner even when the profile
  directory has not yet appeared.

Hosted CI results must be checked on the exact PR head. This change does not
prove live Almas first-request acceptance or repeated-request/cold-reboot
stability; those remain target Ubuntu acceptance gates.