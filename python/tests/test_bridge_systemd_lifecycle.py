from pathlib import Path
import unittest


class BridgeSystemdLifecycleTests(unittest.TestCase):
    def test_service_stops_all_owned_libreoffice_children_on_restart(self):
        repository_root = Path(__file__).resolve().parents[2]
        unit = (
            repository_root
            / "packaging"
            / "systemd"
            / "emwat-linux-bridge.service"
        ).read_text(encoding="utf-8")

        self.assertIn("KillMode=control-group", unit)
        self.assertNotIn("KillMode=process", unit)
        self.assertIn("TimeoutStopSec=30", unit)
        self.assertIn("SendSIGKILL=yes", unit)

    def test_service_keeps_user_desktop_processes_outside_its_cgroup(self):
        repository_root = Path(__file__).resolve().parents[2]
        unit = (
            repository_root
            / "packaging"
            / "systemd"
            / "emwat-linux-bridge.service"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "LibreOffice/soffice processes are children of this unit",
            unit,
        )
        self.assertIn("KillMode=control-group", unit)


if __name__ == "__main__":
    unittest.main()
