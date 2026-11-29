from __future__ import annotations

import pytest

from emwat_linux.service_diagnostics import run_diagnostics


def test_diagnostics_report_transport_only_and_both_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, bytes]] = []

    def fake_probe(url: str, *, expected: bytes, timeout: float) -> tuple[bool, str]:
        calls.append((url, expected))
        return True, "ok"

    monkeypatch.setattr("emwat_linux.service_diagnostics.probe_endpoint", fake_probe)
    result = run_diagnostics()

    assert result["service_reachable"] is True
    assert result["transport_ready"] is True
    assert result["scope"] == "transport_only"
    assert "Almas_end_to_end_persistence" in result["not_verified"]
    assert calls == [
        ("http://127.0.0.1:1984/healthz", b'{"status":"ok"}'),
        ("http://127.0.0.1:1984/?heartbeat", b"TickTack"),
    ]


def test_diagnostics_fail_closed_when_one_route_is_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    outcomes = iter([(True, "ok"), (False, "unexpected_response")])
    monkeypatch.setattr(
        "emwat_linux.service_diagnostics.probe_endpoint",
        lambda *_args, **_kwargs: next(outcomes),
    )

    result = run_diagnostics()

    assert result["service_reachable"] is True
    assert result["transport_ready"] is False


@pytest.mark.parametrize("host", ["localhost", "0.0.0.0", "192.0.2.1"])
def test_diagnostics_reject_non_loopback_literal_hosts(host: str) -> None:
    with pytest.raises(ValueError, match="loopback"):
        run_diagnostics(host=host)


def test_diagnostics_reject_invalid_port_and_timeout() -> None:
    with pytest.raises(ValueError, match="port"):
        run_diagnostics(port=65536)
    with pytest.raises(ValueError, match="timeout"):
        run_diagnostics(timeout=0)