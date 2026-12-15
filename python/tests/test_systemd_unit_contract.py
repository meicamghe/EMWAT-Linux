from pathlib import Path
import unittest


class SystemdUnitContractTests(unittest.TestCase):
    def test_bridge_unit_owns_libreoffice_descendants(self):
        unit_path = (
            Path(__file__).resolve().parents[2]
            / "packaging"
            / "systemd"
            / "emwat-linux-bridge.service"
        )
        unit = unit_path.read_text(encoding="utf-8")
        self.assertIn("KillMode=control-group", unit)
        self.assertNotIn("KillMode=process", unit)
        self.assertIn("TimeoutStopSec=infinity", unit)


if __name__ == "__main__":
    unittest.main()
