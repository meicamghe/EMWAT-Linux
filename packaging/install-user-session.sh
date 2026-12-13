#!/bin/sh
set -eu

: "\${HOME:?HOME is required}"
: "\${EMWAT_UNIT_SOURCE:?EMWAT_UNIT_SOURCE is required}"
: "\${EMWAT_ENV_SOURCE:?EMWAT_ENV_SOURCE is required}"
: "\${EMWAT_SESSION_SOURCE:?EMWAT_SESSION_SOURCE is required}"

for source in "$EMWAT_UNIT_SOURCE" "$EMWAT_ENV_SOURCE" "$EMWAT_SESSION_SOURCE"; do
    [ -s "$source" ] || {
        echo "Required EMWAT user-session source is missing: $source" >&2
        exit 1
    }
done

unit_dir="$HOME/.config/systemd/user"
config_dir="$HOME/.config/emwat-linux"
data_bin="$HOME/.local/share/emwat-linux/bin"
autostart="$HOME/.config/autostart"

mkdir -p "$unit_dir/default.target.wants" "$config_dir" "$data_bin" "$autostart"

# Disable only the obsolete alias. A missing user bus is non-fatal here;
# the outer installer performs daemon-reload/enable/start when the bus exists.
if command -v systemctl >/dev/null 2>&1; then
    systemctl --user disable --now emwat.service 2>/dev/null || true
fi

install -m 0644 "$EMWAT_UNIT_SOURCE" "$unit_dir/emwat-linux-bridge.service"
rm -f "$unit_dir/emwat.service" "$unit_dir/default.target.wants/emwat.service"
ln -sfn emwat-linux-bridge.service "$unit_dir/emwat.service"
ln -sfn ../emwat-linux-bridge.service "$unit_dir/default.target.wants/emwat-linux-bridge.service"

if [ ! -e "$config_dir/bridge.env" ]; then
    install -m 0600 "$EMWAT_ENV_SOURCE" "$config_dir/bridge.env"
fi

# Enable metadata-only diagnostics by default, preserving an explicit choice.
if ! grep -q '^EMWAT_DIAGNOSTICS=' "$config_dir/bridge.env"; then
    printf '\n# Local metadata-only diagnostics; set to 0 to disable.\nEMWAT_DIAGNOSTICS=1\n' >> "$config_dir/bridge.env"
    chmod 0600 "$config_dir/bridge.env"
fi

# Raw request capture contains complete letters and signature data; keep it off by default.
if ! grep -q '^EMWAT_CAPTURE_PAYLOADS=' "$config_dir/bridge.env"; then
    printf '\n# Opt-in local capture of full Word/signature payloads; sensitive data, disabled by default.\nEMWAT_CAPTURE_PAYLOADS=0\n' >> "$config_dir/bridge.env"
    chmod 0600 "$config_dir/bridge.env"
fi

install -m 0755 "$EMWAT_SESSION_SOURCE" "$data_bin/emwat-linux-session-start"

cat > "$autostart/emwat-linux-bridge.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=EMWAT Linux Bridge
Exec="$data_bin/emwat-linux-session-start"
Terminal=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF
chmod 0644 "$autostart/emwat-linux-bridge.desktop"

printf 'Installed EMWAT user-session files for %s.\n' "\${USER:-desktop user}"
