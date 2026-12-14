#!/usr/bin/env python3
"""
Verify that ACVP KAT golden vector fixtures match the C++ constexpr values
in pq_acvp_vectors.hpp.

Loads each JSON fixture from build/fixtures/core/ and compares hex values
against the corresponding fc_acvp:: constexpr in the C++ header.

Usage:
  python3 tooling/verify_acvp_fixtures.py
"""

import json
import re
import sys
from pathlib import Path

HEADER_PATH = Path("/workspace/repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp")
FIXTURE_DIR = Path("/workspace/build/fixtures/core")

# Mapping: fixture file -> list of (field, cpp_constexpr_name)
FIXTURE_VECTOR_MAP = {
    "mldsa87-keygen.json": [
        ("inputs.seed_hex", "ML_DSA_87_KEYGEN_SEED"),
        ("outputs.public_key_hex", "ML_DSA_87_KEYGEN_PK"),
        ("outputs.private_key_hex", "ML_DSA_87_KEYGEN_SK"),
    ],
    "mldsa87-sign.json": [
        ("inputs.message_hex", None),  # fixed message, not from header
        ("inputs.private_key_hex", "ML_DSA_87_KEYGEN_SK"),
        ("inputs.seed_hex", "ML_DSA_87_KEYGEN_SEED"),
    ],
    "mldsa87-verify.json": [
        ("inputs.message_hex", "ML_DSA_87_SIGVER_MSG"),
        ("inputs.signature_hex", "ML_DSA_87_SIGVER_SIG"),
        ("inputs.public_key_hex", "ML_DSA_87_SIGVER_PK"),
    ],
    "mlkem1024-keygen.json": [
        ("inputs.seed_hex", "ML_KEM_1024_KEYGEN_SEED"),
        ("outputs.encapsulation_key_hex", "ML_KEM_1024_KEYGEN_EK"),
        ("outputs.decapsulation_key_hex", "ML_KEM_1024_KEYGEN_DK"),
    ],
    "mlkem1024-encaps.json": [
        ("inputs.encapsulation_key_hex", "ML_KEM_1024_KEYGEN_EK"),
    ],
    "mlkem1024-decaps.json": [
        ("inputs.decapsulation_key_hex", "ML_KEM_1024_DECAPS_DK"),
        ("inputs.ciphertext_hex", "ML_KEM_1024_DECAPS_CT"),
        ("outputs.shared_secret_hex", "ML_KEM_1024_DECAPS_SS"),
    ],
    "slhdsa128s-keygen.json": [
        ("outputs.public_key_hex", "SLH_DSA_128S_KEYGEN_PK"),
        ("outputs.private_key_hex", "SLH_DSA_128S_KEYGEN_SK"),
    ],
    "slhdsa128s-verify.json": [
        ("inputs.message_hex", "SLH_DSA_128S_SIGVER_MSG"),
        ("inputs.signature_hex", "SLH_DSA_128S_SIGVER_SIG"),
        ("inputs.public_key_hex", "SLH_DSA_128S_SIGVER_PK"),
    ],
}


def parse_vector_file():
    """Parse pq_acvp_vectors.hpp to extract constexpr hex strings."""
    vectors = {}
    with open(HEADER_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = re.compile(
        r'inline constexpr char (\w+)\[\]\s*=(?:\s*"[^"]*")+;'
    )
    for match in pattern.finditer(content):
        name = match.group(1)
        full_match = match.group(0)
        quoted = re.findall(r'"([^"]*)"', full_match)
        vectors[name] = "".join(quoted)

    return vectors


def get_nested(obj, dotted_path):
    """Get a value from a nested dict using dotted path."""
    parts = dotted_path.split(".")
    current = obj
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def main():
    print(f"Parsing C++ header: {HEADER_PATH}")
    vectors = parse_vector_file()
    print(f"Found {len(vectors)} vector constants")

    errors = []
    checked = 0

    for fixture_file, field_map in sorted(FIXTURE_VECTOR_MAP.items()):
        fixture_path = FIXTURE_DIR / fixture_file
        if not fixture_path.exists():
            errors.append(f"MISSING: {fixture_path}")
            continue

        with open(fixture_path, "r", encoding="utf-8") as f:
            fixture = json.load(f)

        for field_path, cpp_name in field_map:
            if cpp_name is None:
                # Skip fields not sourced from the header (fixed messages, etc.)
                continue

            expected = vectors.get(cpp_name)
            if expected is None:
                errors.append(f"{fixture_file}:{field_path} -> missing C++ vector {cpp_name}")
                continue

            actual = get_nested(fixture, field_path)
            if actual is None:
                errors.append(f"{fixture_file}:{field_path} -> field not found in fixture")
                continue

            if actual != expected:
                errors.append(
                    f"{fixture_file}:{field_path} -> MISMATCH\n"
                    f"  C++ header ({cpp_name}): {expected[:64]}... ({len(expected)//2} bytes)\n"
                    f"  JSON fixture:          {actual[:64]}... ({len(actual)//2} bytes)"
                )
            else:
                checked += 1

    print(f"\nChecked {checked} vector fields against C++ header.")
    if errors:
        print(f"\n{len(errors)} ERROR(S):")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)
    else:
        print("All fixture vectors match C++ header values. OK.")


if __name__ == "__main__":
    main()
