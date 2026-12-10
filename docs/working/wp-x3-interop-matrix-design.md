# WP-X3 Interop Matrix Design

## Intent and why

The BTS-PQ-1 hard fork replaces secp256k1 with ML-DSA-87 signatures, ML-KEM-1024 key establishment, AES-256-GCM symmetric crypto, SHA-384 hashing, and an SP 800-56C hybrid combiner. Four implementations (core C++, bitshares-js, python-bitshares, plus the BouncyCastle reference) must produce identical derived keys from identical brainkeys and identical serialized bytes for every operation carrying keys or signatures.

The interop matrix is the quality cross-repo track that proves this identity. Any implementation drift blocks all ship gates. This document specifies the CI job, fixture format and naming, drift response protocol, and the two identity tests.

## Goals

1. A CI job that runs shared golden vectors across OpenSSL 3.5, AWS-LC, liboqs, @noble/post-quantum, pyca/cryptography, and BouncyCastle.
2. One canonical fixture set in build/fixtures/; no repo maintains its own divergent vectors.
3. Identical outputs across implementations for ML-DSA-87 signatures, ML-KEM-1024 ciphertexts, hybrid combiner outputs, derived brainkey keys, and serialized bytes.
4. Drift blocks ship gates: any interop failure blocks WP-J5, WP-P4, WP-C7, and all other ship gates until resolved.
5. Fixture naming matches BSIP-138 / BSIP-139 references so the spec and fixtures stay aligned.

## Non-goals

- Implementing any cryptographic primitive (WP-C1 owns that).
- Auditing a single repo's crypto (repo-specific skills own that).
- Release signing or supply chain (WP-C7 / pqc-release-supply-chain owns that).

## Backends and constructions

Six backends, every construction tested on every backend that implements it:

| Backend | Role | Constructions covered |
|---------|------|----------------------|
| OpenSSL 3.5 | Core C++ (fc) default backend | ML-DSA-87, ML-KEM-1024, SHA-384, HKDF-SHA-384, AES-256-GCM |
| AWS-LC | Core C++ (fc) FIPS-aligned backend | ML-DSA-87, ML-KEM-1024, SHA-384, HKDF-SHA-384, AES-256-GCM |
| liboqs | Core C++ (fc) agility/interop backend only | ML-DSA-87, ML-KEM-1024 |
| @noble/post-quantum | bitshares-js | ML-DSA-87, ML-KEM-1024 |
| pyca/cryptography | python-bitshares | HKDF-SHA-384, SHA-384, AES-256-GCM |
| BouncyCastle | Independent Java reference cross-check | All constructions |

Each construction is tested on every backend that implements it. ML-KEM-1024 encapsulation is randomized by design; interop compares shared-secret equality and decapsulation round-trips, not byte-identical ciphertexts.

## Fixture format

Every fixture is a single JSON file with this structure:

```json
{
  "schema": "interop-fixture/v1",
  "bsip": "BSIP-138",
  "section": "3.3",
  "construction": "brainkey-derivation",
  "backend": "reference",
  "created": "2026-12-07T00:00:00Z",
  "inputs": { ... },
  "outputs": { ... },
  "notes": "..."
}
```

- `schema`: fixed value `interop-fixture/v1`.
- `bsip`: the BSIP that normatively specifies this construction (BSIP-138 or BSIP-139).
- `section`: the BSIP section.
- `construction`: one of `mldsa87-keygen`, `mldsa87-sign`, `mldsa87-verify`, `mlkem1024-keygen`, `mlkem1024-encaps`, `mlkem1024-decaps`, `hybrid-combiner`, `pq-memo-S5`, `brainkey-derivation`, `serialization`.
- `backend`: the backend that produced or verifies this fixture (`openssl`, `aws-lc`, `liboqs`, `noble`, `pyca`, `bouncycastle`, `reference`).
- `inputs`: all inputs needed to reproduce the construction (seed, message, key, ciphertext, etc.), hex-encoded for binary data.
- `outputs`: the canonical outputs to compare against.
- `created`: ISO-8601 UTC timestamp.
- `notes`: human-readable description.

Binary data is hex-encoded lowercase with no `0x` prefix. Integer fields are decimal unless the spec says otherwise.

## Fixture naming convention

File names match BSIP-138 / BSIP-139 references:

`build/fixtures/<bsip>-<section>-<construction>-<variant>.json`

