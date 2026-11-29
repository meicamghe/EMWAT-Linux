#!/usr/bin/env bash
set -Eeuo pipefail
REPO_URL="https://github.com/meicamghe/EMWAT-Linux.git"
BRANCH="release/ubuntu-installer-preview"
APP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/emwat-linux"
BIN_DIR="$HOME/.local/bin"
VENV="${APP_ROOT}/.venv"
say() { printf '\n[EMWAT] %s\n' "$*"; }
die() { printf '\n[EMWAT] ERROR: %s\n' "$*" >&2; exit 1; }
[[ "$(uname -s)" == Linux ]] || die "Ubuntu Linux is required."
[[ -r /etc/os-release ]] || die "Cannot identify this Linux distribution."
. /etc/os-release
[[ "${ID:-}" == ubuntu ]] || die "Ubuntu is required (detected: ${PRETTY_NAME:-unknown})."
case "${VERSION_ID:-}" in 22.04|24.04|26.04) ;; *) die "Supported Ubuntu releases: 22.04, 24.04 and 26.04. Detected: ${VERSION_ID:-unknown}." ;; esac
command -v apt-get >/dev/null 2>&1 || die "apt-get is required."
command -v sudo >/dev/null 2>&1 || [[ "$(id -u)" -eq 0 ]] || die "Install sudo or run from an administrator account."
if [[ "$(id -u)" -eq 0 ]]; then APT=(apt-get); else APT=(sudo apt-get); fi
say "Installing LibreOffice Writer, UNO, GTK 4 and Python runtime dependencies."
"${APT[@]}" update
DEBIAN_FRONTEND=noninteractive "${APT[@]}" install -y --no-install-recommends ca-certificates git python3 python3-venv python3-gi python3-uno gir1.2-gtk-4.0 libreoffice-writer
say "Preparing per-user application directory."
mkdir -p "$(dirname "$APP_ROOT")" "$BIN_DIR"
if [[ -d "$APP_ROOT/.git" ]]; then
  git -C "$APP_ROOT" fetch origin "$BRANCH"
  current_branch="$(git -C "$APP_ROOT" branch --show-current)"
  [[ "$current_branch" == "$BRANCH" ]] || die "Existing checkout is on '$current_branch', expected '$BRANCH'. Move it aside manually before retrying."
  [[ -z "$(git -C "$APP_ROOT" status --porcelain)" ]] || die "Existing checkout has local changes; refusing to overwrite them."
  git -C "$APP_ROOT" merge --ff-only "origin/$BRANCH"
elif [[ -e "$APP_ROOT" ]]; then
  die "$APP_ROOT exists but is not an EMWAT Git checkout. Move it aside manually; no files were deleted."
else
  git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$APP_ROOT"
fi
say "Creating a virtual environment with access to Ubuntu GTK and UNO bindings."
if [[ ! -x "$VENV/bin/python" ]]; then python3 -m venv --system-site-packages "$VENV"; fi
"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install "$APP_ROOT/python"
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
say "Checking Python, UNO, LibreOffice and GTK."
"$BIN_DIR/emwat-linux-doctor" || die "Runtime checks failed. Review diagnostics; the application is not ready to launch."
say "Installing per-user desktop launcher."
"$APP_ROOT/packaging/install-desktop-entry.sh"
cat <<EOF

EMWAT Linux preview installed.
Launch:      $BIN_DIR/emwat-linux
Diagnostics: $BIN_DIR/emwat-linux-doctor
If needed, add ~/.local/bin to PATH:
  export PATH="\$HOME/.local/bin:\$PATH"

Engineering preview only: live Almas compatibility is not yet accepted.
Use a controlled test account and non-sensitive document. Save is the
recommended first test; Discard/Cancel wire behavior remains unverified.
EOF
