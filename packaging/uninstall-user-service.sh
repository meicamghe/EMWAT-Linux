#!/bin/sh
set -eu

unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
unit_target="$unit_dir/emwat.service"

if command -v systemctl >/dev/null 2>&1 && [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "$XDG_RUNTIME_DIR/bus" ]; then
    systemctl --user disable --now emwat.service || true
fi
rm -f "$unit_target"
if command -v systemctl >/dev/null 2>&1 && [ -n "${XDG_RUNTIME_DIR:-}" ] && [ -S "$XDG_RUNTIME_DIR/bus" ]; then
    systemctl --user daemon-reload
    systemctl --user reset-failed emwat.service || true
fi
printf 'Removed the per-user EMWAT service unit.\n'