Examples:
- `build/fixtures/BSIP-138-3.3-brainkey-derivation-owner.json`
- `build/fixtures/BSIP-138-3.3-brainkey-derivation-active.json`
- `build/fixtures/BSIP-138-3.3-brainkey-derivation-memo.json`
- `build/fixtures/BSIP-139-5.2-memo-S5-hybrid.json`
- `build/fixtures/BSIP-139-5.2-memo-S5-pure.json`
- `build/fixtures/BSIP-139-5.3-memo-PQ1-interim.json`
- `build/fixtures/core/mldsa87-keygen.json`
- `build/fixtures/core/mldsa87-sign.json`
- `build/fixtures/core/mldsa87-verify.json`
- `build/fixtures/core/mlkem1024-keygen.json`
- `build/fixtures/core/mlkem1024-encaps.json`
- `build/fixtures/core/mlkem1024-decaps.json`
- `build/fixtures/core/hybrid-combiner.json`
- `build/fixtures/core/serialization-variant-key.json`
- `build/fixtures/core/serialization-variant-signature.json`

Variant is the algorithm-specific variant: `owner`, `active`, `memo` for brainkey roles; `hybrid`, `pure` for memo; `core` for core C++ fixtures that are shared across backends.

## Drift response protocol

When any interop run produces a mismatch:

1. CI marks the job `failed` and publishes a drift report to `build/audit-round-N/interop-drift-<runid>.json`.
2. The failing implementation is pinned: no ship gate (WP-J5, WP-P4, WP-C7, or any other) may proceed while the mismatch is open.
3. No workaround or "close enough" acceptance is permitted.
4. The owner repo fixes the implementation to match the canonical fixture. Fixtures are never changed to match an implementation unless BSIP-138/BSIP-139 themselves change.
5. If BSIP-138/BSIP-139 change, fixtures are regenerated and the interop job re-run before any dependent work.
6. The CI job must re-run green on all six backends before ship gates unblock.

## CI job configuration

The workflow lives at `.github/workflows/interop-matrix.yml`. It runs on push and pull request, and on a nightly schedule. It builds a matrix over six backend jobs. Each job:
- checks out the repo,
- installs the backend's toolchain,
- runs the interop harness against `build/fixtures/`,
- compares every output byte-for-byte (or shared-secret round-trip for randomized KEM),
- publishes a per-run result matrix,
- fails the job on any mismatch.

A final aggregate step combines all backend results; if any backend reports drift, the workflow fails and blocks merge via required status check.

## Brainkey derivation identity test

Specification (BSIP-138, Section 3.3):

```
role_info = 'BTS-PQ-v1' || varuint(account_index) || role
# role: 'owner' | 'active' | 'memo'
mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=32)
mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed)
mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=64)
(ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed)
```

The identity test runs all four implementations (core C++, bitshares-js, python-bitshares, BouncyCastle reference) against identical inputs:
- same 16-word brainkey,
- same chain_id,
- same account_index,
- same role (owner, active, memo).

It asserts byte-identical ML-DSA-87 public keys, ML-KEM-1024 encapsulation keys, and derived seeds across all four implementations for all three roles.

Fixtures: `BSIP-138-3.3-brainkey-derivation-{owner,active,memo}.json`.

## Serialization identity test

The serialization identity test runs core C++ (fc), bitshares-js, and python-bitshares against every operation type that carries keys or signatures:
- account authority with mixed legacy/PQ variants,
- account_migrate_pq operation,
- signed_transaction with hybrid signatures,
- PQ memo variant (S-5),
- transfer operation with memo.

Core C++ emits canonical serialized bytes via fc reflection (the same reflector that generates bitshares-js `operations.js`). The test asserts byte-identical output across all three implementations.

Fixtures: `core/serialization-variant-key.json`, `core/serialization-variant-signature.json`, plus per-operation fixtures generated by `js_operation_serializer` and decaffeinated into `bitshares-js/lib/serializer/src/operations.js`.

## Parts left to the builder

- Write the interop harness code (one script per backend language).
- Write the fixture generator for core C++ fixtures.
- Wire `.github/workflows/interop-matrix.yml` into the repo's required status checks.
- Populate `build/fixtures/` with full golden vectors once WP-C1 primitives exist.
- Record auditor_model in any machine-readable audit output (AGENTS.md §11).
