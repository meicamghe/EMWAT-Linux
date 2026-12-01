#!/bin/sh
set -eu

bundle_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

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

(
    cd "$bundle_dir"
    sha256sum -c SHA256SUMS
)

test -s "$bundle_dir/debs/Packages.gz"
test -n "$(find "$bundle_dir/debs" -maxdepth 1 -type f -name 'emwat-linux_*_all.deb' -print -quit)"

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
apt_local --no-download --no-install-recommends install -y emwat-linux python3-cryptography python3-keyring

echo "EMWAT Linux offline installation completed."

# Install and start the systemd user unit in the invoking desktop user's
# session. Never enable a root-owned graphical service or use lingering.
if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ] && command -v runuser >/dev/null 2>&1; then
    user_uid=$(id -u "$SUDO_USER")
    user_home=$(getent passwd "$SUDO_USER" | cut -d: -f6)
    user_bus="/run/user/$user_uid/bus"
    if [ -n "$user_home" ] && [ -S "$user_bus" ]; then
        runuser -u "$SUDO_USER" -- env \
            HOME="$user_home" \
            XDG_RUNTIME_DIR="/run/user/$user_uid" \
            DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
            /usr/bin/emwat-linux-install-user-service
    else
        echo "No active desktop user bus found. After logging into Ubuntu, run: emwat-linux-install-user-service"
    fi
else
    echo "After logging into the Ubuntu desktop, run: emwat-linux-install-user-service"
fi

echo "Run 'emwat-linux-doctor' to inspect runtime and service status."
