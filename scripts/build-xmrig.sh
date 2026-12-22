#!/usr/bin/env bash
# Build the patched miner, package a deterministic x86_64 AppImage into releases/,
# and refresh releases/SHA256SUMS and releases/BUILDINFO.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=/dev/null
source "$ROOT/packaging/build-pins.env"

SRC="$ROOT/vendor/xmrig"
OUT="$ROOT/bin/xmrig"
RELEASES="$ROOT/releases"
IMAGE="${EASY_MONERO_MINER_BUILD_IMAGE:-$DEBIAN_IMAGE}"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/easy_monero_miner/__init__.py")"
APPIMAGE_NAME="EasyMoneroMiner-${VERSION}-x86_64.AppImage"
APPIMAGE_PATH="$RELEASES/$APPIMAGE_NAME"
TOOL_DIR="$ROOT/dist/tools"
APPIMAGETOOL="$TOOL_DIR/appimagetool-${APPIMAGETOOL_VERSION}-x86_64.AppImage"

export SOURCE_DATE_EPOCH DEBIAN_SNAPSHOT APP_BUILD_DATE LIBUV_SHA256 HWLOC_SHA256 OPENSSL_SHA256

verify_sha256() {
  local file="$1"
  local expected="$2"
  local actual
  actual="$(sha256sum "$file" | awk '{print $1}')"
  if [[ "$actual" != "$expected" ]]; then
    echo "hash mismatch for $file" >&2
    echo "expected $expected" >&2
    echo "actual   $actual" >&2
    exit 1
  fi
}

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

download_appimagetool() {
  mkdir -p "$TOOL_DIR"
  if [[ ! -f "$APPIMAGETOOL" ]]; then
    echo "downloading appimagetool ${APPIMAGETOOL_VERSION}"
    if command -v curl >/dev/null 2>&1; then
      curl -L --fail -o "$APPIMAGETOOL" "$APPIMAGETOOL_URL"
    else
      wget -O "$APPIMAGETOOL" "$APPIMAGETOOL_URL"
    fi
  fi
  verify_sha256 "$APPIMAGETOOL" "$APPIMAGETOOL_SHA256"
  chmod +x "$APPIMAGETOOL"
}

write_release_metadata() {
  local appimage_hash
  appimage_hash="$(sha256sum "$APPIMAGE_PATH" | awk '{print $1}')"
  (
    cd "$RELEASES"
    printf '%s  %s\n' "$appimage_hash" "$APPIMAGE_NAME" > SHA256SUMS
  )
  cat > "$RELEASES/BUILDINFO" <<EOF
appimage=${APPIMAGE_NAME}
sha256=${appimage_hash}
debian_image=${IMAGE}
debian_snapshot=${DEBIAN_SNAPSHOT}
source_date_epoch=${SOURCE_DATE_EPOCH}
app_build_date=${APP_BUILD_DATE}
appimagetool=${APPIMAGETOOL_VERSION}
appimagetool_sha256=${APPIMAGETOOL_SHA256}
libuv_sha256=${LIBUV_SHA256}
hwloc_sha256=${HWLOC_SHA256}
openssl_sha256=${OPENSSL_SHA256}
xmrig_source=vendor/xmrig v6.27.0 be97bc8f864fdd94b1c336c8ee62136578f0b080
EOF
  echo "updated $RELEASES/SHA256SUMS"
  cat "$RELEASES/SHA256SUMS"
}

if [[ "$(uname -m)" != "x86_64" ]]; then
  echo "this build supports x86_64 Linux only" >&2
  exit 1
fi
if ! command -v podman >/dev/null 2>&1; then
  echo "podman is required for the deterministic build" >&2
  exit 1
fi

mkdir -p "$ROOT/bin" "$RELEASES" "$ROOT/dist"
download_appimagetool

echo "building patched XMRig in pinned Debian image"
podman run --rm \
  -v "$ROOT:/src:Z" \
  -w /src \
  -e SOURCE_DATE_EPOCH \
  -e DEBIAN_SNAPSHOT \
  -e APP_BUILD_DATE \
  -e LIBUV_SHA256 \
  -e HWLOC_SHA256 \
  -e OPENSSL_SHA256 \
  "$IMAGE" \
  bash -lc '
    set -euo pipefail
    export DEBIAN_FRONTEND=noninteractive
    cat > /etc/apt/sources.list <<EOF
