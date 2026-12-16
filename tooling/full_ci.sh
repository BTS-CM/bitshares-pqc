#!/usr/bin/env bash
# BTS-PQ-1 Full CI (pre-merge only).
# Runs the complete verification pipeline: core build, core tests, JS tests,
# Python tests, PQ KATs, and interop wire check.
#
# Usage: tooling/full_ci.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "=============================================="
echo "  BTS-PQ-1 Full CI Pipeline (pre-merge)"
echo "=============================================="

#-----------------------------------------------------------------------------
# 1. Core build + tests
#-----------------------------------------------------------------------------
echo ""
echo "--- Step 1: Core build + tests ---"
"$ROOT/tooling/build_core.sh" chain_test witness_node all_tests
"$ROOT/tooling/test_core.sh" pq_memo_tests p2p_node_tests operation_unit_tests governance_invariant_tests

#-----------------------------------------------------------------------------
# 2. PQ KATs
#-----------------------------------------------------------------------------
echo ""
echo "--- Step 2: PQ KATs ---"
"$ROOT/tooling/run_pq_kat.sh"

#-----------------------------------------------------------------------------
# 3. JS SDK build + tests
#-----------------------------------------------------------------------------
echo ""
echo "--- Step 3: JS SDK tests ---"
"$ROOT/tooling/build_js.sh"

#-----------------------------------------------------------------------------
# 4. Python SDK tests
#-----------------------------------------------------------------------------
echo ""
echo "--- Step 4: Python SDK tests ---"
"$ROOT/tooling/test_python.sh"

#-----------------------------------------------------------------------------
# 5. Interop wire check
#-----------------------------------------------------------------------------
echo ""
echo "--- Step 5: Interop wire check ---"
"$ROOT/tooling/build_pq_wire_interop.sh"

echo ""
echo "=============================================="
echo "  Full CI pipeline PASSED"
echo "=============================================="