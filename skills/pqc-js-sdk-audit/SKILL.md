---
name: pqc-js-sdk-audit
description: >
  Use when auditing bitshares-js PQ path (WP-J0..J5, Plan Task 4.1): PQ
  signing, PQ memos, wallet v2 (Argon2id + AES-256-GCM), brainkey PQ
  derivation, fee schedule/governance fidelity, and independent audit.
  Triggers: reviewing lib/serializer/src/operations.js, lib/ecc/, lib/chain/,
  and the PQ modules.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC JS SDK Audit (BTS-PQ-1-A3 Aligned)

## Overview

bitshares-js 3.x-PQ must be byte-identical to core on all wire formats.
This includes: variant key/signature serialization (Types.pq_public_key,
Types.pq_signature), TransactionBuilder PQ paths, fee schedule serialization,
governance proposal encoding, envelope handling, weight accumulation with
BigInt above 2^53, and the new status/getPqStatus surfaces.

This skill aligns with **Spec Sections 4.14, 11** and **Plan Tasks 1.7, 4.1**.
It covers acceptance gates **AX-R3, AX-RJ**.

## When to Use

- Verifying Types.pq_public_key and Types.pq_signature mirror core codecs
- Checking TransactionBuilder.addPqSignature and getRequiredSignaturesPq
- Auditing serializeFeeSchedule (byte-identical to core including tags 78, 79)
- Verifying buildProposalCreate with PQ ops inside
- Checking weight accumulator uses Number ≤ 2^53, BigInt above
- Validating getPqStatus returns { class, activation, latch, deadline, schemes }

Do NOT use for: fc crypto primitives (pqc-crypto-primitive-audit), core
protocol (pqc-protocol-variant-audit), Python SDK (pqc-python-sdk-audit).

## Rules (no exceptions)

1. **Regenerate, don't hand-edit.** operations.js is auto-generated from
   core's js_operation_serializer. Hand edits violate the build chain.

2. **Byte-identical to corpus.** Every C++, JS, and Python encoder must
   reproduce tests/fixtures/wire/cases.json exactly.

3. **Types.pq_public_key / Types.pq_signature.** Exact core codec match.
   Tag + exact bytes, no varint length.

4. **Weight accumulator.** Number up to 2^53, BigInt above. Test with
   65536 and 2^53+1.

5. **Envelope validation client-side.** Wrong-length signature rejected
   before broadcast.

6. **Fee schedule includes new ops.** Tags 78, 79 serialized in correct
   position per operation order.

7. **Governance path end-to-end.** Build, sign, submit, approve, execute
   committee parameter change on private chain.

8. **Status surface.** getPqStatus() renders three new surfaces against
   fixture API responses.

## Checklist (every item, in order)

### Variant Serialization (WP-J1)

1. **Types.pq_public_key codec.** Tag 0=ML-DSA-87 (2592 B), 1=ML-DSA-65
   (1952 B, reject), 2=SLH-DSA (32/64 B), 3=SHA-256 commitment (32 B).
   Base58 BTSMLD prefix, SHA-384 checksum. Test: `fee-schedule.test.js`
   corpus match.
   **Plan Task 1.7, 4.1**

2. **Types.pq_signature codec.** Tag 0=ML-DSA-87 (4627 B), 1=ML-DSA-65
   (3309 B, reject), 2=SLH-DSA (per param), 3=Hybrid (4692 B).
   Key reference (32 B) + tag + signature. Test: `envelope.test.js`
   wrong-length rejected.
   **Plan Task 1.7, 4.1**

### Transaction Building (WP-J2, J3)

3. **TransactionBuilder.addPqSignature.** Appends envelope to
   pq_signatures array. Test: envelope.test.js.
   **Plan Task 4.1**

4. **getRequiredSignaturesPq.** Returns { classical, pq } key sets.
   Test: governance.test.js end-to-end.
   **Plan Task 4.1**

5. **buildProposalCreate with PQ ops.** Serializes PQ operation inside
   proposal. Test: governance.test.js.
   **Plan Task 4.1**

### Fee Schedule and Governance (WP-J4, J5)

6. **serializeFeeSchedule byte-identical.** Includes tags 78, 79 in
   correct position. Test: fee-schedule.test.js against shared corpus.
   **Plan Task 4.1**

7. **Governance path end-to-end.** Build, sign, submit, approve, execute
   committee parameter change on private chain. Test: governance.test.js.
   **Plan Task 4.1**

### Weight and Status

8. **Weight accumulator.** Number ≤ 2^53, BigInt above. Test:
   weight.test.js covers 65536 and 2^53+1.
   **Plan Task 4.1**

9. **getPqStatus surface.** Returns { class, activation, latch, deadline,
   schemes }. Test: status.test.js against fixture API responses.
   **Plan Task 4.1**

### Cross-Language Fidelity

10. **Corpus match.** Every case in tests/fixtures/wire/cases.json
    reproduced byte-for-byte. tooling/check_wire_fixtures.py passes.
    **Plan Task 1.7, 4.1**

## Output

```json
{"skill":"pqc-js-sdk-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"JS-01","severity":"Critical|Important|Minor|Note","check":"variant-types|tx-builder|fee-schedule|governance|weight|status|corpus-match","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["surfaces not tested"]}
```

Severity: `Critical` = hand-edited operations.js, corpus mismatch,
envelope wrong-length accepted, fee schedule tag order wrong, weight wraps
at 65535. `Important` = BigInt not used above 2^53, governance path
incomplete, status surface missing. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- operations.js hand-edited instead of regenerated from js_operation_serializer.
- Types.pq_public_key or Types.pq_signature differ from core codec.
- serializeFeeSchedule missing tags 78, 79 or wrong order.
- Weight accumulator uses Number for > 2^53.
- Envelope validation not done client-side.
- getPqStatus surface missing or wrong shape.
- test/fixtures/wire/cases.json not reproduced.