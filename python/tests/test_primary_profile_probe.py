import os
from pathlib import Path
import tempfile
import unittest

from emwat_linux.primary_profile_probe import (
    default_primary_profile_root,
    probe_primary_profile,
)


class PrimaryProfileProbeTests(unittest.TestCase):
    def _profile(self, root: Path) -> Path:
        user = root / "user"
        user.mkdir(parents=True)
        (user / "registrymodifications.xcu").write_text("<items/>", encoding="utf-8")
        return root

    def test_default_profile_path_respects_xdg_config_home(self):
        self.assertEqual(
            default_primary_profile_root(
                home="/home/tester",
                xdg_config_home="/home/tester/custom-config",
            ),
            Path("/home/tester/custom-config/libreoffice/4"),
        )

    def test_reports_missing_profile_without_creating_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "missing"
            proc = Path(temporary) / "proc"
            proc.mkdir()
            result = probe_primary_profile(root, proc_root=proc)
            self.assertEqual(result.status, "not_found")
            self.assertFalse(root.exists())

    def test_reports_uninitialized_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "libreoffice" / "4"
            root.mkdir(parents=True)
            proc = Path(temporary) / "proc"
            proc.mkdir()
            result = probe_primary_profile(root, proc_root=proc)
            self.assertEqual(result.status, "not_initialized")

    def test_detects_default_office_owner_before_profile_directory_exists(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "missing-profile"
            proc = base / "proc"
            process = proc / "1234"
            process.mkdir(parents=True)
            (process / "exe").symlink_to("/usr/lib/libreoffice/program/soffice.bin")
            (process / "cmdline").write_bytes(b"soffice.bin\\0--writer\\0")
            result = probe_primary_profile(root, proc_root=proc, uid=os.getuid())
            self.assertEqual(result.status, "process_detected")
            self.assertFalse(root.exists())
            self.assertTrue(result.matching_process_present)

    def test_reports_available_only_for_initialized_unlocked_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self._profile(Path(temporary) / "libreoffice" / "4")
            proc = Path(temporary) / "proc"
            proc.mkdir()
            result = probe_primary_profile(root, proc_root=proc)
            self.assertEqual(result.status, "available")
            self.assertTrue(result.available)
            self.assertTrue(result.registry_present)

    def test_existing_lock_is_never_removed_or_treated_as_available(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self._profile(Path(temporary) / "libreoffice" / "4")
            lock = root / "user" / ".lock"
            lock.write_text("opaque lock metadata", encoding="utf-8")
            result = probe_primary_profile(root, proc_root=Path(temporary) / "proc")
            self.assertEqual(result.status, "locked_or_stale")
            self.assertTrue(lock.is_file())
            self.assertEqual(lock.read_text(encoding="utf-8"), "opaque lock metadata")

    def test_symlinked_lock_is_reported_locked_without_following_or_removing_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = self._profile(base / "libreoffice" / "4")
            external_target = base / "outside-lock-target"
            external_target.write_text("opaque", encoding="utf-8")
            lock = root / "user" / ".lock"
            lock.symlink_to(external_target)
            result = probe_primary_profile(root, proc_root=base / "proc")
            self.assertEqual(result.status, "locked_or_stale")
            self.assertTrue(lock.is_symlink())
            self.assertEqual(external_target.read_text(encoding="utf-8"), "opaque")

    def test_symlinked_profile_is_reported_unsafe(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            actual = self._profile(base / "actual")
            alias = base / "alias"
            alias.symlink_to(actual, target_is_directory=True)
            result = probe_primary_profile(alias, proc_root=base / "proc")
            self.assertEqual(result.status, "unsafe")

    def test_unavailable_proc_inspection_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self._profile(Path(temporary) / "libreoffice" / "4")
            result = probe_primary_profile(root, proc_root=Path(temporary) / "missing-proc")
            self.assertEqual(result.status, "inspection_unavailable")
            self.assertFalse(result.available)

    def test_detects_running_office_process_with_explicit_primary_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = self._profile(base / "libreoffice" / "4")
            proc = base / "proc"
            process = proc / "1234"
            process.mkdir(parents=True)
            (process / "exe").symlink_to("/usr/lib/libreoffice/program/soffice.bin")
            profile_url = root.as_uri()
            (process / "cmdline").write_bytes(
                f"soffice.bin\0-env:UserInstallation={profile_url}\0".encode()
            )
            result = probe_primary_profile(root, proc_root=proc, uid=os.getuid())
            self.assertEqual(result.status, "process_detected")
            self.assertTrue(result.matching_process_present)

    def test_detects_default_profile_owner_without_explicit_profile_argument(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = self._profile(base / "libreoffice" / "4")
            proc = base / "proc"
            process = proc / "5678"
            process.mkdir(parents=True)
            (process / "exe").symlink_to("/usr/lib/libreoffice/program/soffice.bin")
            (process / "cmdline").write_bytes(b"soffice.bin\0--writer\0")
            result = probe_primary_profile(root, proc_root=proc, uid=os.getuid())
            self.assertEqual(result.status, "process_detected")

    def test_ignores_office_process_using_a_different_explicit_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = self._profile(base / "libreoffice" / "4")
            other = base / "temporary-profile"
            other.mkdir()
            proc = base / "proc"
            process = proc / "1235"
            process.mkdir(parents=True)
            (process / "exe").symlink_to("/usr/lib/libreoffice/program/soffice.bin")
            (process / "cmdline").write_bytes(
                f"soffice.bin\0-env:UserInstallation={other.as_uri()}\0".encode()
            )
            result = probe_primary_profile(root, proc_root=proc, uid=os.getuid())
            self.assertEqual(result.status, "available")
            self.assertFalse(result.matching_process_present)


if __name__ == "__main__":
    unittest.main()
