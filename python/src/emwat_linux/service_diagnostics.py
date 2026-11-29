"""Read-only diagnostics for the local EMWAT bridge service.

This command verifies transport liveness only. It deliberately does not claim
that Almas XML dispatch, LibreOffice document editing, or close-time response
semantics are working.
"""
from __future__ import annotations

import argparse
import json
import sys
from urllib.error import URLError
from urllib.request import urlopen


def probe_endpoint(url: str, *, expected: bytes, timeout: float) -> tuple[bool, str]:
    try:
        with urlopen(url, timeout=timeout) as response:
            body = response.read(4096)
            if response.status != 200:
                return False, f"http_{response.status}"
            if body != expected:
                return False, "unexpected_response"
            return True, "ok"
    except (OSError, URLError, TimeoutError) as exc:
        return False, type(exc).__name__


def run_diagnostics(host: str = "127.0.0.1", port: int = 1984, timeout: float = 2.0) -> dict[str, object]:
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("diagnostics are restricted to loopback")
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    base = f"http://{host}:{port}"
    health_ok, health_detail = probe_endpoint(
        base + "/healthz",
        expected=b'{"status":"ok"}',
        timeout=timeout,
    )
    heartbeat_ok, heartbeat_detail = probe_endpoint(
        base + "/?heartbeat",
        expected=b"TickTack",
        timeout=timeout,
    )
    return {
        "service_reachable": health_ok or heartbeat_ok,
        "transport_ready": health_ok and heartbeat_ok,
        "checks": {
            "healthz": {"ok": health_ok, "detail": health_detail},
            "agent_heartbeat": {"ok": heartbeat_ok, "detail": heartbeat_detail},
        },
        "scope": "transport_only",
        "not_verified": [
            "Almas_origin_and_init_handshake",
            "XML_method_dispatch",
            "LibreOffice_UNO",
            "EditWordDocument_response_contract",
            "Almas_end_to_end_persistence",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the local EMWAT bridge transport")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1984)
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args(argv)
    try:
        result = run_diagnostics(args.host, args.port, args.timeout)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["transport_ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
