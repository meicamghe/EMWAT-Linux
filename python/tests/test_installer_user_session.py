from __future__ import annotations

import http.server
import json
import os
import subprocess
import threading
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
        self.assertIn('systemctl --user unset-environment "${unset_vars[@]}"', helper)
        self.assertIn('service_environment.get(key, "") != current', helper)

    def test_session_helper_restarts_stale_service_environment_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fake_bin = root / "bin"
            fake_bin.mkdir()
            pid_file = root / "service.pid"
            log_file = root / "systemctl.log"

            systemctl = fake_bin / "systemctl"
            systemctl.write_text(
                """#!/bin/sh
printf '%s\\n' "$*" >> "$SYSTEMCTL_LOG"
case "$*" in
  "--user show-environment") exit 0 ;;
  "--user import-environment "*) exit 0 ;;
  "--user is-active --quiet emwat-linux-bridge.service") exit 0 ;;
  "--user show --property=MainPID --value emwat-linux-bridge.service") cat "$PID_FILE"; exit 0 ;;
  "--user reset-failed emwat-linux-bridge.service") exit 0 ;;
  "--user restart emwat-linux-bridge.service") printf '%s\\n' "$MATCHING_PID" > "$PID_FILE"; exit 0 ;;
  *) exit 0 ;;
esac
""",
                encoding="utf-8",
            )
            systemctl.chmod(0o755)
            for name in ("logger", "dbus-update-activation-environment"):
                helper = fake_bin / name
                helper.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                helper.chmod(0o755)

            class HealthHandler(http.server.BaseHTTPRequestHandler):
                def do_GET(self):
                    body = json.dumps({"status": "ok"}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

                def log_message(self, _format, *_args):
                    return

            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HealthHandler)
            server_thread = threading.Thread(target=server.serve_forever, daemon=True)
            server_thread.start()

            current_environment = os.environ.copy()
            current_environment.pop("XAUTHORITY", None)
            current_environment.update(
                {
                    "DISPLAY": ":fresh",
                    "WAYLAND_DISPLAY": "wayland-fresh",
                    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/fresh-session-bus",
                    "XDG_RUNTIME_DIR": "/run/user/fresh",
                }
            )
            stale_environment = current_environment.copy()
            stale_environment.update(
                {
                    "DISPLAY": ":stale",
                    "WAYLAND_DISPLAY": "wayland-stale",
                    "DBUS_SESSION_BUS_ADDRESS": "unix:path=/stale-session-bus",
                    "XDG_RUNTIME_DIR": "/run/user/stale",
                    "XAUTHORITY": "/stale-session-xauthority",
                }
            )
            stale_process = subprocess.Popen(["sleep", "60"], env=stale_environment)
            matching_process = subprocess.Popen(["sleep", "60"], env=current_environment)
            pid_file.write_text(f"{stale_process.pid}\n", encoding="utf-8")

            environment = current_environment.copy()
            environment.update(
                {
                    "HOME": str(root),
                    "PATH": f"{fake_bin}:{environment.get('PATH', '')}",
                    "SYSTEMCTL_LOG": str(log_file),
                    "PID_FILE": str(pid_file),
                    "MATCHING_PID": str(matching_process.pid),
                    "EMWAT_HEALTH_URL": f"http://127.0.0.1:{server.server_port}/healthz",
                }
            )
            try:
                result = subprocess.run(
                    ["bash", str(PACKAGING / "emwat-linux-session-start.sh")],
                    env=environment,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                commands = log_file.read_text(encoding="utf-8").splitlines()
                self.assertEqual(
                    sum(command == "--user restart emwat-linux-bridge.service" for command in commands),
                    1,
                )
                self.assertTrue(
                    any(
                        command.startswith("--user unset-environment ")
                        and "XAUTHORITY" in command
                        for command in commands
                    ),
                    "stale XAUTHORITY was not cleared from the user manager",
                )

                # Once the service inherited the current login environment, a
                # second helper run must leave the healthy bridge untouched.
                log_file.write_text("", encoding="utf-8")
                result = subprocess.run(
                    ["bash", str(PACKAGING / "emwat-linux-session-start.sh")],
                    env=environment,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                commands = log_file.read_text(encoding="utf-8").splitlines()
                self.assertNotIn("--user restart emwat-linux-bridge.service", commands)
            finally:
                stale_process.terminate()
                matching_process.terminate()
                stale_process.wait(timeout=5)
                matching_process.wait(timeout=5)
                server.shutdown()
                server.server_close()
                server_thread.join(timeout=5)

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
