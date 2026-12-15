#!/usr/bin/env bash
# Import the live desktop environment, then verify the canonical bridge is ready.
set -euo pipefail

SERVICE=emwat-linux-bridge.service
LOG_TAG=emwat-linux-session-start
HEALTH_URL=http://127.0.0.1:1984/healthz

log() {
  logger -t "$LOG_TAG" "$*" 2>/dev/null || true
}

bridge_ready() {
  python3 -c '
import json
import urllib.request
try:
    with urllib.request.urlopen("http://127.0.0.1:1984/healthz", timeout=1.5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    raise SystemExit(0 if response.status == 200 and payload.get("status") == "ok" else 1)
except Exception:
    raise SystemExit(1)
' >/dev/null 2>&1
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

# Do not steal the legacy agent's port. If this unit is already healthy, keep
# it running; otherwise recover it and verify an actual HTTP health response.
if systemctl --user is-active --quiet "$SERVICE"; then
  if bridge_ready; then
    log "bridge already active and health endpoint is ready"
    exit 0
  fi
elif command -v ss >/dev/null 2>&1 && ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
  log "port 1984 is occupied by another process; bridge not started"
  exit 0
fi

systemctl --user reset-failed "$SERVICE" 2>/dev/null || true
systemctl --user restart "$SERVICE"

for ((attempt=0; attempt<30; attempt++)); do
  if bridge_ready; then
    log "bridge health endpoint is ready"
    exit 0
  fi
  sleep 1
done

log "bridge service restarted but /healthz did not become ready within 30 seconds"
systemctl --user --no-pager --full status "$SERVICE" 2>&1 | logger -t "$LOG_TAG" 2>/dev/null || true
exit 1
