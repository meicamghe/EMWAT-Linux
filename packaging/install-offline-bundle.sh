#!/bin/sh
set -eu

bundle_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
unit_source="$bundle_dir/emwat-linux-bridge.service"
env_source="$bundle_dir/bridge.env.example"
session_source="$bundle_dir/emwat-linux-session-start.sh"
user_session_source="$bundle_dir/install-user-session.sh"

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

for f in "$unit_source" "$env_source" "$session_source" "$user_session_source"; do
    [ -s "$f" ] || { echo "Required service component missing: $f" >&2; exit 1; }
done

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

# python3-uno is built against an exact LibreOffice core ABI. The bundle
# carries supported bindings for Ubuntu 26.04 GA 26.2.5.2, security 26.2.6.3,
# and updates 26.2.7.3. Select by the already-installed Writer version;
# never replace or downgrade the user's LibreOffice installation.
installed_core_version=$(dpkg-query -W -f='${Version}' libreoffice-core 2>/dev/null || true)
installed_nogui_version=$(dpkg-query -W -f='${Version}' libreoffice-core-nogui 2>/dev/null || true)
matching_uno=0
matching_uno_version=
available_uno_versions=
for uno_package in "$bundle_dir"/debs/python3-uno_*.deb; do
    [ -f "$uno_package" ] || continue
    uno_depends=$(dpkg-deb -f "$uno_package" Depends)
    required_core_version=$(printf '%s\n' "$uno_depends" | sed -n 's/.*libreoffice-core (= \([^)]*\)).*/\1/p')
    [ -n "$required_core_version" ] || continue
    available_uno_versions="${available_uno_versions} ${required_core_version}"
    if [ "$installed_core_version" = "$required_core_version" ] || [ "$installed_nogui_version" = "$required_core_version" ]; then
        matching_uno=1
        matching_uno_version=$(dpkg-deb -f "$uno_package" Version)
    fi
done
if [ "$matching_uno" -ne 1 ]; then
    echo "No bundled python3-uno binding matches the installed LibreOffice core." >&2
    echo "Installed core: ${installed_core_version:-none} (nogui: ${installed_nogui_version:-none})" >&2
    echo "Supported core versions:${available_uno_versions:- none}" >&2
    echo "Install a supported Ubuntu 26.04 LibreOffice version, then retry. LibreOffice is intentionally not bundled." >&2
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
apt_local --no-download --no-install-recommends install -y emwat-linux "python3-uno=$matching_uno_version"

