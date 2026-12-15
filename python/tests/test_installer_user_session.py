from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGING = REPO_ROOT / "packaging"


class OfflineUserSessionInstallerTests(unittest.TestCase):
    def test_installer_shell_sources_parse_independently(self):
        for name in (
            "install-offline-bundle.sh",
            "install-user-session.sh",
            "emwat-linux-session-start.sh",
        ):
            with self.subTest(name=name):
                shell = "bash" if name == "emwat-linux-session-start.sh" else "sh"
                result = subprocess.run(
                    [shell, "-n", str(PACKAGING / name)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_helper_installs_unit_autostart_and_default_diagnostics(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "home"
            home.mkdir()
            source = root / "sources"
            source.mkdir()
            unit = source / "emwat-linux-bridge.service"
            env = source / "bridge.env.example"
            session = source / "emwat-linux-session-start.sh"
            unit.write_text("[Unit]\nDescription=Test bridge\n", encoding="utf-8")
            env.write_text("EMWAT_HOST=127.0.0.1\n", encoding="utf-8")
            session.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

            fake_bin = root / "bin"
            fake_bin.mkdir()
            systemctl = fake_bin / "systemctl"
            systemctl.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            systemctl.chmod(0o755)

            environment = os.environ.copy()
            environment.update(
                {
                    "HOME": str(home),
                    "USER": "emwat-test",
                    "PATH": f"{fake_bin}:{environment.get('PATH', '')}",
                    "EMWAT_UNIT_SOURCE": str(unit),
                    "EMWAT_ENV_SOURCE": str(env),
                    "EMWAT_SESSION_SOURCE": str(session),
                }
            )
            result = subprocess.run(
                ["sh", str(PACKAGING / "install-user-session.sh")],
                env=environment,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            unit_dir = home / ".config/systemd/user"
            config = home / ".config/emwat-linux/bridge.env"
            session_target = home / ".local/share/emwat-linux/bin/emwat-linux-session-start"
            desktop = home / ".config/autostart/emwat-linux-bridge.desktop"
            self.assertTrue((unit_dir / "emwat-linux-bridge.service").is_file())
            self.assertTrue((unit_dir / "emwat.service").is_symlink())
            self.assertTrue((unit_dir / "default.target.wants/emwat-linux-bridge.service").is_symlink())
            self.assertTrue(session_target.is_file())
            self.assertTrue(desktop.is_file())
            configured = config.read_text(encoding="utf-8")
            self.assertIn("EMWAT_DIAGNOSTICS=1", configured)
            self.assertIn("EMWAT_CAPTURE_PAYLOADS=0", configured)
            self.assertIn(str(session_target), desktop.read_text(encoding="utf-8"))

    def test_offline_bundle_uses_isolated_helper_and_launches_management_window(self):
        installer = (PACKAGING / "install-offline-bundle.sh").read_text(encoding="utf-8")
        builder = (PACKAGING / "build-offline-bundle.sh").read_text(encoding="utf-8")
        self.assertIn('user_session_source="$bundle_dir/install-user-session.sh"', installer)
        self.assertIn('sh "$user_session_source"', installer)
        self.assertNotIn('sh -eu -c', installer)
        self.assertIn('install-user-session.sh" "$bundle/install-user-session.sh"', builder)
        self.assertIn('/usr/bin/emwat-linux', installer)
        self.assertIn('management-window.log', installer)
        self.assertIn('no graphical display was available', installer)

    def test_session_helper_refreshes_stale_graphical_environment(self):
        helper = (PACKAGING / "emwat-linux-session-start.sh").read_text(encoding="utf-8")
        # A healthy /healthz response must not hide a service process that was
        # started before XDG autostart imported the graphical login variables.
        self.assertIn('systemctl --user show --property=MainPID --value "$SERVICE"', helper)
        self.assertIn('/proc/{int(sys.argv[1])}/environ', helper)
        self.assertIn('if bridge_ready && service_session_environment_matches; then', helper)
        self.assertIn('systemctl --user restart "$SERVICE"', helper)
        self.assertIn('bridge health endpoint and graphical session environment are ready', helper)
        self.assertIn('"DBUS_SESSION_BUS_ADDRESS"', helper)
        self.assertIn('"WAYLAND_DISPLAY"', helper)

    def test_helper_preserves_explicit_diagnostics_opt_out(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            home = root / "home"
            home.mkdir()
            source = root / "sources"
            source.mkdir()
            unit = source / "unit.service"
            env = source / "bridge.env"
            session = source / "session.sh"
            unit.write_text("[Unit]\n", encoding="utf-8")
            env.write_text("EMWAT_DIAGNOSTICS=0\nEMWAT_CAPTURE_PAYLOADS=1\n", encoding="utf-8")
            session.write_text("#!/bin/sh\n", encoding="utf-8")
            fake_bin = root / "bin"
            fake_bin.mkdir()
            systemctl = fake_bin / "systemctl"
            systemctl.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
            systemctl.chmod(0o755)

            environment = os.environ.copy()
            environment.update(
                {
                    "HOME": str(home),
                    "PATH": f"{fake_bin}:{environment.get('PATH', '')}",
                    "EMWAT_UNIT_SOURCE": str(unit),
                    "EMWAT_ENV_SOURCE": str(env),
                    "EMWAT_SESSION_SOURCE": str(session),
                }
            )
            result = subprocess.run(
                ["sh", str(PACKAGING / "install-user-session.sh")],
                env=environment,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            values = (home / ".config/emwat-linux/bridge.env").read_text(encoding="utf-8")
            self.assertEqual(values.count("EMWAT_DIAGNOSTICS="), 1)
            self.assertIn("EMWAT_DIAGNOSTICS=0", values)
            self.assertIn("EMWAT_CAPTURE_PAYLOADS=1", values)


if __name__ == "__main__":
    unittest.main()
