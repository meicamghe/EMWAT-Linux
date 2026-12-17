import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from emwat_linux.primary_profile_manager import (
    PrimaryProfileConflict,
    PrimaryProfileOfficeManager,
    _validate_primary_profile_path,
)
from emwat_linux.primary_profile_probe import PrimaryProfileProbe


class FakeProcess:
    def __init__(self, _command, **_kwargs):
        self.returncode = None
        self.terminated = False
        self.waited = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = 0

    def wait(self, timeout=None):
        self.waited = True
        return self.returncode


class FakeDesktopManager:
    def createInstanceWithContext(self, name, context):
        assert name == "com.sun.star.frame.Desktop"
        return object()


class FakeContext:
    ServiceManager = FakeDesktopManager()


class PrimaryProfileOfficeManagerTests(unittest.TestCase):
    def test_primary_profile_rejects_group_writable_profile_components(self):
        with tempfile.TemporaryDirectory(prefix="emwat-profile-permissions-") as directory:
            root = Path(directory) / "profile"
            user = root / "user"
            user.mkdir(parents=True)
            registry = user / "registrymodifications.xcu"
            registry.write_text("<items/>", encoding="utf-8")
            for path, mode in (
                (root, 0o770),
                (user, 0o770),
                (registry, 0o660),
            ):
                with self.subTest(path=path.name):
                    path.chmod(mode)
                    with self.assertRaisesRegex(PrimaryProfileConflict, "unsafe_profile_path"):
                        _validate_primary_profile_path(root)
                    path.chmod(0o700 if path.is_dir() else 0o600)

    def test_primary_profile_rejects_group_writable_manager_lock_directory(self):
        with tempfile.TemporaryDirectory(prefix="emwat-manager-lock-") as directory:
            lock_dir = Path(directory) / "state"
            lock_dir.mkdir(mode=0o770)
            lock_dir.chmod(0o770)
            manager = PrimaryProfileOfficeManager(
                profile_root=Path(directory) / "profile",
                process_factory=Mock(),
                connector=Mock(),
                probe=self.available_probe,
            )
            manager._ownership_lock_path = lock_dir / "primary.lock"
            with self.assertRaisesRegex(PrimaryProfileConflict, "unsafe_manager_state"):
                manager._acquire_ownership_lock()
            self.assertFalse((lock_dir / "primary.lock").exists())

    def available_probe(self, _path):
        return PrimaryProfileProbe(
            "available", True, True, True, False, False
        )

    def test_multiple_documents_share_one_process_and_context(self):
        processes = []

        def process_factory(command, **kwargs):
            process = FakeProcess(command, **kwargs)
            processes.append((command, process, kwargs))
            return process

        connector = Mock(return_value=FakeContext())
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-test",
            process_factory=process_factory,
            connector=connector,
            probe=self.available_probe,
        )
        first = manager.acquire()
        second = manager.acquire()

        self.assertEqual(len(processes), 1)
        self.assertEqual(connector.call_count, 1)
        self.assertIs(first.process, second.process)
        self.assertIs(first.context, second.context)
        self.assertIs(first.desktop, second.desktop)
        self.assertEqual(manager.active_session_count, 2)
        self.assertTrue(manager.process_owned)

        manager.release(first)
        self.assertEqual(manager.active_session_count, 1)
        self.assertIsNone(first.process.returncode)
        manager.release(second)
        self.assertEqual(manager.active_session_count, 0)
        self.assertIsNone(second.process.returncode)

        manager.shutdown()
        self.assertTrue(second.process.terminated)
        self.assertTrue(second.process.waited)

    def test_missing_profile_is_created_by_the_owned_persistent_process(self):
        with tempfile.TemporaryDirectory(prefix="emwat-profile-bootstrap-") as directory:
            profile_root = Path(directory) / "profile"
            processes = []

            def process_factory(command, **kwargs):
                self.assertFalse(profile_root.exists())
                self.assertNotIn("--terminate_after_init", command)
                self.assertTrue(any(
                    item.startswith("-env:UserInstallation=")
                    and item.endswith(profile_root.as_uri())
                    for item in command
                ))
                user = profile_root / "user"
                user.mkdir(parents=True)
                (user / "registrymodifications.xcu").write_text(
                    "created-by-owned-process", encoding="utf-8"
                )
                process = FakeProcess(command, **kwargs)
                processes.append(process)
                return process

            def probe(_path):
                if not profile_root.exists():
                    return PrimaryProfileProbe(
                        "not_found", False, False, False, False, False
                    )
                return PrimaryProfileProbe(
                    "available", True, True, True, False, False
                )

            manager = PrimaryProfileOfficeManager(
                profile_root=profile_root,
                process_factory=process_factory,
                connector=Mock(return_value=FakeContext()),
                probe=probe,
            )
            lease = manager.acquire()
            try:
                self.assertEqual(len(processes), 1)
                self.assertTrue(
                    (profile_root / "user" / "registrymodifications.xcu").is_file()
                )
                self.assertIs(lease.process, processes[0])
            finally:
                manager.release(lease)
                manager.shutdown()

    def test_partially_initialized_profile_is_not_repaired_or_reset(self):
        process_factory = Mock()
        probe = Mock(return_value=PrimaryProfileProbe(
            "not_initialized", True, True, False, False, False
        ))
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-partial",
            process_factory=process_factory,
            connector=Mock(),
            probe=probe,
        )
        with self.assertRaises(PrimaryProfileConflict) as raised:
            manager.acquire()
        self.assertEqual(raised.exception.status, "not_initialized")
        process_factory.assert_not_called()

    def test_interprocess_ownership_lock_prevents_second_manager_start(self):
        profile_root = "/tmp/emwat-primary-profile-interprocess"
        first = PrimaryProfileOfficeManager(
            profile_root=profile_root,
            process_factory=lambda command, **kwargs: FakeProcess(command, **kwargs),
            connector=Mock(return_value=FakeContext()),
            probe=self.available_probe,
        )
        second_factory = Mock()
        second = PrimaryProfileOfficeManager(
            profile_root=profile_root,
            process_factory=second_factory,
            connector=Mock(return_value=FakeContext()),
            probe=self.available_probe,
        )
        lease = first.acquire()
        try:
            with self.assertRaisesRegex(PrimaryProfileConflict, "another_service"):
                second.acquire()
            second_factory.assert_not_called()
        finally:
            first.release(lease)
            first.shutdown()

    def test_profile_conflict_does_not_start_or_mutate_office(self):
        process_factory = Mock()
        probe = Mock(return_value=PrimaryProfileProbe(
            "process_detected", True, True, True, False, True
        ))
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-conflict",
            process_factory=process_factory,
            connector=Mock(),
            probe=probe,
        )
        with self.assertRaises(PrimaryProfileConflict) as raised:
            manager.acquire()
        self.assertEqual(raised.exception.status, "process_detected")
        process_factory.assert_not_called()

    def test_release_rejects_foreign_or_duplicate_lease(self):
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-release",
            process_factory=lambda command, **kwargs: FakeProcess(command, **kwargs),
            connector=Mock(return_value=FakeContext()),
            probe=self.available_probe,
        )
        lease = manager.acquire()
        with self.assertRaisesRegex(RuntimeError, "lease_not_active"):
            manager.release(type(lease)(
                token="foreign", process=lease.process, port=lease.port,
                context=lease.context, desktop=lease.desktop
            ))
        manager.release(lease)
        with self.assertRaisesRegex(RuntimeError, "lease_not_active"):
            manager.release(lease)
        manager.shutdown()

    def test_shutdown_refuses_active_sessions(self):
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-active",
            process_factory=lambda command, **kwargs: FakeProcess(command, **kwargs),
            connector=Mock(return_value=FakeContext()),
            probe=self.available_probe,
        )
        lease = manager.acquire()
        with self.assertRaisesRegex(RuntimeError, "active_sessions"):
            manager.shutdown()
        manager.release(lease)
        manager.shutdown()


    def test_startup_cleanup_timeout_preserves_process_ownership(self):
        class StuckProcess(FakeProcess):
            def terminate(self):
                self.terminated = True

            def wait(self, timeout=None):
                raise subprocess.TimeoutExpired("soffice", timeout)

        process = StuckProcess(["soffice"])
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-stuck",
            process_factory=lambda command, **kwargs: process,
            connector=Mock(side_effect=RuntimeError("uno_connect_failed")),
            probe=self.available_probe,
        )
        with self.assertRaisesRegex(RuntimeError, "startup_cleanup_timeout"):
            manager.acquire()
        self.assertTrue(manager.process_owned)
        self.assertIs(manager._process, process)
        self.assertEqual(manager.active_session_count, 0)
        with self.assertRaisesRegex(RuntimeError, "startup_cleanup_pending"):
            manager.acquire()
        self.assertIs(manager._process, process)
        self.assertEqual(manager.active_session_count, 0)

    def test_shutdown_never_kills_a_process_that_was_not_started_by_manager(self):
        manager = PrimaryProfileOfficeManager(
            profile_root="/tmp/emwat-primary-profile-unowned",
            process_factory=lambda command, **kwargs: FakeProcess(command, **kwargs),
            connector=Mock(return_value=FakeContext()),
            probe=self.available_probe,
        )
        lease = manager.acquire()
        manager.release(lease)
        manager._owns_process = False
        with self.assertRaisesRegex(RuntimeError, "unowned"):
            manager.shutdown()
        self.assertIsNotNone(manager._process)


if __name__ == "__main__":
    unittest.main()
