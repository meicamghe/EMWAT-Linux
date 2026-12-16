# LibreOffice primary-profile adapter integration

## Scope

The production LibreOffice bridge now uses one adapter-owned
`PrimaryProfileOfficeManager` when `use_primary_profile=True`. The bridge
factory enables this mode for its default adapter. A caller-supplied adapter
keeps its own lifecycle contract.

## Process and document lifecycle

- The manager takes a per-profile `flock` in the user's private EMWAT state
  directory before probing or starting LibreOffice, preventing overlapping
  service processes from claiming the same primary profile.
- The manager probes the user's primary profile before starting LibreOffice.
- A successful manager start owns one dedicated LibreOffice process group,
  UNO component context, and desktop.
- Each opened Word document receives an independent process lease and keeps
  its own temporary work directory, recovery session, listeners, and saved
  document state.
- Closing or cleaning up a document releases only that document's lease.
  Shared LibreOffice remains running for other open documents.
- Repeated cleanup is idempotent for shared-process handles; it never falls
  through to the legacy private-process termination path.
- The HTTP server registers adapter shutdown as a close callback. The bridge
  runtime drains accepted request workers before calling `server_close`, so
  the manager is shut down only after active document requests have completed.
  Failed callbacks remain pending for a later close retry; successful callbacks
  are not repeated, and no new callbacks can be registered after shutdown starts.

## Safety rules

- The manager does not remove profile lock files or attach to a desktop process
  whose UNO ownership cannot be proven.
- Startup conflicts are reported rather than resolved by killing an existing
  process.
- Process liveness is checked against the complete owned process group, not
  only the `soffice` launcher PID, which may exit while its child remains.
- The manager stops only the process group it created. Shutdown sends SIGTERM
  and waits; it does not escalate to SIGKILL. A timeout preserves ownership
  metadata so shutdown can be retried.
- If opening a document fails after UNO has loaded it, the adapter attempts to
  close/dispose that partial document before releasing its lease. If that
  cannot be confirmed, the lease remains active and prevents unsafe shutdown.
- A close timeout or missing close notification is not treated as a successful
  close. While the shared process and document may still be alive, cleanup
  preserves the lease and per-document work directory, blocking manager shutdown.
- The legacy isolated-profile path remains available to direct adapter users
  unless they explicitly opt in with `use_primary_profile=True`.

## Validation boundary

CI is required for Python bridge transport, Debian packaging, and the Ubuntu
26.04 offline installer. The tests cover independent leases, release without
process termination, shutdown refusal with active leases, server close callback
retry, and the existing isolated-profile adapter behavior. The dedicated real
UNO integration suite also opens two simultaneous documents through the
primary-profile adapter, closes the first while proving the shared process and
second document remain alive, then closes the second and verifies manager
shutdown.

This integration does not claim that Almas Word fields, signer-image mapping,
or letter-protection semantics are complete. Those remain separate evidence-
driven workstreams.
