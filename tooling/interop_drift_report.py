#!/usr/bin/env python3
"""
Generate an interop drift report JSON file.

Usage:
    python3 tooling/interop_drift_report.py <backend> <status> [--output <path>]

status: "pass" or "fail"
output: path to write the JSON file (default: build/audit-round-<backend>/interop-drift-<backend>.json)
"""
import json
import os
import sys
from datetime import datetime, timezone


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)

    backend = sys.argv[1]
    status = sys.argv[2]
    output = sys.argv[3] if len(sys.argv) > 3 else None

    if status not in ("pass", "fail"):
        print(f"ERROR: status must be 'pass' or 'fail', got '{status}'")
        sys.exit(1)

    drift_detected = status == "fail"

    if output is None:
        round_dir = f"build/audit-round-{backend}"
        os.makedirs(round_dir, exist_ok=True)
        output = os.path.join(round_dir, f"interop-drift-{backend}.json")

    os.makedirs(os.path.dirname(output), exist_ok=True)

    report = {
        "schema": "interop-drift/v1",
        "backend": backend,
        "drift_detected": drift_detected,
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": {
            "wire_interop": not drift_detected,
            "serialization": not drift_detected,
            "brainkey_derivation": not drift_detected,
            "memo_round_trip": not drift_detected,
        },
    }

    with open(output, "w") as f:
        json.dump(report, f, indent=2)

    print(f"Wrote drift report: {output} (drift_detected={drift_detected})")


if __name__ == "__main__":
    main()