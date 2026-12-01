#!/bin/sh
set -eu

# Keep this builder executable: CI invokes it directly from the checkout.

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
version=${1:-0.1.0}
output_dir=${2:-"$repo_root/dist"}
bundle_name=emwat-linux-offline-ubuntu-26.04-amd64

case "$version" in
    ''|*[!0-9A-Za-z.+:~_-]*)
        echo "Invalid Debian package version: $version" >&2
        exit 2
        ;;
esac

for command_name in docker dpkg-deb dpkg-scanpackages sha256sum tar; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required build command not found: $command_name" >&2
        exit 1
    }
done

stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT HUP INT TERM
app_deb="emwat-linux_${version}_all.deb"

sh "$repo_root/packaging/build-application-package.sh" "$version" "$stage"
test -s "$stage/$app_deb"
mkdir -p "$stage/$bundle_name/debs" "$output_dir"
# Stage the application package as the host user before Docker writes the
# dependency archive directory through the bind mount.
cp "$stage/$app_deb" "$stage/$bundle_name/debs/"

# Resolve and download the complete runtime dependency closure in a clean
# Ubuntu 26.04 amd64 container. The host's preinstalled packages must not
# accidentally be omitted from the offline bundle.
docker run --rm --platform linux/amd64 \
    -e "APP_DEB=$app_deb" \
    -v "$stage:/out" \
    ubuntu:26.04 bash -euxo pipefail -c '
        . /etc/os-release
        test "$ID" = ubuntu
        test "$VERSION_ID" = 26.04
        test "$(dpkg --print-architecture)" = amd64

        export DEBIAN_FRONTEND=noninteractive
        apt-get -o Acquire::Retries=5 \
          -o Acquire::http::Timeout=60 \
          -o Acquire::https::Timeout=60 update
        # The target already has LibreOffice Writer. Install it only in this
        # disposable resolver so python3-uno dependencies are satisfied and
        # apt downloads UNO plus EMWAT dependencies, not LibreOffice itself.
        apt-get -o Acquire::Retries=5 \
          -o Acquire::http::Timeout=60 \
          -o Acquire::https::Timeout=60 \
          install -y --no-install-recommends libreoffice-writer
        apt-get \
          -o Acquire::Retries=5 \
          -o Acquire::http::Timeout=60 \
          -o Acquire::https::Timeout=60 \
          -o Dir::Cache::archives=/out/'"$bundle_name"'/debs \
          --download-only --no-install-recommends install -y \
          "/out/$APP_DEB" python3-cryptography python3-keyring libperl5.40 \
          # Persian font families are part of the offline runtime payload.
          fonts-ir fonts-vazirmatn fonts-irannastaliq

        cp "/out/$APP_DEB" "/out/'"$bundle_name"'/debs/"
    '

(
    cd "$stage/$bundle_name/debs"
    rm -rf partial lock
    dpkg-scanpackages . /dev/null > Packages
    gzip -9c Packages > Packages.gz
)

bundle="$stage/$bundle_name"
cp "$repo_root/packaging/install-offline-bundle.sh" "$bundle/"
cp "$repo_root/packaging/systemd/emwat.service" "$bundle/emwat.service"
cat > "$bundle/TARGET" <<EOF
TARGET_UBUNTU=26.04
TARGET_CODENAME=resolute
TARGET_ARCH=amd64
APP_VERSION=$version
EOF

(
    cd "$bundle"
    find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
)

archive="$output_dir/$bundle_name.tar.gz"
tar -czf "$archive" -C "$stage" "$bundle_name"
printf 'Offline bundle created: %s\n' "$archive"
printf 'Package count: '
find "$bundle/debs" -maxdepth 1 -type f -name '*.deb' | wc -l
printf 'Bundle size: '
du -h "$archive" | awk '{print $1}'
