from __future__ import annotations

import pytest

from emwat_linux.service import (
    BridgeServiceConfig,
    _parse_parent_origins,
    check_runtime,
    load_config,
)


def test_load_config_uses_captured_almas_and_local_bridge_origins():
    config = load_config(
        {
            "EMWAT_PARENT_ORIGINS": "https://automation.bsi.ir",
            "EMWAT_BRIDGE_PORT": "1984",
        }
    )
    assert config.port == 1984
    assert config.allowed_origins == frozenset({"http://127.0.0.1:1984"})
    assert config.parent_origins == frozenset({"https://automation.bsi.ir"})


def test_parent_origins_are_normalized_case_insensitively():
    assert _parse_parent_origins("HTTPS://AUTOMATION.BSI.IR") == frozenset(
        {"https://automation.bsi.ir"}
    )


def test_load_config_accepts_multiple_explicit_parent_origins():
    config = load_config(
        {
            "EMWAT_PARENT_ORIGINS": "https://automation.bsi.ir,https://almas.example",
            "EMWAT_BRIDGE_PORT": "1984",
        }
    )
    assert config.parent_origins == frozenset(
        {"https://automation.bsi.ir", "https://almas.example"}
    )


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "*",
        "null",
        "https://automation.bsi.ir/path",
        "https://user:pass@automation.bsi.ir",
        "https://automation.bsi.ir?x=1",
        "ftp://automation.bsi.ir",
        "https://automation.bsi.ir:99999",
        "https://automation.bsi.ir\\n.evil",
    ],
)
def test_parent_origin_parser_rejects_non_origin_values(raw):
    with pytest.raises(ValueError):
        _parse_parent_origins(raw)


@pytest.mark.parametrize("port", ["0", "65536", "-1", "abc", "1.5"])
def test_load_config_rejects_invalid_ports(port):
    with pytest.raises(ValueError):
        load_config(
            {
                "EMWAT_PARENT_ORIGINS": "https://automation.bsi.ir",
                "EMWAT_BRIDGE_PORT": port,
            }
        )


def test_load_config_requires_parent_origin():
    with pytest.raises(ValueError, match="EMWAT_PARENT_ORIGINS"):
        load_config({"EMWAT_BRIDGE_PORT": "1984"})


def test_load_config_rejects_invalid_timeout():
    with pytest.raises(ValueError):
        load_config(
            {
                "EMWAT_PARENT_ORIGINS": "https://automation.bsi.ir",
                "EMWAT_SOCKET_TIMEOUT": "0",
            }
        )


def test_runtime_check_requires_a_desktop_session():
    config = BridgeServiceConfig(
        port=1984,
        parent_origins=frozenset({"https://automation.bsi.ir"}),
    )
    with pytest.raises(RuntimeError, match="graphical session"):
        check_runtime(
            config,
            environ={},
            which=lambda _name: "/usr/bin/soffice",
            importer=lambda _name: object(),
        )


def test_runtime_check_accepts_installed_uno_and_writer():
    config = BridgeServiceConfig(
        port=1984,
        parent_origins=frozenset({"https://automation.bsi.ir"}),
    )
    imported = []
    result = check_runtime(
        config,
        environ={"DISPLAY": ":0"},
        which=lambda name: "/usr/bin/soffice" if name == "soffice" else None,
        importer=lambda name: imported.append(name) or object(),
    )
    assert imported == ["uno", "unohelper"]
    assert result["soffice"] == "/usr/bin/soffice"
    assert result["uno"] == "available"
    assert result["unohelper"] == "available"
