#!/bin/bash
# install_build_essential.sh — Install build toolchain for bitshares-core C++ build.
#
# Run with root/sudo:
#   sudo bash tooling/install_build_essential.sh
#
# Required for: WP-C1 fc PQ crypto module (AX-0 / AX-1 build).
# Blocks: libbfd-2.44-system.so may still be missing after this (Debian trixie
# ships libbfd.a static only in binutils-dev). If `as`/`ld` still fail, see
# FIXME-ses-20261206-221000 and tooling/make_libbfd_stub.py.
set -euo pipefail

apt-get update
apt-get install -y \
    build-essential \
    cmake \
    g++ \
    gcc \
    make \
    git \
    ccache \
    autoconf \
    automake \
    libtool \
    doxygen \
    ca-certificates \
    libssl-dev \
    libzstd-dev \
    libc6-dev \
    libcurl4-openssl-dev \
    libbz2-dev \
    liblzma-dev \
    zlib1g-dev \
    libncurses-dev \
    libkrb5-dev \
    libgssapi-krb5-2 \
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
    libboost-coroutine-dev

echo "=== Build toolchain installed ==="
gcc --version | head -1
g++ --version | head -1
cmake --version | head -1
make --version | head -1
