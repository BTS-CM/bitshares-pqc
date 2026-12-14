#!/usr/bin/env python3
"""Fail when bitshares-js operations.js drifts from the core reflector.

CI and pre-merge checks run this after building js_operation_serializer:

    nice -n 19 cmake --build repos/bitshares-core/build \
        --target js_operation_serializer -j3
    python3 tooling/check_js_operations_sync.py

Exit 0 means the checked-in file matches a fresh generation. Exit 1 prints a
unified diff of what a regeneration would change.
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GENERATOR = os.path.join(ROOT, "tooling", "gen_js_operations.py")


def main() -> int:
    result = subprocess.run(
        [sys.executable, GENERATOR, "--check"],
        capture_output=True,
        text=True,
    )
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode != 0:
        print("\noperations.js is stale. Regenerate with:")
        print("  python3 tooling/gen_js_operations.py")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())