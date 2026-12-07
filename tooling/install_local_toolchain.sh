#!/bin/bash
# install_local_toolchain.sh — Install build toolchain without root/sudo.
#
# Downloads .deb packages via apt-get download and extracts them with
# dpkg-deb -x to /home/oracle/local/. Creates the symlinks needed so that
# gcc/g++/cmake/make resolve to the locally installed versions.
#
# Usage: tooling/install_local_toolchain.sh [--no-boost]
#
# Required by: FIXME-ses-20261206-221008 (libzstd.a linker resolution),
# REQUIREMENTS.md "Local toolchain (installed without root)" section.
#
# Blocks: WP-C0 AX-0 (witness_node build), which blocks WP-C1/C2/C3.

set -u -o pipefail

PREFIX=/home/oracle/local
DEB_DIR=/tmp/opencode/debs
INSTALL_BOOST=${1:---no-boost}

mkdir -p "$DEB_DIR" "$PREFIX/usr" "$PREFIX/lib"

log() { echo "[install-toolchain] $*"; }

fail() { echo "[install-toolchain] ERROR: $*" >&2; exit 1; }

# Download a .deb package (no root needed). Returns 0 on success, 1 on failure.
download() {
  local pkg="$1"
  log "downloading $pkg ..."
  if apt-get download "$pkg" 2>/dev/null; then
    # apt-get download puts the .deb in CWD; move it into DEB_DIR.
    local deb
    deb=$(ls -1t "${pkg}_"*.deb 2>/dev/null | head -1)
    if [ -n "$deb" ]; then
      mv -f "$deb" "$DEB_DIR/"
    fi
    return 0
  else
    log "WARNING: apt-get download failed for $pkg — skipping (may be provided by another package)"
    return 1
  fi
}

# Extract a .deb into the prefix.
extract() {
  local deb="$1"
  log "extracting $(basename "$deb") ..."
  dpkg-deb -x "$deb" "$PREFIX" || fail "dpkg-deb -x failed for $deb"
}

# --- Core compiler and build tools ---
log "=== Core toolchain ==="
download gcc-14
download g++-14
download make
download cmake

for deb in "$DEB_DIR"/*.deb; do
  [ -f "$deb" ] && extract "$deb"
done

# --- Boost libraries (needed for bitshares-core) ---
if [ "$INSTALL_BOOST" != "--no-boost" ]; then
  log "=== Boost 1.83 ==="
  # Download all libboost dev packages we need.
  for pkg in \
    libboost-dev \
    libboost-thread-dev \
    libboost-iostreams-dev \
    libboost-date-time-dev \
    libboost-system-dev \
    libboost-filesystem-dev \
    libboost-program-options-dev \
    libboost-chrono-dev \
    libboost-test-dev \
    libboost-context-dev \
    libboost-regex-dev \
    libboost-coroutine-dev \
  ; do
    download "$pkg"
  done
  for deb in "$DEB_DIR"/libboost_*.deb; do
    [ -f "$deb" ] && extract "$deb"
  done
fi

# --- Supporting dev libraries ---
log "=== Supporting dev libraries ==="
for pkg in \
  libzstd-dev \
  libkrb5-dev \
  libcurl4-openssl-dev \
  libbz2-dev \
  liblzma-dev \
  zlib1g-dev \
  libncurses-dev \
  libcom_err-dev \
  libkeyutils-dev \
  libgssapi-krb5-2 \
  libcom_err2 \
  libkeyutils1 \
  libssl-dev \
; do
  download "$pkg"
done
for deb in "$DEB_DIR"/*.deb; do
  [ -f "$deb" ] && extract "$deb"
done

# --- Create symlinks so gcc/g++/cc/c++ resolve to gcc-14/g++-14 ---
log "=== Symlinks ==="
BIN="$PREFIX/usr/bin"
ln -sf x86_64-linux-gnu-gcc-14 "$BIN/gcc" 2>/dev/null || ln -sf gcc-14 "$BIN/gcc"
ln -sf x86_64-linux-gnu-g++-14 "$BIN/g++" 2>/dev/null || ln -sf g++-14 "$BIN/g++"
ln -sf x86_64-linux-gnu-g++-14 "$BIN/c++" 2>/dev/null || ln -sf g++-14 "$BIN/c++"
ln -sf x86_64-linux-gnu-gcc-14 "$BIN/cc" 2>/dev/null || ln -sf gcc-14 "$BIN/cc"
ln -sf x86_64-linux-gnu-gcc-ar-14 "$BIN/gcc-ar" 2>/dev/null || true
ln -sf x86_64-linux-gnu-gcc-ranlib-14 "$BIN/gcc-ranlib" 2>/dev/null || true

# Library symlinks (dev packages install .so symlinks, but ensure .so exists):
LIB="$PREFIX/usr/lib/x86_64-linux-gnu"
for lib in libzstd libssl libcrypto libkrb5 libgssapi_krb5 libcom_err libkeyutils; do
  if [ -e "$LIB/${lib}.so.1" ] && [ ! -e "$LIB/${lib}.so" ]; then
    ln -sf "${lib}.so.1" "$LIB/${lib}.so"
  fi
  if [ -e "$LIB/${lib}.so.3" ] && [ ! -e "$LIB/${lib}.so" ]; then
    ln -sf "${lib}.so.3" "$LIB/${lib}.so"
  fi
  if [ -e "$LIB/${lib}.so.2" ] && [ ! -e "$LIB/${lib}.so" ]; then
    ln -sf "${lib}.so.2" "$LIB/${lib}.so"
  fi
done

# Copy libcom_err.so.2 from system if not in local (per REQUIREMENTS.md):
if [ ! -e "$LIB/libcom_err.so.2" ]; then
  cp /usr/lib/x86_64-linux-gnu/libcom_err.so.2 "$LIB/" 2>/dev/null || true
fi

log "=== Toolchain verification ==="
export PATH="$BIN:$PATH"
gcc --version | head -1
g++ --version | head -1
cmake --version | head -1
make --version | head -1

log "=== Done. Next: configure bitshares-core with ==="
log "  export PATH=$BIN:\$PATH"
log "  export LD_LIBRARY_PATH=$PREFIX/usr/lib/x86_64-linux-gnu:\$LD_LIBRARY_PATH"
log "  cmake -S repos/bitshares-core -B repos/bitshares-core/_build \\"
log "    -DCMAKE_C_COMPILER=$BIN/gcc -DCMAKE_CXX_COMPILER=$BIN/g++ \\"
log "    -DCMAKE_C_FLAGS=\"--sysroot=$PREFIX -I$PREFIX/usr/include\" \\"
log "    -DCMAKE_CXX_FLAGS=\"--sysroot=$PREFIX -I$PREFIX/usr/include\" \\"
log "    -DCMAKE_EXE_LINKER_FLAGS=\"-L$LIB -L/usr/lib/x86_64-linux-gnu -L/lib/x86_64-linux-gnu -lssl -lcrypto -lzstd -lkrb5 -lgssapi_krb5 -lcom_err -lkeyutils\" \\"
log "    -DMANUAL_SUBMODULES=1 -DFC_PQ_IMPL=openssl \\"
log "    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBoost_NO_BOOST_CMAKE=ON ..."
