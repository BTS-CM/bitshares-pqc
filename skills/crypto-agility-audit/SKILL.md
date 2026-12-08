---
name: crypto-agility-audit
description: >
  Use when auditing PQC agility slots and CNSA 2.0 anchors (Plan Tasks 1.3, 2.5, 3.4):
  variant registry reserves tags for HQC (FIPS 207) and FN-DSA (FIPS 206),
  governance floors enforce agility bounds, and every protocol negotiation
  has downgrade protection. Triggers: reviewing protocol/types.hpp,
  chain_parameters.hpp, committee_member_evaluator.cpp, and the agility
  registry.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Crypto Agility Audit (BTS-PQ-1-A3 Aligned)

## Overview

Crypto agility is not "we can change later" — it is a consensus-enforced
invariant. The variant registry reserves tags for HQC (FIPS 207) and
FN-DSA (FIPS 206). Governance floors in the committee evaluator prevent
disabling the last PQ family. Every protocol negotiation has explicit
downgrade protection (pq_format_mismatch, pq_required_but_peer_is_legacy).

This skill aligns with **Spec Sections 3, 4.12, 4.14** and **Plan Tasks 1.3, 2.5, 3.4**.
It covers acceptance gates **AX-R9, AX-R14**.

## When to Use

- Verifying pq_public_key_type tags reserve 1=ML-DSA-65, 2=SLH-DSA for HQC/FN-DSA
- Checking pq_signature_type tags reserve 1=ML-DSA-65, 2=SLH-DSA
- Auditing governance invariant validation in committee_member_evaluator.cpp
- Verifying pq_format_mismatch and pq_required_but_peer_is_legacy errors
- Checking disabled_pq_schemes bit set in chain_parameters

Do NOT use for: primitive implementations (pqc-crypto-primitive-audit),
protocol variant types (pqc-protocol-variant-audit), P2P transport
(pqc-p2p-transport-audit).

## Rules (no exceptions)

1. **Tags are reserved, not implemented.** ML-DSA-65 (tag 1) and
   ML-KEM-768 are reserved in both key and signature variant registries.
   They MUST be rejected with unsupported_pq_algorithm. Do not implement
   them in this program.

2. **HQC and FN-DSA slots.** Tag 2 in pq_public_key_type (SLH-DSA) and
   tag 2 in pq_signature_type (SLH-DSA) are the agility escape hatches.
   Future HQC/FN-DSA would use new tags, not reuse these.

3. **Governance floors enforced in evaluator.** Committee vote that:
   - Clears pq_serialization_active latch → rejected (pq_serialization_latch)
   - Disables last approved PQ family → rejected
   - Re-enables ECDSA-only after sunset → rejected
   Permitted agility changes still succeed.

4. **Downgrade protection everywhere.**
   - P2P: pq_format_mismatch, pq_required_but_peer_is_legacy
   - Memo: hybrid path only after latch, fail-closed
   - Block: PQ leg required when witness has PQ key and latch set
   - Authority: classical-only spend rejected post-sunset

5. **No hard-coded algorithm lists.** Accepted algorithms derived from
   variant registry at runtime. New algorithms added by tag, not by
   editing consensus code.

6. **CBOM records algorithm pins.** CycloneDX CBOM includes exact
   algorithm versions and backend pins per repo.

## Checklist (every item, in order)

### Variant Registry Reserves

1. **pq_public_key_type tags.** 0=ML-DSA-87, 1=ML-DSA-65 (reserved,
   reject), 2=SLH-DSA (agility), 3=SHA-256 commitment. Tag 1 rejected
   with unsupported_pq_algorithm. Evidence: pq_key.hpp.
   **Plan Task 1.3**

2. **pq_signature_type tags.** 0=ML-DSA-87, 1=ML-DSA-65 (reserved,
   reject), 2=SLH-DSA (agility), 3=Hybrid. Tag 1 rejected with
   unsupported_pq_algorithm. Evidence: pq_signature.hpp.
   **Plan Task 1.4**

3. **ML-DSA-65 and ML-KEM-768 not implemented.** No backend code,
   no test fixtures, no consensus paths. Evidence: grep for mldsa65,
   mlkem768 returns only reservation comments.
   **Plan Task 1.1, 1.3**

### Governance Floors

4. **validate_pq_governance_change function.** Throws on:
   - last_approved_pq_family_cannot_be_disabled
   - ecdsa_only_authority_cannot_be_reenabled_after_sunset
   - disabling_a_scheme_does_not_strand_funds
   Permitted changes succeed. Evidence: committee_member_evaluator.cpp.
   **Plan Task 3.4**

5. **disabled_pq_schemes bit set.** chain_parameters::ext gains
   optional<uint32_t> disabled_pq_schemes as bit set over pq_public_key_type
   tags, appended last. Evidence: chain_parameters.hpp.
   **Plan Task 3.4**

6. **Committee vote test.** Unanimous witness vote on private chain
   asserts evaluator result for each forbidden transition. Test:
   governance_invariant_tests.cpp passes.
   **Plan Task 3.4**

### Downgrade Protection

7. **P2P downgrade explicit.** pq_format_mismatch and
   pq_required_but_peer_is_legacy errors used. No silent fallback.
   Evidence: stcp_socket.cpp, node.cpp.
   **Plan Task 3.2**

8. **Memo fail-closed.** Encryption error never falls back to classical.
   Hybrid path only after latch. Evidence: pq_memo.cpp, wallet.cpp.
   **Plan Task 3.1**

9. **Block PQ leg required.** When witness has PQ key and latch set,
   classical-only block rejected. Evidence: db_block.cpp.
   **Plan Task 2.4**

10. **Authority classical-only rejected post-sunset.** Transfer evaluator
    refuses classical-only recipient after activation + 6 months.
    Evidence: account_evaluator.cpp.
    **Plan Task 5.1 (Phase 5)**

## Output

```json
{"skill":"crypto-agility-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"CA-01","severity":"Critical|Important|Minor|Note","check":"variant-reserves|ml-dsa-65-not-impl|governance-floors|downgrade-p2p|downgrade-memo|downgrade-block|downgrade-authority|disabled-schemes","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["paths not audited"]}
```

Severity: `Critical` = ML-DSA-65 implemented, governance floor missing,
downgrade silent, tags not reserved. `Important` = disabled_pq_schemes
not in chain_parameters, committee vote test missing. `Minor`/`Note` =
doc deltas.

## Red Flags — STOP and verify

- ML-DSA-65 or ML-KEM-768 backend code exists.
- Tag 1 not rejected with unsupported_pq_algorithm.
- Committee vote to disable last PQ family succeeds.
- Committee vote to clear latch succeeds.
- P2P silently falls back to classical.
- Memo encryption catches exception and continues classical.
- Block with PQ witness key accepts classical-only signature.
- disabled_pq_schemes not a bit set over pq_public_key_type tags.