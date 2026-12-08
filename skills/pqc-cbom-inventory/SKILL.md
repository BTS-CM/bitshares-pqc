---
name: pqc-cbom-inventory
description: >
  Use when auditing CycloneDX CBOM inventory (WP-X1, Plan Task 4.5):
  per-repo CBOM with algorithm pins, backend versions, KAT status,
  and key/signature sizes. Triggers: reviewing tooling/generate_cbom.py
  and the CBOM outputs.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC CBOM Inventory Audit (BTS-PQ-1-A3 Aligned)

## Overview

The Cryptographic Bill of Materials (CBOM) is the cryptographic
counterpart to the SBOM. It records every algorithm, backend, key size,
signature size, and KAT status used in the repo. One per repo:
bitshares-core, bitshares-fc, bitshares-js, python-bitshares.

This skill aligns with **Spec Section 8.1** and **Plan Task 4.5**.
It covers acceptance gate **AX-R20**.

## When to Use

- Verifying tooling/generate_cbom.py produces valid CycloneDX CBOM
- Checking algorithm pins, backend versions, KAT status per repo
- Validating key/signature sizes match Appendix F
- Ensuring CBOM is committed to each repo

Do NOT use for: release signing (pqc-release-supply-chain), SBOM.

## Rules (no exceptions)

1. **One CBOM per repo.** Four CBOMs: bitshares-core, bitshares-fc,
   bitshares-js, python-bitshares. Each committed to its repo.

2. **Algorithm inventory complete.** Every cryptographic construction
   used in the repo is listed: ML-DSA-87, ML-KEM-1024, SLH-DSA-128s,
   SLH-DSA-256s, AES-256-GCM, Argon2id, HKDF-SHA-384, SHA-384,
   SHA-256, SHA3-256, ECDH (secp256k1, legacy only).

3. **Backend versions exact.** OpenSSL version (e.g., 3.5.0), AWS-LC
   version (e.g., 2024-XX-XX), liboqs version (e.g., 0.11.0), Node.js
   version (e.g., 20.18.0), Python version (e.g., 3.11.9), pyca/cryptography
   version (e.g., 42.0.0).

4. **KAT status per backend.** For each algorithm x backend pair:
   PASS (all ACVP vectors pass), FAIL (vector mismatch), SKIP (backend
   lacks implementation). No "UNTESTED".

5. **Key and signature sizes.** Exact sizes from Appendix F:
   ML-DSA-87 pk 2592 B, sig 4627 B; ML-KEM-1024 ek 1568 B, dk 3168 B,
   ct 1568 B, ss 32 B; SLH-DSA-128s pk 32 B, sig 7856 B; SLH-DSA-256s
   pk 64 B, sig 29792 B; Hybrid sig 4692 B; Legacy pk 33 B, sig 65 B.

6. **CBOM format.** CycloneDX 1.6 with custom properties for
   crypto-specific fields. Evidence: tooling/generate_cbom.py output.

## Checklist (every item, in order)

### Per-Repo CBOM

1. **bitshares-core CBOM.** Includes all consensus crypto: ML-DSA-87,
   ML-KEM-1024, SLH-DSA, hybrid, AES-256-GCM, Argon2id, HKDF-SHA-384,
   ECDH (legacy). Backend: OpenSSL 3.5+, AWS-LC. Evidence:
   bitshares-core/CBOM.json.
   **Plan Task 4.5**

2. **bitshares-fc CBOM.** Includes fc/crypto primitives: all above plus
   value types. Backend: OpenSSL 3.5+, AWS-LC, liboqs. Evidence:
   bitshares-fc/CBOM.json.
   **Plan Task 4.5**

3. **bitshares-js CBOM.** Includes @noble/secp256k1 (legacy), @noble/hashes
   (SHA-384), custom PQ implementations or WASM bindings. Backend: JS
   native, WASM. Evidence: bitshares-js/CBOM.json.
   **Plan Task 4.5**

4. **python-bitshares CBOM.** Includes pyca/cryptography (AES-GCM, HKDF,
   Argon2id), optional liboqs-python (ML-DSA, ML-KEM, SLH-DSA). Backend:
   OpenSSL via cryptography, liboqs. Evidence: python-bitshares/CBOM.json.
   **Plan Task 4.5**

### Content Validation

5. **Algorithm inventory complete.** grep for each algorithm name in
   CBOM returns entry. No algorithm used in repo missing from CBOM.
   **Plan Task 4.5**

6. **Backend versions exact.** Version strings match `openssl version`,
   `node --version`, `python3 --version`, `pip show cryptography`.
   **Plan Task 4.5**

7. **KAT status per backend.** Table: algorithm x backend → PASS/FAIL/SKIP.
   ML-DSA-87 on OpenSSL: PASS. ML-KEM-1024 on OpenSSL: SKIP (3.5 lacks).
   SLH-DSA on liboqs: PASS. Evidence: CBOM kataStatus field.
   **Plan Task 4.5**

8. **Key/signature sizes match Appendix F.** CBOM keySize and
   signatureSize fields match Spec Appendix F exactly. No drift.
   **Plan Task 4.5**

9. **CBOM committed.** Each repo has CBOM.json in root (or docs/).
   git log shows commit adding it. Evidence: git log --oneline CBOM.json.
   **Plan Task 4.5**

## Output

```json
{"skill":"pqc-cbom-inventory","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"CBOM-01","severity":"Critical|Important|Minor|Note","check":"core-cbom|fc-cbom|js-cbom|py-cbom|algo-inventory|backend-versions|kat-status|key-sizes|committed","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["repos not audited"]}
```

Severity: `Critical` = CBOM missing for any repo, algorithm used but not
in CBOM, KAT status UNTESTED, key/size mismatch with Appendix F.
`Important` = backend version fuzzy, CBOM not committed. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- CBOM missing for bitshares-core, bitshares-fc, bitshares-js, or python-bitshares.
- Algorithm used in code but not listed in CBOM.
- KAT status "UNTESTED" or missing for any algorithm x backend.
- Key size in CBOM differs from Appendix F (e.g., ML-DSA-87 pk != 2592).
- Backend version not exact (e.g., "OpenSSL 3.5" instead of "3.5.0").
- CBOM not committed to repo.