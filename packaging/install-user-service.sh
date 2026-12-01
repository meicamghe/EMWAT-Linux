#!/bin/sh
set -eu

unit_source=/usr/lib/emwat-linux/systemd/emwat.service
unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
unit_target="$unit_dir/emwat.service"

if [ ! -r "$unit_source" ]; then
    echo "EMWAT systemd user unit is missing: $unit_source" >&2
    exit 1
fi
if ! command -v systemctl >/dev/null 2>&1; then
    echo "systemctl is required to install the EMWAT user service." >&2
    exit 1
fi
if [ -z "${XDG_RUNTIME_DIR:-}" ] || [ ! -S "$XDG_RUNTIME_DIR/bus" ]; then
    echo "No active systemd user session was found. Log in to the Ubuntu desktop, then run: emwat-linux-install-user-service" >&2
    exit 2
fi

mkdir -p "$unit_dir"
install -m 0644 "$unit_source" "$unit_target"
systemctl --user daemon-reload
systemctl --user enable --now emwat.service
systemctl --user --no-pager --full status emwat.service
