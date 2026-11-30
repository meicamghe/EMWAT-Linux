#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_DIR="$HOME/.config/emwat-linux"
DATA_DIR="$HOME/.local/share/emwat-linux"
UNIT_DIR="$HOME/.config/systemd/user"
AUTOSTART_DIR="$HOME/.config/autostart"
VENV="$DATA_DIR/venv"
SESSION_START="$DATA_DIR/bin/emwat-linux-session-start"
SERVICE="emwat-linux-bridge.service"

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "This installer supports Linux only." >&2
  exit 2
fi

for command in python3 systemctl install; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Missing required command: $command" >&2
    exit 2
  }
done

command -v soffice >/dev/null 2>&1 || {
  echo "LibreOffice Writer is missing. Install libreoffice-writer first." >&2
  exit 2
}

python3 - <<'PY'
try:
    import uno
    import unohelper
except ImportError as exc:
    raise SystemExit(
        "Python UNO is unavailable. Install the distribution package python3-uno "
        "for the same system Python used by python3."
    ) from exc
print("Python UNO: OK")
PY

systemctl --user show-environment >/dev/null 2>&1 || {
  echo "The systemd user manager is unavailable for this desktop session." >&2
  exit 2
}

mkdir -p "$CONFIG_DIR" "$DATA_DIR" "$DATA_DIR/bin" "$UNIT_DIR" "$AUTOSTART_DIR"
chmod 700 "$CONFIG_DIR" "$DATA_DIR"

if [[ ! -e "$CONFIG_DIR/bridge.env" ]]; then
  install -m 600 "$ROOT/packaging/systemd/bridge.env.example" "$CONFIG_DIR/bridge.env"
  echo "Created $CONFIG_DIR/bridge.env; review EMWAT_PARENT_ORIGINS before starting."
else
  chmod 600 "$CONFIG_DIR/bridge.env"
fi

python3 -m venv --system-site-packages "$VENV"
OFFLINE_WHEEL=""
if [[ -d "$ROOT/offline-wheels" ]]; then
  OFFLINE_WHEEL="$(find "$ROOT/offline-wheels" -maxdepth 1 -type f -name 'emwat_linux_bridge-*.whl' -print -quit)"
fi
if [[ -n "$OFFLINE_WHEEL" ]]; then
  echo "Installing the prebuilt offline Python wheel: $(basename "$OFFLINE_WHEEL")"
  "$VENV/bin/python" -m pip install --no-deps --no-index "$OFFLINE_WHEEL"
else
  "$VENV/bin/python" -m pip install --no-deps --no-build-isolation "$ROOT/python"
fi

install -m 644 \
  "$ROOT/packaging/systemd/emwat-linux-bridge.service" \
  "$UNIT_DIR/emwat-linux-bridge.service"
install -m 755 \
  "$ROOT/scripts/emwat-linux-session-start.sh" \
  "$SESSION_START"

# XDG autostart runs inside the logged-in desktop session. The helper imports
# its actual DISPLAY/Wayland/DBus environment into systemd before starting the
# service, avoiding the boot-time race caused by default.target.
cat > "$AUTOSTART_DIR/emwat-linux-bridge.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=EMWAT Linux Bridge
Comment=Start the native EMWAT bridge after desktop login
Exec="$SESSION_START"
Terminal=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF
chmod 644 "$AUTOSTART_DIR/emwat-linux-bridge.desktop"

# Pass the active graphical-session variables to the user service manager
# for an immediate start during this installation session.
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

systemctl --user daemon-reload

# This is intentionally a session-started service, not a default.target unit.
# Remove any enablement left by older installers so systemd cannot launch it
# before DISPLAY/Wayland exists at boot. XDG autostart starts it after login.
systemctl --user disable "$SERVICE" >/dev/null 2>&1 || true

# Never race the existing Windows/Wine Agent for the captured port.
if command -v ss >/dev/null 2>&1 && ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
  echo "Port 1984 is already listening."
  echo "The native package and user unit are installed, but the service was NOT started."
  echo "Stop the existing Wine Agent, then run:"
  echo "  systemctl --user start $SERVICE"
  echo "The desktop-login autostart will try again at the next desktop login."
  exit 0
fi

systemctl --user reset-failed "$SERVICE" 2>/dev/null || true
systemctl --user start "$SERVICE"

echo
echo "Native EMWAT bridge installation completed."
echo "Desktop-login autostart: $AUTOSTART_DIR/emwat-linux-bridge.desktop"
echo "Check: systemctl --user status $SERVICE"
echo "Logs:  journalctl --user -u $SERVICE -f"
echo "Probe: $VENV/bin/emwat-linux-bridge-check"
echo
echo "The bridge starts after desktop login; it is not enabled at boot."
echo "The installer does not stop or remove the Wine service."
echo "Stop the old service yourself before starting this one if it owns port 1984."
