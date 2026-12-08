---
name: hardfork-upgrade-safety-audit
description: >
  Use when auditing consensus upgrade safety for the BTS-PQ-1 hard fork
  (pq0→pq1→pq2→pq3), branch merges, and the new consensus mechanisms
  (variant key/signature types, account_migrate_pq, PQ block signing,
  sunset guard). Triggers: preparing merge boundary tests, reviewing HF
  visitor logic for variant types, auditing state migration at HF
  boundaries, or closing Gate G1/G2 in the rollout plan. "The date passes"
  is not safety; "state hash matches reference" is.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Hardfork-Upgrade Safety Audit (BTS-PQ-1-A3 Aligned)

## Overview

A hardfork is not a date — it is a state migration with irreversible
consensus consequences. This skill audits: branch merges (pq0→pq1→pq2→pq3),
staged HF activations (toolchain → fc crypto → protocol → consensus), and
net-new consensus mechanisms (variant public_key_type/signature_type,
account_migrate_pq, PQ block/witness signing, the legacy sunset guard).
"The date passes" is not safety; "state hash matches reference" is.

The BTS-PQ-1 fork activates on Gate G1 readiness, not a calendar date. The
legacy secp256k1 stack is frozen security-patch-only and must remain able to
verify historical blocks forever (PQ-signed checkpoints are the path to
eventually dropping the code).

This skill aligns with **Spec Sections 4.5, 4.11, 8, 10** and **Plan Tasks 1.6, 1.9, 1.10, 2.4, 2.5**.
It covers acceptance gates **AX-R3, AX-R4, AX-R5, AX-R6, AX-R9, AX-R15**.

## When to Use

- Auditing the pq0→pq1→pq2→pq3 four-branch merge (Appendix B order)
- Reviewing BSIP-137/BSIP-138/BSIP-139 staged HF activation (variant types,
  brainkey derivation, memo format)
- Auditing account_migrate_pq as a consensus upgrade (atomicity +
  determinism + irreversibility)
- Any new op, object, or HF constant that changes consensus rules
  (account_migrate_pq, PQ memo variant, weak-hash HTLC rejection)

Do NOT use for: implementation audit of individual branches
(`pqc-crypto-primitive-audit`, `pqc-protocol-variant-audit`), or
cryptographic primitive audit (use `pqc-crypto-primitive-audit`).

## Rules (no exceptions)

1. **Merge = composition, not union.** Four branches with disjoint op
   ranges still share: maintenance interval order, hardfork visitor,
   database indexes, fee schedule enum, genesis initialization. The merge
   audit must prove no cross-branch invariant violation at every shared
   touchpoint.

2. **Staged HF = state dependency chain.** pq0→pq1→pq2→pq3 is a
   sequence, not a set. pq1's fc crypto types must be valid input for
   pq2's protocol adoption; pq2's variant types must be valid input for
   pq3's consensus enforcement. The audit must trace the chain.

3. **New mechanism = atomicity + determinism + irreversibility.**
   account_migrate_pq must be: atomic (single with_transaction),
   deterministic (authority walk produces same result on all nodes),
   irreversible (migration flag monotonic once PQ authorities installed).
   No evaluator reverts a completed migration.

4. **Evidence is state-hash equivalence + property tests, not logs.** A
   chain_test log does not prove upgrade safety. The gate closes on:
   merge boundary test (pq0+pq1+pq2+pq3 ops in one block = sequential
   application), HF visitor fuzz (random ops at every HF height), state
   hash at HF boundaries, migration atomicity proof.

5. **Legacy isolation is a proof obligation, not a claim.** At every HF
   boundary, legacy secp256k1 verification of historical blocks must keep
   working. No evaluator may FC_ASSERT on PQ-only object existence for
   legacy transactions. This must be proven by test, not asserted in a
   comment.

6. **Format gating is the wire contract.** Legacy blocks serve legacy
   bytes; PQ blocks serve current bytes. A node that serves a historical
   block in the wrong format breaks sync. The format selector reads
   activation block from chain state, not compile-time constant.

