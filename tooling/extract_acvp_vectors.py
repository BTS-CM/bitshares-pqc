#!/usr/bin/env python3
"""Extract selected NIST ACVP PQ vectors into a C++ header.

Source: usnistgov/ACVP-Server, gen-val/json-files. Each file's vsId and
isSample flag are recorded in the generated header.
The generated header is committed so tests do not need network access.

Usage:
  python3 tooling/extract_acvp_vectors.py \
      --acvp-dir /tmp/pq_acvp \
      --output repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_vectors.hpp
"""

import argparse
import hashlib
import json
import os
import sys

RETRIEVAL_DATE = "2026-12-09"

# (directory, parameter set, function or None, tcId, expected testPassed)
SELECTIONS = [
    ("ML-DSA-keyGen-FIPS204", "ML-DSA-87", None, 51, None),
    ("ML-DSA-sigVer-FIPS204", "ML-DSA-87", None, 72, False),
    ("ML-KEM-keyGen-FIPS203", "ML-KEM-1024", None, 51, None),
    ("ML-KEM-encapDecap-FIPS203", "ML-KEM-1024", "decapsulation", 96, None),
    ("SLH-DSA-keyGen-FIPS205", "SLH-DSA-SHA2-128s", None, 1, None),
    ("SLH-DSA-sigVer-FIPS205", "SLH-DSA-SHA2-128s", None, 266, False),
]

# header name -> (source directory, prompt field, expected field)
OUTPUTS = [
    ("ML_DSA_87_KEYGEN_SEED", "ML-DSA-keyGen-FIPS204", "seed", None),
    ("ML_DSA_87_KEYGEN_PK", "ML-DSA-keyGen-FIPS204", None, "pk"),
    ("ML_DSA_87_KEYGEN_SK", "ML-DSA-keyGen-FIPS204", None, "sk"),
    ("ML_DSA_87_SIGVER_PK", "ML-DSA-sigVer-FIPS204", "pk", None),
    ("ML_DSA_87_SIGVER_MSG", "ML-DSA-sigVer-FIPS204", "message", None),
    ("ML_DSA_87_SIGVER_SIG", "ML-DSA-sigVer-FIPS204", "signature", None),
    ("ML_KEM_1024_KEYGEN_SEED", "ML-KEM-keyGen-FIPS203", "seed", None),
    ("ML_KEM_1024_KEYGEN_EK", "ML-KEM-keyGen-FIPS203", None, "ek"),
    ("ML_KEM_1024_KEYGEN_DK", "ML-KEM-keyGen-FIPS203", None, "dk"),
    ("ML_KEM_1024_DECAPS_DK", "ML-KEM-encapDecap-FIPS203", "dk", None),
    ("ML_KEM_1024_DECAPS_CT", "ML-KEM-encapDecap-FIPS203", "c", None),
    ("ML_KEM_1024_DECAPS_SS", "ML-KEM-encapDecap-FIPS203", None, "k"),
    ("SLH_DSA_128S_KEYGEN_PK", "SLH-DSA-keyGen-FIPS205", None, "pk"),
    ("SLH_DSA_128S_KEYGEN_SK", "SLH-DSA-keyGen-FIPS205", None, "sk"),
    ("SLH_DSA_128S_SIGVER_PK", "SLH-DSA-sigVer-FIPS205", "pk", None),
    ("SLH_DSA_128S_SIGVER_MSG", "SLH-DSA-sigVer-FIPS205", "message", None),
    ("SLH_DSA_128S_SIGVER_SIG", "SLH-DSA-sigVer-FIPS205", "signature", None),
]

EXPECTED_SIZES = {
    "ML_DSA_87_KEYGEN_SEED": 32,
    "ML_DSA_87_KEYGEN_PK": 2592,
    "ML_DSA_87_KEYGEN_SK": 4896,
    "ML_DSA_87_SIGVER_PK": 2592,
    "ML_KEM_1024_KEYGEN_SEED": 64,
    "ML_KEM_1024_KEYGEN_EK": 1568,
    "ML_KEM_1024_KEYGEN_DK": 3168,
    "ML_KEM_1024_DECAPS_DK": 3168,
    "ML_KEM_1024_DECAPS_CT": 1568,
    "ML_KEM_1024_DECAPS_SS": 32,
    "SLH_DSA_128S_KEYGEN_PK": 32,
    "SLH_DSA_128S_KEYGEN_SK": 64,
    "SLH_DSA_128S_SIGVER_PK": 32,
}


