import unittest


class GtkRecoveryViewImportTests(unittest.TestCase):
    def test_module_import_does_not_require_py_gobject(self):
        # GTK is loaded lazily by build_recovery_picker, keeping the bridge
        # and its headless test suite independent of a graphical session.
        from emwat_linux.gtk_recovery_view import build_recovery_picker

        self.assertTrue(callable(build_recovery_picker))

    def test_extreme_timestamp_does_not_crash_view_rendering(self):
        from emwat_linux.gtk_recovery_view import _format_timestamp

        self.assertEqual(_format_timestamp(1e300), "زمان نامعتبر")

    def test_restore_store_errors_have_actionable_messages(self):
        from emwat_linux.gtk_recovery_view import _restore_error_message
        from emwat_linux.recovery_store import RecoveryStoreError

        cases = {
            "recovery_restore_destination_exists": "فایل مقصد از قبل وجود دارد؛ نام دیگری انتخاب کنید.",
            "recovery_restore_extension_mismatch": "پسوند فایل مقصد با نوع سند بازیابی‌شده سازگار نیست.",
            "recovery_restore_directory_missing": "پوشه مقصد وجود ندارد.",
        }
        for code, expected in cases.items():
            with self.subTest(code=code):
                self.assertEqual(
                    _restore_error_message(RecoveryStoreError(code)), expected
                )

        fallback = _restore_error_message(
            RecoveryStoreError("recovery_restore_failed")
        )
        self.assertIn("بازیابی انجام نشد", fallback)


if __name__ == "__main__":
    unittest.main()
