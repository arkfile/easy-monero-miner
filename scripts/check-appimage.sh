#!/usr/bin/env bash
# Offline check of a built AppImage: bundled miner only, no donation strings,
# and the Python package does not open network connections of its own.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APPIMAGE="${1:-}"
if [[ -z "$APPIMAGE" ]]; then
  APPIMAGE="$(find "$ROOT/releases" -maxdepth 1 -name 'EasyMoneroMiner-*-x86_64.AppImage' | sort | tail -n 1)"
fi
if [[ ! -f "$APPIMAGE" ]]; then
  echo "AppImage not found" >&2
  exit 1
fi

WORKDIR="$(mktemp -d)"
cleanup() { rm -rf "$WORKDIR"; }
trap cleanup EXIT

(
  cd "$WORKDIR"
  APPIMAGE_EXTRACT_AND_RUN=1 "$APPIMAGE" --appimage-extract >/dev/null
)

MINER="$WORKDIR/squashfs-root/usr/bin/xmrig"
if [[ ! -x "$MINER" ]]; then
  echo "bundled xmrig is missing" >&2
  exit 1
fi
if strings "$MINER" | grep -E 'donate\.(v2|ssl)\.xmrig\.com|48edfHu7V9Z84Yzz'; then
  echo "donation strings are present in the bundled miner" >&2
  exit 1
fi

PYROOT="$WORKDIR/squashfs-root/usr/lib/easy-monero-miner/easy_monero_miner"
if grep -R --include='*.py' -E 'urllib\.request|http\.client|requests\.|socket\.create_connection|urlopen' "$PYROOT"; then
  echo "Python package contains a network call" >&2
  exit 1
fi

echo "checked $APPIMAGE"
echo "bundled miner has no donation strings"
echo "Python package has no network client calls"