# Optional user-supplied fonts live beside this installer in ./fonts/.
# Preserve subdirectories and install only desktop TTF/OTF files; no fonts
# are downloaded or bundled by this project.
font_source="$bundle_dir/fonts"
font_target="/usr/local/share/fonts/truetype/emwat"
if [ -d "$font_source" ] && find "$font_source" -type f \( -iname '*.ttf' -o -iname '*.otf' \) -print -quit | grep -q .; then
    find "$font_source" -type f \( -iname '*.ttf' -o -iname '*.otf' \) \
        -exec sh -c '
            source_dir=$1
            target_dir=$2
            shift 2
            for font do
                relative_path=${font#"$source_dir"/}
                install -D -m 0644 "$font" "$target_dir/$relative_path"
            done
        ' sh "$font_source" "$font_target" {} +
    if command -v fc-cache >/dev/null 2>&1; then
        fc-cache -f "$font_target"
        echo "Installed optional user fonts from $font_source."
    else
        echo "Fonts were copied, but fc-cache is unavailable; refresh the font cache manually." >&2
    fi
else
    echo "No optional TTF/OTF files found in $font_source; continuing without extra fonts."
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
        HOME="$user_home" \
        EMWAT_UNIT_SOURCE="$unit_source" \
        EMWAT_ENV_SOURCE="$env_source" \
        EMWAT_SESSION_SOURCE="$session_source" \
        sh "$user_session_source"

    # Install the GTK management window in the invoking user's Applications
    # menu. This is independent of the background systemd user service.
    runuser -u "$SUDO_USER" -- env \
        HOME="$user_home" \
        XDG_DATA_HOME="$user_home/.local/share" \
        emwat-linux-install-desktop-entry
    test -s "$user_home/.local/share/applications/org.emwat.Linux.desktop"

    user_bus="/run/user/$user_uid/bus"
    if [ -S "$user_bus" ]; then
        user_systemctl() {
            runuser -u "$SUDO_USER" -- env \
                HOME="$user_home" \
                XDG_RUNTIME_DIR="/run/user/$user_uid" \
                DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
                systemctl --user "$@"
        }

        # The user bus socket can appear before the systemd user manager is
        # ready to answer requests. Retry rather than aborting the installer.
        manager_ready=0
        attempt=0
        while [ "$attempt" -lt 30 ]; do
            if user_systemctl show-environment >/dev/null 2>&1; then
                manager_ready=1
                break
            fi
            attempt=$((attempt + 1))
            sleep 1
        done

        if [ "$manager_ready" -eq 1 ]; then
            if user_systemctl daemon-reload && user_systemctl enable emwat-linux-bridge.service; then
                if ! ss -ltnH 2>/dev/null | awk '$4 ~ /:1984$/ { found=1 } END { exit !found }'; then
                    user_systemctl start emwat-linux-bridge.service || true
                fi
                service_active=0
                attempt=0
                while [ "$attempt" -lt 30 ]; do
                    if user_systemctl is-active --quiet emwat-linux-bridge.service; then
                        service_active=1
                        break
                    fi
                    attempt=$((attempt + 1))
                    sleep 1
                done
                if [ "$service_active" -eq 1 ]; then
                    echo "EMWAT user service is active for $SUDO_USER."
                    user_systemctl --no-pager --full status emwat-linux-bridge.service || true
                else
                    echo "EMWAT unit is installed and enabled, but did not become active during installer wait."
                    echo "The desktop session helper will retry after login; inspect with emwat-linux-doctor."
                fi
            else
                echo "EMWAT unit files are installed, but systemd could not reload/enable the user unit."
                echo "The desktop session helper will retry after login; inspect with emwat-linux-doctor."
            fi
        else
            echo "EMWAT unit files are installed, but the user systemd manager did not become ready within 30 seconds."
            echo "The desktop session helper will retry after login; inspect with emwat-linux-doctor."
        fi

        # Launch the management window after install when the user's graphical
        # session is available. Keep a per-user log for GTK startup failures.
        session_environment=$(user_systemctl show-environment 2>/dev/null || true)
        session_display=$(printf '%s\n' "$session_environment" | sed -n 's/^DISPLAY=//p' | tail -n 1)
        session_wayland=$(printf '%s\n' "$session_environment" | sed -n 's/^WAYLAND_DISPLAY=//p' | tail -n 1)
        session_xauthority=$(printf '%s\n' "$session_environment" | sed -n 's/^XAUTHORITY=//p' | tail -n 1)
        session_display=${session_display:-${DISPLAY:-}}
        session_wayland=${session_wayland:-${WAYLAND_DISPLAY:-}}
        session_xauthority=${session_xauthority:-${XAUTHORITY:-}}
        if [ -n "$session_display" ] || [ -n "$session_wayland" ]; then
            runuser -u "$SUDO_USER" -- env \
                HOME="$user_home" \
                XDG_RUNTIME_DIR="/run/user/$user_uid" \
                DBUS_SESSION_BUS_ADDRESS="unix:path=$user_bus" \
                DISPLAY="$session_display" \
                WAYLAND_DISPLAY="$session_wayland" \
                XAUTHORITY="$session_xauthority" \
                sh -c 'exec /usr/bin/emwat-linux >> "$HOME/.local/share/emwat-linux/management-window.log" 2>&1 </dev/null' &
            echo "EMWAT management window launch requested for $SUDO_USER."
        else
            echo "EMWAT management window is installed in Applications; no graphical display was available to open it automatically."
        fi
    else
        echo "EMWAT service unit was installed for $SUDO_USER but is not active: no user session bus was found."
        echo "Log into the Ubuntu desktop, then run: systemctl --user daemon-reload && systemctl --user enable --now emwat-linux-bridge.service"
    fi
else
    echo "EMWAT package is installed, but no invoking desktop user could be identified."
    echo "Log into the Ubuntu desktop, open a terminal as the desktop user (not root), and run:"
    echo "  emwat-linux-install-user-service"
    echo "The helper installs and enables emwat-linux-bridge.service for that user."
fi

echo "Run 'emwat-linux-doctor' from the desktop session to inspect runtime and service status."
