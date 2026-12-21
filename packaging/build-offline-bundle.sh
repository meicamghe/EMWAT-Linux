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
# Use Canonical's Docker Official Images mirror on Amazon ECR Public. This is
# the same ubuntu:26.04 image but avoids Docker Hub OAuth/rate-limit failures
# in hosted CI runners.
docker run --rm --platform linux/amd64 \
    -e "APP_DEB=$app_deb" \
    -v "$stage:/out" \
    public.ecr.aws/docker/library/ubuntu:26.04 bash -euxo pipefail -c '
        . /etc/os-release
        test "$ID" = ubuntu
        test "$VERSION_ID" = 26.04
        test "$(dpkg --print-architecture)" = amd64

        export DEBIAN_FRONTEND=noninteractive

        # Keep Ubuntu archive mirrors on HTTP in the minimal resolver image.
        # HTTPS certificate validation fails in some hosted container networks;
        # APT still verifies signed Release metadata and package checksums.
        APT_NET_OPTS="-o Acquire::Retries=10 -o Acquire::http::Timeout=45 -o APT::Update::Error-Mode=any"
        attempt=1
        until apt-get $APT_NET_OPTS update; do
          if [ "$attempt" -ge 4 ]; then
            echo "APT index refresh failed after $attempt attempts" >&2
            exit 1
          fi
          attempt=$((attempt + 1))
          sleep $((attempt * 10))
        done
        # The target already has LibreOffice Writer. Install it only in this
        # disposable resolver so python3-uno dependencies are satisfied and
        # apt downloads UNO plus EMWAT dependencies, not LibreOffice itself.
        apt-get $APT_NET_OPTS install -y --no-install-recommends libreoffice-writer curl ca-certificates
        update-ca-certificates

        # APT drops in-progress downloads as the unprivileged _apt user.
        # The bind-mounted archive directory is created by the host user,
        # so explicitly make its partial directory writable before download.
        ARCHIVE_DIR="/out/'"$bundle_name"'/debs"
        mkdir -p "$ARCHIVE_DIR/partial"
        chmod 1777 "$ARCHIVE_DIR" "$ARCHIVE_DIR/partial"

        # Keep both supported preinstalled Writer ABIs in the local APT repo.
        # Ubuntu 26.04 security images may still have 26.2.6.3 while the
        # updates pocket supplies 26.2.7.3. Never replace the preinstalled Writer.
        (
          cd "$ARCHIVE_DIR"
          apt-get -o APT::Sandbox::User=root download "python3-uno=4:26.2.6.3-0ubuntu0.26.04.2"
          mv "python3-uno_4%3a26.2.6.3-0ubuntu0.26.04.2_amd64.deb" "python3-uno_26.2.6.3-0ubuntu0.26.04.2_amd64.deb"
          echo "27e39b7b9d60471046afdb9dbfc05d7156654c434b7cebb1381215c33cda7504  python3-uno_26.2.6.3-0ubuntu0.26.04.2_amd64.deb" | sha256sum -c -
        )

        # Ubuntu 26.04 GA shipped LibreOffice 26.2.5.2. Its original
        # official Launchpad build is now superseded in the live archive,
        # so fetch only the python3-uno binary from that immutable build record.
        # Pin the SHA256 published in the official Launchpad buildinfo manifest.
        (
          cd "$ARCHIVE_DIR"
          curl --fail --location --retry 5 --retry-all-errors --output python3-uno_26.2.5.2-0ubuntu0.26.04.1_amd64.deb https://launchpadlibrarian.net/872684817/python3-uno_26.2.5.2-0ubuntu0.26.04.1_amd64.deb
          echo "1444aac9366f765f1775fccbe87c54b41179bc8fdbfcb1b716d54efc7c2dd325  python3-uno_26.2.5.2-0ubuntu0.26.04.1_amd64.deb" | sha256sum -c -
        )

        # Remove build-only TLS/download tooling before resolving the offline
        # runtime closure. Otherwise packages pulled in only for curl/CA setup
        # appear preinstalled here and are omitted from the bundle, even though
        # they are absent from a clean target that already has Writer.
        apt-get $APT_NET_OPTS remove -y curl ca-certificates
        apt-get $APT_NET_OPTS autoremove -y

        # The installer matches python3-uno to the already-installed Writer
        # core ABI. LibreOffice itself is never bundled, replaced or downgraded.
        # Supported ABI builds: 26.2.5.2 (Ubuntu GA), 26.2.6.3 (security),
        # and 26.2.7.3 (updates).

        attempt=1
        until apt-get $APT_NET_OPTS \
          -o Dir::Cache::archives="$ARCHIVE_DIR" \
          --download-only --no-install-recommends install -y \
          "/out/$APP_DEB"; do
          if [ "$attempt" -ge 5 ]; then
            echo "Offline dependency download failed after $attempt attempts" >&2
            exit 1
          fi
          attempt=$((attempt + 1))
          echo "Retrying incomplete dependency download (attempt $attempt/5)..." >&2
          sleep $((attempt * 15))
        done

        # Ensure no unresolved APT partial downloads are silently packaged.
        if find "$ARCHIVE_DIR/partial" -type f -print -quit | grep -q .; then
          echo "APT left incomplete files in $ARCHIVE_DIR/partial" >&2
          exit 1
        fi

        # User-supplied fonts are optional siblings of the extracted installer.
        # Never download or bundle a distro font package (including Ghostscript
        # URW PostScript base fonts) into the EMWAT offline archive.
        for package_file in "$ARCHIVE_DIR"/*.deb; do
          [ -f "$package_file" ] || continue
          package_name=$(dpkg-deb -f "$package_file" Package)
          case "$package_name" in
            fonts-*|ttf-*|otf-*|xfonts-base|xfonts-100dpi|xfonts-75dpi|xfonts-scalable|xfonts-cyrillic|gsfonts|gsfonts-*|ghostscript|ghostscript-*|libgs[0-9]*|libgs-dev|libgs-common)
              echo "Unexpected bundled font/ghostscript package: $package_name" >&2
              exit 1
              ;;
          esac
        done
        cp "/out/$APP_DEB" "$ARCHIVE_DIR/"
    '

(
    cd "$stage/$bundle_name/debs"
    rm -rf partial lock
    dpkg-scanpackages --multiversion . /dev/null > Packages
    gzip -9c Packages > Packages.gz
)

bundle="$stage/$bundle_name"
cp "$repo_root/packaging/install-offline-bundle.sh" "$bundle/"
# Preserve direct-execution behavior in the extracted offline archive.
chmod 0755 "$bundle/install-offline-bundle.sh"
cp "$repo_root/packaging/systemd/emwat-linux-bridge.service" "$bundle/emwat-linux-bridge.service"
cp "$repo_root/packaging/systemd/bridge.env.example" "$bundle/bridge.env.example"
cp "$repo_root/packaging/emwat-linux-session-start.sh" "$bundle/emwat-linux-session-start.sh"
cp "$repo_root/packaging/install-user-session.sh" "$bundle/install-user-session.sh"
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
