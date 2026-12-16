#!/usr/bin/env bash
# BTS-PQ-1 Core test runner.
# Runs specific test suites from chain_test with low-priority binary execution.
#
# Usage: tooling/test_core.sh [test_suite1 [test_suite2 ...]]
# Defaults: pq_memo_tests p2p_node_tests operation_unit_tests governance_invariant_tests
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CORE="$ROOT/repos/bitshares-core"
BUILD="$CORE/_build"
TEST_BIN="$BUILD/tests/chain_test"

SUITES=("${@:-pq_memo_tests p2p_node_tests operation_unit_tests governance_invariant_tests}")

if [[ ! -x "$TEST_BIN" ]]; then
    echo "ERROR: $TEST_BIN not found. Run tooling/build_core.sh chain_test first."
    exit 1
fi

echo "=== BTS-PQ-1 Core Test Runner ==="
echo "Test binary: $TEST_BIN"
echo "Suites: ${SUITES[*]}"

export GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000

for suite in "${SUITES[@]}"; do
    echo "--- Running $suite ---"
    "$TEST_BIN" --run_test="$suite"
done

echo ""
echo "=== Core tests complete ==="