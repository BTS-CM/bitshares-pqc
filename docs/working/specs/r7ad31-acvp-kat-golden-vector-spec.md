# BTS-PQ-1 R7-AD-31: ACVP KAT Golden Vector Fixture Spec

**Status:** Draft  
**Related TODO:** R7-AD-31 (Critical)  
**Related FIXME:** R8-AD-09 (Critical — same finding, cross-reference)

## 1. Problem

All 6 fixture files in `build/fixtures/core/` contain `EXAMPLE_REPLACE_WITH_ACVP_KAT_VALUE` placeholders instead of real NIST ACVP KAT golden vectors. This means:

- Cross-repo interop (WP-X3) cannot verify byte-identical serialization because JS/Python have no real vectors to reproduce.
- The `pq_acvp_kat_test.cpp` tests use embedded `constexpr` vectors from `pq_acvp_vectors.hpp`, but the JSON fixtures that client libraries should consume are empty shells.
- Gate G1 cross-repo conformance cannot be demonstrated without real golden vectors.

## 2. Requirements

### 2.1 Functional

1. Replace all `EXAMPLE_REPLACE_WITH_ACVP_KAT_VALUE` placeholders in the 6 existing fixture files with real ACVP KAT vector values extracted from `pq_acvp_vectors.hpp`.
2. Create 2 additional fixture files for SLH-DSA-128s key generation and signature verification.
3. Each fixture must follow the existing `interop-fixture/v1` JSON schema.
4. Each fixture must record provenance: NIST ACVP server, vsId, tcId, isSample flag, retrieval date, SHA-384 of source files.
5. JS and Python client libraries must be able to load each fixture and reproduce byte-identical results.

### 2.2 Non-functional

1. No network access required — vectors are already embedded in the committed C++ header.
2. Fixtures are deterministic — same inputs always produce same outputs.
3. Negative test vectors (sigVer with `testPassed=false`) must be marked as expected-to-fail.
4. Sample vectors (isSample=true) must be marked accordingly.

## 3. Vector Inventory

| Algorithm | Operation | vsId | tcId | isSample | testPassed | Source file |
|-----------|-----------|------|------|----------|------------|-------------|
| ML-DSA-87 | keyGen | 42 | 51 | false | n/a | pq_acvp_vectors.hpp |
| ML-DSA-87 | sigVer | 42 | 72 | false | false | pq_acvp_vectors.hpp |
| ML-KEM-1024 | keyGen | 42 | 51 | false | n/a | pq_acvp_vectors.hpp |
| ML-KEM-1024 | decapsulation | 42 | 96 | true | n/a | pq_acvp_vectors.hpp |
| SLH-DSA-128s | keyGen | 53 | 1 | true | n/a | pq_acvp_vectors.hpp |
| SLH-DSA-128s | sigVer | 53 | 266 | true | false | pq_acvp_vectors.hpp |

## 4. Target Fixture Files

| File | Construction | Inputs | Outputs |
|------|-------------|--------|---------|
| `mldsa87-keygen.json` | mldsa87-keygen | seed_hex | public_key_hex, private_key_hex, sizes |
| `mldsa87-sign.json` | mldsa87-sign | message_hex, private_key_hex, seed_hex | signature_hex, size |
| `mldsa87-verify.json` | mldsa87-verify | message_hex, signature_hex, public_key_hex | valid (false for negative) |
| `mlkem1024-keygen.json` | mlkem1024-keygen | seed_hex | ek_hex, dk_hex, sizes |
| `mlkem1024-encaps.json` | mlkem1024-encaps | ek_hex, coins_hex | ct_hex, ss_hex, sizes |
| `mlkem1024-decaps.json` | mlkem1024-decaps | dk_hex, ct_hex | ss_hex, decapsulation_failed |
| `slhdsa128s-keygen.json` | slhdsa128s-keygen | (none, deterministic) | public_key_hex, private_key_hex, sizes |
| `slhdsa128s-verify.json` | slhdsa128s-verify | message_hex, signature_hex, public_key_hex | valid (false for negative) |

## 5. Acceptance Criteria

1. All 8 fixture files contain real hex values (no `EXAMPLE_REPLACE_WITH_ACVP_KAT_VALUE`).
2. `./build/libraries/fc/tests/all_tests --run_test=acvp_*` passes all 7 test cases.
3. `tooling/run_pq_kat.sh` exits 0.
4. A verification script confirms each JSON fixture matches the corresponding `fc_acvp::` constexpr in `pq_acvp_vectors.hpp`.
5. Fixture JSON is valid and parseable by JS `JSON.parse()` and Python `json.loads()`.
