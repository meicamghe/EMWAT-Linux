#!/bin/sh
set -eu
base=/usr/lib/emwat-linux
unit_source="$base/systemd/emwat-linux-bridge.service"
env_source="$base/systemd/bridge.env.example"
session_source="$base/packaging/emwat-linux-session-start.sh"
unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
config_dir="${XDG_CONFIG_HOME:-$HOME/.config}/emwat-linux"
data_bin="${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux/bin"
autostart_dir="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
for f in "$unit_source" "$env_source" "$session_source"; do [ -r "$f" ] || { echo "Missing: $f" >&2; exit 1; }; done
[ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "$XDG_RUNTIME_DIR/bus" ] || { echo "Log into the Ubuntu desktop first." >&2; exit 2; }
mkdir -p "$unit_dir/default.target.wants" "$config_dir" "$data_bin" "$autostart_dir"
systemctl --user disable --now emwat.service 2>/dev/null || true
rm -f "$unit_dir/emwat.service" "$unit_dir/default.target.wants/emwat.service"
install -m 0644 "$unit_source" "$unit_dir/emwat-linux-bridge.service"
ln -sfn emwat-linux-bridge.service "$unit_dir/emwat.service"
ln -sfn ../emwat-linux-bridge.service "$unit_dir/default.target.wants/emwat-linux-bridge.service"
[ -e "$config_dir/bridge.env" ] || install -m 0600 "$env_source" "$config_dir/bridge.env"
install -m 0755 "$session_source" "$data_bin/emwat-linux-session-start"
cat > "$autostart_dir/emwat-linux-bridge.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=EMWAT Linux Bridge
Exec="$data_bin/emwat-linux-session-start"
Terminal=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF
chmod 0644 "$autostart_dir/emwat-linux-bridge.desktop"
systemctl --user daemon-reload
systemctl --user enable emwat-linux-bridge.service
if command -v ss >/dev/null 2>&1 && ss -ltnH | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
 echo "Port 1984 is occupied; bridge unit enabled but not started."
 exit 0
fi
systemctl --user start emwat-linux-bridge.service
systemctl --user --no-pager --full status emwat-linux-bridge.service
