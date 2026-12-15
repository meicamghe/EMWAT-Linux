#!/usr/bin/env bash
# Import the live desktop environment, then verify the canonical bridge is ready.
set -euo pipefail

SERVICE=emwat-linux-bridge.service
LOG_TAG=emwat-linux-session-start
HEALTH_URL="${EMWAT_HEALTH_URL:-http://127.0.0.1:1984/healthz}"

log() {
  logger -t "$LOG_TAG" "$*" 2>/dev/null || true
}

bridge_ready() {
  python3 -c '
import json
import sys
import urllib.request
try:
    with urllib.request.urlopen(sys.argv[1], timeout=1.5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    raise SystemExit(0 if response.status == 200 and payload.get("status") == "ok" else 1)
except Exception:
    raise SystemExit(1)
' "$HEALTH_URL" >/dev/null 2>&1
}

# systemd services inherit the manager environment only when they start.
# Importing DISPLAY/DBus after an early default.target start does not update
# an already-running bridge process. Compare the actual service environment
# with this graphical login before deciding that a healthy HTTP listener is
# ready to launch visible LibreOffice windows.
service_session_environment_matches() {
  local main_pid
  main_pid="$(systemctl --user show --property=MainPID --value "$SERVICE" 2>/dev/null || true)"
  [[ "$main_pid" =~ ^[1-9][0-9]*$ ]] || return 1
  python3 - "$main_pid" <<'PY' >/dev/null 2>&1
import os
import sys

try:
    with open(f"/proc/{int(sys.argv[1])}/environ", "rb") as stream:
        entries = stream.read().split(b"\0")
except (OSError, ValueError, IndexError):
    raise SystemExit(1)

service_environment = {}
for entry in entries:
    if b"=" in entry:
        key, value = entry.split(b"=", 1)
        service_environment[key.decode(errors="replace")] = value.decode(errors="replace")

for key in (
    "DISPLAY",
    "WAYLAND_DISPLAY",
    "XAUTHORITY",
    "DBUS_SESSION_BUS_ADDRESS",
    "XDG_RUNTIME_DIR",
    "XDG_SESSION_TYPE",
):
    current = os.environ.get(key, "")
    if service_environment.get(key, "") != current:
        raise SystemExit(1)
raise SystemExit(0)
PY
}

# XDG autostart can run before the per-user systemd manager has finished
# exposing its bus. Retry rather than silently abandoning the only startup
# path; preserve the session environment supplied by the desktop.
manager_ready=0
for ((attempt=0; attempt<30; attempt++)); do
  if systemctl --user show-environment >/dev/null 2>&1; then
    manager_ready=1
    break
  fi
  sleep 1
done
if ((manager_ready == 0)); then
  log "user systemd manager/bus was not ready after 30 seconds"
  exit 1
fi

display_ready=0
for ((attempt=0; attempt<60; attempt++)); do
  if [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]; then
    display_ready=1
    break
  fi
  sleep 1
done
if ((display_ready == 0)); then
  log "no graphical display appeared within 60 seconds"
  exit 1
fi

vars=()
for name in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_RUNTIME_DIR XDG_SESSION_TYPE; do
  [[ -n "${!name:-}" ]] && vars+=("$name")
done
if (("${#vars[@]}")); then
  systemctl --user import-environment "${vars[@]}" 2>/dev/null || true
  if command -v dbus-update-activation-environment >/dev/null 2>&1; then
    dbus-update-activation-environment --systemd "${vars[@]}" 2>/dev/null || true
  fi
fi

# Also clear values that belonged to a previous desktop session. Importing
# only present variables would otherwise leave stale manager values in place.
unset_vars=()
for name in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_RUNTIME_DIR XDG_SESSION_TYPE; do
  [[ -n "${!name:-}" ]] || unset_vars+=("$name")
done
if (("${#unset_vars[@]}")); then
  systemctl --user unset-environment "${unset_vars[@]}" 2>/dev/null || true
fi

# A healthy HTTP endpoint is not enough: an active service may have inherited
# a pre-login environment without DISPLAY/DBus. Restart only our own active
# unit when that process environment is stale; KillMode=control-group ensures
# old LibreOffice descendants are cleaned up with the bridge.
if systemctl --user is-active --quiet "$SERVICE"; then
  if bridge_ready && service_session_environment_matches; then
    log "bridge is active, HTTP-ready, and has the current graphical session environment"
    exit 0
  fi
  if bridge_ready; then
    log "bridge HTTP endpoint is ready but its process has a stale graphical session environment; restarting"
  else
    log "bridge is active but its health endpoint is not ready; restarting"
  fi
elif command -v ss >/dev/null 2>&1 && ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
  log "port 1984 is occupied by another process; bridge not started"
  exit 0
fi

systemctl --user reset-failed "$SERVICE" 2>/dev/null || true
systemctl --user restart "$SERVICE"

for ((attempt=0; attempt<30; attempt++)); do
  if bridge_ready && service_session_environment_matches; then
    log "bridge health endpoint and graphical session environment are ready"
    exit 0
  fi
  sleep 1
done

log "bridge restarted but HTTP readiness and graphical session environment did not become ready within 30 seconds"
systemctl --user --no-pager --full status "$SERVICE" 2>&1 | logger -t "$LOG_TAG" 2>/dev/null || true
exit 1
