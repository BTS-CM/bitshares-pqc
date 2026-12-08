---
name: pqc-fee-economics
description: >
  Use when auditing BSIP-142 fee schedule and state bloat (Section 4,
  Plan Tasks 1.5, 2.7): exact-length checks, count caps, dedicated PQ
  signature budget, measured performance table, and fee parameter
  collision avoidance. Triggers: reviewing protocol/fee_schedule.hpp,
  protocol/fee_schedule.cpp, chain_parameters.hpp, and the fee parameters
  for PQ operations.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# PQC Fee Economics Audit (BTS-PQ-1-A3 Aligned)

## Overview

The fee schedule must handle PQ signatures without breaking legacy
economics. Key mechanisms: exact-length checks (no varint length on PQ
types), count caps (max signatures per tx), dedicated PQ signature byte
budget (chain parameter), and cheap-checks-first ordering (structure
before crypto). Fee parameters append at end of enum, never insert.

This skill aligns with **Spec Section 4** and **Plan Tasks 1.5, 2.7**.
It covers acceptance gates **AX-R3, AX-R13**.

## When to Use

- Verifying fee_parameters enum appends only (tags 78, 79)
- Checking pq_signature_data_fee and maximum_signature_data_size parameters
- Auditing exact-length checks on PQ signatures
- Validating count caps and byte budget
- Ensuring cheap-checks-first in signature store

Do NOT use for: core protocol types (pqc-protocol-variant-audit), client
SDKs (pqc-js-sdk-audit, pqc-python-sdk-audit).

## Rules (no exceptions)

1. **Fee parameters append only.** New fee parameters for account_migrate_pq
   (tag 79) and unblind_to_pq_account (tag 78) appended at end. Legacy
   fee IDs unchanged. transform_to_fee_parameters derives from operation
   order automatically.

2. **Exact-length checks on PQ signatures.** PQ signature envelope has
   known size per tag. No varint length prefix. Rejection before
   allocation. Cheap check: declared size == expected size for tag.

3. **Count cap.** Max signatures per transaction (chain parameter:
   maximum_signature_count). Default 100. Rejected before verification.

4. **Byte budget.** Max total signature bytes per transaction (chain
   parameter: maximum_signature_data_size). Default 1 MB. Rejected before
   verification.

5. **Cheap checks first.** Signature store constructor does: count cap
   check, byte budget check, tag validity, exact length, duplicate
   key_ref rejection. Only then calls cryptographic verify().

6. **Fee quoted = fee charged.** get_required_fees computes size under
   the format the chain will use (next block's format). API fee quote
   matches chain charge.

7. **Measured performance table.** BSIP-142 includes measured per-op
   ratios and aggregate block validation figure. Not "comparable to
   ECDSA".

## Checklist (every item, in order)

### Fee Parameter Structure

1. **Fee parameters append only.** transform_to_fee_parameters derives
   from operation order. Tags 78, 79 at end. Legacy 0-77 unchanged.
   tooling/check_operation_tags.py passes. Evidence: fee_schedule.hpp.
   **Plan Task 1.5**

2. **PQ fee parameters in chain_parameters.** pq_signature_data_fee
   (per-byte), maximum_signature_data_size (budget), maximum_signature_count
   (count cap), chainbase_schema_version. Appended last in ext.
   Evidence: chain_parameters.hpp.
   **Plan Task 1.10, 2.7**

### Signature Store Economics

3. **Exact-length check.** pq_signature_store constructor validates
   each envelope: tag valid, length == expected for tag. Rejects
   pq_signature_size_mismatch before verify(). Evidence: pq_authorization.cpp.
   **Plan Task 2.2**

4. **Count cap.** maximum_signature_count parameter. 10,000 signatures
   rejected cheaply (< 1 ms, zero verify calls). Test:
   over_length_rejected_before_verify uses counting backend.
   **Plan Task 2.2**

5. **Byte budget.** maximum_signature_data_size parameter. 1 MB default.
   Test: over_budget_rejected_before_verify.
   **Plan Task 2.2**

6. **Duplicate key_ref rejection.** Two envelopes with same key_id
   rejected with pq_duplicate_key_reference. Test:
   duplicate_key_ref_rejected.
   **Plan Task 2.2**

7. **Cheap checks first.** Constructor order: count cap, byte budget,
   tag validity, exact length, duplicate key_ref. Only then verify().
   Evidence: pq_authorization.cpp constructor.
   **Plan Task 2.2**

### Fee Quoting

8. **get_required_fees uses next block format.** database::
   serialization_format_for_block(head_block_num() + 1) used for size
   calculation. Test: quoted_fee_matches_the_fee_the_chain_charges passes.
   **Plan Task 2.7**

9. **Performance table measured.** BSIP-142 includes: per-op CPU cycles,
   memory, wall time for PQ vs legacy; aggregate block validation at
   max block size. Not "comparable to ECDSA".
   **Plan Task 4.4 (BSIP-142)**

## Output

```json
{"skill":"pqc-fee-economics","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"FE-01","severity":"Critical|Important|Minor|Note","check":"fee-params-append|pq-fee-params|exact-length|count-cap|byte-budget|cheap-first|fee-quote|perf-table","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["checks not audited"]}
```

Severity: `Critical` = fee parameter insert (not append), PQ signature
has varint length, count cap missing, byte budget missing, cheap checks
not first, fee quote uses legacy size. `Important` = performance table
not measured, duplicate key_ref not rejected. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Fee parameter inserted at tag 42 (shifts all later fees).
- PQ signature envelope has varint length prefix.
- maximum_signature_count not enforced before verify.
- maximum_signature_data_size not enforced before verify.
- verify() called before structure checks.
- get_required_fees uses current format instead of next block format.
- BSIP-142 says "comparable to ECDSA" without measurements.