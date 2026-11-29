#!/usr/bin/env bash
set -Eeuo pipefail
say() { printf '\n[EMWAT OFFLINE] %s\n' "$*"; }
die() { printf '\n[EMWAT OFFLINE] ERROR: %s\n' "$*" >&2; exit 1; }
BUNDLE_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
[[ "$(uname -s)" == Linux ]] || die "Linux is required."
[[ -r /etc/os-release ]] || die "Cannot identify this distribution."
. /etc/os-release
[[ "${ID:-}" == ubuntu && "${VERSION_ID:-}" == 26.04 ]] || die "This bundle requires Ubuntu 26.04 LTS (detected: ${PRETTY_NAME:-unknown})."
command -v dpkg >/dev/null 2>&1 || die "dpkg is required."
[[ "$(dpkg --print-architecture)" == amd64 ]] || die "This bundle requires amd64."
DEB_DIR="$BUNDLE_DIR/debs"
WHEEL_DIR="$BUNDLE_DIR/wheelhouse"
[[ -d "$DEB_DIR" && -n "$(find "$DEB_DIR" -maxdepth 1 -name '*.deb' -print -quit)" ]] || die "Offline .deb payload is missing."
[[ -n "$(find "$WHEEL_DIR" -maxdepth 1 -name 'emwat_linux_bridge-*.whl' -print -quit)" ]] || die "EMWAT application wheel is missing."
APP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux"
BIN_DIR="$HOME/.local/bin"
VENV="$APP_ROOT/.venv"
[[ ! -e "$APP_ROOT" ]] || die "$APP_ROOT already exists. Move it aside or back it up before installing; nothing was overwritten."
if [[ "$(id -u)" -eq 0 ]]; then APT=(apt-get); else command -v sudo >/dev/null 2>&1 || die "sudo is required to install Ubuntu system packages."; APT=(sudo apt-get); fi
say "Installing bundled Ubuntu 26.04 packages without network access."
if [[ "$(id -u)" -eq 0 ]]; then
  install -m 0644 "$DEB_DIR"/*.deb /var/cache/apt/archives/
  dpkg -i "$DEB_DIR"/*.deb || true
  DEBIAN_FRONTEND=noninteractive apt-get -f install -y --no-download --no-install-recommends
else
  sudo install -m 0644 "$DEB_DIR"/*.deb /var/cache/apt/archives/
  sudo dpkg -i "$DEB_DIR"/*.deb || true
  sudo env DEBIAN_FRONTEND=noninteractive apt-get -f install -y --no-download --no-install-recommends
fi
say "Installing the bundled EMWAT application source and wheel."
mkdir -p "$APP_ROOT" "$BIN_DIR"
tar -xzf "$BUNDLE_DIR/app-source.tar.gz" -C "$APP_ROOT"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/python" -m pip install --no-index --no-deps "$WHEEL_DIR"/emwat_linux_bridge-*.whl
cat > "$BIN_DIR/emwat-linux" <<EOF
#!/bin/sh
exec "$VENV/bin/emwat-linux" "\$@"
EOF
cat > "$BIN_DIR/emwat-linux-doctor" <<EOF
#!/bin/sh
exec "$VENV/bin/emwat-linux-doctor" "\$@"
EOF
cat > "$BIN_DIR/emwat-linux-desktop-entry" <<EOF
#!/bin/sh
exec "$VENV/bin/emwat-linux-desktop-entry" "\$@"
EOF
chmod 0755 "$BIN_DIR/emwat-linux" "$BIN_DIR/emwat-linux-doctor" "$BIN_DIR/emwat-linux-desktop-entry"
export PATH="$BIN_DIR:$PATH"
say "Checking required local runtime dependencies."
"$BIN_DIR/emwat-linux-doctor" || die "Runtime checks failed; review the diagnostic output."
say "Installing the per-user desktop launcher."
"$APP_ROOT/packaging/install-desktop-entry.sh"
cat <<EOF

EMWAT Linux offline preview installed.
Launch:      $BIN_DIR/emwat-linux
Diagnostics: $BIN_DIR/emwat-linux-doctor
No network connection was used by this installer.
This is an engineering preview; live Almas compatibility is not yet accepted.
EOF