7. **Latch is one-way.** pq_serialization_active once true never becomes
   false. Committee vote to clear it is rejected with
   pq_serialization_latch.

**Violating the letter of these rules is violating the spirit of the rules.**

## Checklist (every item, in order)

### Four-Branch Merge (pq0→pq1→pq2→pq3)

1. **Maintenance interval order.** Enumerate all sweeps on the merged
   chain. Prove: (a) no sweep reads state written by a later sweep in the
   same interval; (b) interval ordering preserved across pq0/pq1/pq2/pq3.
   Cite db_maint.cpp line ranges per sweep.

2. **Hardfork visitor collision for variant types.**
   proposal_operation_hardfork_visitor dispatches by HF version. Verify:
   (a) every op tag maps to exactly one evaluator at every HF height;
   (b) no op falls through to the wrong evaluator at boundary heights
   (pre-HF reject, post-HF accept); (c) variant key/signature ops gated
   by the correct pq HF constants.

3. **Database index coexistence.** pq2 adds authority/object schema changes
   for variant types; pq3 adds PQ-signed checkpoint objects. Verify: (a)
   no object_id_type collision; (b) composite secondary index keys are
   disjoint; (c) chainbase schema version bump with migration/replay path.

4. **Fee schedule parameter collision.** Each branch appends to
   fee_parameters_type enum (BSIP-142: PQ signature data fee, size limits,
   signature-byte budget). Verify: (a) legacy op fee IDs unchanged;
   (b) new fee parameters appended at end; (c) no branch inserts into
   pre-existing sequence. Cite protocol/fee_schedule.hpp enum.

5. **Genesis/initialization order.** database::init_genesis constructs
   objects in HF-gated blocks. Verify pq0/pq1/pq2/pq3 genesis lambdas
   don't assume each other's objects exist.

### Staged HF Activation (pq0→pq1→pq2→pq3)

6. **State dependency chain.** For each HF in sequence, prove:
   - pq0 (toolchain): no crypto content, unblocks the build
   - pq1 (fc crypto): ML-DSA/ML-KEM types valid input for pq2
   - pq2 (protocol): variant types valid input for pq3 consensus
   - pq3 (consensus): hard fork gate, sunset guard, PQ block signing
   Cite the evaluator FC_ASSERT or read that enforces each dependency.

7. **Voting-side fork logic.** hardfork_version_vote supermajority
   activates the HF. Audit: (a) dummy dates don't create "zombie HF"
   where vote passes but head_block_time() < date; (b) witness vote
   counting is deterministic; (c) HF activation is monotonic (no rollback).

8. **Legacy asset isolation at each HF.** At every HF boundary, run the
   test suite: legacy secp256k1 operations (transfer, limit order, pool
   swap, HTLC, witness feed) execute with legacy evaluators, no new object
   reads. Any new FC_ASSERT on a PQ-only object for a legacy transaction
   = FAIL.

9. **Format serving fidelity.** At each HF boundary, a node in current
   format serves pre-activation blocks in legacy format. Test:
   `pre_activation_block_serves_legacy_bytes` passes at every HF height.

### New Consensus Mechanisms

10. **account_migrate_pq atomicity + determinism.** Walks the authority
    tree (multisig, threshold, key-weight). Prove: (a) wrapped in a single
    database::with_transaction; (b) deterministic — same input produces
    same result across all nodes; (c) respects weight_threshold exactly.

11. **Migration irreversibility.** Once PQ authorities are installed, the
    migration flag is monotonic. Prove: (a) no evaluator clears PQ
    authorities back to legacy; (b) migrated account excluded from
    legacy-only paths post-sunset; (c) persisted in DB with no rollback
    path.

12. **PQ block/witness signing.** Witness block_signing_key accepts
    ML-DSA-87; signed_block carries the variant signature. Prove both legs
    verified during hybrid window; legacy-only rejected after sunset T.

### Cross-Cutting

13. **Merge boundary test.** Single test case: apply pq0 + pq1 + pq2 +
    pq3 ops in one block at each HF height. Assert post-state equals
    sequential single-branch application. Output:
    build/evidence/merge-boundary-test.log.

