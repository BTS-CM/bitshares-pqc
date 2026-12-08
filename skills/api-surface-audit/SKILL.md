---
name: api-surface-audit
description: >
  Use when auditing API compatibility and PQ-aware discovery (Plan Task 2.7):
  published arity preserved, fee quote matches chain charge, weight
  accumulator uses uint64_t, and new PQ discovery methods. Triggers:
  reviewing app/database_api.cpp, wallet/wallet.cpp, and the arity
  checker tool.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# API Surface Audit (BTS-PQ-1-A3 Aligned)

## Overview

The API is the contract between core and clients. Every published
method signature is immutable. New methods are `_pq` variants. Fee
quotes must match what the chain charges. Weight accumulator uses
uint64_t (chain type). Third-party clients discover required PQ keys.

This skill aligns with **Spec Sections 4.13, 4.14** and **Plan Task 2.7**.
It covers acceptance gates **AX-R13**.

## When to Use

- Running tooling/check_api_arity.py against pre-PQ baseline (commit 28b4bd51)
- Verifying get_required_fees uses next block format
- Checking wallet weight accumulator uses uint64_t
- Validating new PQ discovery methods (_pq variants)

Do NOT use for: core protocol (pqc-protocol-variant-audit), client SDKs
(pqc-js-sdk-audit, pqc-python-sdk-audit).

## Rules (no exceptions)

1. **Arity preserved.** No removed methods, no renamed arguments, no
   changed argument counts. check_api_arity.py diffs against
   docs/api-baseline.json (generated from commit 28b4bd51).

2. **New methods are _pq variants.** Never change existing signature.
   Add: get_required_signatures_pq, get_potential_signatures_pq,
   verify_account_authority_pq, create_witness_pq, update_witness_pq.

3. **Fee quote = chain charge.** get_required_fees computes size under
   `database::serialization_format_for_block(head_block_num() + 1)`.
   Not legacy size.

4. **Broadcast callback uses format-keyed id.** broadcast_transaction_
   with_callback registers under id computed with the format the chain
   will use.

5. **Wallet weight accumulator uses uint64_t.** Not BigInt in C++.
   Chain type is uint64_t.

6. **Third-party discovery.** Client can call get_required_signatures_pq
   and get_potential_signatures_pq to discover required PQ keys before
   signing.

## Checklist (every item, in order)

### Arity Preservation

1. **check_api_arity.py passes.** Diffs every reflected method name
   and argument count against docs/api-baseline.json (from commit
   28b4bd51). Fails on removed method, renamed arg, changed count.
   **Plan Task 2.7**

2. **No changed existing signatures.** grep for method names in
   database_api.hpp shows no removals/renames. Only _pq additions.
   **Plan Task 2.7**

### Fee Quoting

3. **Quoted fee matches chain charge.** Test: `quoted_fee_matches_the_fee_the_chain_charges`
   passes. Fee quote uses next block format size.
   **Plan Task 2.7**

4. **get_required_fees uses next block format.**
   serialization_format_for_block(head_block_num() + 1) used.
   Evidence: fee_schedule.cpp.
   **Plan Task 2.7**

### Weight and Discovery

5. **Weight accumulator uint64_t.** Wallet and chain use uint64_t
   for weight sums. Test: `weight_sum_above_65535_does_not_wrap` passes.
   **Plan Task 2.7**

6. **PQ discovery methods.** get_required_signatures_pq,
   get_potential_signatures_pq, verify_account_authority_pq,
   create_witness_pq, update_witness_pq exist and work.
   Test: `third_party_client_discovers_required_pq_keys` passes.
   **Plan Task 2.7**

6. **Broadcast callback format-keyed.** Registers under id computed
   with format chain will use. Evidence: database_api.cpp.
   **Plan Task 2.7**

## Output

```json
{"skill":"api-surface-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"API-01","severity":"Critical|Important|Minor|Note","check":"arity-preserved|fee-quote|weight-uint64|pq-discovery|broadcast-format","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["endpoints not checked"]}
```

Severity: `Critical` = published method removed/renamed, fee quote
uses legacy size, weight wraps at 65535, PQ discovery missing.
`Important` = broadcast callback uses wrong format. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- check_api_arity.py fails.
- get_required_fees uses current format instead of next block format.
- Weight accumulator uses BigInt in C++.
- New methods replace old ones instead of _pq variants.
- broadcast_transaction_with_callback registers under legacy-format id.