def load(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def sha384(path):
    digest = hashlib.sha384()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hex_bytes(value, label):
    if not isinstance(value, str) or len(value) % 2 != 0:
        raise SystemExit(f"{label}: missing or odd-length hex string")
    try:
        return bytes.fromhex(value)
    except ValueError as exc:
        raise SystemExit(f"{label}: invalid hex: {exc}") from exc


def select(acvp_dir, directory, parameter_set, function, tc_id, expected_passed):
    prompt_path = os.path.join(acvp_dir, directory, "prompt.json")
    expected_path = os.path.join(acvp_dir, directory, "expectedResults.json")
    prompt = load(prompt_path)
    expected = load(expected_path)

    if prompt.get("vsId") is None:
        raise SystemExit(f"{directory}: missing vsId")

    group = None
    for candidate in prompt["testGroups"]:
        if candidate.get("parameterSet") != parameter_set:
            continue
        if function is not None and candidate.get("function") != function:
            continue
        group = candidate
        break
    if group is None:
        raise SystemExit(f"{directory}: no group for {parameter_set} {function or ''}")

    test = next((item for item in group["tests"] if item["tcId"] == tc_id), None)
    if test is None:
        raise SystemExit(f"{directory}: no tcId {tc_id}")

    expected_group = next(
        (item for item in expected["testGroups"] if item["tgId"] == group["tgId"]), None
    )
    if expected_group is None:
        raise SystemExit(f"{directory}: no expected group for tgId {group['tgId']}")
    expected_test = next(
        (item for item in expected_group["tests"] if item["tcId"] == tc_id), None
    )
    if expected_test is None:
        raise SystemExit(f"{directory}: no expected result for tcId {tc_id}")

    if expected_passed is not None and expected_test.get("testPassed") is not expected_passed:
        raise SystemExit(
            f"{directory} tcId {tc_id}: expected testPassed={expected_passed}, "
            f"got {expected_test.get('testPassed')}"
        )

    return test, expected_test


def cpp_literal(name, data):
    text = data.hex().upper()
    chunks = [text[i:i + 100] for i in range(0, len(text), 100)]
    lines = [f'inline constexpr char {name}[] =']
    for index, chunk in enumerate(chunks):
        suffix = ";" if index == len(chunks) - 1 else ""
        lines.append(f'   "{chunk}"{suffix}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--acvp-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    selected = {}
    for directory, parameter_set, function, tc_id, expected_passed in SELECTIONS:
        selected[directory] = select(
            args.acvp_dir, directory, parameter_set, function, tc_id, expected_passed
        )

    values = {}
    for name, directory, prompt_field, expected_field in OUTPUTS:
        test, expected_test = selected[directory]
        if name == "ML_KEM_1024_KEYGEN_SEED":
            data = hex_bytes(test.get("d"), f"{directory}:d") + hex_bytes(
                test.get("z"), f"{directory}:z"
            )
        else:
            raw = test.get(prompt_field) if prompt_field else expected_test.get(expected_field)
            source = f"{directory}:{prompt_field or expected_field}"
            data = hex_bytes(raw, source)
        if name in EXPECTED_SIZES and len(data) != EXPECTED_SIZES[name]:
            raise SystemExit(
                f"{name}: expected {EXPECTED_SIZES[name]} bytes, got {len(data)}"
            )
        values[name] = data
        print(f"{name}: {len(data)} bytes")

    provenance = []
    for directory, _, _, _, _ in SELECTIONS:
        prompt_path = os.path.join(args.acvp_dir, directory, "prompt.json")
        prompt = load(prompt_path)
        provenance.append(
            f"//   {directory}: vsId={prompt.get('vsId')} "
            f"isSample={str(prompt.get('isSample')).lower()}"
        )
        for filename in ("prompt.json", "expectedResults.json"):
            path = os.path.join(args.acvp_dir, directory, filename)
            provenance.append(f"//     {filename} {sha384(path)}")

    output = [
        "#pragma once",
        "// Generated by tooling/extract_acvp_vectors.py. Do not edit by hand.",
        "// Source: NIST ACVP-Server, gen-val/json-files.",
        f"// Retrieved: {RETRIEVAL_DATE}.",
        "// Provenance:",
        *provenance,
        "",
        "namespace fc_acvp {",
        "",
    ]
    for name, _, _, _ in OUTPUTS:
        output.append(cpp_literal(name, values[name]))
        output.append("")
    output.append("} // namespace fc_acvp")
    output.append("")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(output))
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
