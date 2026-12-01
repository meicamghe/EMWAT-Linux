#!/bin/sh
set -eu

bundle_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
unit_source="$bundle_dir/emwat.service"

if [ "$(id -u)" -ne 0 ]; then
    if command -v sudo >/dev/null 2>&1; then
        exec sudo -- "$0" "$@"
    fi
    echo "Run this installer as root (sudo is not available)." >&2
    exit 1
fi

if [ ! -r /etc/os-release ]; then
    echo "Cannot identify the target operating system." >&2
    exit 1
fi
. /etc/os-release

if [ "${ID:-}" != ubuntu ] || [ "${VERSION_ID:-}" != 26.04 ]; then
    echo "This offline bundle targets Ubuntu 26.04 only; detected ${PRETTY_NAME:-unknown}." >&2
    exit 1
fi

if [ "$(dpkg --print-architecture)" != amd64 ]; then
    echo "This offline bundle targets amd64; detected $(dpkg --print-architecture)." >&2
    exit 1
fi

grep -Fx 'TARGET_UBUNTU=26.04' "$bundle_dir/TARGET" >/dev/null
grep -Fx 'TARGET_CODENAME=resolute' "$bundle_dir/TARGET" >/dev/null
grep -Fx 'TARGET_ARCH=amd64' "$bundle_dir/TARGET" >/dev/null

if [ ! -s "$unit_source" ]; then
    echo "Required service file is missing beside the installer: $unit_source" >&2
    exit 1
fi

(
    cd "$bundle_dir"
    sha256sum -c SHA256SUMS
)

test -s "$bundle_dir/debs/Packages.gz"
test -n "$(find "$bundle_dir/debs" -maxdepth 1 -type f -name 'emwat-linux_*_all.deb' -print -quit)"
if ! command -v libreoffice >/dev/null 2>&1 && ! command -v soffice >/dev/null 2>&1; then
    echo "LibreOffice Writer is required but was not found. Install it before running this EMWAT offline bundle." >&2
    exit 1
fi
if find "$bundle_dir/debs" -maxdepth 1 -type f -name 'libreoffice*.deb' -print -quit | grep -q .; then
    echo "This bundle must not contain LibreOffice packages; install Writer on Ubuntu first." >&2
    exit 1
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/lists/partial" "$tmp/archives/partial"

# Use an isolated APT source list containing only the bundle's local file
# repository. A temporary writable cache keeps the transferred bundle intact.
# --no-download prevents APT from fetching anything externally.
bundle_uri=$(printf '%s' "$bundle_dir" | sed -e 's/%/%25/g' -e 's/ /%20/g' -e 's/#/%23/g')
printf 'deb [trusted=yes] file:%s/debs ./\n' "$bundle_uri" > "$tmp/sources.list"

for package_file in "$bundle_dir"/debs/*.deb; do
    ln -s "$package_file" "$tmp/archives/"
done

apt_local() {
    apt-get \
        -o "Dir::Etc::sourcelist=$tmp/sources.list" \
        -o 'Dir::Etc::sourceparts=-' \
        -o "Dir::State::lists=$tmp/lists" \
        -o "Dir::Cache::archives=$tmp/archives" \
        -o 'APT::Get::List-Cleanup=0' \
        -o 'Acquire::Languages=none' \
        "$@"
}

apt_local update
apt_local --no-download --no-install-recommends install -y \
    emwat-linux python3-cryptography python3-keyring \
    fonts-ir fonts-vazirmatn fonts-irannastaliq

for font_package in fonts-ir fonts-vazirmatn fonts-irannastaliq; do
    dpkg-query -W -f='${Status}\\n' "$font_package" 2>/dev/null | grep -Fx 'install ok installed' >/dev/null || {
        echo "Required Persian font package was not installed: $font_package" >&2
        exit 1
    }
done

if command -v fc-cache >/dev/null 2>&1; then
    fc-cache -f >/dev/null 2>&1 || true
fi

echo "EMWAT Linux offline package installation completed."

# Install the sibling unit directly for the invoking desktop user. The
# systemd user manager is never configured as root and lingering is not used.
if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ] && command -v runuser >/dev/null 2>&1; then
    user_record=$(getent passwd "$SUDO_USER" || true)
    user_home=$(printf '%s\n' "$user_record" | cut -d: -f6)
    user_uid=$(id -u "$SUDO_USER")
    if [ -z "$user_home" ] || [ ! -d "$user_home" ]; then
        echo "Cannot determine the home directory for invoking user: $SUDO_USER" >&2
        exit 1
    fi

    runuser -u "$SUDO_USER" -- env \
        HOME="$user_home" EMWAT_UNIT_SOURCE="$unit_source" \
        sh -eu -c '
            unit_dir="$HOME/.config/systemd/user"
            mkdir -p "$unit_dir/default.target.wants"
            install -m 0644 "$EMWAT_UNIT_SOURCE" "$unit_dir/emwat.service"
            # Persist enablement even when installation happens outside an
            # active desktop session and systemctl --user has no D-Bus bus.
            ln -sfn ../emwat.service "$unit_dir/default.target.wants/emwat.service"
        '

    # Install the GTK management window in the invoking user's Applications
    # menu. This is independent of the background systemd user service.
    runuser -u "$SUDO_USER" -- env \
        HOME="$user_home" \
        XDG_DATA_HOME="$user_home/.local/share" \
        emwat-linux-install-desktop-entry
    test -s "$user_home/.local/share/applications/org.emwat.Linux.desktop"

    user_bus="/run/user/$user_uid/bus"
    if [ -S "$user_bus" ]; then
        runuser -u "$SUDO_USER" -- env \
            HOME="$user_home" \
            XDG_RUNTIME_DIR="/run/user/$user_uid" \
            DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
            systemctl --user daemon-reload
        runuser -u "$SUDO_USER" -- env \
            HOME="$user_home" \
            XDG_RUNTIME_DIR="/run/user/$user_uid" \
            DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
            systemctl --user enable --now emwat.service
        runuser -u "$SUDO_USER" -- env \
            HOME="$user_home" \
            XDG_RUNTIME_DIR="/run/user/$user_uid" \
            DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
            systemctl --user is-active --quiet emwat.service
        runuser -u "$SUDO_USER" -- env \
            HOME="$user_home" \
            XDG_RUNTIME_DIR="/run/user/$user_uid" \
            DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
            systemctl --user --no-pager --full status emwat.service
        echo "EMWAT user service is active for $SUDO_USER."
    else
        echo "EMWAT service unit was installed for $SUDO_USER but is not active: no user session bus was found."
        echo "Log into the Ubuntu desktop, then run: systemctl --user daemon-reload && systemctl --user enable --now emwat.service"
    fi
else
    echo "EMWAT package is installed, but no invoking desktop user could be identified."
    echo "Log into the Ubuntu desktop and install the sibling emwat.service into ~/.config/systemd/user/, then run:"
    echo "  systemctl --user daemon-reload && systemctl --user enable --now emwat.service"
fi

echo "Run 'emwat-linux-doctor' from the desktop session to inspect runtime and service status."
