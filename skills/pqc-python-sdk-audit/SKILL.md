---
name: pqc-python-sdk-audit
description: >
  Use when auditing the python-bitshares PQ path (WP-P0..P4, fork
  bitshares/pqc-py): pyca/cryptography backend (>= 46, ML-KEM/ML-DSA via
  AWS-LC-based releases) behind a backend interface; optional liboqs-python
  backend for testing; hybrid KEM + AES-GCM memo replacing graphenebase
  ECIES; Argon2id wallet KDF; ACVP vectors in tests; PQ brainkey
  derivation; variant serialization matching core fixtures; TransactionBuilder
  PQ paths and account_migrate_pq; wallet v2 with import; uptick CLI
  (migrate, pq-memo, registry commands); cross-interop with JS; custodian
  reference implementation + exchange conformance suite; 0.8-PQ ship gate.
  Triggers: reviewing bitshares/ and graphenelib crypto, memo, wallet, and
  CLI code.
version: 1.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Python SDK Audit

## Overview

python-bitshares is dormant (last release v0.7.1, May 2022) and re-exports
graphenebase with pyCryptodome AES-CBC. WP-P0 revives graphenelib with a
pyca/cryptography backend (ML-KEM/ML-DSA via its AWS-LC-based releases)
behind a backend interface; optional liboqs-python for testing only. The
Python path avoids the JS side-channel question by using pyca/cryptography's
AWS-LC/BoringSSL backend, which ships constant-time ML-KEM and ML-DSA with
no pure-Python fallback on any signing path. Variant serialization matches
core fixtures byte-for-byte; WP-P1 drives a full migration and PQ transfer
on testnet (AX-P1). WP-P4 cuts 0.8-PQ with PyPI trusted publishing +
attestations after the Python PQ path audit closes.

## When to Use

- Auditing WP-P0 graphenelib: pyca/cryptography backend interface,
  liboqs-python optional, hybrid KEM + AES-GCM memo replacing graphenebase
  ECIES, Argon2id KDF, ACVP vectors, PQ brainkey derivation
- Reviewing WP-P1 bitshares: variant serialization matching core fixtures,
  TransactionBuilder PQ paths, account_migrate_pq, wallet v2 + import,
  uptick CLI commands, docs
- Checking WP-P2 registry client + JS cross-interop + DEXBot/Beet stubs
- Auditing WP-P3 custodian reference impl + deposit/withdraw parsers +
  exchange conformance test-suite runner
- Verifying WP-P4 0.8-PQ ship gate: Python PQ path audit closed, interop
  matrix green

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), core
protocol variants (pqc-protocol-variant-audit), JS SDK (pqc-js-sdk-audit),
or wallet v2 crypto design (pqc-wallet-v2-audit covers shared spec).

## Rules (no exceptions)

1. **pyca/cryptography backend (>= 46).** ML-KEM/ML-DSA via AWS-LC-based
   releases; backend interface so liboqs-python is optional/testing-only;
   no pure-Python fallback on any signing path.
2. **Hybrid KEM + AES-GCM memo.** Replaces graphenebase ECIES (secp256k1
   ECDH to SHA-512 to AES-256-CBC with 4-byte SHA-256 checksum); malleable
   construction removed.
3. **Argon2id wallet KDF.** Memory-hard: at least 64 MiB, t=3, p=1, ~0.5 s
   on target hardware. Weak single/few-pass SHA KDF removed.
4. **ACVP vectors in tests.** ML-DSA-87, ML-KEM-1024, SLH-DSA KATs in the
   test suite.
5. **Variant serialization matches core fixtures.** Byte-identical with
   bitshares-core golden vectors (shared via x/interop-matrix).
6. **PQ brainkey derivation.** HKDF-SHA-384(brainkey, BTS-PQ-v1 ||
   account_index || role) per Section 3.3 / BSIP-138; identical to JS and
   core.
7. **uptick CLI.** migrate, pq-memo, registry commands; drives full
   migration and PQ transfer on testnet (AX-P1).
