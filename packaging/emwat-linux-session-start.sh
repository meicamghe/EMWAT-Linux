#!/usr/bin/env bash
# Import the live desktop environment, then start the single canonical bridge.
set -euo pipefail
SERVICE=emwat-linux-bridge.service
LOG_TAG=emwat-linux-session-start

systemctl --user show-environment >/dev/null 2>&1 || exit 0
for ((attempt=0; attempt<60; attempt++)); do
  [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]] && break
  sleep 1
done
if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  logger -t "$LOG_TAG" "no graphical display appeared within 60 seconds"
  exit 0
fi
vars=()
for name in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_RUNTIME_DIR XDG_SESSION_TYPE; do
  [[ -n "${!name:-}" ]] && vars+=("$name")
done
if (("${#vars[@]}")); then
  systemctl --user import-environment "${vars[@]}" 2>/dev/null || true
  command -v dbus-update-activation-environment >/dev/null 2>&1 && dbus-update-activation-environment --systemd "${vars[@]}" 2>/dev/null || true
fi
# Do not steal the legacy Wine Agent's port. If our own unit is active, it owns it.
if ! systemctl --user is-active --quiet "$SERVICE" && command -v ss >/dev/null 2>&1 &&
   ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
  logger -t "$LOG_TAG" "port 1984 is occupied by another process; bridge not started"
  exit 0
fi
systemctl --user reset-failed "$SERVICE" 2>/dev/null || true
systemctl --user restart "$SERVICE"
