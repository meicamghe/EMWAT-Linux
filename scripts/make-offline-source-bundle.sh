#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${1:-$ROOT/dist}"
ARCHIVE="$OUTPUT_DIR/emwat-linux-offline-source.tar.gz"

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

mkdir -p "$OUTPUT_DIR"
rm -f "$ARCHIVE"
tar -czf "$ARCHIVE" -C "$ROOT" \
  --exclude='.git' \
  --exclude='EMWAT_Extracted.zip' \
  --exclude='__pycache__' \
  --exclude='*.py[cod]' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='dist' \
  python/pyproject.toml \
  python/src/emwat_linux \
  packaging/systemd/bridge.env.example \
  packaging/systemd/emwat-linux-bridge.service \
  scripts/install-user-service.sh \
  scripts/emwat-linux-session-start.sh \
  docs/NATIVE-BRIDGE-INSTALL-TEST.md

if tar -tzf "$ARCHIVE" | grep -Fq 'EMWAT_Extracted.zip'; then
  echo "Forbidden EMWAT_Extracted.zip found in source bundle." >&2
  rm -f "$ARCHIVE"
  exit 3
fi

sha256sum "$ARCHIVE"
echo "Offline source bundle created: $ARCHIVE"
