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


## Exact-head hosted CI evidence — 2026-12-17

### First-use bootstrap (PR #65)

The bootstrap implementation was tested on PR head
`f673b0b20b0922c665b782c3afa872c65ce3dcee`. All four required workflows
completed successfully:

- Python bridge transport: run `49891765770`.
- LibreOffice UNO integration (44 tests): run `49891765893`.
- Linux application Debian package lifecycle: run `49891765888`.
- Ubuntu 26.04 offline installer: run `49891765784`, including clean-container
  installation with networking disabled, supported UNO binding metadata
  verification, and artifact upload.

PR #65 was merged into the integration branch before the subsequent profile
permission hardening.

### Profile permission hardening (PR #71)

The group-writable profile and manager-lock checks were tested on exact PR
head `1ff536e662f770fa036cc61571f39e53eb9f45eb`. All three workflows passed:

- Python bridge transport: run `50040046263`.
- Linux application Debian package lifecycle: run `50040046196`.
- Ubuntu 26.04 offline installer: run `50040046344`, including clean-container
  installation with networking disabled and supported UNO binding metadata
  verification.

PR #71 was squash-merged as commit
`a20fa4916796d9b726679015a9fa0f3a89474fb0`.
The offline artifact produced by run `50040046344` is
`emwat-linux-offline-ubuntu-26.04-amd64`, 126,155,337 bytes,
SHA-256 `d70a51821500ec3e7bd18553c7911e50bae2e02ae80e5096221b58deeac634ec`.
The artifact is a CI output, not yet a user-installed VM acceptance result.

### Remaining target-system acceptance

Hosted CI does not replace tests on the target Ubuntu 26.04 VM. Still required:
first request against a genuinely absent primary profile, multiple sequential
letters, closing one letter without stopping the shared LibreOffice process,
non-destructive conflict with a separately running desktop LibreOffice, and
cold reboot followed by the first Almas letter. Do not mark the release fully
accepted until those target-system checks pass.
