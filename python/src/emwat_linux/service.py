"""Headless systemd entry point for the EMWAT Almas bridge."""
from __future__ import annotations

import signal
import threading
from typing import Any

from emwat_linux.bridge_supervisor import BridgeSupervisorState


_SUPERVISOR_POLL_SECONDS = 0.25



def run_service(supervisor: Any | None = None) -> int:
    """Run the bridge until systemd requests shutdown, without starting GTK."""
    if supervisor is None:
        from emwat_linux.deployment import create_default_bridge_supervisor

        supervisor = create_default_bridge_supervisor()

    stopped = threading.Event()

    def request_stop(_signum: int, _frame: object) -> None:
        stopped.set()

    previous_term = signal.signal(signal.SIGTERM, request_stop)
    previous_int = signal.signal(signal.SIGINT, request_stop)
    started = False
    try:
        supervisor.start()
        started = True
        # The HTTP serving loop runs in a supervised worker thread. If that
        # thread fails after startup, the service process must exit non-zero so
        # systemd's Restart=on-failure policy can recover it. Waiting only for
        # SIGTERM would leave a dead bridge behind a live main process.
        while not stopped.wait(_SUPERVISOR_POLL_SECONDS):
            if supervisor.state is BridgeSupervisorState.FAILED:
                failure = supervisor.failure
                raise RuntimeError("bridge_supervisor_runtime_failed") from failure
    finally:
        try:
            if started:
                supervisor.stop()
        finally:
            signal.signal(signal.SIGTERM, previous_term)
            signal.signal(signal.SIGINT, previous_int)
    return 0


def main() -> int:
    return run_service()


if __name__ == "__main__":
    raise SystemExit(main())
