import json
import subprocess
import unittest
from unittest.mock import patch


class _Response:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps({"status": "ok"}).encode("utf-8")


class SystemdUserServiceControllerTests(unittest.TestCase):
    def test_active_systemd_unit_is_not_ready_without_health_response(self):
        from emwat_linux.systemd_user_service import SystemdUserServiceController

        controller = SystemdUserServiceController()
        active = subprocess.CompletedProcess(args=[], returncode=0, stdout="active\n", stderr="")
        with (
            patch("emwat_linux.systemd_user_service.subprocess.run", return_value=active),
            patch("emwat_linux.systemd_user_service.urllib.request.urlopen", side_effect=OSError("not ready")),
        ):
            self.assertEqual(controller.state.value, "failed")
        self.assertEqual(controller.failure, "service_active_but_health_endpoint_not_ready")

    def test_start_waits_for_real_health_endpoint(self):
        from emwat_linux.systemd_user_service import SystemdUserServiceController

        controller = SystemdUserServiceController()
        active = subprocess.CompletedProcess(args=[], returncode=0, stdout="active\n", stderr="")
        with (
            patch("emwat_linux.systemd_user_service.subprocess.run", return_value=active) as run,
            patch("emwat_linux.systemd_user_service.urllib.request.urlopen", return_value=_Response()),
            patch("emwat_linux.systemd_user_service.time.sleep"),
        ):
            controller.start()
            self.assertEqual(controller.state.value, "running")
        self.assertEqual(run.call_args_list[0].args[0][:4], ["systemctl", "--user", "start", "emwat-linux-bridge.service"])

    def test_stop_controls_only_the_user_unit(self):
        from emwat_linux.systemd_user_service import SystemdUserServiceController

        controller = SystemdUserServiceController()
        inactive = subprocess.CompletedProcess(args=[], returncode=0, stdout="inactive\n", stderr="")
        with (
            patch("emwat_linux.systemd_user_service.subprocess.run", return_value=inactive) as run,
            patch("emwat_linux.systemd_user_service.time.sleep"),
        ):
            controller.stop()
            self.assertEqual(controller.state.value, "stopped")
        self.assertEqual(run.call_args_list[0].args[0][:4], ["systemctl", "--user", "stop", "emwat-linux-bridge.service"])

    def test_rejects_invalid_unit_name(self):
        from emwat_linux.systemd_user_service import SystemdUserServiceController

        for value in ("", " unit", "unit "):
            with self.subTest(value=value), self.assertRaises(ValueError):
                SystemdUserServiceController(value)


if __name__ == "__main__":
    unittest.main()
