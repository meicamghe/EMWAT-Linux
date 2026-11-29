#!/usr/bin/env bash
set -Eeuo pipefail
APP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux"
BIN_DIR="$HOME/.local/bin"
"$APP_ROOT/packaging/uninstall-desktop-entry.sh" 2>/dev/null || true
rm -f "$BIN_DIR/emwat-linux" "$BIN_DIR/emwat-linux-doctor" "$BIN_DIR/emwat-linux-desktop-entry"
printf 'Removed EMWAT per-user launchers. Source and virtual environment remain at %s\n' "$APP_ROOT"
