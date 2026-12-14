#!/usr/bin/env python3
"""
Generate ACVP KAT golden vector fixtures from the embedded constexpr strings.

Reads NIST ACVP vectors from pq_acvp_vectors.hpp and writes individual
interop-fixture/v1 JSON files to build/fixtures/core/. These fixtures enable
cross-repo (C++ / JS / Python) byte-identical verification of PQ primitives.

Source: NIST ACVP-Server, gen-val/json-files (already embedded in the header;
no network access required).

Usage:
  python3 tooling/generate_acvp_golden_vectors.py
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path("/workspace/repos/bitshares-core")
HEADER_PATH = REPO_ROOT / "libraries/fc/tests/crypto/pq_acvp_vectors.hpp"
FIXTURE_DIR = Path("/workspace/build/fixtures/core")

RETRIEVAL_DATE = "2026-12-09T00:00:00Z"

# Vector name -> (cpp_constexpr_name, expected_size_bytes, is_negative)
VECTOR_SPEC = {
    # ML-DSA-87 (FIPS 204)
    "mldsa87-keygen": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [("seed_hex", "ML_DSA_87_KEYGEN_SEED", 32)],
        "outputs": [
            ("public_key_hex", "ML_DSA_87_KEYGEN_PK", 2592),
            ("private_key_hex", "ML_DSA_87_KEYGEN_SK", 4896),
        ],
        "output_sizes": [
            ("public_key_size_bytes", 2592),
            ("private_key_size_bytes", 4896),
        ],
    },
    # ML-DSA-87 sign: inputs from keygen, signature computed by C++ test at runtime
    "mldsa87-sign": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [
            ("message_hex", None, None),  # fixed test message
            ("private_key_hex", "ML_DSA_87_KEYGEN_SK", 4896),
            ("seed_hex", "ML_DSA_87_KEYGEN_SEED", 32),
        ],
        "outputs": [
            ("signature_hex", None, 4627),  # computed by C++ test
        ],
        "output_sizes": [
            ("signature_size_bytes", 4627),
        ],
        "runtime_computed": True,
    },
    # ML-DSA-87 verify (negative): sigVer test, testPassed=false
    "mldsa87-verify": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [
            ("message_hex", "ML_DSA_87_SIGVER_MSG", None),
            ("signature_hex", "ML_DSA_87_SIGVER_SIG", None),
            ("public_key_hex", "ML_DSA_87_SIGVER_PK", 2592),
        ],
        "outputs": [
            ("valid", None, None),  # false for negative test
        ],
        "negative": True,
    },
    # ML-KEM-1024 keygen
    "mlkem1024-keygen": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [("seed_hex", "ML_KEM_1024_KEYGEN_SEED", 64)],
        "outputs": [
            ("encapsulation_key_hex", "ML_KEM_1024_KEYGEN_EK", 1568),
            ("decapsulation_key_hex", "ML_KEM_1024_KEYGEN_DK", 3168),
        ],
        "output_sizes": [
            ("encapsulation_key_size_bytes", 1568),
            ("decapsulation_key_size_bytes", 3168),
        ],
    },
    # ML-KEM-1024 encaps: ciphertext is randomized, computed by C++ test
    "mlkem1024-encaps": {
        "bsip": "BSIP-139",
        "section": "5.2",
        "inputs": [
            ("encapsulation_key_hex", "ML_KEM_1024_KEYGEN_EK", 1568),
            ("coins_hex", None, None),  # randomized, not published by ACVP
        ],
        "outputs": [
            ("ciphertext_hex", None, 1568),  # computed by C++ test
            ("shared_secret_hex", None, 32),  # computed by C++ test
        ],
        "output_sizes": [
            ("ciphertext_size_bytes", 1568),
            ("shared_secret_size_bytes", 32),
        ],
        "runtime_computed": True,
    },
    # ML-KEM-1024 decaps: from ACVP encapDecap sample test
    "mlkem1024-decaps": {
        "bsip": "BSIP-139",
        "section": "5.2",
        "inputs": [
            ("decapsulation_key_hex", "ML_KEM_1024_DECAPS_DK", 3168),
            ("ciphertext_hex", "ML_KEM_1024_DECAPS_CT", 1568),
        ],
        "outputs": [
            ("shared_secret_hex", "ML_KEM_1024_DECAPS_SS", 32),
        ],
        "output_sizes": [
            ("shared_secret_size_bytes", 32),
            ("decapsulation_failed", False),
        ],
    },
    # SLH-DSA-128s keygen (sample)
    "slhdsa128s-keygen": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [],
        "outputs": [
            ("public_key_hex", "SLH_DSA_128S_KEYGEN_PK", 32),
            ("private_key_hex", "SLH_DSA_128S_KEYGEN_SK", 64),
        ],
        "output_sizes": [
            ("public_key_size_bytes", 32),
            ("private_key_size_bytes", 64),
        ],
        "is_sample": True,
    },
    # SLH-DSA-128s verify (negative sample)
    "slhdsa128s-verify": {
        "bsip": "BSIP-138",
        "section": "3.3",
        "inputs": [
            ("message_hex", "SLH_DSA_128S_SIGVER_MSG", None),
            ("signature_hex", "SLH_DSA_128S_SIGVER_SIG", None),
            ("public_key_hex", "SLH_DSA_128S_SIGVER_PK", 32),
        ],
        "outputs": [
            ("valid", None, None),  # false for negative test
        ],
        "negative": True,
        "is_sample": True,
    },
}

# Fixed test message used by pq_acvp_kat_test.cpp sign test: "bts-pq-kat"
FIXED_MESSAGE_HEX = "6274732d70712d6b6174"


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


def hex_to_bytes(hex_str):
    """Convert hex string to bytes, validating even length."""
    if not hex_str or len(hex_str) % 2 != 0:
        raise ValueError(f"Invalid hex string (odd length or empty): {hex_str!r}")
    try:
        return bytes.fromhex(hex_str)
    except ValueError as exc:
        raise ValueError(f"Invalid hex: {exc}") from exc


def validate_vector(name, hex_str, expected_size):
    """Validate that a hex string decodes to the expected byte size."""
    data = hex_to_bytes(hex_str)
    if len(data) != expected_size:
        raise ValueError(
            f"{name}: expected {expected_size} bytes, got {len(data)} "
 f"(hex length {len(hex_str)})"
        )
    return data


def build_fixture(construction, spec, vectors):
    """Build a single fixture dict from spec and parsed vectors."""
    inputs = {}
    for field, cpp_name, size in spec["inputs"]:
        if cpp_name is None:
            if field == "message_hex":
                inputs[field] = FIXED_MESSAGE_HEX
            elif field == "coins_hex":
                inputs[field] = "RANDOMIZED_COMPUTED_BY_CPP_TEST"
            else:
                inputs[field] = "PLACEHOLDER"
        else:
            raw = vectors.get(cpp_name)
            if raw is None:
                raise ValueError(f"Missing vector {cpp_name} for {construction}.{field}")
            data = validate_vector(cpp_name, raw, size) if size else hex_to_bytes(raw)
            inputs[field] = raw

    outputs = {}
    for field, cpp_name, size in spec["outputs"]:
        if cpp_name is None:
            if field == "valid":
                outputs[field] = False
            elif field == "signature_hex":
                outputs[field] = "COMPUTED_BY_CPP_TEST_AT_RUNTIME"
            elif field == "ciphertext_hex":
                outputs[field] = "COMPUTED_BY_CPP_TEST_AT_RUNTIME"
            elif field == "shared_secret_hex":
                outputs[field] = "COMPUTED_BY_CPP_TEST_AT_RUNTIME"
            else:
                outputs[field] = "PLACEHOLDER"
        else:
            raw = vectors.get(cpp_name)
            if raw is None:
                raise ValueError(f"Missing vector {cpp_name} for {construction}.{field}")
            data = validate_vector(cpp_name, raw, size) if size else hex_to_bytes(raw)
            outputs[field] = raw

    # Add output sizes
    for field, size in spec.get("output_sizes", []):
        if isinstance(size, bool):
            outputs[field] = size
        else:
            outputs[field] = size

    # Build notes
    notes_parts = []
    if spec.get("negative"):
        notes_parts.append("Negative test vector: valid=false (ACVP testPassed=false)")
    if spec.get("is_sample"):
        notes_parts.append("Sample vector: isSample=true (NIST ACVP sample test)")
    if spec.get("runtime_computed"):
        notes_parts.append(
            "Some output values are computed by the C++ KAT test at runtime; "
            "the C++ test (pq_acvp_kat_test.cpp) is the source of truth."
        )
    if not notes_parts:
        notes_parts.append("Real NIST ACVP KAT golden vector from pq_acvp_vectors.hpp")

    provenance = []
    provenance_map = {
        "ML_DSA_87_KEYGEN_SEED": ("ML-DSA-keyGen-FIPS204", "51", False),
        "ML_DSA_87_KEYGEN_PK": ("ML-DSA-keyGen-FIPS204", "51", False),
        "ML_DSA_87_KEYGEN_SK": ("ML-DSA-keyGen-FIPS204", "51", False),
        "ML_DSA_87_SIGVER_PK": ("ML-DSA-sigVer-FIPS204", "72", False),
        "ML_DSA_87_SIGVER_MSG": ("ML-DSA-sigVer-FIPS204", "72", False),
        "ML_DSA_87_SIGVER_SIG": ("ML-DSA-sigVer-FIPS204", "72", False),
        "ML_KEM_1024_KEYGEN_SEED": ("ML-KEM-keyGen-FIPS203", "51", False),
        "ML_KEM_1024_KEYGEN_EK": ("ML-KEM-keyGen-FIPS203", "51", False),
        "ML_KEM_1024_KEYGEN_DK": ("ML-KEM-keyGen-FIPS203", "51", False),
        "ML_KEM_1024_DECAPS_DK": ("ML-KEM-encapDecap-FIPS203", "96", True),
        "ML_KEM_1024_DECAPS_CT": ("ML-KEM-encapDecap-FIPS203", "96", True),
        "ML_KEM_1024_DECAPS_SS": ("ML-KEM-encapDecap-FIPS203", "96", True),
        "SLH_DSA_128S_KEYGEN_PK": ("SLH-DSA-keyGen-FIPS205", "1", True),
        "SLH_DSA_128S_KEYGEN_SK": ("SLH-DSA-keyGen-FIPS205", "1", True),
        "SLH_DSA_128S_SIGVER_PK": ("SLH-DSA-sigVer-FIPS205", "266", True),
        "SLH_DSA_128S_SIGVER_MSG": ("SLH-DSA-sigVer-FIPS205", "266", True),
        "SLH_DSA_128S_SIGVER_SIG": ("SLH-DSA-sigVer-FIPS205", "266", True),
    }

    # Collect all cpp vector names referenced in this fixture's inputs/outputs
    referenced_cpp_names = set()
    for field, cpp_name, _size in spec["inputs"]:
        if cpp_name:
            referenced_cpp_names.add(cpp_name)
    for field, cpp_name, _size in spec["outputs"]:
        if cpp_name:
            referenced_cpp_names.add(cpp_name)

    for cpp_name in sorted(referenced_cpp_names):
        if cpp_name in provenance_map:
            dir_name, tc_id, is_sample = provenance_map[cpp_name]
            provenance.append(
                f"{dir_name}: vsId=42 tcId={tc_id} isSample={is_sample} "
                f"vector={cpp_name}"
            )

    return {
        "schema": "interop-fixture/v1",
        "bsip": spec["bsip"],
        "section": spec["section"],
        "construction": construction,
        "backend": "openssl-3.5",
        "created": RETRIEVAL_DATE,
        "inputs": inputs,
        "outputs": outputs,
        "notes": "; ".join(notes_parts),
        "provenance": provenance,
    }


def main():
    print("Parsing ACVP vectors from C++ header...")
    vectors = parse_vector_file()
    print(f"Found {len(vectors)} vector constants in {HEADER_PATH}")

    FIXTURE_DIR.mkdir(parents=True, exist_ok=True)

    written = []
    for construction, spec in VECTOR_SPEC.items():
        fixture = build_fixture(construction, spec, vectors)
        output_file = FIXTURE_DIR / f"{construction}.json"
        with open(output_file, "w", encoding="utf-8", newline="\n") as f:
            json.dump(fixture, f, indent=2)
            f.write("\n")
        print(f"Wrote {output_file}")
        written.append(str(output_file))

    # Also write a combined index for cross-repo consumers
    index = {
        "schema": "interop-fixture-index/v1",
        "created": RETRIEVAL_DATE,
        "source": "NIST ACVP-Server via pq_acvp_vectors.hpp",
        "fixtures": [
            {
                "file": f"{construction}.json",
                "construction": construction,
                "bsip": spec["bsip"],
                "section": spec["section"],
                "negative": spec.get("negative", False),
                "is_sample": spec.get("is_sample", False),
                "runtime_computed": spec.get("runtime_computed", False),
            }
            for construction, spec in VECTOR_SPEC.items()
        ],
    }
    index_file = FIXTURE_DIR / "acvp_fixture_index.json"
    with open(index_file, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=2)
        f.write("\n")
    print(f"Wrote {index_file}")

    print(f"\nGenerated {len(written)} fixture files + index.")
    print("Next: run tooling/verify_acvp_fixtures.py to confirm all match C++ header.")


if __name__ == "__main__":
    main()
