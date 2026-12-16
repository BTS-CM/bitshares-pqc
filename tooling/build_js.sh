#!/usr/bin/env bash
# BTS-PQ-1 JS SDK build + test helper.
# Regenerates operations.js from core's js_operation_serializer if needed,
# then runs the JS test suite (serializer, ecc, authority weight, etc).
#
# Usage: tooling/build_js.sh [test_pattern]
# Default test pattern: pq_variant|pq_wire_interop|pq_authority_weight|pq_canary
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORE="$ROOT/repos/bitshares-core"
JS="$ROOT/repos/bitshares-js"
TEST_PATTERN="${1:-pq_variant|pq_wire_interop|pq_authority_weight|pq_canary}"

echo "=== BTS-PQ-1 JS SDK Build + Test ==="

#-----------------------------------------------------------------------------
# Step 1: Build js_operation_serializer (needed for regeneration)
#-----------------------------------------------------------------------------
echo "--- Building js_operation_serializer ---"
nice -n 19 cmake --build "$CORE/_build" -j3 --target js_operation_serializer

#-----------------------------------------------------------------------------
# Step 2: Regenerate operations.js from core reflector
#-----------------------------------------------------------------------------
echo "--- Regenerating operations.js ---"
SERIALIZER_BIN="$CORE/_build/programs/js_operation_serializer/js_operation_serializer"
if [[ -x "$SERIALIZER_BIN" ]]; then
    "$SERIALIZER_BIN" > /tmp/operations_raw.js
    echo "Raw serializer output written to /tmp/operations_raw.js"
    echo "Decaffeinate step: copy /tmp/operations_raw.js to $JS/lib/serializer/src/operations.js manually, then commit."
else
    echo "WARNING: js_operation_serializer binary not found. Skipping regeneration."
fi

#-----------------------------------------------------------------------------
# Step 3: Run JS test suite
#-----------------------------------------------------------------------------
echo "--- Running JS tests (pattern: $TEST_PATTERN) ---"
cd "$JS"
npm run test:serializer -- --grep "$TEST_PATTERN"

echo ""
echo "=== JS build + test complete ==="