# Recovery retention policy

The recovery store intentionally has **no automatic deletion policy by default**.
This protects unsaved user work until the desktop product exposes a clear
retention setting and communicates the consequences.

The opt-in `emwat_linux.recovery_retention` module provides two explicit limits:

- `max_age_seconds`: remove validated snapshots older than the configured age.
- `max_snapshots`: retain the newest configured number of valid snapshots.

At least one limit is required; a count limit must be at least one. When both
limits are configured, age expiry is applied first, then the count limit is
applied to the remaining snapshots. Invalid or unverifiable entries are not
enumerated and are not deleted by this policy.

The caller must invoke `apply_recovery_retention(store, policy)` at a deliberate
lifecycle point. The module does not start a timer, delete files during import,
or choose a retention period on behalf of the user. This is policy execution,
not encryption: snapshot bytes remain unencrypted at rest. A production UI
must obtain informed user/admin configuration before enabling it.

## Optional encryption at rest

`RecoverySnapshotStore(root, encryption_key=key)` enables AES-256-GCM encryption for new snapshots. The key must be exactly 32 bytes and is injected by the trusted application; it is never written to the recovery directory or manifest. The on-disk document begins with a versioned envelope marker and contains a fresh 96-bit nonce plus authenticated ciphertext. Encrypted filenames use opaque random identifiers so they do not expose the plaintext SHA-256; the digest remains in the private manifest for post-decryption integrity checking. The manifest records the algorithm and nonce, while the plaintext SHA-256 remains an integrity/content identifier checked after authenticated decryption. Session ID, document name, plaintext size, and plaintext SHA-256 are bound as AES-GCM associated data. The nonce stored in the manifest is also checked against the nonce embedded in the encrypted envelope before decryption.

Key custody is deliberately outside this module. The optional `recovery_key_provider` helper now retrieves or creates a stable key through the freedesktop Secret Service backend and injects it into the store. It deliberately rejects other keyring backends, including plaintext fallback stores. KWallet integration and administrator-managed provider adapters remain future work. The application composition root exposes this as the explicit `encrypt_recovery=True` option on `create_libreoffice_bridge_server()`. It obtains the key through Secret Service and injects the resulting store into `LibreOfficeAdapter`. The default remains plaintext. If a caller supplies its own office adapter, the composition root rejects combining it with `encrypt_recovery=True` rather than assuming that custom adapter uses the encrypted store. Do not place the key beside the recovery directory, in the manifest, in logs, or in source control. If the key is lost, encrypted snapshots cannot be recovered. Key rotation and automatic migration are not implemented. Install the optional `recovery-keyring` extra and ensure a running desktop Secret Service is available before using the helper.

Compatibility is fail-closed:
- A store without a key cannot read encrypted schema-version 2 snapshots.
- A store configured with a key rejects legacy plaintext schema-version 1 snapshots rather than silently mixing encrypted and plaintext data.
- Existing plaintext snapshots are not automatically migrated or deleted. Back them up and perform an explicit, separately reviewed migration before switching a live profile to encryption.
- Encryption is opt-in at the storage API boundary; the current LibreOffice adapter still uses the default plaintext store unless the application injects an encrypted `RecoverySnapshotStore`.

AES-GCM protects snapshot contents at rest, not filenames, manifest metadata, timestamps, file sizes, or the user's unlocked session. Filesystem permissions remain enabled as an additional control. This feature must not be described as enabled by default.


## Snapshot size-bound validation

The recovery store constructor accepts `max_snapshot_bytes` only as a positive
built-in integer. Booleans, floating-point values (including integral-looking
floats), strings, zero, negative values, and `None` are rejected before any
filesystem access. This keeps the configured read/write bound unambiguous and
prevents Python's bool-is-int behavior from silently accepting invalid limits.


## Manifest input bounds and symlink handling

Recovery manifests are fixed-size metadata, not document payloads. The store
now caps their encoded size at 64 KiB and reads at most one byte beyond that
limit, so a corrupted or replaced manifest cannot trigger an unbounded
allocation during catalog enumeration or direct restore. Manifest reads use
a no-follow file descriptor where the platform provides `O_NOFOLLOW`, verify
that the opened object is a regular file, and parse only strict UTF-8 JSON
objects. Oversized, non-regular, symlinked or malformed manifests fail closed;
catalog listing skips them without exposing their contents.

Regression tests cover oversized manifests and a manifest symlink pointing
outside the recovery directory. This hardening does not change the manifest
schema or recovery document format.


The bounded manifest parser also converts JSON nesting-depth failures into a
stable recovery-manifest validation error. A deeply nested but size-bounded
JSON value is therefore skipped by catalog enumeration rather than leaking a
`RecursionError` to the caller.

## Snapshot payload read bounds and symlink protection

Snapshot payloads are opened through a file descriptor with `O_NOFOLLOW` where
the platform supports it. The opened object must be a regular file; its size
is checked against the configured document limit plus the encryption envelope
overhead, and the read itself is capped at limit + 1 byte to remain bounded if
the file grows after the metadata check. A replaced symlink, non-regular file,
or oversized payload fails closed before decryption or document parsing.

Regression tests cover the bounded read and simulate a path-check race in
which a regular snapshot is replaced by a symlink before the descriptor open.


## Immediate baseline and confirmed-save Recovery snapshots — candidate PR #18

The Writer adapter now publishes its initial post-field-fill baseline into the Recovery store immediately after validating the first saved Word copy. A confirmed Writer save also refreshes the Recovery store, while periodic snapshots continue to cover dirty edits between saves. This removes the prior gap where a short session could end before the first periodic snapshot existed.

See [Recovery immediate baseline and save capture](RECOVERY-IMMEDIATE-BASELINE-AND-SAVE-CAPTURE-2026-12-13.md). The installed GTK picker, interrupted-save recovery, explicit restore, and target-VM crash behavior remain open acceptance requirements.
