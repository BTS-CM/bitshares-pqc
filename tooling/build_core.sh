#!/usr/bin/env bash
# BTS-PQ-1 Core build helper.
# Builds specific targets in bitshares-core with low priority (-j3).
#
# Usage: tooling/build_core.sh [target1 [target2 ...]]
# Defaults: chain_test witness_node all_tests
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORE="$ROOT/repos/bitshares-core"
BUILD="$CORE/_build"

TARGETS=("${@:-chain_test witness_node all_tests}")

mkdir -p "$BUILD"

echo "=== BTS-PQ-1 Core Build ==="
echo "Targets: ${TARGETS[*]}"
echo "Build dir: $BUILD"

cmake -S "$CORE" -B "$BUILD" > /dev/null 2>&1 || true

for target in "${TARGETS[@]}"; do
    echo "--- Building $target ---"
    nice -n 19 cmake --build "$BUILD" -j3 --target "$target"
done

echo ""
echo "=== Core build complete ==="