import hashlib
import os
from pathlib import Path
import stat
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from emwat_linux.recovery_store import RecoverySnapshotStore, RecoveryStoreError


class RecoverySnapshotStoreTests(unittest.TestCase):
    def test_snapshot_is_atomic_private_and_verifiable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            store = RecoverySnapshotStore(root)
            session_id = store.create_session()
            payload = bytes.fromhex("D0CF11E0A1B11AE1") + b"legacy-word-document"

            info = store.save_snapshot(session_id, payload)

            self.assertTrue(info.document_name.startswith("document-"))
            self.assertTrue(info.document_name.endswith(".doc"))
            self.assertEqual(info.size_bytes, len(payload))
            self.assertEqual(info.sha256, hashlib.sha256(payload).hexdigest())
            self.assertEqual(store.load_snapshot(session_id), payload)
            self.assertEqual(len(store.list_snapshots()), 1)
            self.assertEqual(stat.S_IMODE((root / session_id).stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(info.document_path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE((root / session_id / "manifest.json").stat().st_mode), 0o600)

            store.remove_session(session_id)
            self.assertEqual(store.list_snapshots(), ())

    def test_concurrent_writers_leave_one_consistent_manifest_and_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            first_store = RecoverySnapshotStore(root)
            second_store = RecoverySnapshotStore(root)
            session_id = first_store.create_session()
            payloads = tuple(
                bytes.fromhex("D0CF11E0A1B11AE1") + f"writer-{index}".encode()
                for index in range(24)
            )

            def save(index):
                store = first_store if index % 2 else second_store
                return store.save_snapshot(session_id, payloads[index])

            def list_during_writes(_index):
                store = first_store if _index % 2 else second_store
                return store.list_snapshots()

            with ThreadPoolExecutor(max_workers=8) as executor:
                save_futures = [
                    executor.submit(save, index) for index in range(len(payloads))
                ]
                list_futures = [
                    executor.submit(list_during_writes, index) for index in range(24)
                ]
                saved_items = [future.result() for future in save_futures]
                listings = [future.result() for future in list_futures]

            for item in saved_items:
                self.assertEqual(
                    item.document_name, f"document-{item.sha256}.doc"
                )
            for listing in listings:
                self.assertIsInstance(listing, tuple)
                for item in listing:
                    self.assertEqual(
                        item.document_name, f"document-{item.sha256}.doc"
                    )

            final_payload = first_store.load_snapshot(session_id)
            self.assertIn(final_payload, payloads)
            documents = tuple((root / session_id).glob("document-*"))
            self.assertEqual(len(documents), 1)
            self.assertEqual(documents[0].read_bytes(), final_payload)

    def test_store_lock_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            root.mkdir(mode=0o700)
            outside = Path(temporary) / "outside-lock"
            outside.write_text("not a lock", encoding="utf-8")
            (root / ".store.lock").symlink_to(outside)

            store = RecoverySnapshotStore(root)
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_store_lock_invalid"):
                store.create_session()
            self.assertEqual(outside.read_text(encoding="utf-8"), "not a lock")

    def test_store_lock_hard_link_is_rejected_without_chmod_side_effect(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            root.mkdir(mode=0o700)
            outside = Path(temporary) / "outside-lock"
            outside.write_text("not a lock", encoding="utf-8")
            outside.chmod(0o644)
            os.link(outside, root / ".store.lock")

            store = RecoverySnapshotStore(root)
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_store_lock_invalid"):
                store.create_session()
            self.assertEqual(outside.read_text(encoding="utf-8"), "not a lock")
            self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o644)


    def test_docx_container_is_recognized(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            session_id = store.create_session()
            payload = b"PK\x03\x04" + b"synthetic-docx"
            info = store.save_snapshot(session_id, payload)
            self.assertTrue(info.document_name.startswith("document-"))
            self.assertTrue(info.document_name.endswith(".docx"))
            self.assertEqual(store.load_snapshot(session_id), payload)

    def test_manifest_switch_keeps_previous_snapshot_if_update_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            session_id = store.create_session()
            first = bytes.fromhex("D0CF11E0A1B11AE1") + b"first-document"
            second = bytes.fromhex("D0CF11E0A1B11AE1") + b"second-document"
            store.save_snapshot(session_id, first)

            atomic_write = store._atomic_write

            def fail_manifest(destination, payload):
                if destination.name == "manifest.json":
                    raise OSError("simulated_manifest_commit_failure")
                atomic_write(destination, payload)

            store._atomic_write = fail_manifest
            with self.assertRaisesRegex(OSError, "simulated_manifest_commit_failure"):
                store.save_snapshot(session_id, second)
            store._atomic_write = atomic_write

            self.assertEqual(store.load_snapshot(session_id), first)

            store.save_snapshot(session_id, second)
            document_files = tuple((Path(temporary) / "recovery" / session_id).glob("document-*"))
            self.assertEqual(len(document_files), 1)
            self.assertEqual(store.load_snapshot(session_id), second)

    def test_corrupted_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            session_id = store.create_session()
            info = store.save_snapshot(
                session_id,
                bytes.fromhex("D0CF11E0A1B11AE1") + b"document",
            )
            info.document_path.write_bytes(b"tampered")
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_snapshot_size_mismatch"):
                store.load_snapshot(session_id)

    def test_snapshot_size_limit_is_enforced(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery", max_snapshot_bytes=16)
            session_id = store.create_session()
            payload = bytes.fromhex("D0CF11E0A1B11AE1") + b"oversized"
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_snapshot_too_large"):
                store.save_snapshot(session_id, payload)
            self.assertFalse(store.has_snapshot(session_id))

    def test_corrupt_snapshot_is_not_listed_or_reported_as_available(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            session_id = store.create_session()
            info = store.save_snapshot(
                session_id,
                bytes.fromhex("D0CF11E0A1B11AE1") + b"document",
            )
            info.document_path.write_bytes(b"tampered")
            self.assertFalse(store.has_snapshot(session_id))
            self.assertEqual(store.list_snapshots(), ())

    def test_snapshot_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            store = RecoverySnapshotStore(root)
            session_id = store.create_session()
            outside = Path(temporary) / "outside.doc"
            outside.write_bytes(bytes.fromhex("D0CF11E0A1B11AE1") + b"outside")
            info = store.save_snapshot(session_id, outside.read_bytes())
            info.document_path.unlink()
            info.document_path.symlink_to(outside)
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_snapshot_unavailable"):
                store.load_snapshot(session_id)

    def test_restore_writes_verified_snapshot_atomically_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            store = RecoverySnapshotStore(root)
            session_id = store.create_session()
            payload = bytes.fromhex("D0CF11E0A1B11AE1") + b"recover-me"
            store.save_snapshot(session_id, payload)
            destination = Path(temporary) / "restored.doc"

            restored = store.restore_snapshot(session_id, destination)

            self.assertEqual(restored, destination)
            self.assertEqual(destination.read_bytes(), payload)
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o600)
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_restore_destination_exists"):
                store.restore_snapshot(session_id, destination)
            self.assertEqual(destination.read_bytes(), payload)

    def test_restore_rejects_wrong_extension(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            session_id = store.create_session()
            store.save_snapshot(session_id, bytes.fromhex("D0CF11E0A1B11AE1") + b"doc")
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_restore_extension_mismatch"):
                store.restore_snapshot(session_id, Path(temporary) / "restored.docx")

    def test_symlinked_recovery_root_is_rejected_and_not_enumerated(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            outside = base / "outside"
            outside.mkdir()
            store = RecoverySnapshotStore(outside)
            session_id = store.create_session()
            store.save_snapshot(
                session_id,
                bytes.fromhex("D0CF11E0A1B11AE1") + b"outside-document",
            )

            link = base / "recovery-link"
            link.symlink_to(outside, target_is_directory=True)
            linked_store = RecoverySnapshotStore(link)

            self.assertEqual(linked_store.list_snapshots(), ())
            with self.assertRaisesRegex(
                RecoveryStoreError, "recovery_root_symlink_rejected"
            ):
                linked_store.create_session()
            with self.assertRaisesRegex(
                RecoveryStoreError, "recovery_root_symlink_rejected"
            ):
                linked_store.load_snapshot(session_id)

    def test_remove_session_rejects_symlink_without_touching_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "recovery"
            store = RecoverySnapshotStore(root)
            session_id = store.create_session()
            outside = base / "outside"
            outside.mkdir()
            (outside / "keep.txt").write_text("keep", encoding="utf-8")
            (root / session_id).rmdir()
            (root / session_id).symlink_to(outside, target_is_directory=True)

            with self.assertRaisesRegex(
                RecoveryStoreError, "recovery_session_symlink_rejected"
            ):
                store.remove_session(session_id)

            self.assertEqual((outside / "keep.txt").read_text(encoding="utf-8"), "keep")

    def test_invalid_session_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            store = RecoverySnapshotStore(Path(temporary) / "recovery")
            with self.assertRaisesRegex(RecoveryStoreError, "recovery_session_id_invalid"):
                store.load_snapshot("../outside")


if __name__ == "__main__":
    unittest.main()