14. **HF visitor property test.** Fuzz test generating random op sequences
    across all HF versions (pre-pq0, pq0, pq1, pq2, pq3). Verify
    visitor.visit(op) returns the correct evaluator for every op tag at
    every HF. Output: hf-visitor-fuzz.log.

15. **State hash equivalence.** database::calculate_state_hash() at each
    HF boundary matches pre-merge baseline for legacy assets; new assets
    hash to deterministic values. Output: state-hash-at-hf.json.

16. **Fee schedule regression.** chain_test fee_schedule tests pass at all
    HF heights with legacy + new ops mixed.

17. **Format keyed cache test.** transaction_id_is_keyed_by_format and
    block_id_keyed_by_format pass at each HF boundary.

18. **Activation latch test.** committee_cannot_clear_the_latch and
    unset_parameter_before_floor_stays_legacy pass.

## Output

```json
{"skill":"hardfork-upgrade-safety-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","phase":"merge|staged-hf|mechanism|all",
 "merge":{"maintenance_order":"file:line ranges per sweep",
   "hf_visitor":"PASS|FAIL","db_indexes":"PASS|FAIL",
   "fee_schedule":"PASS|FAIL","genesis_order":"PASS|FAIL",
   "boundary_test":"build/evidence/merge-boundary-test.log"},
 "staged_hf":{"state_chain":["pq0→pq1","pq1→pq2","pq2→pq3"],
   "legacy_isolation":["secp256k1 transfer","limit order","HTLC","witness feed"],
   "voting_logic":"PASS|FAIL",
   "serve_fidelity":"PASS|FAIL"},
 "mechanism":{"migrate_pq_atomicity":"file:line of with_transaction",
   "migrate_pq_determinism":"PASS|FAIL","migrate_pq_irreversibility":"PASS|FAIL",
   "pq_block_signing":"PASS|FAIL"},
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],
 "not_covered":["HFs not exercised in tests","state paths not traced"]}
```

Severity: `Critical` = merge boundary test missing, state dependency chain
broken, account_migrate_pq not atomic/irreversible, legacy isolation FAIL
at any HF, format serving broken, latch clearable. `Important` = maintenance
order unpinned, HF visitor collision possible, fee schedule shift risk.
`Minor`/`Note` = doc deltas.

## Rationalizations (from RED baseline 2026-12-08)

| Excuse | Reality |
|--------|---------|
| "Merge is just git merge; tags don't collide" | Four branches share maintenance order, HF visitor, DB indexes, fee enum, genesis. Tag collision is the LEAST of it. |
| "Staged HFs are independent; dates are dummies" | They are a STATE DEPENDENCY CHAIN. pq1's crypto types feed pq2; pq2's variants feed pq3. Date is the trigger, state is the requirement. |
| "account_migrate_pq is just a new op" | It's a CONSENSUS UPGRADE: atomic transfer + deterministic authority walk + irreversible flag. One bug = stolen accounts or frozen migrations. |
| "Prior rounds covered replay; merge adds no new logic" | Prior rounds replayed branches in isolation. Merge boundary (pq0+pq1+pq2+pq3 ops in one block) has NEVER been tested. That is the audit. |
| "Legacy blocks verify by construction" | Construction is a CLAIM. Test secp256k1 verification of historical blocks at every HF boundary or it's a finding. |
| "Format serving works by default" | A node that flips format one block before its peer serves unreadable blocks. Format selector must read chain state. |

## Red Flags — STOP and prove

- Merge audit reports "no tag collision" and stops.
- Staged HF audit checks dates but not state dependencies.
- account_migrate_pq audit checks evaluator exists but not with_transaction + authority walk + irreversibility.
- No merge boundary test (pq0+pq1+pq2+pq3 ops in one block).
- No HF visitor fuzz test across all HF versions.
- No state hash at HF boundaries.
- Legacy asset test suite doesn't run at every HF boundary.
- Gate closed on "code compiles" or "binary runs" without the evidence artifacts.
- Fork activates on a calendar date without Gate G1.

**All of these mean: the upgrade is NOT audited. Produce the evidence or NO_GO.**