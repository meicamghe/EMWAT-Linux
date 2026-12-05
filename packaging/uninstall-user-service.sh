#!/bin/sh
set -eu
unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
if command -v systemctl >/dev/null 2>&1 && [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "$XDG_RUNTIME_DIR/bus" ]; then
 systemctl --user disable --now emwat-linux-bridge.service 2>/dev/null || true
 systemctl --user disable --now emwat.service 2>/dev/null || true
fi
rm -f "$unit_dir/emwat-linux-bridge.service" "$unit_dir/emwat.service"
rm -f "$unit_dir/default.target.wants/emwat-linux-bridge.service" "$unit_dir/default.target.wants/emwat.service"
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/emwat-linux-bridge.desktop"
rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux/bin/emwat-linux-session-start"
if command -v systemctl >/dev/null 2>&1 && [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "$XDG_RUNTIME_DIR/bus" ]; then
 systemctl --user daemon-reload
 systemctl --user reset-failed emwat-linux-bridge.service emwat.service || true
fi
echo "Removed EMWAT user service. User configuration was preserved."
