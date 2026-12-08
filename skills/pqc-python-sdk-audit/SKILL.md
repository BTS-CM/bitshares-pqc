---
name: pqc-python-sdk-audit
description: >
  Use when auditing python-bitshares PQ path (WP-P0..P4, Plan Task 4.2): PQ
  signing, PQ memos, wallet v2 (Argon2id + AES-256-GCM), brainkey PQ
  derivation, fee schedule/governance fidelity, and uptick CLI.
  Triggers: reviewing bitsharesbase/operations.py, bitsharesbase/signedtransactions.py,
  bitshares/transactionbuilder.py, and the PQ modules.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Python SDK Audit (BTS-PQ-1-A3 Aligned)

## Overview

python-bitshares 0.8-PQ must be byte-identical to core on all wire formats.
This includes: variant key/signature serialization, TransactionBuilder PQ
paths, fee schedule serialization, governance proposal encoding, envelope
handling, authority satisfaction above 65535 with account and address
authorities, and committee parameter change end-to-end.

This skill aligns with **Spec Sections 4.14, 11** and **Plan Tasks 1.7, 4.2**.
It covers acceptance gates **AX-R3, AX-RP**.

## When to Use

- Verifying bitsharesbase PQ key/signature types mirror core codecs
- Checking TransactionBuilder PQ paths
- Auditing fee schedule serialization (byte-identical to core)
- Verifying governance proposal with PQ ops
- Checking authority satisfaction above 65535 with account/address authorities
- Validating committee parameter change end-to-end
- Checking uptick CLI PQ commands

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), core
protocol (pqc-protocol-variant-audit), JS SDK (pqc-js-sdk-audit).

## Rules (no exceptions)

1. **Byte-identical to corpus.** Every C++, JS, and Python encoder must
   reproduce tests/fixtures/wire/cases.json exactly.

2. **Variant key/signature types.** Tag + exact bytes, no varint length.
   Match core Tags: 0=ML-DSA-87, 1=ML-DSA-65 (reject), 2=SLH-DSA, 3=SHA-256 commitment (keys);
   0=ML-DSA-87, 1=ML-DSA-65 (reject), 2=SLH-DSA, 3=Hybrid (signatures).

3. **Authority satisfaction.** Weights are uint16 in core; Python accumulator
   must handle > 65535 correctly (use Python int). Account and address
   authorities both supported.

3. **Fee schedule includes new ops.** Tags 78, 79 serialized in correct
   position per operation order.

4. **Governance path end-to-end.** Build, sign, submit, approve, execute
   committee parameter change on private chain.

5. **Envelope validation client-side.** Wrong-length signature rejected
   before broadcast.

6. **Cross-language vectors.** Identical inputs produce identical outputs
   in C++, JS, Python.

## Checklist (every item, in order)

### Variant Serialization

1. **pq_public_key codec.** Tag 0=ML-DSA-87 (2592 B), 1=ML-DSA-65
   (1952 B, reject), 2=SLH-DSA (32/64 B), 3=SHA-256 commitment (32 B).
   Base58 BTSMLD prefix, SHA-384 checksum. Test: corpus match.
   **Plan Task 1.7, 4.2**

2. **pq_signature codec.** Tag 0=ML-DSA-87 (4627 B), 1=ML-DSA-65
   (3309 B, reject), 2=SLH-DSA (per param), 3=Hybrid (4692 B).
   Key reference (32 B) + tag + signature. Test: wrong-length rejected.
   **Plan Task 1.7, 4.2**

### Transaction Building

3. **TransactionBuilder.add_pq_signature.** Appends envelope to
   pq_signatures list. Test: test_pq_fidelity.py.
   **Plan Task 4.2**

4. **get_required_signatures_pq.** Returns { classical, pq } key sets.
   Test: governance end-to-end.
   **Plan Task 4.2**

5. **Proposal with PQ ops.** Serializes PQ operation inside proposal.
   Test: test_pq_fidelity.py.
   **Plan Task 4.2**

### Fee Schedule and Governance

6. **Fee schedule byte-identical.** Includes tags 78, 79 in correct
   position. Test: test_pq_fidelity.py against shared corpus.
   **Plan Task 4.2**

7. **Governance path end-to-end.** Build, sign, submit, approve, execute
   committee parameter change on private chain. Test: test_pq_fidelity.py.
   **Plan Task 4.2**

### Authority and Edge Cases

8. **Authority satisfaction > 65535.** Weights sum correctly with Python
   int. Test: weight_sum_above_65535_does_not_wrap passes.
   **Plan Task 2.7, 4.2**

9. **Account and address authorities.** Both authority types correctly
   handled in PQ path. Test: test_pq_fidelity.py.
   **Plan Task 4.2**

10. **Wrong-length envelope rejected client-side.** Test:
    envelope_wrong_length_rejected passes.
    **Plan Task 4.2**

### Cross-Language Fidelity

11. **Corpus match.** Every case in tests/fixtures/wire/cases.json
    reproduced byte-for-byte. tooling/check_wire_fixtures.py passes.
    **Plan Task 1.7, 4.2**

## Output

```json
{"skill":"pqc-python-sdk-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"PY-01","severity":"Critical|Important|Minor|Note","check":"variant-types|tx-builder|fee-schedule|governance|authority|envelope|corpus-match","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["surfaces not tested"]}
```

Severity: `Critical` = corpus mismatch, envelope wrong-length accepted,
fee schedule tag order wrong, authority satisfaction wraps at 65535,
address authority dropped. `Important` = governance path incomplete,
envelope validation not client-side. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Variant serialization differs from core codec.
- Fee schedule missing tags 78, 79 or wrong order.
- Authority satisfaction uses uint16 and wraps at 65535.
- Address authority silently dropped in migration.
- Envelope validation not done client-side.
- test/fixtures/wire/cases.json not reproduced byte-for-byte.
- PyPI trusted publishing not configured (for WP-P4).