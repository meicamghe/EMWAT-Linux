import io
from collections import namedtuple
from types import SimpleNamespace
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from emwat_linux import doctor


PythonVersion = namedtuple("PythonVersion", "major minor micro releaselevel serial")


class DoctorTests(unittest.TestCase):
    def test_collect_checks_reports_required_optional_and_service_components(self):
        with (
            patch.object(doctor.shutil, "which", side_effect=lambda name: "/usr/bin/soffice" if name == "soffice" else None),
            patch.object(doctor, "_module_available", return_value=True),
            patch.object(doctor, "_gtk4_available", return_value=False),
            patch.object(doctor, "_user_service_status", return_value=(False, "emwat.service is not installed for this user")),
        ):
            checks = doctor.collect_checks()

        by_name = {check.name: check for check in checks}
        self.assertTrue(by_name["libreoffice"].available)
        self.assertTrue(by_name["uno"].available)
        self.assertFalse(by_name["gtk4"].available)
        self.assertFalse(by_name["gtk4"].required)
        self.assertFalse(by_name["emwat_service"].available)
        self.assertFalse(by_name["emwat_service"].required)
        self.assertIn("not installed", by_name["emwat_service"].detail)

    def test_missing_required_dependency_returns_failure(self):
        with (
            patch.object(doctor.shutil, "which", return_value=None),
            patch.object(doctor, "_module_available", return_value=False),
            patch.object(doctor, "_gtk4_available", return_value=False),
            patch.object(doctor, "_user_service_status", return_value=(False, "unit missing")),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main([])

        self.assertEqual(result, 1)
        self.assertIn("libreoffice", output.getvalue())
        self.assertIn("uno", output.getvalue())
        self.assertIn("WARNING", output.getvalue())

    def test_optional_gtk_and_missing_service_do_not_fail_dependency_diagnostics(self):
        with (
            patch.object(doctor.shutil, "which", return_value="/usr/bin/libreoffice"),
            patch.object(doctor, "_module_available", return_value=True),
            patch.object(doctor, "_gtk4_available", return_value=False),
            patch.object(doctor, "_user_service_status", return_value=(False, "unit missing")),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main([])

        self.assertEqual(result, 0)
        self.assertIn("WARNING", output.getvalue())
        self.assertIn("emwat_service", output.getvalue())

    def test_json_output_is_machine_readable_and_includes_service_state(self):
        import json

        with (
            patch.object(doctor.shutil, "which", return_value="/usr/bin/libreoffice"),
            patch.object(doctor, "_module_available", return_value=True),
            patch.object(doctor, "_gtk4_available", return_value=True),
            patch.object(doctor, "_user_service_status", return_value=(True, "active")),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main(["--json"])

        self.assertEqual(result, 0)
        parsed = json.loads(output.getvalue())
        self.assertEqual(
            {item["name"] for item in parsed},
            {"python", "libreoffice", "uno", "gtk4", "emwat_service", "libreoffice_primary_profile"},
        )
        service = next(item for item in parsed if item["name"] == "emwat_service")
        self.assertTrue(service["available"])

    def test_profile_lock_is_a_warning_and_is_never_a_required_dependency(self):
        with (
            patch.object(doctor.shutil, "which", return_value="/usr/bin/libreoffice"),
            patch.object(doctor, "_module_available", return_value=True),
            patch.object(doctor, "_gtk4_available", return_value=True),
            patch.object(doctor, "_user_service_status", return_value=(True, "active")),
            patch.object(
                doctor,
                "probe_primary_profile",
                return_value=SimpleNamespace(status="locked_or_stale", available=False),
            ),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main([])

        self.assertEqual(result, 0)
        self.assertIn("WARNING  libreoffice_primary_profile", output.getvalue())
        self.assertIn("will not be removed automatically", output.getvalue())

    def test_user_service_status_distinguishes_missing_unit(self):
        completed = type("Completed", (), {"returncode": 3, "stdout": "not-found\n", "stderr": ""})()
        with (
            patch.object(doctor.shutil, "which", return_value="/usr/bin/systemctl"),
            patch.object(doctor.subprocess, "run", side_effect=[completed, completed]),
        ):
            available, detail = doctor._user_service_status()
        self.assertFalse(available)
        self.assertIn("not installed", detail)

    def test_python_below_minimum_version_is_required_failure(self):
        with (
            patch.object(doctor.sys, "version_info", PythonVersion(3, 9, 18, "final", 0)),
            patch.object(doctor.shutil, "which", return_value="/usr/bin/libreoffice"),
            patch.object(doctor, "_module_available", return_value=True),
            patch.object(doctor, "_gtk4_available", return_value=True),
            patch.object(doctor, "_user_service_status", return_value=(True, "active")),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main([])

        self.assertEqual(result, 1)
        self.assertIn("MISSING  python: 3.9.18", output.getvalue())
        self.assertIn("Required runtime dependencies are missing: python", output.getvalue())

    def test_json_reports_missing_required_runtime_with_failure_exit_code(self):
        import json

        with (
            patch.object(doctor.sys, "version_info", PythonVersion(3, 12, 0, "final", 0)),
            patch.object(doctor.shutil, "which", return_value=None),
            patch.object(doctor, "_module_available", return_value=False),
            patch.object(doctor, "_gtk4_available", return_value=False),
            patch.object(doctor, "_user_service_status", return_value=(False, "unit missing")),
        ):
            output = io.StringIO()
            with redirect_stdout(output):
                result = doctor.main(["--json"])

        self.assertEqual(result, 1)
        parsed = json.loads(output.getvalue())
        by_name = {item["name"]: item for item in parsed}
        self.assertFalse(by_name["libreoffice"]["available"])
        self.assertTrue(by_name["libreoffice"]["required"])
        self.assertFalse(by_name["gtk4"]["available"])
        self.assertFalse(by_name["gtk4"]["required"])
        self.assertFalse(by_name["emwat_service"]["available"])
        self.assertFalse(by_name["emwat_service"]["required"])


if __name__ == "__main__":
    unittest.main()
