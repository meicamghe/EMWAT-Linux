# LibreOffice primary-profile first-use bootstrap — 2026-12-16

## Race-safe startup policy

A separate short-lived `--terminate_after_init` process is not used. There
would be a gap between profile initialization and the persistent UNO process,
and a desktop LibreOffice launch could claim the profile during that gap. A
second `soffice` invocation may also be forwarded to an already-running
desktop process, so a first-use initializer must never be treated as an
isolated harmless command.

## Implementation

- Probe the default profile and same-user LibreOffice processes before startup.
- An existing, initialized, unlocked profile may be started only after its
  owner, registry and filesystem type/permissions pass validation.
- A genuinely absent profile is started directly by the long-lived
  manager-owned LibreOffice process. That same process creates the profile,
  acquires LibreOffice's own profile lock, exposes the manager's private
  loopback UNO listener and remains alive for document leases.
- The process must remain alive in the manager-created process group while
  UNO connects. A forwarded command that exits cannot be accepted as the
  manager-owned office.
- After UNO connects on first use, the manager validates that LibreOffice
  created a real, owner-owned profile registry before issuing a document
  lease.
- Partial, locked, unsafe, process-detected and uninspectable states remain
  fail-closed. No existing profile or desktop process is reset, attached to,
  or terminated.

## Validation

- Unit coverage verifies a missing profile is created by the same persistent
  process that owns the UNO listener, with no second initializer command.
- Unit coverage verifies a partially initialized profile is not repaired.
- A real UNO integration test starts from an absent profile, opens a DOCX,
  checks the generated registry, closes the document, and verifies the owned
  shared process exits on adapter shutdown.
- The process probe checks for a possible desktop owner even when the profile
  directory has not yet appeared.

Hosted CI results must be checked on the exact PR head. This change does not
prove live Almas first-request acceptance or repeated-request/cold-reboot
stability; those remain target Ubuntu acceptance gates.


## Filesystem trust boundary — 2026-12-17

The profile root, `user` directory and `registrymodifications.xcu` must be
owned by the current user, have the expected directory/regular-file type,
not be symlinks, and must not be writable by the group or by other users.
The manager's inter-process lock directory has the same owner/type and
non-group/non-world-writable requirement. Existing permissions are inspected;
the bridge does not chmod, repair or rewrite an existing profile. Unsafe
permissions produce a typed fail-closed conflict before LibreOffice starts.

This protects the profile registry and the lock-file namespace from mutation
by another member of the user's group, which could otherwise bypass profile
ownership serialization. Regression tests cover group-writable profile
components and manager lock directories.
