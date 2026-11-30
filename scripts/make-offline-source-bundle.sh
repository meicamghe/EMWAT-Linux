#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${1:-$ROOT/dist}"
ARCHIVE="$OUTPUT_DIR/emwat-linux-offline-source.tar.gz"
STAGING="$(mktemp -d)"
trap 'rm -rf "$STAGING"' EXIT
BUNDLE_ROOT="$STAGING/emwat-linux-offline-source"
WHEEL_DIR="$BUNDLE_ROOT/offline-wheels"

command -v python3 >/dev/null 2>&1 || {
  echo "python3 is required to build the offline wheel." >&2
  exit 2
}
python3 -m pip --version >/dev/null 2>&1 || {
  echo "python3 pip is required on the connected bundle-building machine." >&2
  exit 2
}

required=(
  "python/pyproject.toml"
  "python/src/emwat_linux"
  "packaging/systemd/bridge.env.example"
  "packaging/systemd/emwat-linux-bridge.service"
  "scripts/install-user-service.sh"
  "scripts/emwat-linux-session-start.sh"
  "docs/NATIVE-BRIDGE-INSTALL-TEST.md"
)
for item in "${required[@]}"; do
  if [[ ! -e "$ROOT/$item" ]]; then
    echo "Missing required source-bundle item: $item" >&2
    exit 2
  fi
done

mkdir -p "$OUTPUT_DIR" "$WHEEL_DIR"
python3 -m pip wheel --no-deps --wheel-dir "$WHEEL_DIR" "$ROOT/python"
if ! compgen -G "$WHEEL_DIR/emwat_linux_bridge-*.whl" >/dev/null; then
  echo "The Python wheel was not produced." >&2
  exit 3
fi

mkdir -p "$BUNDLE_ROOT/python" "$BUNDLE_ROOT/packaging/systemd" "$BUNDLE_ROOT/scripts" "$BUNDLE_ROOT/docs"
cp "$ROOT/python/pyproject.toml" "$BUNDLE_ROOT/python/pyproject.toml"
mkdir -p "$BUNDLE_ROOT/python/src"
cp -a "$ROOT/python/src/emwat_linux" "$BUNDLE_ROOT/python/src/"
cp "$ROOT/packaging/systemd/bridge.env.example" "$BUNDLE_ROOT/packaging/systemd/"
cp "$ROOT/packaging/systemd/emwat-linux-bridge.service" "$BUNDLE_ROOT/packaging/systemd/"
cp "$ROOT/scripts/install-user-service.sh" "$BUNDLE_ROOT/scripts/"
cp "$ROOT/scripts/emwat-linux-session-start.sh" "$BUNDLE_ROOT/scripts/"
cp "$ROOT/docs/NATIVE-BRIDGE-INSTALL-TEST.md" "$BUNDLE_ROOT/docs/"

rm -f "$ARCHIVE" "$ARCHIVE.sha256"
tar -czf "$ARCHIVE" -C "$STAGING" emwat-linux-offline-source
if tar -tzf "$ARCHIVE" | grep -Fq 'EMWAT_Extracted.zip'; then
  echo "Forbidden EMWAT_Extracted.zip found in source bundle." >&2
  rm -f "$ARCHIVE"
  exit 4
fi
sha256sum "$ARCHIVE" > "$ARCHIVE.sha256"
cat "$ARCHIVE.sha256"
echo "Offline source bundle created: $ARCHIVE"
