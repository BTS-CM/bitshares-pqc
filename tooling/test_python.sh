#!/usr/bin/env bash
# BTS-PQ-1 Python SDK test runner.
# Runs Python PQ test suite with specific patterns.
#
# Usage: tooling/test_python.sh [test_pattern]
# Default pattern: pq (runs all test_pq*.py)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT/repos/python-bitshares"
TEST_PATTERN="${1:-pq}"

echo "=== BTS-PQ-1 Python SDK Test Runner ==="
echo "Test pattern: $TEST_PATTERN"

cd "$PY"

# Install dependencies if needed
if [[ ! -d .venv ]]; then
    echo "--- Creating virtual environment ---"
    python3 -m venv .venv
    .venv/bin/pip install -e . pytest tox tox-gh-actions
fi

# Run tests
echo "--- Running pytest ---"
PYTHONPATH=. .venv/bin/python -m pytest tests/test_${TEST_PATTERN}.py -v --tb=short 2>/dev/null || \
    .venv/bin/python -m pytest tests/ -k "${TEST_PATTERN}" -v --tb=short

echo ""
echo "=== Python tests complete ==="