"""Controls and observes the packaged per-user systemd bridge service.

The GTK process is only a management client. It must not create a second
listener or stop the background service merely because the window closes.
"""
from __future__ import annotations

import json
import subprocess
import time
import urllib.request
from dataclasses import dataclass


UNIT_NAME = "emwat-linux-bridge.service"
HEALTH_URL = "http://127.0.0.1:1984/healthz"


@dataclass(frozen=True)
class UserServiceState:
    value: str


class SystemdUserServiceController:
    """Small synchronous controller intended to run from GTK worker threads."""

    def __init__(self, unit_name: str = UNIT_NAME) -> None:
        if not isinstance(unit_name, str) or not unit_name or unit_name.strip() != unit_name:
            raise ValueError("systemd_unit_name_invalid")
        self.unit_name = unit_name
        self._failure: str | None = None

    @property
    def failure(self) -> str | None:
        return self._failure

    def _systemctl(self, operation: str, *, timeout: float | None = 15.0) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                ["systemctl", "--user", operation, self.unit_name],
                check=False,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            self._failure = f"systemctl_{operation}_failed:{type(exc).__name__}"
            raise RuntimeError(self._failure) from exc
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            self._failure = f"systemctl_{operation}_failed" + (f":{detail[:240]}" if detail else "")
            raise RuntimeError(self._failure)
        return result

    @staticmethod
    def _health_ready() -> bool:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=1.5) as response:
                payload = json.loads(response.read().decode("utf-8"))
                return response.status == 200 and payload.get("status") == "ok"
        except Exception:
            return False

    @property
    def state(self) -> UserServiceState:
        try:
            result = subprocess.run(
                [
                    "systemctl", "--user", "show", self.unit_name,
                    "--property=ActiveState", "--value",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=4.0,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            self._failure = f"systemd_state_query_failed:{type(exc).__name__}"
            return UserServiceState("failed")
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "").strip()
            self._failure = "systemd_state_query_failed" + (f":{detail[:240]}" if detail else "")
            return UserServiceState("failed")

        active_state = result.stdout.strip().lower()
        if active_state in {"activating", "reloading"}:
            return UserServiceState("starting")
        if active_state == "deactivating":
            return UserServiceState("stopping")
        if active_state == "active":
            if self._health_ready():
                self._failure = None
                return UserServiceState("running")
            self._failure = "service_active_but_health_endpoint_not_ready"
            return UserServiceState("failed")
        if active_state == "failed":
            return UserServiceState("failed")
        return UserServiceState("stopped")

    def start(self) -> None:
        current_state = self.state.value
        if current_state == "running":
            self._failure = None
            return
        self._failure = None
        # A unit may be ActiveState=active while its HTTP bridge is unhealthy.
        # In that case "start" is a no-op in systemd; restart it explicitly.
        operation = "restart" if current_state == "failed" else "start"
        # Restart can wait for an active Writer request to finish. Do not time
        # out the systemctl client while systemd is intentionally draining it.
        self._systemctl(operation, timeout=None if operation == "restart" else 15.0)
        for _attempt in range(30):
            if self.state.value == "running":
                self._failure = None
                return
            time.sleep(1)
        self._failure = self._failure or "service_health_timeout_after_start"
        raise RuntimeError(self._failure)

    def stop(self) -> None:
        # The service drains open Writer documents before stopping. systemctl
        # must remain attached to that job until the user closes the document;
        # a short client timeout would falsely report failure while the stop job
        # is still pending in the user systemd manager.
        self._systemctl("stop", timeout=None)
        for _attempt in range(15):
            state = self.state.value
            if state == "stopped":
                self._failure = None
                return
            time.sleep(1)
        self._failure = self._failure or "service_stop_timeout"
        raise RuntimeError(self._failure)


def create_default_systemd_user_service_controller() -> SystemdUserServiceController:
    """Create the GTK management client for the installed per-user unit."""
    return SystemdUserServiceController()


__all__ = [
    "HEALTH_URL",
    "UNIT_NAME",
    "SystemdUserServiceController",
    "UserServiceState",
    "create_default_systemd_user_service_controller",
]
