# Recovery cross-process active-session protection — 2026-12-16

## Problem

The GTK recovery picker runs in a different process from the systemd-owned
bridge. The previous recovery store used only an in-process Python lock, so
the picker could discard a snapshot while Writer was still open and the
bridge's periodic recovery worker was still updating it.

## Contract

- The bridge acquires a per-session POSIX `flock(LOCK_EX|LOCK_NB)` lease
  immediately after creating the recovery session and before publishing the
  first snapshot.
- The lock descriptor stays open for the lifetime of the live document.
  Kernel process teardown releases the lock after a bridge crash.
- The recovery catalog exposes a boolean `active` field. The GTK picker
  labels active entries as in-use and disables their Discard action.
- The store independently rejects discard of a leased session with
  `recovery_session_active`; UI state is not treated as an authorization
  boundary.
- The adapter may remove its own active session only during its explicit
  document cleanup/finalization path. Ordinary service/UI/retention callers
  cannot remove a live session.
- Retention ignores active sessions and remains opt-in. No default cleanup
  policy is enabled.
- After the document closes without a successful final export, the adapter
  releases the lease but retains the snapshot for recovery.
- After a successful final export, the adapter removes the session and
  releases its lease.

## Validation

- Store tests use a separate process to hold the lease and verify that another
  process sees the active state and cannot delete the session.
- Service tests verify active state is exposed and discard is rejected.
- Retention tests verify active Writer sessions are never pruned.
- Real UNO integration verifies a live document's recovery snapshot is marked
  active, cannot be discarded through another store instance, and disappears
  after successful final export.

This is Linux-native recovery lifecycle protection. It does not claim
compatibility with the Windows `.easz` archive or its password format.
Installed Ubuntu/Almas interrupted-save and restore acceptance remains
required.


## 2026-12-19 hardening — no active-lease override

The store keeps the historical `allow_active` keyword only for call-site compatibility, but now rejects `allow_active=True` with `recovery_session_active_override_forbidden`. An active Writer document cannot be discarded by an internal caller bypassing the cross-process lease. The regression test exercises this explicit override attempt and verifies the active snapshot remains protected. This is a local store invariant; it does not replace installed Recovery restore acceptance.


The adapter's normal close path was updated in the same hardening sequence: after confirmed document closure and office-process lease release, it releases the recovery lease and then calls ordinary `remove_session(session_id)`. Final export no longer attempts early removal with an active lease. This preserves the store invariant while still removing empty sessions; snapshots with recovery content remain retained. Regression coverage asserts the exact release → inspect → remove order.


The partial-open failure path follows the same rule: once any partially opened document is confirmed closed and its office lease is released, the adapter releases the recovery lease before ordinary session removal. If document closure or office-lease release fails, cleanup stops and the recovery lease remains held rather than risking deletion of a live document's recovery state.


Partial-open cleanup also checks for an existing recovery snapshot after releasing the lease. It removes only an empty session; if a snapshot was captured before the open attempt failed, that data is retained for recovery instead of being deleted with the temporary office directory.
