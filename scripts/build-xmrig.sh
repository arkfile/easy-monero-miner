#!/usr/bin/env bash
# Build the patched, donation-free XMRig binary.
# Prefer a Debian 12 container so the result can run on recent Debian and
# RHEL-family systems with an older glibc than the build host.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/vendor/xmrig"
OUT="$ROOT/bin/xmrig"
IMAGE="${EASY_MONERO_MINER_BUILD_IMAGE:-docker.io/library/debian:12}"

verify_binary() {
  local binary="$1"
  if [[ ! -x "$binary" ]]; then
    echo "missing binary: $binary" >&2
    exit 1
  fi
  if strings "$binary" | grep -E 'donate\.(v2|ssl)\.xmrig\.com|48edfHu7V9Z84Yzz'; then
    echo "donation strings are still present in $binary" >&2
    exit 1
  fi
  echo "verified: no XMRig donation hosts or donation wallet in $binary"
}

build_in_tree() {
  local work="$1"
  cd "$work/scripts"
  ./build_deps.sh
  mkdir -p "$work/build"
  cd "$work/build"
  cmake .. \
    -DXMRIG_DEPS="$work/scripts/deps" \
    -DWITH_HTTP=OFF \
    -DWITH_OPENCL=OFF \
    -DWITH_CUDA=OFF \
    -DWITH_BENCHMARK=ON
  make -j"$(nproc)"
}

mkdir -p "$ROOT/bin"

if command -v podman >/dev/null 2>&1; then
  echo "building patched XMRig in $IMAGE"
  podman run --rm \
    -v "$ROOT:/src:Z" \
    -w /src \
    "$IMAGE" \
    bash -lc '
      set -euo pipefail
      export DEBIAN_FRONTEND=noninteractive
      apt-get update
      apt-get install -y --no-install-recommends \
        build-essential cmake automake libtool autoconf wget ca-certificates \
        pkg-config git file binutils
      rm -rf /tmp/xmrig-build
      mkdir -p /tmp/xmrig-build
      cp -a /src/vendor/xmrig/. /tmp/xmrig-build/
      cd /tmp/xmrig-build/scripts
      ./build_deps.sh
      mkdir -p /tmp/xmrig-build/build
      cd /tmp/xmrig-build/build
      cmake .. \
        -DXMRIG_DEPS=/tmp/xmrig-build/scripts/deps \
        -DWITH_HTTP=OFF \
        -DWITH_OPENCL=OFF \
        -DWITH_CUDA=OFF \
        -DWITH_BENCHMARK=ON
      make -j"$(nproc)"
      install -m 0755 /tmp/xmrig-build/build/xmrig /src/bin/xmrig
    '
else
  echo "podman not found; building on the host"
  build_in_tree "$SRC"
  install -m 0755 "$SRC/build/xmrig" "$OUT"
fi

verify_binary "$OUT"
file "$OUT"
echo "wrote $OUT"
