#!/usr/bin/env python3
"""Pad PQ key and signature hex fields in the wire fixture corpus.

BSIP-137 defines exact-size PQ encodings: tag plus a fixed number of bytes for
key and signature data. Hand-written fixtures often used short placeholder
hex, which the loose legacy codec accepted and the exact-size codec rejects.
This script normalizes every tagged node in cases.json to the canonical size,
repeating the last byte when padding so the value stays deterministic.

Usage:
    python3 tooling/normalize_wire_fixture_pq_sizes.py
    python3 tooling/normalize_wire_fixture_pq_sizes.py --check
"""

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = os.path.join(
    ROOT, "repos/bitshares-core/tests/fixtures/wire/cases.json"
)

KEY_SIZES = {0: 2592, 1: 1952, 3: 32}  # tag 2 is variable (parameter-set byte)
SIG_SIZES = {0: 4627, 1: 3309, 3: 4692}
KEY_REF_SIZE = 32


def resize_hex(value, size):
    """Repeat the final byte until the value reaches `size` bytes."""
    if len(value) % 2:
        raise ValueError(f"odd-length hex: {value!r}")
    if len(value) >= size * 2:
        return value[: size * 2]
    unit = value[-2:] if value else "42"
    return value + unit * ((size * 2 - len(value)) // 2)


def normalize_node(node):
    """Pad tagged key/signature nodes in place. Returns True if changed."""
    changed = False
    if isinstance(node, dict):
        tag = node.get("tag")
        if isinstance(tag, int):
            for field, sizes in (("data", KEY_SIZES), ("sig", SIG_SIZES)):
                if field in node and isinstance(node[field], str):
                    size = sizes.get(tag)
                    if size is not None:
                        padded = resize_hex(node[field], size)
                        if padded != node[field]:
                            node[field] = padded
                            changed = True
            if "key_ref" in node and isinstance(node["key_ref"], str):
                padded = resize_hex(node["key_ref"], KEY_REF_SIZE)
                if padded != node["key_ref"]:
                    node["key_ref"] = padded
                    changed = True
        for value in node.values():
            if normalize_node(value):
                changed = True
    elif isinstance(node, list):
        for value in node:
            if normalize_node(value):
                changed = True
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any fixture needs padding",
    )
    args = parser.parse_args()

    with open(CASES, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    changed = normalize_node(data)
    if args.check:
        if changed:
            print("wire fixtures have non-canonical PQ field sizes")
            return 1
        print("wire fixtures use canonical PQ field sizes")
        return 0

    if not changed:
        print("wire fixtures already canonical")
        return 0

    with open(CASES, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    print(f"normalized {os.path.relpath(CASES, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())