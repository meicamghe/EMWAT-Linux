#!/usr/bin/env bash
set -Eeuo pipefail
say(){ printf '\n[EMWAT OFFLINE] %s\n' "$*"; }
die(){ printf '\n[EMWAT OFFLINE] ERROR: %s\n' "$*" >&2; exit 1; }
BUNDLE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
[[ "$(uname -s)" == Linux ]] || die "Linux is required."
[[ -r /etc/os-release ]] || die "Cannot identify this distribution."
. /etc/os-release
[[ "${ID:-}" == ubuntu && "${VERSION_ID:-}" == 26.04 ]] || die "This installer requires Ubuntu 26.04 LTS."
[[ "$(dpkg --print-architecture)" == amd64 ]] || die "This installer requires amd64."
command -v python3 >/dev/null || die "python3 is missing."
python3 -c 'import sys; assert sys.version_info >= (3,14), sys.version' || die "Python 3.14 or newer is required."
python3 -c 'import uno, gi; gi.require_version("Gtk","4.0"); from gi.repository import Gtk; print("UNO + GTK OK")' || die "UNO/GTK bindings are unavailable. This installer intentionally does not install system packages."
python3 -m pip --version >/dev/null 2>&1 || die "python3-pip is required."
python3 -c 'import setuptools' >/dev/null 2>&1 || die "python3-setuptools is required."
WHEEL_DIR="$BUNDLE_DIR/wheelhouse"
SOURCE_ARCHIVE="$BUNDLE_DIR/app-source.tar.gz"
WHEEL="$(find "$WHEEL_DIR" -maxdepth 1 -name 'emwat_linux_bridge-*.whl' -print -quit)"
[[ -n "$WHEEL" && -f "$SOURCE_ARCHIVE" ]] || die "Bundle payload is incomplete."
APP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux"
BIN_DIR="$HOME/.local/bin"
VENV="$APP_ROOT/.venv"
[[ ! -e "$APP_ROOT" ]] || die "$APP_ROOT already exists. Back it up or move it aside; nothing was overwritten."
mkdir -p "$APP_ROOT" "$BIN_DIR"
tar -xzf "$SOURCE_ARCHIVE" -C "$APP_ROOT"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/python" -m pip install --no-index --no-deps --no-build-isolation "$WHEEL" || die "Local wheel installation failed."
for app in emwat-linux emwat-linux-doctor emwat-linux-desktop-entry; do
  cat > "$BIN_DIR/$app" <<EOF
#!/bin/sh
exec "$VENV/bin/$app" "\$@"
EOF
  chmod 0755 "$BIN_DIR/$app"
done
say "Running local runtime diagnostics."
"$BIN_DIR/emwat-linux-doctor" || die "Runtime diagnostics failed."
say "Installing desktop launcher."
bash "$APP_ROOT/packaging/install-desktop-entry.sh"
cat <<EOF

EMWAT Linux offline preview installed.
Launch:      $BIN_DIR/emwat-linux
Diagnostics: $BIN_DIR/emwat-linux-doctor
No network, apt, git or pip index was used.
EOF
