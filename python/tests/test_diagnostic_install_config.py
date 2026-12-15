from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_user_session_installer_enables_open_diagnostics_without_overriding_choice():
    installer = (ROOT / "packaging" / "install-user-session.sh").read_text(
        encoding="utf-8"
    )
    example = (ROOT / "packaging" / "systemd" / "bridge.env.example").read_text(
        encoding="utf-8"
    )

    assert "EMWAT_DIAGNOSTICS=1" in example
    assert "grep -q '^EMWAT_DIAGNOSTICS=' \"$config_dir/bridge.env\"" in installer
    assert "printf '\\n# Local metadata-only diagnostics; set to 0 to disable.\\nEMWAT_DIAGNOSTICS=1\\n'" in installer
    assert "chmod 0600 \"$config_dir/bridge.env\"" in installer


def test_diagnostic_report_path_and_privacy_contract_are_documented():
    documentation = (
        ROOT / "docs" / "LOCAL-OPEN-TIME-DIAGNOSTICS-2026-12-09.md"
    ).read_text(encoding="utf-8")

    assert "~/.local/share/emwat-linux/diagnostics/" in documentation
    assert "EMWAT_DIAGNOSTICS=0" in documentation
    assert "does not capture Word COM" in documentation
