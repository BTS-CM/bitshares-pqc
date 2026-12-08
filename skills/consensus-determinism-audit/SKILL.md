---
name: consensus-determinism-audit
description: >
  Use when auditing hybrid signature determinism (Plan Tasks 2.3, 2.4):
  verify_authority produces same result on all nodes, account_migrate_pq
  is deterministic, and PQ block signing is deterministic. Triggers:
  reviewing protocol/transaction.cpp, chain/db_block.cpp, and the
  authority checker.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Consensus Determinism Audit (BTS-PQ-1-A3 Aligned)

## Overview

Consensus determinism means: same input → same output on every node,
every time. For PQC this means: hybrid signature verification order
doesn't affect result, authority walk is deterministic, and PQ block
signing produces identical blocks from identical state.

This skill aligns with **Spec Sections 4.3, 4.4** and **Plan Tasks 2.3, 2.4**.
It covers acceptance gates **AX-R8, AX-R9**.

## When to Use

- Verifying verify_authority determinism with mixed signatures
- Checking account_migrate_pq evaluator determinism
- Auditing PQ block signing determinism
- Checking no non-deterministic data structures in consensus paths

Do NOT use for: crypto primitives (pqc-crypto-primitive-audit), P2P
transport (pqc-p2p-transport-audit), replay (replay-soak-audit).

## Rules (no exceptions)

1. **Hybrid signature order invariant.** Classical and PQ legs verified
   independently; result is logical AND. Order of signatures in
   pq_signatures array doesn't change outcome.

2. **Authority walk deterministic.** verify_authority iterates
   key_auths and pq_key_auths in defined order (sorted by key bytes).
   Same input authorities + same signatures = same result.

3. **account_migrate_pq deterministic.** Authority walk for multisig
   produces same result on all nodes. No timestamp or randomness in
   migration logic.

4. **PQ block signing deterministic.** Given same witness key, same
   block header, same chain state → same block signature. No randomness
   in signing (ML-DSA hedged signing uses fresh randomizer but output
   is deterministic for given randomizer; randomizer is per-signature,
   not consensus-critical).

5. **No iteration over unordered maps in consensus.** flat_set/flat_map
   used, not std::unordered_map. Iteration order defined.

## Checklist (every item, in order)

### Authority Verification

1. **verify_authority signature order invariant.** Shuffle classical
   signatures and PQ envelopes; result identical. Test: shuffle test
   in pq_authority_tests.cpp.
   **Plan Task 2.3**

2. **Authority walk sorted iteration.** key_auths and pq_key_auths
   iterated in key-byte order. Evidence: protocol/authority.cpp
   verify_authority loop.
   **Plan Task 2.3**

3. **Hybrid signature = AND of legs.** Classical leg verified against
   classical authority; PQ leg verified against pq_key_auths. Both
   must pass for hybrid envelope. Evidence: pq_authorization.cpp.
   **Plan Task 2.3**

### Migration and Block Signing

4. **account_migrate_pq deterministic.** Same input (authorities,
   replacement) → same output on all nodes. Test: run migration on
   two nodes with same state; compare DB.
   **Plan Task 2.6**

5. **PQ block signing deterministic.** Same witness key + same block
   header + same chain state → same block. Test: produce block on
   two nodes; compare signatures.
   **Plan Task 2.4**

6. **No unordered_map in consensus paths.** grep for unordered_map in
   libraries/chain, libraries/protocol consensus files returns only
   non-consensus uses (or flat_map).
   **Plan Task 2.3, 2.4**

## Output

```json
{"skill":"consensus-determinism-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"CD-01","severity":"Critical|Important|Minor|Note","check":"hybrid-order|authority-walk|migrate-determinism|block-signing|unordered-map","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not checked"]}
```

Severity: `Critical` = hybrid signature order changes result, authority
walk not sorted, account_migrate_pq non-deterministic, block signing
non-deterministic, unordered_map in consensus. `Important` = iteration
order not documented. `Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Hybrid signature verification result depends on envelope order.
- verify_authority iterates key_auths in insertion order (not sorted).
- account_migrate_pq uses timestamp or randomness.
- PQ block signing uses non-deterministic randomness in consensus path.
- std::unordered_map used in verify_authority or block signing.