deb [check-valid-until=no] https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT} bookworm main
deb [check-valid-until=no] https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT} bookworm-updates main
deb [check-valid-until=no] https://snapshot.debian.org/archive/debian-security/${DEBIAN_SNAPSHOT} bookworm-security main
EOF
    apt-get update
    apt-get install -y --no-install-recommends \
      build-essential cmake automake libtool autoconf wget ca-certificates \
      pkg-config git file binutils python3 python3-tk tk tcl

    rm -rf /tmp/xmrig-build
    mkdir -p /tmp/xmrig-build
    cp -a /src/vendor/xmrig/. /tmp/xmrig-build/
    cd /tmp/xmrig-build/scripts
    ./build_deps.sh
    echo "${LIBUV_SHA256}  build/v1.53.0.tar.gz" | sha256sum -c -
    echo "${HWLOC_SHA256}  build/hwloc-2.15.0.tar.gz" | sha256sum -c -
    echo "${OPENSSL_SHA256}  build/openssl-3.5.9.tar.gz" | sha256sum -c -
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

    APPDIR=/src/dist/AppDir
    rm -rf "$APPDIR"
    mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/lib" "$APPDIR/usr/share/tcltk"
    PYVER="$(python3 -c "import sys; print(f\"{sys.version_info.major}.{sys.version_info.minor}\")")"
    install -m 0755 /src/bin/xmrig "$APPDIR/usr/bin/xmrig"
    install -m 0755 /usr/bin/python${PYVER} "$APPDIR/usr/bin/python3"
    cp -a /usr/lib/python${PYVER} "$APPDIR/usr/lib/"
    rm -rf "$APPDIR/usr/lib/python${PYVER}/test" "$APPDIR/usr/lib/python${PYVER}/tkinter/test"
    mkdir -p "$APPDIR/usr/lib/easy-monero-miner"
    cp -a /src/easy_monero_miner "$APPDIR/usr/lib/easy-monero-miner/"
    find "$APPDIR/usr/lib/easy-monero-miner" -type d -name __pycache__ -prune -exec rm -rf {} +
    cp -a /usr/share/tcltk/tcl8.6 /usr/share/tcltk/tk8.6 "$APPDIR/usr/share/tcltk/"
    if [[ -d /usr/share/tcltk/blt2.5 ]]; then
      cp -a /usr/share/tcltk/blt2.5 "$APPDIR/usr/share/tcltk/"
    fi

    copy_deps() {
      local target="$1"
      [[ -e "$target" ]] || return 0
      ldd "$target" 2>/dev/null | awk "/=> \\// {print \$3} /^\\// {print \$1}" | while read -r lib; do
        [[ -f "$lib" ]] || continue
        case "$(basename "$lib")" in
          linux-vdso.so.1|ld-linux-x86-64.so.2|libc.so.6|libm.so.6|libdl.so.2|libpthread.so.0|librt.so.1|libresolv.so.2|libutil.so.1|libanl.so.1|libBrokenLocale.so.1)
            continue
            ;;
        esac
        local dest="$APPDIR/usr/lib/$(basename "$lib")"
        if [[ ! -e "$dest" ]]; then
          cp -a "$lib" "$dest"
          copy_deps "$lib"
        fi
      done
    }

    copy_deps "$APPDIR/usr/bin/python3"
    copy_deps "$APPDIR/usr/bin/xmrig"
    copy_deps "$APPDIR/usr/lib/python${PYVER}/lib-dynload/_tkinter.cpython-${PYVER//./}-x86_64-linux-gnu.so"
    find "$APPDIR/usr/lib/python${PYVER}/lib-dynload" -name "*.so" -print0 | while IFS= read -r -d "" so; do
      copy_deps "$so"
    done
    if [[ -f /usr/lib/x86_64-linux-gnu/libpython${PYVER}.so.1.0 ]]; then
      cp -a /usr/lib/x86_64-linux-gnu/libpython${PYVER}.so* "$APPDIR/usr/lib/"
    fi

    install -m 0755 /src/packaging/AppRun "$APPDIR/AppRun"
    install -m 0644 /src/packaging/easy-monero-miner.desktop "$APPDIR/easy-monero-miner.desktop"
    python3 /src/packaging/make_icon.py "$APPDIR/easy-monero-miner.png"
    ln -sfn easy-monero-miner.png "$APPDIR/.DirIcon"
    find "$APPDIR" -exec touch -h -d "@${SOURCE_DATE_EPOCH}" {} +
  '

verify_binary "$OUT"
file "$OUT"
echo "wrote $OUT"

echo "creating $APPIMAGE_PATH"
rm -f "$APPIMAGE_PATH"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$APPIMAGETOOL" "$ROOT/dist/AppDir" "$APPIMAGE_PATH"
chmod +x "$APPIMAGE_PATH"
write_release_metadata
echo "wrote $APPIMAGE_PATH"