8. **PyPI trusted publishing + attestations.** 0.8-PQ release ships with
   attestations; named maintenance owner is a worker-proposal condition.
9. **Exchange conformance suite.** Custodian reference implementation with
   PQ custody keys, HSM signing guide, deposit/withdraw parsers for variant
   signatures and PQ memos; conformance suite passes against a reference
   exchange sandbox (AX-P3).

## Checklist (every item, in order)

### WP-P0 py/pq0-graphenelib (P0-Blocking, weeks 2-4)

1. **pyca/cryptography backend.** Backend interface defined; ML-KEM/ML-DSA
   via AWS-LC-based releases; no pure-Python fallback on signing paths.
2. **liboqs-python backend.** Optional, testing-only, behind a flag.
3. **Hybrid KEM + AES-GCM memo.** Replaces graphenebase ECIES; CBC+
   checksum removed from memo path.
4. **Argon2id KDF.** 64 MiB, t=3, p=1, ~0.5 s target.
5. **ACVP vectors in tests.** KATs for ML-DSA-87, ML-KEM-1024, SLH-DSA.
6. **PQ brainkey derivation.** HKDF-SHA-384 per BSIP-138.
7. **AX-P0.** KATs pass; memo interop with JS and core fixtures.

### WP-P1 py/pq1-bitshares (P0-Blocking, weeks 4-6)

8. **Variant serialization.** Matches core fixtures byte-for-byte.
9. **TransactionBuilder PQ paths.** account_migrate_pq operation
   construction; variant signatures.
10. **Wallet v2.** create/upgrade/import with Argon2id; v1 import path.
11. **uptick CLI.** migrate, pq-memo, registry commands.
12. **Docs.** Migration guide for Python users.
13. **AX-P1.** CLI drives a full migration and PQ transfer on testnet.

### WP-P2 py/pq2-registry (P0-Parallel, weeks 5-7)

14. **Registry client.** Read/write against WP-C8 API.
15. **Cross-interop tests with JS.** Shared vector corpus; JS/Python PQ1
    memo exchange passes both directions (AX-P2).
16. **DEXBot/Beet coordination stubs.** Adapters for ecosystem tooling.
17. **AX-P2.** JS/Python PQ1 memo exchange passes both directions.

### WP-P3 py/pq3-exchange-sdk (P1, weeks 7-10)

18. **Custodian reference implementation.** PQ custody keys; HSM signing
    guide.
19. **Deposit/withdraw parsers.** For variant signatures and PQ memos.
20. **Exchange conformance test-suite runner.** Passes against reference
    exchange sandbox.
21. **AX-P3.** Conformance suite passes.

### WP-P4 py/release/0.8-PQ (ship gate)

22. **All WP-P0..P3 merged.** Python PQ path audit closed; PyPI trusted
    publishing with attestations; migration guide.
23. **AX-P4.** Interop matrix green; audit findings resolved or accepted.

## Output

```json
{"skill":"pqc-python-sdk-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PY-01","severity":"Critical|Important|Minor|Note","check":"pyca-backend|hybrid-memo|argon2id|acvp-vectors|variant-serialization|brainkey-derivation|uptick-cli|pypi-attestations|exchange-conformance|js-interop","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["backends not tested"]}
```

Severity: `Critical` = pure-Python fallback on a signing path, graphenebase
ECIES still in memo path, variant serialization not byte-identical to core,
no PyPI trusted publishing/attestations, JS/Python PQ1 memo exchange fails.
`Important` = ACVP vectors missing from tests, Argon2id below floor,
custodian reference impl missing HSM guide, exchange conformance not run.
`Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- pyCryptodome AES-CBC still used for memo encryption.
- Pure-Python crypto used on any signing path.
- Serialization differs from core golden fixtures.
- No PyPI trusted publishing or attestations on 0.8-PQ.
- JS and Python cannot exchange a PQ1 memo both directions.