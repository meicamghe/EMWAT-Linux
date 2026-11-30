"""Runnable native Linux service entry point for the EMWAT bridge.

The service is deliberately fail-closed: it requires the captured Almas parent
origin, allows only the local XHR origin for the configured loopback port, and
never fabricates a successful response when a document was not returned.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import importlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
from threading import Event, Thread
from urllib.parse import urlsplit

from emwat_linux.application import create_libreoffice_bridge_server
from emwat_linux.bridge import BridgeResponse


@dataclass(frozen=True)
class BridgeServiceConfig:
    port: int
    parent_origins: frozenset[str]
    soffice_path: str = "soffice"
    socket_timeout_seconds: float = 10.0

    @property
    def allowed_origins(self) -> frozenset[str]:
        # The captured iframe sends XHR to this exact loopback URL.
        return frozenset({f"http://127.0.0.1:{self.port}"})


def _parse_parent_origins(raw: str) -> frozenset[str]:
    origins = frozenset(part.strip() for part in raw.split(",") if part.strip())
    if not origins:
        raise ValueError(
            "EMWAT_PARENT_ORIGINS is required; set the Almas parent-page origin"
        )
    for origin in origins:
        parsed = urlsplit(origin)
        try:
            valid_port = parsed.port is None or 1 <= parsed.port <= 65535
        except ValueError:
            valid_port = False
        if (
            not origin.isascii()
            or any(ch.isspace() or ord(ch) < 33 for ch in origin)
            or "\\" in origin
            or parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.hostname is None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or "*" in origin
            or not valid_port
        ):
            raise ValueError(f"invalid bare HTTP(S) origin: {origin!r}")
    return frozenset(
        f"{urlsplit(origin).scheme.lower()}://{urlsplit(origin).netloc.lower()}"
        for origin in origins
    )


def load_config(environ: dict[str, str] | None = None) -> BridgeServiceConfig:
    env = os.environ if environ is None else environ
    raw_port = env.get("EMWAT_BRIDGE_PORT", "1984").strip()
    if not raw_port.isascii() or not raw_port.isdigit():
        raise ValueError("EMWAT_BRIDGE_PORT must be an integer from 1 to 65535")
    port = int(raw_port, 10)
    if not 1 <= port <= 65535:
        raise ValueError("EMWAT_BRIDGE_PORT must be an integer from 1 to 65535")

    raw_timeout = env.get("EMWAT_SOCKET_TIMEOUT", "10").strip()
    try:
        timeout = float(raw_timeout)
    except ValueError as exc:
        raise ValueError("EMWAT_SOCKET_TIMEOUT must be a positive number") from exc
    if not 0 < timeout <= 300:
        raise ValueError("EMWAT_SOCKET_TIMEOUT must be greater than 0 and at most 300")

    soffice_path = env.get("EMWAT_SOFFICE_PATH", "soffice").strip()
    if not soffice_path:
        raise ValueError("EMWAT_SOFFICE_PATH cannot be empty")

    return BridgeServiceConfig(
        port=port,
        parent_origins=_parse_parent_origins(env.get("EMWAT_PARENT_ORIGINS", "")),
        soffice_path=soffice_path,
        socket_timeout_seconds=timeout,
    )


def check_runtime(
    config: BridgeServiceConfig,
    *,
    environ: dict[str, str] | None = None,
    which=None,
    importer=None,
) -> dict[str, str]:
    """Check GUI, LibreOffice and PyUNO prerequisites without launching them."""
    env = os.environ if environ is None else environ
    find_executable = shutil.which if which is None else which
    import_module = importlib.import_module if importer is None else importer

    if not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")):
        raise RuntimeError(
            "no graphical session detected; start this user service from the desktop session"
        )

    executable = find_executable(config.soffice_path)
    if executable is None:
        candidate = Path(config.soffice_path).expanduser()
        if not (candidate.is_file() and os.access(candidate, os.X_OK)):
            raise RuntimeError("LibreOffice soffice executable was not found")

    for module_name in ("uno", "unohelper"):
        try:
            import_module(module_name)
        except ImportError as exc:
            raise RuntimeError(
                f"Python UNO module {module_name!r} is unavailable; install the distro python3-uno package"
            ) from exc

    return {
        "soffice": executable or str(Path(config.soffice_path).expanduser()),
        "uno": "available",
        "unohelper": "available",
        "display": env.get("WAYLAND_DISPLAY") or env.get("DISPLAY", "available"),
    }


def _not_returned_response(_result, _request) -> BridgeResponse:
    # This is deliberately an HTTP error, never a success-shaped placeholder.
    # The normal LibreOffice close path returns a document and does not use it.
    return BridgeResponse(
        body=b"document_not_returned",
        content_type="text/plain; charset=utf-8",
        status=500,
    )


def build_server(config: BridgeServiceConfig):
    """Compose the recovered EditWordDocument route with native LibreOffice."""
    return create_libreoffice_bridge_server(
        allowed_origins=config.allowed_origins,
        allowed_parent_origins=config.parent_origins,
        cancel_response_factory=_not_returned_response,
        host="127.0.0.1",
        port=config.port,
        socket_timeout_seconds=config.socket_timeout_seconds,
    )


def serve(config: BridgeServiceConfig) -> None:
    server = build_server(config)
    office_adapter = getattr(server, "office_adapter", None)
    stop_requested = Event()
    worker = Thread(
        target=server.serve_forever,
        name="emwat-http-bridge",
        daemon=True,
    )
    worker_started = False

    def request_stop(_signum, _frame) -> None:
        stop_requested.set()

    previous_handlers = {}
    for signum in (signal.SIGTERM, signal.SIGINT):
        previous_handlers[signum] = signal.signal(signum, request_stop)

    try:
        if office_adapter is not None:
            office_adapter.start_supervisor()
            print("LibreOffice shared supervisor ready", flush=True)
        worker.start()
        worker_started = True
        print(
            f"EMWAT native bridge listening on http://127.0.0.1:{server.address[1]}",
            flush=True,
        )
        while not stop_requested.wait(0.5):
            if not worker.is_alive():
                raise RuntimeError("EMWAT HTTP bridge worker stopped unexpectedly")
    except KeyboardInterrupt:
        stop_requested.set()
    finally:
        if worker_started:
            server.shutdown()
            worker.join(timeout=5)
        server.server_close()
        if office_adapter is not None:
            stopped = office_adapter.shutdown()
            if not stopped:
                print(
                    "LibreOffice supervisor shutdown deferred until open documents close",
                    flush=True,
                )
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)
        print("EMWAT native bridge stopped", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the native EMWAT Linux bridge")
    parser.add_argument(
        "--check-runtime",
        action="store_true",
        help="validate Almas origin, GUI, LibreOffice and Python UNO prerequisites",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config()
        runtime = check_runtime(config)
        if args.check_runtime:
            print(json.dumps(runtime, ensure_ascii=False, indent=2))
            return 0
        serve(config)
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"emwat-linux-bridge: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
