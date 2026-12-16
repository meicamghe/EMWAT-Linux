#!/usr/bin/env bash
# Import the real desktop-session environment before starting the EMWAT bridge.
set -euo pipefail

SERVICE="emwat-linux-bridge.service"
LOG_TAG="emwat-linux-session-start"

if ! systemctl --user show-environment >/dev/null 2>&1; then
  logger -t "$LOG_TAG" "systemd user manager is unavailable; skipping startup"
  exit 0
fi

# XDG autostart normally runs after the desktop is ready. Keep a bounded wait
# for slower sessions so DISPLAY/WAYLAND_DISPLAY are not missed at login.
for ((attempt = 0; attempt < 60; attempt++)); do
  if [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]; then
    break
  fi
  sleep 1
done

if [[ -z "${DISPLAY:-}" && -z "${WAYLAND_DISPLAY:-}" ]]; then
  logger -t "$LOG_TAG" "no X11/Wayland display appeared within 60 seconds"
  exit 0
fi

session_vars=()
for name in DISPLAY WAYLAND_DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS XDG_RUNTIME_DIR XDG_SESSION_TYPE; do
  if [[ -n "${!name:-}" ]]; then
    session_vars+=("$name")
  fi
done

if (("${#session_vars[@]}")); then
  systemctl --user import-environment "${session_vars[@]}" 2>/dev/null || true
  if command -v dbus-update-activation-environment >/dev/null 2>&1; then
    dbus-update-activation-environment --systemd "${session_vars[@]}" 2>/dev/null || true
  fi
fi

# Do not compete with the legacy Wine Agent if it still owns port 1984.
if ! systemctl --user is-active --quiet "$SERVICE" \
  && command -v ss >/dev/null 2>&1 \
  && ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
  logger -t "$LOG_TAG" "port 1984 is occupied by another process; native bridge was not started"
  exit 0
fi

systemctl --user reset-failed "$SERVICE" 2>/dev/null || true
systemctl --user restart "$SERVICE"
